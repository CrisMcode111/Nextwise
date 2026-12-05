-- Provisional synthetic-tested 90-day retention. Historical month totals are
-- kept separately from individual records; they are not provider invoices.
alter table whatnext_private.privacy_export_requests add column disposed_at timestamptz;
alter table whatnext_private.privacy_export_requests add column disposed_by uuid references auth.users(id);
alter table whatnext_private.privacy_export_requests add column disposal_reason text;
alter table whatnext_private.privacy_export_requests add constraint privacy_export_disposal_complete
  check ((disposed_at is null and disposed_by is null and disposal_reason is null) or
    (disposed_at is not null and disposed_by is not null and pg_catalog.length(pg_catalog.btrim(disposal_reason)) between 1 and 2000));
create table whatnext_private.retention_monthly_totals (
  quota_month date primary key,
  discoveries bigint not null default 0,
  completed bigint not null default 0,
  interrupted bigint not null default 0,
  planning bigint not null default 0,
  assessment bigint not null default 0,
  searches bigint not null default 0,
  estimated_total numeric not null default 0,
  estimated_count bigint not null default 0,
  confirmed_total numeric not null default 0,
  confirmed_count bigint not null default 0,
  responses bigint not null default 0,
  input_total numeric not null default 0,
  input_count bigint not null default 0,
  output_total numeric not null default 0,
  output_count bigint not null default 0,
  cached_total numeric not null default 0,
  cached_count bigint not null default 0
);
alter table whatnext_private.retention_monthly_totals enable row level security;
revoke all on whatnext_private.retention_monthly_totals from public,anon,authenticated,service_role;

-- Erasure can be pending before its inventory is captured, for example while
-- the subject has an active execution. Protect shared links during that gap.
create function whatnext_private.retention_case_pending_erasure(p_case uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists(select 1 from whatnext_private.beta_users u
    where u.erasure_requested_at is not null and u.erasure_completed_at is null and (
      exists(select 1 from whatnext_private.case_feedback_refs r join whatnext_private.feedback_events f on f.id=r.feedback_id
        where r.case_id=p_case and f.user_id=u.user_id)
      or exists(select 1 from whatnext_private.case_quotation_refs r join whatnext_private.discoveries d on d.id=r.discovery_id
        where r.case_id=p_case and d.user_id=u.user_id)
      or exists(select 1 from whatnext_private.case_execution_signal_refs r join whatnext_private.discoveries d on d.id=r.discovery_id
        where r.case_id=p_case and d.user_id=u.user_id)
      or exists(select 1 from whatnext_private.case_source_refs r join whatnext_private.recommendation_refs rr on rr.id=r.recommendation_id
        join whatnext_private.discoveries d on d.id=rr.discovery_id where r.case_id=p_case and d.user_id=u.user_id)))
$$;
revoke all on function whatnext_private.retention_case_pending_erasure(uuid) from public,anon,authenticated,service_role;

create function whatnext_private.retention_case_protected(p_discovery uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists(select 1 from (
    select case_id from whatnext_private.case_quotation_refs where discovery_id=p_discovery
    union select case_id from whatnext_private.case_execution_signal_refs where discovery_id=p_discovery
    union select r.case_id from whatnext_private.case_source_refs r join whatnext_private.recommendation_refs rr on rr.id=r.recommendation_id where rr.discovery_id=p_discovery
  ) links where exists(select 1 from whatnext_private.privacy_export_items i
      join whatnext_private.privacy_export_requests r on r.id=i.request_id
      where i.item_kind='case' and i.item_id=links.case_id and r.disposed_at is null)
    or exists(select 1 from whatnext_private.privacy_erasure_review_items i
      join whatnext_private.privacy_erasure_reviews r on r.id=i.review_id
      join whatnext_private.beta_users u on u.user_id=r.user_id
      where i.item_kind='case' and i.item_id=links.case_id and u.erasure_requested_at is not null and u.erasure_completed_at is null)
    or whatnext_private.retention_case_pending_erasure(links.case_id))
$$;
revoke all on function whatnext_private.retention_case_protected(uuid) from public,anon,authenticated,service_role;

create function whatnext_private.admin_expire_usage(p_actor uuid) returns integer
language plpgsql security definer set search_path = '' as $$
declare d whatnext_private.discoveries%rowtype; s whatnext_private.beta_settings%rowtype;
  day_value date; month_value date; n integer:=0; m record;
begin
  if p_actor is null then raise exception 'missing actor'; end if;
  select * into strict s from whatnext_private.beta_settings where singleton for update;
  day_value:=(pg_catalog.clock_timestamp() at time zone s.quota_timezone)::date;
  month_value:=pg_catalog.date_trunc('month',day_value::timestamp)::date;
  for d in select x.* from whatnext_private.discoveries x
    join whatnext_private.beta_users u on u.user_id=x.user_id
    where x.created_at < pg_catalog.clock_timestamp()-interval '90 days'
      and x.completed_at < pg_catalog.clock_timestamp()-interval '90 days'
      and x.quota_day<day_value and x.quota_month<month_value
      and x.state in ('completed','failed','interrupted') and x.usage_status='confirmed'
      and (u.erasure_requested_at is null or u.erasure_completed_at is not null)
      and not exists(select 1 from whatnext_private.privacy_export_requests r where r.user_id=x.user_id and r.disposed_at is null)
      and not exists(select 1 from whatnext_private.retention_holds h where h.discovery_id=x.id and h.released_at is null)
      and not exists(select 1 from whatnext_private.feedback_events f where f.discovery_id=x.id)
      and not exists(select 1 from whatnext_private.feedback_current f where f.discovery_id=x.id)
      and not whatnext_private.retention_case_protected(x.id)
      and not exists(select 1 from whatnext_private.discovery_attempts a where a.discovery_id=x.id
        and (a.state in ('reserved','running') or a.usage_status<>'confirmed'
          or a.created_at>=pg_catalog.clock_timestamp()-interval '90 days'))
      and not exists(select 1 from whatnext_private.model_usage_reports r join whatnext_private.discovery_attempts a on a.id=r.attempt_id
        where a.discovery_id=x.id and r.received_at>=pg_catalog.clock_timestamp()-interval '90 days')
    order by x.created_at,x.id limit 10 for update of x skip locked
  loop
    -- Recheck after the discovery lock. Hold creation and feedback operations
    -- take that lock and may have committed since the candidate snapshot.
    if not exists(select 1 from whatnext_private.discoveries x join whatnext_private.beta_users u on u.user_id=x.user_id
      where x.id=d.id and x.created_at<pg_catalog.clock_timestamp()-interval '90 days'
        and x.completed_at<pg_catalog.clock_timestamp()-interval '90 days'
        and x.quota_day<day_value and x.quota_month<month_value and x.state in ('completed','failed','interrupted')
        and x.usage_status='confirmed' and (u.erasure_requested_at is null or u.erasure_completed_at is not null))
      or exists(select 1 from whatnext_private.privacy_export_requests r where r.user_id=d.user_id and r.disposed_at is null)
      or exists(select 1 from whatnext_private.retention_holds h where h.discovery_id=d.id and h.released_at is null)
      or exists(select 1 from whatnext_private.feedback_events f where f.discovery_id=d.id)
      or exists(select 1 from whatnext_private.feedback_current f where f.discovery_id=d.id)
      or whatnext_private.retention_case_protected(d.id)
      or exists(select 1 from whatnext_private.discovery_attempts a where a.discovery_id=d.id and
        (a.state in ('reserved','running') or a.usage_status<>'confirmed' or a.created_at>=pg_catalog.clock_timestamp()-interval '90 days'))
      or exists(select 1 from whatnext_private.model_usage_reports r join whatnext_private.discovery_attempts a on a.id=r.attempt_id
        where a.discovery_id=d.id and r.received_at>=pg_catalog.clock_timestamp()-interval '90 days') then continue; end if;
    select count(*) responses,coalesce(sum(r.input_tokens),0) input_total,count(r.input_tokens) input_count,
      coalesce(sum(r.output_tokens),0) output_total,count(r.output_tokens) output_count,
      coalesce(sum(r.cached_input_tokens),0) cached_total,count(r.cached_input_tokens) cached_count
      into m from whatnext_private.model_usage_reports r join whatnext_private.discovery_attempts a on a.id=r.attempt_id
      where a.discovery_id=d.id;
    insert into whatnext_private.retention_monthly_totals as t
      (quota_month,discoveries,completed,interrupted,planning,assessment,searches,estimated_total,estimated_count,
       confirmed_total,confirmed_count,responses,input_total,input_count,output_total,output_count,cached_total,cached_count)
    values(d.quota_month,1,(d.state='completed')::integer,(d.state='interrupted')::integer,d.planning_calls,d.assessment_calls,d.search_calls,
      coalesce(d.estimated_cost_microusd,0),(d.estimated_cost_microusd is not null)::integer,
      coalesce(d.confirmed_cost_microusd,0),(d.confirmed_cost_microusd is not null)::integer,
      m.responses,m.input_total,m.input_count,m.output_total,m.output_count,m.cached_total,m.cached_count)
    on conflict(quota_month) do update set discoveries=t.discoveries+excluded.discoveries,completed=t.completed+excluded.completed,
      interrupted=t.interrupted+excluded.interrupted,planning=t.planning+excluded.planning,assessment=t.assessment+excluded.assessment,
      searches=t.searches+excluded.searches,estimated_total=t.estimated_total+excluded.estimated_total,
      estimated_count=t.estimated_count+excluded.estimated_count,confirmed_total=t.confirmed_total+excluded.confirmed_total,
      confirmed_count=t.confirmed_count+excluded.confirmed_count,responses=t.responses+excluded.responses,
      input_total=t.input_total+excluded.input_total,input_count=t.input_count+excluded.input_count,
      output_total=t.output_total+excluded.output_total,output_count=t.output_count+excluded.output_count,
      cached_total=t.cached_total+excluded.cached_total,cached_count=t.cached_count+excluded.cached_count;
    delete from whatnext_private.model_usage_reports where attempt_id in (select id from whatnext_private.discovery_attempts where discovery_id=d.id);
    delete from whatnext_private.discovery_attempts where discovery_id=d.id;
    delete from whatnext_private.case_quotation_refs where discovery_id=d.id;
    delete from whatnext_private.case_execution_signal_refs where discovery_id=d.id;
    delete from whatnext_private.recommendation_refs where discovery_id=d.id;
    delete from whatnext_private.discoveries where id=d.id;
    n:=n+1;
  end loop;
  insert into whatnext_private.admin_audit(actor_id,action,details)
    values(p_actor,'expired_usage_removed',pg_catalog.jsonb_build_object('count',n));
  return n;
end $$;
revoke all on function whatnext_private.admin_expire_usage(uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_expire_usage(uuid) to service_role;

alter function whatnext_private.admin_model_usage_overview() rename to admin_model_usage_overview_live;
revoke all on function whatnext_private.admin_model_usage_overview_live() from public,anon,authenticated,service_role;
create function whatnext_private.admin_model_usage_overview() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare live jsonb; a record; result jsonb;
begin
  -- Keep the live query and retained totals on the same side of a cleanup.
  perform 1 from whatnext_private.beta_settings where singleton for share;
  live:=whatnext_private.admin_model_usage_overview_live();
  select coalesce(sum(planning+assessment),0) calls,coalesce(sum(responses),0) responses,
    coalesce(sum(input_total),0) input_total,coalesce(sum(input_count),0) input_count,
    coalesce(sum(output_total),0) output_total,coalesce(sum(output_count),0) output_count,
    coalesce(sum(cached_total),0) cached_total,coalesce(sum(cached_count),0) cached_count into a
    from whatnext_private.retention_monthly_totals;
  result:=live || pg_catalog.jsonb_build_object(
    'authorized_model_calls',(live->>'authorized_model_calls')::numeric+a.calls,
    'responses_recorded',(live->>'responses_recorded')::numeric+a.responses,
    'missing_input_reports',(live->>'missing_input_reports')::numeric+a.responses-a.input_count,
    'missing_output_reports',(live->>'missing_output_reports')::numeric+a.responses-a.output_count,
    'missing_cached_reports',(live->>'missing_cached_reports')::numeric+a.responses-a.cached_count,
    'input_tokens_reported',case when live->>'input_tokens_reported' is null and a.input_count=0 then null else coalesce((live->>'input_tokens_reported')::numeric,0)+a.input_total end,
    'output_tokens_reported',case when live->>'output_tokens_reported' is null and a.output_count=0 then null else coalesce((live->>'output_tokens_reported')::numeric,0)+a.output_total end,
    'cached_input_tokens_reported',case when live->>'cached_input_tokens_reported' is null and a.cached_count=0 then null else coalesce((live->>'cached_input_tokens_reported')::numeric,0)+a.cached_total end);
  return result;
end $$;

alter function whatnext_private.admin_billing_observation(text,date) rename to admin_billing_observation_live;
revoke all on function whatnext_private.admin_billing_observation_live(text,date) from public,anon,authenticated,service_role;
create function whatnext_private.admin_billing_observation(p_provider text,p_month date) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare live jsonb; a whatnext_private.retention_monthly_totals%rowtype; usage jsonb;
begin
  perform 1 from whatnext_private.beta_settings where singleton for share;
  live:=whatnext_private.admin_billing_observation_live(p_provider,p_month);
  if live is null then return null; end if;
  select * into a from whatnext_private.retention_monthly_totals where quota_month=p_month;
  if not found then return live; end if;
  live:=live || pg_catalog.jsonb_build_object('quota_month_discoveries',(live->>'quota_month_discoveries')::numeric+a.discoveries,
    'quota_month_authorized_model_calls',(live->>'quota_month_authorized_model_calls')::numeric+a.planning+a.assessment,
    'quota_month_authorized_searches',(live->>'quota_month_authorized_searches')::numeric+a.searches);
  if p_provider='openai' then
    usage:=live->'quota_month_model_usage';
    usage:=usage || pg_catalog.jsonb_build_object('responses_recorded',(usage->>'responses_recorded')::numeric+a.responses,
      'missing_input_reports',(usage->>'missing_input_reports')::numeric+a.responses-a.input_count,
      'missing_output_reports',(usage->>'missing_output_reports')::numeric+a.responses-a.output_count,
      'missing_cached_reports',(usage->>'missing_cached_reports')::numeric+a.responses-a.cached_count,
      'input_tokens_reported',case when usage->>'input_tokens_reported' is null and a.input_count=0 then null else coalesce((usage->>'input_tokens_reported')::numeric,0)+a.input_total end,
      'output_tokens_reported',case when usage->>'output_tokens_reported' is null and a.output_count=0 then null else coalesce((usage->>'output_tokens_reported')::numeric,0)+a.output_total end,
      'cached_input_tokens_reported',case when usage->>'cached_input_tokens_reported' is null and a.cached_count=0 then null else coalesce((usage->>'cached_input_tokens_reported')::numeric,0)+a.cached_total end);
    live:=live || pg_catalog.jsonb_build_object('quota_month_model_usage',usage);
  end if;
  return live;
end $$;

alter function whatnext_private.admin_overview() rename to admin_overview_live;
revoke all on function whatnext_private.admin_overview_live() from public,anon,authenticated,service_role;
create function whatnext_private.admin_overview() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare live jsonb; u jsonb; f jsonb; k text; a record;
begin
  perform 1 from whatnext_private.beta_settings where singleton for share;
  live:=whatnext_private.admin_overview_live(); u:=live->'usage'; f:=live->'feedback';
  select coalesce(sum(completed),0) completed,coalesce(sum(interrupted),0) interrupted,
    coalesce(sum(estimated_total),0) estimated_total,coalesce(sum(estimated_count),0) estimated_count,
    coalesce(sum(confirmed_total),0) confirmed_total,coalesce(sum(confirmed_count),0) confirmed_count into a
    from whatnext_private.retention_monthly_totals;
  u:=u || pg_catalog.jsonb_build_object('completed',(u->>'completed')::numeric+a.completed,
    'interrupted',(u->>'interrupted')::numeric+a.interrupted,
    'estimated_cost_records',(u->>'estimated_cost_records')::numeric+a.estimated_count,
    'recorded_confirmed_cost_records',(u->>'recorded_confirmed_cost_records')::numeric+a.confirmed_count,
    'estimated_cost_microusd',case when u->>'estimated_cost_microusd' is null and a.estimated_count=0 then null else coalesce((u->>'estimated_cost_microusd')::numeric,0)+a.estimated_total end,
    'recorded_confirmed_cost_microusd',case when u->>'recorded_confirmed_cost_microusd' is null and a.confirmed_count=0 then null else coalesce((u->>'recorded_confirmed_cost_microusd')::numeric,0)+a.confirmed_total end);
  for k in select pg_catalog.jsonb_object_keys(f) loop
    f:=pg_catalog.jsonb_set(f,array[k],(f->k)||pg_catalog.jsonb_build_object('eligible',((f->k)->>'eligible')::numeric+a.completed,'missing',((f->k)->>'missing')::numeric+a.completed));
  end loop;
  return live || pg_catalog.jsonb_build_object('usage',u,'feedback',f);
end $$;
revoke all on function whatnext_private.admin_model_usage_overview(),whatnext_private.admin_billing_observation(text,date),whatnext_private.admin_overview() from public,anon,authenticated;
grant execute on function whatnext_private.admin_model_usage_overview(),whatnext_private.admin_billing_observation(text,date),whatnext_private.admin_overview() to service_role;
