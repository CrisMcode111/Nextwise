-- The owner verifies the request outside this operation. This erases selected
-- application content, not the Supabase Auth identity or local browser data.
alter table whatnext_private.beta_users add column erasure_requested_at timestamptz;
alter table whatnext_private.beta_users add column erasure_completed_at timestamptz;

create or replace function whatnext_private.admin_set_user_state(p_actor uuid,p_user uuid,p_expected text,p_state text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare current_user_state text; requested timestamptz;
begin
  if p_state not in ('waiting','suspended','revoked') or p_expected not in ('waiting','admitted','suspended','revoked') or p_state=p_expected then return false; end if;
  perform 1 from whatnext_private.beta_settings where singleton for update;
  select status,erasure_requested_at into current_user_state,requested from whatnext_private.beta_users where user_id=p_user for update;
  if not found or requested is not null or current_user_state<>p_expected or (p_state='waiting' and current_user_state not in ('suspended','revoked')) then return false; end if;
  update whatnext_private.beta_users set status=p_state,modified_at=pg_catalog.clock_timestamp(),
    queued_at=case when p_state='waiting' then pg_catalog.clock_timestamp() else queued_at end,
    admitted_at=case when p_state='waiting' then null else admitted_at end where user_id=p_user;
  insert into whatnext_private.admin_audit(actor_id,action,target_user_id,details)
    values(p_actor,'user_state_changed',p_user,pg_catalog.jsonb_build_object('previous',p_expected,'new',p_state));
  return true;
end $$;

create function whatnext_private.admin_erase_account_batch(p_actor uuid,p_user uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare u whatnext_private.beta_users%rowtype; ids uuid[]; removed integer;
begin
  if p_actor is null or p_user is null then return null; end if;
  -- Same ordering as admission, access changes and provider-stage claims.
  perform 1 from whatnext_private.beta_settings where singleton for update;
  select * into u from whatnext_private.beta_users where user_id=p_user for update;
  if not found then return null; end if;
  if u.erasure_completed_at is not null then return pg_catalog.jsonb_build_object('status','completed','removed',0); end if;
  if u.erasure_requested_at is null then
    update whatnext_private.beta_users set status='revoked',erasure_requested_at=pg_catalog.clock_timestamp(),
      modified_at=pg_catalog.clock_timestamp() where user_id=p_user;
    insert into whatnext_private.admin_audit(actor_id,action,target_user_id,details)
      values(p_actor,'account_erasure_started',p_user,pg_catalog.jsonb_build_object('previous',u.status,'new','revoked'));
  end if;
  -- An in-flight execution may still complete or incur charges. Never erase its
  -- state or automatically refund it; reconcile expired leases separately.
  if exists(select 1 from whatnext_private.discoveries where user_id=p_user and state in ('reserved','running','awaiting_clarification')) then
    return pg_catalog.jsonb_build_object('status','pending_execution','removed',0);
  end if;
  select pg_catalog.array_agg(id) into ids from (
    select id from whatnext_private.feedback_events where user_id=p_user order by created_at,id limit 100
  ) events;
  if ids is not null then
    delete from whatnext_private.feedback_current where event_id=any(ids);
    delete from whatnext_private.case_feedback_refs where feedback_id=any(ids);
    delete from whatnext_private.feedback_events where id=any(ids);
    get diagnostics removed = row_count;
    insert into whatnext_private.admin_audit(actor_id,action,target_user_id,details)
      values(p_actor,'account_feedback_erased',p_user,pg_catalog.jsonb_build_object('count',removed));
    return pg_catalog.jsonb_build_object('status','more','removed',removed);
  end if;
  delete from whatnext_private.recommendation_refs where discovery_id in
    (select id from whatnext_private.discoveries where user_id=p_user);
  -- Retain the quota and provider accounting ledger. The digest is no longer
  -- usable to correlate project input; the account remains revoked.
  update whatnext_private.discoveries set request_digest=pg_catalog.decode(pg_catalog.repeat('00',32),'hex'),
    idempotency_key=pg_catalog.gen_random_uuid(),clarification_expires_at=null where user_id=p_user;
  update whatnext_private.beta_users set erasure_completed_at=pg_catalog.clock_timestamp() where user_id=p_user;
  insert into whatnext_private.admin_audit(actor_id,action,target_user_id)
    values(p_actor,'account_application_erasure_completed',p_user);
  return pg_catalog.jsonb_build_object('status','completed','removed',0);
end $$;
revoke all on function whatnext_private.admin_erase_account_batch(uuid,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_erase_account_batch(uuid,uuid) to service_role;
