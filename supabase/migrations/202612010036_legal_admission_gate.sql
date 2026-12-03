-- The server verifies current legal configuration on every admission attempt.
-- When unavailable, existing admitted users can return, but no user is added
-- to the queue and no waiting account is promoted.
create function whatnext_private.admit_with_legal(p_user uuid,p_legal boolean) returns text
language plpgsql security definer set search_path = '' as $$
declare u whatnext_private.beta_users%rowtype;
begin
  if p_user is null or p_legal is null then return 'legal_unavailable'; end if;
  if p_legal then return whatnext_private.admit(p_user); end if;
  perform 1 from whatnext_private.beta_settings where singleton for update;
  select * into u from whatnext_private.beta_users where user_id=p_user for update;
  if not found then return 'legal_unavailable'; end if;
  if u.auth_user_id is null then return 'revoked'; end if;
  return u.status;
end $$;
revoke all on function whatnext_private.admit(uuid) from service_role;
revoke all on function whatnext_private.admit_with_legal(uuid,boolean) from public,anon,authenticated;
grant execute on function whatnext_private.admit_with_legal(uuid,boolean) to service_role;
