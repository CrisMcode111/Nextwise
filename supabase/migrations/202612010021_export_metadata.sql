-- Export metadata for an account without execution leases, request digests or secrets.
create function whatnext_private.admin_account_metadata_export(p_user uuid,p_kind text,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
 if p_user is null or (p_time is null)<>(p_id is null) then return null; end if;
 if p_kind='recommendations' then
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',r.id,'discovery_id',r.discovery_id,'created_at',r.created_at,'novelty',r.novelty,'quotation_matched',r.quotation_matched,'source_date_available',r.source_date_available) order by r.created_at,r.id),'[]'::jsonb) into result
  from (select r.* from whatnext_private.recommendation_refs r join whatnext_private.discoveries d on d.id=r.discovery_id where d.user_id=p_user and (p_time is null or (r.created_at,r.id)>(p_time,p_id)) order by r.created_at,r.id limit 101) r;
 elsif p_kind='attempts' then
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',a.id,'discovery_id',a.discovery_id,'created_at',a.discovery_created_at,'timestamp_basis','discovery_created_at','sequence',a.sequence,'state',a.state,'usage_status',a.usage_status,'planning_calls',a.planning_calls,'assessment_calls',a.assessment_calls,'search_calls',a.search_calls,'model_usage',(select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('stage',m.stage,'input_tokens',m.input_tokens,'output_tokens',m.output_tokens,'cached_input_tokens',m.cached_input_tokens,'received_at',m.received_at) order by m.stage),'[]'::jsonb) from whatnext_private.model_usage_reports m where m.attempt_id=a.id)) order by a.discovery_created_at,a.id),'[]'::jsonb) into result
  from (select a.*,d.created_at as discovery_created_at from whatnext_private.discovery_attempts a join whatnext_private.discoveries d on d.id=a.discovery_id where d.user_id=p_user and (p_time is null or (d.created_at,a.id)>(p_time,p_id)) order by d.created_at,a.id limit 101) a;
 else return null; end if;
 return result;
end $$;
revoke all on function whatnext_private.admin_account_metadata_export(uuid,text,timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_account_metadata_export(uuid,text,timestamptz,uuid) to service_role;
