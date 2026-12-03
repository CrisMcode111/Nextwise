-- Account subject audit metadata only. The actor and unrelated case text are
-- excluded to avoid disclosing another person's identity or private context.
create function whatnext_private.admin_account_audit_export(p_user uuid,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
  if p_user is null or (p_time is null)<>(p_id is null) then return null; end if;
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',a.id,'created_at',a.created_at,
    'action',a.action,'details',(select coalesce(pg_catalog.jsonb_object_agg(k,v),'{}'::jsonb)
      from pg_catalog.jsonb_each(coalesce(a.details,'{}'::jsonb)) as d(k,v)
      where k in ('previous','new','count'))) order by a.created_at,a.id),'[]'::jsonb) into result
  from (select id,created_at,action,details from whatnext_private.admin_audit
    where target_user_id=p_user and (p_time is null or (created_at,id)>(p_time,p_id))
    order by created_at,id limit 101) a;
  return result;
end $$;
revoke all on function whatnext_private.admin_account_audit_export(uuid,timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_account_audit_export(uuid,timestamptz,uuid) to service_role;

alter function whatnext_private.admin_account_export(uuid,text,timestamptz,uuid) rename to admin_account_export_base;
revoke all on function whatnext_private.admin_account_export_base(uuid,text,timestamptz,uuid) from public,anon,authenticated,service_role;
create function whatnext_private.admin_account_export(p_user uuid,p_kind text,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb; erasure jsonb;
begin
  result:=whatnext_private.admin_account_export_base(p_user,p_kind,p_time,p_id);
  if p_kind='feedback' and result is not null then
    select coalesce(pg_catalog.jsonb_agg(item||pg_catalog.jsonb_build_object('current',exists(
      select 1 from whatnext_private.feedback_current f where f.user_id=p_user and f.event_id=(item->>'id')::uuid)) order by ord),'[]'::jsonb)
      into result from pg_catalog.jsonb_array_elements(result) with ordinality as x(item,ord);
    return result;
  end if;
  if p_kind<>'account' or result is null or pg_catalog.jsonb_array_length(result)=0 then return result; end if;
  select pg_catalog.jsonb_build_object('erasure_requested_at',erasure_requested_at,'erasure_completed_at',erasure_completed_at)
    into erasure from whatnext_private.beta_users where user_id=p_user;
  return pg_catalog.jsonb_build_array((result->0)||erasure);
end $$;
revoke all on function whatnext_private.admin_account_export(uuid,text,timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_account_export(uuid,text,timestamptz,uuid) to service_role;
