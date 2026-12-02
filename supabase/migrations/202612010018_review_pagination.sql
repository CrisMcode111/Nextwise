create index investigation_case_order on whatnext_private.investigation_cases(created_at desc,id desc);
create index evolution_record_order on whatnext_private.evolution_records(created_at desc,id desc);
create function whatnext_private.admin_cases_page(p_time timestamptz,p_id uuid) returns jsonb
language sql security definer set search_path = '' as $$
 select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',c.id,'investigator',c.investigator,
 'trigger',c.trigger_code,'engine_version',c.engine_version,'observation',c.observation,'hypothesis',c.hypothesis,
 'resolution',c.resolution,'status',c.review_status,'human_validated',c.human_validated,'version',c.review_version,
 'created_at',c.created_at,'feedback_count',(select count(*) from whatnext_private.case_feedback_refs r where r.case_id=c.id))
 order by c.created_at desc,c.id desc),'[]'::jsonb) from
 (select * from whatnext_private.investigation_cases where (p_time is null and p_id is null) or
 (p_time is not null and p_id is not null and (created_at,id)<(p_time,p_id)) order by created_at desc,id desc limit 101) c
$$;
create function whatnext_private.admin_evolutions_page(p_time timestamptz,p_id uuid) returns jsonb
language sql security definer set search_path = '' as $$
 select coalesce(pg_catalog.jsonb_agg(pg_catalog.to_jsonb(e) order by e.created_at desc,e.id desc),'[]'::jsonb) from
 (select * from whatnext_private.evolution_records where (p_time is null and p_id is null) or
 (p_time is not null and p_id is not null and (created_at,id)<(p_time,p_id)) order by created_at desc,id desc limit 101) e
$$;
revoke all on function whatnext_private.admin_cases_page(timestamptz,uuid) from public,anon,authenticated;
revoke all on function whatnext_private.admin_evolutions_page(timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_cases_page(timestamptz,uuid) to service_role;
grant execute on function whatnext_private.admin_evolutions_page(timestamptz,uuid) to service_role;
