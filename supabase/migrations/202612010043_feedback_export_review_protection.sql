-- A request may still need its subject-specific links and feedback while its
-- export is being prepared. Export requests have no disposal/completion marker,
-- so their evidence remains protected until such a lifecycle exists.
create or replace function whatnext_private.admin_expire_feedback(p_actor uuid) returns integer
language plpgsql security definer set search_path = '' as $$
declare discovery_ids uuid[]; event_ids uuid[]; removed integer;
begin
  if p_actor is null then raise exception 'missing actor'; end if;
  select pg_catalog.array_agg(id order by id) into discovery_ids from (
    select d.id from whatnext_private.discoveries d
    join whatnext_private.beta_users u on u.user_id=d.user_id
    where u.erasure_requested_at is null
      and not exists(select 1 from whatnext_private.privacy_export_requests r where r.user_id=d.user_id)
      and not exists(select 1 from whatnext_private.retention_holds h where h.discovery_id=d.id and h.released_at is null)
      and exists(select 1 from whatnext_private.feedback_events f where f.discovery_id=d.id
        and f.created_at < pg_catalog.clock_timestamp()-interval '90 days')
    order by d.id limit 10 for update of d skip locked
  ) locked;
  if discovery_ids is null then return 0; end if;
  -- Recheck after discovery locks: export creation also takes those locks.
  select pg_catalog.array_agg(id order by created_at,id) into event_ids from (
    select f.id,f.created_at from whatnext_private.feedback_events f
    join whatnext_private.beta_users u on u.user_id=f.user_id
    where f.discovery_id=any(discovery_ids) and u.erasure_requested_at is null
      and not exists(select 1 from whatnext_private.privacy_export_requests r where r.user_id=f.user_id)
      and not exists(select 1 from whatnext_private.retention_holds h where h.discovery_id=f.discovery_id and h.released_at is null)
      and f.created_at < pg_catalog.clock_timestamp()-interval '90 days'
    order by f.created_at,f.id limit 100
  ) expired;
  if event_ids is null then return 0; end if;
  delete from whatnext_private.feedback_current where event_id=any(event_ids);
  delete from whatnext_private.case_feedback_refs where feedback_id=any(event_ids);
  delete from whatnext_private.feedback_events where id=any(event_ids);
  get diagnostics removed = row_count;
  insert into whatnext_private.admin_audit(actor_id,action,details)
    values(p_actor,'expired_feedback_removed',pg_catalog.jsonb_build_object('count',removed));
  return removed;
end $$;
