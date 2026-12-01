-- Foundation only. Apply to a disposable database first; never auto-apply to production.
create schema if not exists whatnext_private;
revoke all on schema whatnext_private from public, anon, authenticated;
grant usage on schema whatnext_private to service_role;

create table whatnext_private.beta_settings (
  singleton boolean primary key default true check (singleton),
  registration_enabled boolean not null default false,
  discovery_enabled boolean not null default false,
  financial_exposure_accepted boolean not null default false,
  max_admitted integer not null default 5 check (max_admitted >= 0),
  user_daily integer not null default 1 check (user_daily >= 0),
  user_monthly integer not null default 10 check (user_monthly >= 0),
  global_daily integer not null default 5 check (global_daily >= 0),
  global_monthly integer not null default 50 check (global_monthly >= 0),
  quota_timezone text not null default 'Europe/Paris',
  version bigint not null default 1 check (version > 0),
  modified_at timestamptz not null default clock_timestamp()
);
insert into whatnext_private.beta_settings(singleton) values(true);

create table whatnext_private.beta_users (
  user_id uuid primary key references auth.users(id),
  status text not null default 'waiting' check (status in ('waiting','admitted','suspended','revoked')),
  queued_at timestamptz not null default clock_timestamp(),
  admitted_at timestamptz,
  modified_at timestamptz not null default clock_timestamp()
);
create index beta_waiting_queue on whatnext_private.beta_users(queued_at,user_id) where status='waiting';

create table whatnext_private.discoveries (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references whatnext_private.beta_users(user_id),
  idempotency_key uuid not null,
  request_digest bytea not null check (octet_length(request_digest)=32),
  quota_day date not null,
  quota_month date not null,
  engine_version text not null check (length(engine_version) between 1 and 100),
  language text not null check (language in ('en','fr')),
  state text not null default 'reserved' check (state in ('reserved','running','awaiting_clarification','completed','failed','interrupted')),
  usage_status text not null default 'reserved' check (usage_status in ('reserved','confirmed','uncertain')),
  planning_calls integer not null default 0 check (planning_calls >= 0),
  assessment_calls integer not null default 0 check (assessment_calls >= 0),
  search_calls integer not null default 0 check (search_calls >= 0),
  confirmed_cost_microusd bigint check (confirmed_cost_microusd >= 0),
  estimated_cost_microusd bigint check (estimated_cost_microusd >= 0),
  diagnostic_code text check (length(diagnostic_code) <= 100),
  created_at timestamptz not null default clock_timestamp(),
  completed_at timestamptz,
  unique(user_id,idempotency_key)
);
create unique index discovery_one_active on whatnext_private.discoveries(user_id)
  where state in ('reserved','running','awaiting_clarification');
create index discovery_quota_day on whatnext_private.discoveries(quota_day,user_id);
create index discovery_quota_month on whatnext_private.discoveries(quota_month,user_id);

create table whatnext_private.discovery_attempts (
  id uuid primary key default gen_random_uuid(),
  discovery_id uuid not null references whatnext_private.discoveries(id),
  sequence smallint not null check (sequence in (1,2)),
  planning_allowance smallint not null check (planning_allowance between 0 and 1),
  assessment_allowance smallint not null check (assessment_allowance between 0 and 1),
  search_allowance smallint not null check (search_allowance between 0 and 3),
  state text not null default 'reserved' check (state in ('reserved','running','completed','failed','interrupted')),
  lease_id uuid,
  lease_expires_at timestamptz,
  usage_status text not null default 'reserved' check (usage_status in ('reserved','confirmed','uncertain')),
  unique(discovery_id,sequence)
);

create table whatnext_private.recommendation_refs (
  id uuid primary key default gen_random_uuid(),
  discovery_id uuid not null references whatnext_private.discoveries(id),
  novelty text check (novelty in ('recent_development','established_opportunity','novelty_unverified')),
  quotation_matched boolean,
  source_date_available boolean,
  created_at timestamptz not null default clock_timestamp(),
  unique(id,discovery_id)
);
create table whatnext_private.feedback_events (
  id uuid primary key default gen_random_uuid(),
  discovery_id uuid not null references whatnext_private.discoveries(id),
  recommendation_id uuid,
  user_id uuid not null references whatnext_private.beta_users(user_id),
  event_type text not null,
  evaluation text not null check (length(evaluation) between 1 and 100),
  comment text check (length(comment) <= 500),
  engine_version text not null,
  idempotency_key uuid not null,
  created_at timestamptz not null default clock_timestamp(),
  unique(user_id,idempotency_key),
  foreign key(recommendation_id,discovery_id) references whatnext_private.recommendation_refs(id,discovery_id)
);
create table whatnext_private.investigation_cases (
  id uuid primary key default gen_random_uuid(),
  investigator text not null check (investigator in ('evidence','relevance','blind_spot','evolution')),
  trigger_code text not null, engine_version text not null,
  observation text not null, hypothesis text, resolution text,
  review_status text not null default 'open' check (review_status in ('open','under_review','confirmed','rejected','inconclusive','resolved')),
  human_validated boolean not null default false,
  created_at timestamptz not null default clock_timestamp()
);
create table whatnext_private.evolution_records (
  id uuid primary key default gen_random_uuid(),
  case_id uuid references whatnext_private.investigation_cases(id),
  record_type text not null, generalized_finding text, affected_component text,
  baseline_version text, candidate_version text, evaluation_criteria text,
  experiment_outcome text, approval_state text not null default 'draft' check (approval_state in ('draft','approved','rejected')),
  rollback_reference text, created_at timestamptz not null default clock_timestamp()
);
create table whatnext_private.admin_audit (
  id uuid primary key default gen_random_uuid(),
  actor_id uuid not null references auth.users(id), action text not null,
  target_user_id uuid references auth.users(id), created_at timestamptz not null default clock_timestamp()
);

alter table whatnext_private.beta_settings enable row level security;
alter table whatnext_private.beta_users enable row level security;
alter table whatnext_private.discoveries enable row level security;
alter table whatnext_private.discovery_attempts enable row level security;
alter table whatnext_private.recommendation_refs enable row level security;
alter table whatnext_private.feedback_events enable row level security;
alter table whatnext_private.investigation_cases enable row level security;
alter table whatnext_private.evolution_records enable row level security;
alter table whatnext_private.admin_audit enable row level security;
revoke all on all tables in schema whatnext_private from public, anon, authenticated;

-- The caller is a privileged server which has independently verified the identity.
-- The singleton row serializes admission, settings changes, and all quota reservations.
create function whatnext_private.admit(p_user uuid) returns text
language plpgsql security definer set search_path = '' as $$
declare s whatnext_private.beta_settings%rowtype; u whatnext_private.beta_users%rowtype;
begin
  select * into strict s from whatnext_private.beta_settings where singleton for update;
  insert into whatnext_private.beta_users(user_id) values(p_user) on conflict do nothing;
  select * into strict u from whatnext_private.beta_users where user_id=p_user for update;
  if s.registration_enabled then
    -- Promote the oldest queue entries first, using UUID as deterministic tie breaker.
    update whatnext_private.beta_users set status='admitted', admitted_at=clock_timestamp(), modified_at=clock_timestamp()
      where user_id in (select user_id from whatnext_private.beta_users where status='waiting'
        order by queued_at,user_id limit greatest(0,s.max_admitted-(select count(*)::integer from whatnext_private.beta_users where status='admitted')));
  end if;
  return (select status from whatnext_private.beta_users where user_id=p_user);
end $$;

create function whatnext_private.reserve(p_user uuid,p_key uuid,p_digest bytea,p_engine text,p_language text)
returns table(result text, discovery_id uuid, attempt_id uuid)
language plpgsql security definer set search_path = '' as $$
declare s whatnext_private.beta_settings%rowtype; d whatnext_private.discoveries%rowtype;
  day_value date; month_value date; new_id uuid; new_attempt uuid;
begin
  select * into strict s from whatnext_private.beta_settings where singleton for update;
  if not exists(select 1 from whatnext_private.beta_users where user_id=p_user and status='admitted') then
    return query select 'not_admitted'::text,null::uuid,null::uuid; return;
  end if;
  if not s.discovery_enabled or not s.financial_exposure_accepted then return query select 'disabled'::text,null::uuid,null::uuid; return; end if;
  select * into d from whatnext_private.discoveries where user_id=p_user and idempotency_key=p_key;
  if found then
    if d.request_digest is distinct from p_digest or d.engine_version is distinct from p_engine or d.language is distinct from p_language then
      return query select 'idempotency_conflict'::text,d.id,null::uuid;
    else return query select 'existing'::text,d.id,null::uuid; end if; return;
  end if;
  if exists(select 1 from whatnext_private.discoveries where user_id=p_user and state in ('reserved','running','awaiting_clarification')) then
    return query select 'active'::text,null::uuid,null::uuid; return;
  end if;
  day_value := (clock_timestamp() at time zone s.quota_timezone)::date;
  month_value := date_trunc('month',day_value::timestamp)::date;
  if (select count(*) from whatnext_private.discoveries where user_id=p_user and quota_day=day_value)>=s.user_daily
    or (select count(*) from whatnext_private.discoveries where user_id=p_user and quota_month=month_value)>=s.user_monthly
    or (select count(*) from whatnext_private.discoveries where quota_day=day_value)>=s.global_daily
    or (select count(*) from whatnext_private.discoveries where quota_month=month_value)>=s.global_monthly then
    return query select 'quota_exhausted'::text,null::uuid,null::uuid; return;
  end if;
  insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language)
    values(p_user,p_key,p_digest,day_value,month_value,p_engine,p_language) returning id into new_id;
  insert into whatnext_private.discovery_attempts(discovery_id,sequence,planning_allowance,assessment_allowance,search_allowance)
    values(new_id,1,1,1,3) returning id into new_attempt;
  return query select 'reserved'::text,new_id,new_attempt;
end $$;

revoke all on function whatnext_private.admit(uuid) from public, anon, authenticated;
revoke all on function whatnext_private.reserve(uuid,uuid,bytea,text,text) from public, anon, authenticated;
grant execute on function whatnext_private.admit(uuid) to service_role;
grant execute on function whatnext_private.reserve(uuid,uuid,bytea,text,text) to service_role;
