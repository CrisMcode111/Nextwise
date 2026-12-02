create index admin_audit_order on whatnext_private.admin_audit(created_at desc,id desc);
-- Only structured administrative metadata is returned; never add free-form content here.
create function whatnext_private.admin_audit_page(p_time timestamptz,p_id uuid) returns jsonb
language sql security definer set search_path = '' as $$
 select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',a.id,'actor_id',a.actor_id,
 'target_user_id',a.target_user_id,'action',a.action,'created_at',a.created_at,
 'details',(select coalesce(pg_catalog.jsonb_object_agg(k,v),'{}'::jsonb) from pg_catalog.jsonb_each(coalesce(a.details,'{}'::jsonb)) as d(k,v)
 where k in ('previous','new','previous_version','case_id','record_id','previous_case_id','previous_status','new_status','decision')))
 order by a.created_at desc,a.id desc),'[]'::jsonb) from
 (select * from whatnext_private.admin_audit where (p_time is null and p_id is null) or
 (p_time is not null and p_id is not null and (created_at,id)<(p_time,p_id)) order by created_at desc,id desc limit 101) a
$$;
revoke all on function whatnext_private.admin_audit_page(timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_audit_page(timestamptz,uuid) to service_role;
