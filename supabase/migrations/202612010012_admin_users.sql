-- The privileged server validates the owner UUID before calling these RPCs.
create function whatnext_private.admin_users() returns jsonb
language sql security definer set search_path = '' as $$
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('user_id',u.user_id,'status',u.status,
    'queued_at',u.queued_at,'admitted_at',u.admitted_at,'modified_at',u.modified_at) order by u.queued_at,u.user_id),'[]'::jsonb)
  from (select * from whatnext_private.beta_users order by queued_at,user_id limit 200) u
$$;
create function whatnext_private.admin_set_user_state(p_actor uuid,p_user uuid,p_expected text,p_state text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare current_user_state text;
begin
  if p_state not in ('waiting','suspended','revoked') or p_expected not in ('waiting','admitted','suspended','revoked') or p_state=p_expected then return false; end if;
  perform 1 from whatnext_private.beta_settings where singleton for update;
  select status into current_user_state from whatnext_private.beta_users where user_id=p_user for update;
  if not found or current_user_state<>p_expected or (p_state='waiting' and current_user_state not in ('suspended','revoked')) then return false; end if;
  update whatnext_private.beta_users set status=p_state,modified_at=pg_catalog.clock_timestamp(),
    queued_at=case when p_state='waiting' then pg_catalog.clock_timestamp() else queued_at end,
    admitted_at=case when p_state='waiting' then null else admitted_at end where user_id=p_user;
  insert into whatnext_private.admin_audit(actor_id,action,target_user_id,details)
    values(p_actor,'user_state_changed',p_user,pg_catalog.jsonb_build_object('previous',p_expected,'new',p_state));
  return true;
end $$;
revoke all on function whatnext_private.admin_users() from public,anon,authenticated;
revoke all on function whatnext_private.admin_set_user_state(uuid,uuid,text,text) from public,anon,authenticated;
grant execute on function whatnext_private.admin_users() to service_role;
grant execute on function whatnext_private.admin_set_user_state(uuid,uuid,text,text) to service_role;
