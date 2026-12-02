-- Keyset pagination follows the same deterministic order as the admission queue.
create function whatnext_private.admin_users_page(p_after_time timestamptz,p_after_user uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
  if (p_after_time is null) <> (p_after_user is null) then return null; end if;
  select pg_catalog.jsonb_build_object('users',coalesce(pg_catalog.jsonb_agg(
    pg_catalog.jsonb_build_object('user_id',u.user_id,'status',u.status,'queued_at',u.queued_at,
      'admitted_at',u.admitted_at,'modified_at',u.modified_at) order by u.queued_at,u.user_id), '[]'::jsonb))
  into result from (select user_id,status,queued_at,admitted_at,modified_at from whatnext_private.beta_users
    where p_after_time is null or (queued_at,user_id) > (p_after_time,p_after_user)
    order by queued_at,user_id limit 101) u;
  return result;
end $$;
revoke all on function whatnext_private.admin_users_page(timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_users_page(timestamptz,uuid) to service_role;
