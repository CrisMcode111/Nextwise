-- Expose only structured evidence references. Comments, identities and project
-- content remain outside the case review list. Retention may remove links.
create function whatnext_private.admin_case_observations(p_case uuid,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
  if p_case is null or (p_time is null)<>(p_id is null) or
    not exists(select 1 from whatnext_private.investigation_cases where id=p_case) then return null; end if;
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',f.id,'discovery_id',f.discovery_id,
    'recommendation_id',f.recommendation_id,'event_type',f.event_type,'evaluation',f.evaluation,
    'engine_version',f.engine_version,'created_at',f.created_at) order by f.created_at,f.id),'[]'::jsonb) into result
  from (select f.* from whatnext_private.feedback_events f join whatnext_private.case_feedback_refs r on r.feedback_id=f.id
    where r.case_id=p_case and (p_time is null or (f.created_at,f.id)>(p_time,p_id))
    order by f.created_at,f.id limit 101) f;
  return result;
end $$;
revoke all on function whatnext_private.admin_case_observations(uuid,timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_case_observations(uuid,timestamptz,uuid) to service_role;
