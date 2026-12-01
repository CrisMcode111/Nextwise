-- The privileged HTTP caller verifies the configured owner UUID before this
-- function is called. The setting and audit record commit atomically.
create function whatnext_private.admin_shutdown(p_actor uuid) returns boolean
language plpgsql security definer set search_path = '' as $$
declare changed boolean;
begin
  update whatnext_private.beta_settings set discovery_enabled=false,version=version+1,
    modified_at=pg_catalog.clock_timestamp() where singleton and discovery_enabled
    returning true into changed;
  if coalesce(changed,false) then
    insert into whatnext_private.admin_audit(actor_id,action) values(p_actor,'discovery_shutdown');
    return true;
  end if;
  return false;
end $$;
revoke all on function whatnext_private.admin_shutdown(uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_shutdown(uuid) to service_role;
