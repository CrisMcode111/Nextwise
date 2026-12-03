-- Owner-operated, bounded cleanup of feedback older than the provisional period.
-- Does not remove usage records, authentication identities or investigation text.
create index feedback_retention_order on whatnext_private.feedback_events(created_at,id);

create function whatnext_private.admin_expire_feedback(p_actor uuid) returns integer
language plpgsql security definer set search_path = '' as $$
declare discovery_ids uuid[]; event_ids uuid[]; removed integer;
begin
  if p_actor is null then raise exception 'missing actor'; end if;
  -- Feedback writes lock their discovery first. Lock the same rows in stable
  -- order so concurrent submissions and cleanup cannot race on current state.
  select pg_catalog.array_agg(id order by id) into discovery_ids from (
    select d.id from whatnext_private.discoveries d
    where exists (select 1 from whatnext_private.feedback_events f
                  where f.discovery_id=d.id and f.created_at < pg_catalog.clock_timestamp()-interval '90 days')
    order by d.id limit 10 for update of d skip locked
  ) locked;
  if discovery_ids is null then return 0; end if;
  select pg_catalog.array_agg(id order by created_at,id) into event_ids from (
    select f.id,f.created_at from whatnext_private.feedback_events f
    where f.discovery_id=any(discovery_ids) and f.created_at < pg_catalog.clock_timestamp()-interval '90 days'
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
revoke all on function whatnext_private.admin_expire_feedback(uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_expire_feedback(uuid) to service_role;

create or replace function whatnext_private.admin_audit_page(p_time timestamptz,p_id uuid) returns jsonb
language sql security definer set search_path = '' as $$
 select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',a.id,'actor_id',a.actor_id,
 'target_user_id',a.target_user_id,'action',a.action,'created_at',a.created_at,
 'details',(select coalesce(pg_catalog.jsonb_object_agg(k,v),'{}'::jsonb) from pg_catalog.jsonb_each(coalesce(a.details,'{}'::jsonb)) as d(k,v)
 where k in ('previous','new','previous_version','case_id','record_id','previous_case_id','previous_status','new_status','decision','count')))
 order by a.created_at desc,a.id desc),'[]'::jsonb) from
 (select * from whatnext_private.admin_audit where (p_time is null and p_id is null) or
 (p_time is not null and p_id is not null and (created_at,id)<(p_time,p_id)) order by created_at desc,id desc limit 101) a
$$;
