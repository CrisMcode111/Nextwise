-- Read-only building block for a future request-scoped privacy review.
-- It must be called before subject references are detached; it does not itself
-- create a review, authorize disclosure, or change the erasure workflow.
create function whatnext_private.admin_privacy_case_candidates(p_user uuid, p_time timestamptz, p_id uuid)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
  if p_user is null or (p_time is null)<>(p_id is null) then return null; end if;
  if not exists(select 1 from whatnext_private.beta_users where user_id=p_user) then return null; end if;
  with related(case_id) as (
    select r.case_id from whatnext_private.case_feedback_refs r
      join whatnext_private.feedback_events f on f.id=r.feedback_id where f.user_id=p_user
    union
    select r.case_id from whatnext_private.case_source_refs r
      join whatnext_private.recommendation_refs rr on rr.id=r.recommendation_id
      join whatnext_private.discoveries d on d.id=rr.discovery_id where d.user_id=p_user
    union
    select r.case_id from whatnext_private.case_quotation_refs r
      join whatnext_private.discoveries d on d.id=r.discovery_id where d.user_id=p_user
    union
    select r.case_id from whatnext_private.case_execution_signal_refs r
      join whatnext_private.discoveries d on d.id=r.discovery_id where d.user_id=p_user
  ), page as (
    select c.id,c.created_at from related r join whatnext_private.investigation_cases c on c.id=r.case_id
      where p_time is null or (c.created_at,c.id)>(p_time,p_id)
      order by c.created_at,c.id limit 101
  )
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object(
    'id',p.id,'created_at',p.created_at,
    'evolution_ids',coalesce((select pg_catalog.jsonb_agg(e.id order by e.id) from whatnext_private.evolution_records e
      where e.case_id=p.id or exists(select 1 from whatnext_private.evolution_related_cases r
        where r.evolution_id=e.id and r.case_id=p.id)),'[]'::jsonb)) order by p.created_at,p.id),'[]'::jsonb)
  into result from page p;
  return result;
end $$;
revoke all on function whatnext_private.admin_privacy_case_candidates(uuid,timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_privacy_case_candidates(uuid,timestamptz,uuid) to service_role;
