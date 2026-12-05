-- Serialize erasure with export creation and disposal using their existing lock order.
-- An open request must be completed or explicitly disposed before erasure can
-- revoke access and detach the evidence needed to fulfil it.
alter function whatnext_private.admin_erase_account_batch(uuid,uuid) rename to admin_erase_account_batch_before_export_guard;
revoke all on function whatnext_private.admin_erase_account_batch_before_export_guard(uuid,uuid) from public,anon,authenticated,service_role;

create function whatnext_private.admin_erase_account_batch(p_actor uuid,p_user uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  if p_actor is null or p_user is null then return null; end if;
  perform 1 from whatnext_private.beta_settings where singleton for update;
  perform 1 from whatnext_private.beta_users where user_id=p_user for update;
  if not found then return null; end if;
  if exists(select 1 from whatnext_private.privacy_export_requests where user_id=p_user and disposed_at is null) then
    return pg_catalog.jsonb_build_object('status','pending_export','removed',0);
  end if;
  return whatnext_private.admin_erase_account_batch_before_export_guard(p_actor,p_user);
end $$;
revoke all on function whatnext_private.admin_erase_account_batch(uuid,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_erase_account_batch(uuid,uuid) to service_role;
