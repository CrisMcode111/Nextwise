-- Disposal is an explicit owner action, independent of delivery. Closed
-- requests cannot be used to disclose a stale inventory after cleanup.
create function whatnext_private.admin_dispose_privacy_export(p_actor uuid,p_user uuid,p_request uuid,p_reason text) returns boolean
language plpgsql security definer set search_path = '' as $$
begin
  if p_actor is null or p_user is null or p_actor=p_user or p_request is null or p_reason is null
    or pg_catalog.length(pg_catalog.btrim(p_reason)) not between 1 and 2000 then return false; end if;
  perform 1 from whatnext_private.beta_settings where singleton for update;
  perform 1 from whatnext_private.beta_users where user_id=p_user for update;
  if not found then return false; end if;
  perform 1 from whatnext_private.discoveries where user_id=p_user order by id for update;
  update whatnext_private.privacy_export_requests set disposed_at=pg_catalog.clock_timestamp(),disposed_by=p_actor,disposal_reason=p_reason
    where id=p_request and user_id=p_user and disposed_at is null;
  if not found then return false; end if;
  update whatnext_private.privacy_export_decisions set approved_excerpt=null where request_id=p_request;
  insert into whatnext_private.admin_audit(actor_id,action,target_user_id,details)
    values(p_actor,'privacy_export_disposed',p_user,pg_catalog.jsonb_build_object('request_id',p_request));
  return true;
end $$;
revoke all on function whatnext_private.admin_dispose_privacy_export(uuid,uuid,uuid,text) from public,anon,authenticated;
grant execute on function whatnext_private.admin_dispose_privacy_export(uuid,uuid,uuid,text) to service_role;

alter function whatnext_private.admin_privacy_export_page(uuid,uuid,timestamptz,uuid,boolean) rename to admin_privacy_export_page_before_disposal;
revoke all on function whatnext_private.admin_privacy_export_page_before_disposal(uuid,uuid,timestamptz,uuid,boolean) from public,anon,authenticated,service_role;
create function whatnext_private.admin_privacy_export_page(p_user uuid,p_request uuid,p_time timestamptz,p_id uuid,p_disclose boolean) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform 1 from whatnext_private.beta_users where user_id=p_user for share;
  perform 1 from whatnext_private.privacy_export_requests where id=p_request and user_id=p_user and disposed_at is null for update;
  if not found then return null; end if;
  return whatnext_private.admin_privacy_export_page_before_disposal(p_user,p_request,p_time,p_id,p_disclose);
end $$;
revoke all on function whatnext_private.admin_privacy_export_page(uuid,uuid,timestamptz,uuid,boolean) from public,anon,authenticated;
grant execute on function whatnext_private.admin_privacy_export_page(uuid,uuid,timestamptz,uuid,boolean) to service_role;

alter function whatnext_private.admin_privacy_export_text(uuid,uuid,text,uuid) rename to admin_privacy_export_text_before_disposal;
revoke all on function whatnext_private.admin_privacy_export_text_before_disposal(uuid,uuid,text,uuid) from public,anon,authenticated,service_role;
create function whatnext_private.admin_privacy_export_text(p_user uuid,p_request uuid,p_kind text,p_item uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform 1 from whatnext_private.beta_users where user_id=p_user for share;
  perform 1 from whatnext_private.privacy_export_requests where id=p_request and user_id=p_user and disposed_at is null for update;
  if not found then return null; end if;
  return whatnext_private.admin_privacy_export_text_before_disposal(p_user,p_request,p_kind,p_item);
end $$;
revoke all on function whatnext_private.admin_privacy_export_text(uuid,uuid,text,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_privacy_export_text(uuid,uuid,text,uuid) to service_role;

alter function whatnext_private.admin_privacy_export_decide(uuid,uuid,uuid,text,uuid,text,date,text,text) rename to admin_privacy_export_decide_before_disposal;
revoke all on function whatnext_private.admin_privacy_export_decide_before_disposal(uuid,uuid,uuid,text,uuid,text,date,text,text) from public,anon,authenticated,service_role;
create function whatnext_private.admin_privacy_export_decide(p_actor uuid,p_user uuid,p_request uuid,p_kind text,p_item uuid,p_reason text,p_date date,p_expected text,p_excerpt text) returns boolean
language plpgsql security definer set search_path = '' as $$
begin
  perform 1 from whatnext_private.beta_users where user_id=p_user for share;
  perform 1 from whatnext_private.privacy_export_requests where id=p_request and user_id=p_user and disposed_at is null for update;
  if not found then return false; end if;
  return whatnext_private.admin_privacy_export_decide_before_disposal(p_actor,p_user,p_request,p_kind,p_item,p_reason,p_date,p_expected,p_excerpt);
end $$;
revoke all on function whatnext_private.admin_privacy_export_decide(uuid,uuid,uuid,text,uuid,text,date,text,text) from public,anon,authenticated;
grant execute on function whatnext_private.admin_privacy_export_decide(uuid,uuid,uuid,text,uuid,text,date,text,text) to service_role;

create function whatnext_private.retention_feedback_protected(p_feedback uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists(select 1 from whatnext_private.case_feedback_refs f where f.feedback_id=p_feedback and (
    exists(select 1 from whatnext_private.privacy_export_items i join whatnext_private.privacy_export_requests r on r.id=i.request_id
      where i.item_kind='case' and i.item_id=f.case_id and r.disposed_at is null)
    or exists(select 1 from whatnext_private.privacy_erasure_review_items i
      join whatnext_private.privacy_erasure_reviews r on r.id=i.review_id
      join whatnext_private.beta_users u on u.user_id=r.user_id
      where i.item_kind='case' and i.item_id=f.case_id and u.erasure_requested_at is not null and u.erasure_completed_at is null)
    or whatnext_private.retention_case_pending_erasure(f.case_id)))
$$;
revoke all on function whatnext_private.retention_feedback_protected(uuid) from public,anon,authenticated,service_role;

create or replace function whatnext_private.admin_expire_feedback(p_actor uuid) returns integer
language plpgsql security definer set search_path = '' as $$
declare discovery_ids uuid[]; event_ids uuid[]; removed integer;
begin
  if p_actor is null then raise exception 'missing actor'; end if;
  -- Serialize shared-case inventory capture with expiration, including when
  -- the pending request belongs to a different subject.
  perform 1 from whatnext_private.beta_settings where singleton for update;
  select pg_catalog.array_agg(id order by id) into discovery_ids from (
    select d.id from whatnext_private.discoveries d join whatnext_private.beta_users u on u.user_id=d.user_id
    where u.erasure_requested_at is null
      and not exists(select 1 from whatnext_private.privacy_export_requests r where r.user_id=d.user_id and r.disposed_at is null)
      and not exists(select 1 from whatnext_private.retention_holds h where h.discovery_id=d.id and h.released_at is null)
      and exists(select 1 from whatnext_private.feedback_events f where f.discovery_id=d.id and f.created_at<pg_catalog.clock_timestamp()-interval '90 days'
        and not whatnext_private.retention_feedback_protected(f.id))
    order by d.id limit 10 for update of d skip locked) locked;
  if discovery_ids is null then return 0; end if;
  select pg_catalog.array_agg(id order by created_at,id) into event_ids from (
    select f.id,f.created_at from whatnext_private.feedback_events f join whatnext_private.beta_users u on u.user_id=f.user_id
    where f.discovery_id=any(discovery_ids) and u.erasure_requested_at is null
      and not exists(select 1 from whatnext_private.privacy_export_requests r where r.user_id=f.user_id and r.disposed_at is null)
      and not exists(select 1 from whatnext_private.retention_holds h where h.discovery_id=f.discovery_id and h.released_at is null)
      and not whatnext_private.retention_feedback_protected(f.id)
      and f.created_at<pg_catalog.clock_timestamp()-interval '90 days'
    order by f.created_at,f.id limit 100) expired;
  if event_ids is null then return 0; end if;
  delete from whatnext_private.feedback_current where event_id=any(event_ids);
  delete from whatnext_private.case_feedback_refs where feedback_id=any(event_ids);
  delete from whatnext_private.feedback_events where id=any(event_ids);
  get diagnostics removed=row_count;
  insert into whatnext_private.admin_audit(actor_id,action,details)
    values(p_actor,'expired_feedback_removed',pg_catalog.jsonb_build_object('count',removed));
  return removed;
end $$;
