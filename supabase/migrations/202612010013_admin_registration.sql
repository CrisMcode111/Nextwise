-- Opening additionally requires the server's explicit legal approval configuration.
-- The service role remains callable only by the owner-verified server.
create function whatnext_private.admin_set_registration(p_actor uuid,p_version bigint,p_enabled boolean,p_legal_approved boolean) returns boolean
language plpgsql security definer set search_path = '' as $$
declare s whatnext_private.beta_settings%rowtype;
begin
  if p_version is null or p_enabled is null or (p_enabled and p_legal_approved is distinct from true) then return false; end if;
  select * into strict s from whatnext_private.beta_settings where singleton for update;
  if s.version<>p_version or s.registration_enabled=p_enabled then return false; end if;
  update whatnext_private.beta_settings set registration_enabled=p_enabled,version=version+1,
    modified_at=pg_catalog.clock_timestamp() where singleton;
  insert into whatnext_private.admin_audit(actor_id,action,details) values(p_actor,'registration_changed',
    pg_catalog.jsonb_build_object('previous',s.registration_enabled,'new',p_enabled,'previous_version',s.version));
  return true;
end $$;
revoke all on function whatnext_private.admin_set_registration(uuid,bigint,boolean,boolean) from public,anon,authenticated;
grant execute on function whatnext_private.admin_set_registration(uuid,bigint,boolean,boolean) to service_role;
