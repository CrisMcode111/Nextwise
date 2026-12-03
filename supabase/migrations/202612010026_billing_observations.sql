-- Owner-entered provider account totals are observations, not per-discovery
-- charges, independently verified invoices, or a spending cap. Revisions are
-- append-only so corrections do not erase earlier observations.
create table whatnext_private.billing_observations (
  provider text not null check(provider in ('openai','tavily')),
  period_month date not null check(period_month=date_trunc('month',period_month::timestamp)::date),
  revision bigint not null check(revision>0),
  total_microusd bigint not null check(total_microusd between 0 and 1000000000000),
  source_type text not null check(source_type in ('invoice','dashboard')),
  recorded_by uuid not null references auth.users(id),
  recorded_at timestamptz not null default pg_catalog.clock_timestamp(),
  primary key(provider,period_month,revision)
);
alter table whatnext_private.billing_observations enable row level security;
revoke all on whatnext_private.billing_observations from public,anon,authenticated,service_role;

create function whatnext_private.admin_billing_observation(p_provider text,p_month date) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
  if p_provider is null or p_provider not in ('openai','tavily') or p_month is null
    or p_month<>pg_catalog.date_trunc('month',p_month::timestamp)::date then return null; end if;
  select pg_catalog.to_jsonb(b) into result from whatnext_private.billing_observations b
    where b.provider=p_provider and b.period_month=p_month order by b.revision desc limit 1;
  return pg_catalog.jsonb_build_object('observation',result,
    'history',(select coalesce(pg_catalog.jsonb_agg(pg_catalog.to_jsonb(h) order by h.revision desc),'[]'::jsonb) from
      (select revision,total_microusd,source_type,recorded_by,recorded_at from whatnext_private.billing_observations
       where provider=p_provider and period_month=p_month order by revision desc limit 25) h),
    'quota_month_discoveries',(select count(*) from whatnext_private.discoveries d where d.quota_month=p_month),
    'quota_month_authorized_model_calls',(select coalesce(sum(d.planning_calls+d.assessment_calls),0) from whatnext_private.discoveries d where d.quota_month=p_month),
    'quota_month_authorized_searches',(select coalesce(sum(d.search_calls),0) from whatnext_private.discoveries d where d.quota_month=p_month),
    'quota_month_uncertain',(select count(*) from whatnext_private.discoveries d where d.quota_month=p_month and d.usage_status='uncertain'));
end $$;

create function whatnext_private.admin_record_billing_observation(p_actor uuid,p_provider text,p_month date,
  p_expected bigint,p_total bigint,p_source text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare previous whatnext_private.billing_observations%rowtype; revision bigint;
begin
  if p_actor is null or p_provider is null or p_provider not in ('openai','tavily') or p_month is null
    or p_month<>pg_catalog.date_trunc('month',p_month::timestamp)::date or p_expected is null or p_expected<0
    or p_total is null or p_total not between 0 and 1000000000000
    or p_source is null or p_source not in ('invoice','dashboard') then return false; end if;
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('billing:'||p_provider||':'||p_month::text,0));
  select * into previous from whatnext_private.billing_observations
    where provider=p_provider and period_month=p_month order by revision desc limit 1;
  revision:=coalesce(previous.revision,0);
  if revision<>p_expected then return false; end if;
  insert into whatnext_private.billing_observations(provider,period_month,revision,total_microusd,source_type,recorded_by)
    values(p_provider,p_month,revision+1,p_total,p_source,p_actor);
  insert into whatnext_private.admin_audit(actor_id,action,details)
    values(p_actor,'billing_observation_recorded',pg_catalog.jsonb_build_object('previous_version',revision,'new',revision+1));
  return true;
end $$;
revoke all on function whatnext_private.admin_billing_observation(text,date) from public,anon,authenticated;
revoke all on function whatnext_private.admin_record_billing_observation(uuid,text,date,bigint,bigint,text) from public,anon,authenticated;
grant execute on function whatnext_private.admin_billing_observation(text,date) to service_role;
grant execute on function whatnext_private.admin_record_billing_observation(uuid,text,date,bigint,bigint,text) to service_role;
