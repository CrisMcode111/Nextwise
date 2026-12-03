-- Export only observations attributable to the requested account. Shared case
-- identifiers and owner-authored case text are deliberately not included.
create function whatnext_private.admin_account_signal_export(p_user uuid,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
  if p_user is null or (p_time is null)<>(p_id is null) then return null; end if;
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',d.id,'discovery_id',d.id,
    'created_at',d.created_at,'signals',
    (select coalesce(pg_catalog.jsonb_agg(s.signal order by s.signal::text),'[]'::jsonb) from (
      select pg_catalog.jsonb_build_object('trigger',c.trigger_code,'count',r.signal_count) signal
      from whatnext_private.case_execution_signal_refs r join whatnext_private.investigation_cases c on c.id=r.case_id where r.discovery_id=d.id
      union all
      select pg_catalog.jsonb_build_object('trigger',c.trigger_code,'count',r.failure_count)
      from whatnext_private.case_quotation_refs r join whatnext_private.investigation_cases c on c.id=r.case_id where r.discovery_id=d.id
      union all
      select pg_catalog.jsonb_build_object('trigger',c.trigger_code,'recommendation_id',r.recommendation_id)
      from whatnext_private.case_source_refs r join whatnext_private.investigation_cases c on c.id=r.case_id
        join whatnext_private.recommendation_refs rr on rr.id=r.recommendation_id where rr.discovery_id=d.id
      union all
      select pg_catalog.jsonb_build_object('trigger',c.trigger_code,'feedback_id',r.feedback_id)
      from whatnext_private.case_feedback_refs r join whatnext_private.investigation_cases c on c.id=r.case_id
        join whatnext_private.feedback_events f on f.id=r.feedback_id where f.discovery_id=d.id and f.user_id=p_user
    ) s)) order by d.created_at,d.id),'[]'::jsonb) into result
  from (select id,created_at from whatnext_private.discoveries where user_id=p_user
    and (p_time is null or (created_at,id)>(p_time,p_id)) order by created_at,id limit 101) d;
  return result;
end $$;
revoke all on function whatnext_private.admin_account_signal_export(uuid,timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_account_signal_export(uuid,timestamptz,uuid) to service_role;
