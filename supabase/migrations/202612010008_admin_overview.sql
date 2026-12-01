-- The caller is the privileged HTTP server, which must verify the configured
-- immutable owner UUID before invoking this aggregate-only function.
create function whatnext_private.admin_overview() returns jsonb
language sql security definer set search_path = '' as $$
  select pg_catalog.jsonb_build_object(
    'settings',pg_catalog.jsonb_build_object('registration_enabled',s.registration_enabled,
      'discovery_enabled',s.discovery_enabled,'financial_exposure_accepted',s.financial_exposure_accepted,
      'max_admitted',s.max_admitted,'user_daily',s.user_daily,'user_monthly',s.user_monthly,
      'global_daily',s.global_daily,'global_monthly',s.global_monthly,'quota_timezone',s.quota_timezone,
      'version',s.version,'modified_at',s.modified_at),
    'users',(select pg_catalog.jsonb_object_agg(status,n) from
      (select status,count(*) n from whatnext_private.beta_users group by status) users),
    'usage',pg_catalog.jsonb_build_object(
      'daily',(select count(*) from whatnext_private.discoveries d where d.quota_day=(pg_catalog.clock_timestamp() at time zone s.quota_timezone)::date),
      'monthly',(select count(*) from whatnext_private.discoveries d where d.quota_month=pg_catalog.date_trunc('month',(pg_catalog.clock_timestamp() at time zone s.quota_timezone)::date::timestamp)::date),
      'active',(select count(*) from whatnext_private.discoveries d where d.state in ('reserved','running','awaiting_clarification')),
      'interrupted',(select count(*) from whatnext_private.discoveries d where d.state='interrupted'),
      'uncertain',(select count(*) from whatnext_private.discoveries d where d.usage_status='uncertain'),
      'completed',(select count(*) from whatnext_private.discoveries d where d.state='completed'),
      'estimated_cost_microusd',(select sum(d.estimated_cost_microusd) from whatnext_private.discoveries d),
      'estimated_cost_records',(select count(d.estimated_cost_microusd) from whatnext_private.discoveries d),
      'recorded_confirmed_cost_microusd',(select sum(d.confirmed_cost_microusd) from whatnext_private.discoveries d),
      'recorded_confirmed_cost_records',(select count(d.confirmed_cost_microusd) from whatnext_private.discoveries d)),
    'feedback',(select pg_catalog.jsonb_object_agg(types.kind,pg_catalog.jsonb_build_object(
      'responses',(select count(distinct f.discovery_id) from whatnext_private.feedback_current f where f.event_type=types.kind),
      'eligible',(select count(*) from whatnext_private.discoveries d where d.state='completed'),
      'missing',(select count(*) from whatnext_private.discoveries d where d.state='completed' and not exists
        (select 1 from whatnext_private.feedback_current f where f.discovery_id=d.id and f.event_type=types.kind))))
      from (values('usefulness'),('relevance'),('novelty'),('feasibility'),('actionability')) types(kind)),
    'open_investigations',(select count(*) from whatnext_private.investigation_cases c where c.review_status in ('open','under_review'))
  ) from whatnext_private.beta_settings s where s.singleton
$$;
revoke all on function whatnext_private.admin_overview() from public,anon,authenticated;
grant execute on function whatnext_private.admin_overview() to service_role;
