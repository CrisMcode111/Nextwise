-- The original primary case and its approval gate remain authoritative.
-- Additional cases are explicitly related evidence, not automatic findings.
create table whatnext_private.evolution_related_cases (
  evolution_id uuid not null references whatnext_private.evolution_records(id),
  case_id uuid not null references whatnext_private.investigation_cases(id),
  primary key(evolution_id,case_id)
);
alter table whatnext_private.evolution_related_cases enable row level security;
revoke all on whatnext_private.evolution_related_cases from public,anon,authenticated,service_role;

create function whatnext_private.admin_set_evolution_related(p_actor uuid,p_record uuid,p_version bigint,p_cases uuid[])
returns boolean language plpgsql security definer set search_path = '' as $$
declare e whatnext_private.evolution_records%rowtype;
begin
  if p_actor is null or p_version is null or p_cases is null or cardinality(p_cases)>20
    or coalesce(array_ndims(p_cases),1)>1 or exists(select 1 from unnest(p_cases) x where x is null)
    or (select count(distinct x) from unnest(p_cases) x)<>cardinality(p_cases) then return false; end if;
  select * into e from whatnext_private.evolution_records where id=p_record for update;
  if not found or e.approval_state<>'draft' or e.record_version<>p_version
    or e.case_id=any(p_cases) or exists(select 1 from unnest(p_cases) x
      where not exists(select 1 from whatnext_private.investigation_cases c where c.id=x)) then return false; end if;
  delete from whatnext_private.evolution_related_cases where evolution_id=p_record;
  insert into whatnext_private.evolution_related_cases(evolution_id,case_id)
    select p_record,x from unnest(p_cases) x;
  update whatnext_private.evolution_records set record_version=record_version+1 where id=p_record;
  insert into whatnext_private.admin_audit(actor_id,action,details)
    values(p_actor,'evolution_related_cases_updated',pg_catalog.jsonb_build_object('record_id',p_record,'previous_version',p_version,'case_ids',p_cases));
  return true;
end $$;
revoke all on function whatnext_private.admin_set_evolution_related(uuid,uuid,bigint,uuid[]) from public,anon,authenticated;
grant execute on function whatnext_private.admin_set_evolution_related(uuid,uuid,bigint,uuid[]) to service_role;

create or replace function whatnext_private.admin_evolutions_page(p_time timestamptz,p_id uuid) returns jsonb
language sql security definer set search_path = '' as $$
 select coalesce(pg_catalog.jsonb_agg(pg_catalog.to_jsonb(e)||pg_catalog.jsonb_build_object('related_cases',
   coalesce((select pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',c.id,'engine_version',c.engine_version,
      'trigger',c.trigger_code,'status',c.review_status) order by c.created_at,c.id)
     from whatnext_private.evolution_related_cases r join whatnext_private.investigation_cases c on c.id=r.case_id
     where r.evolution_id=e.id),'[]'::jsonb)) order by e.created_at desc,e.id desc),'[]'::jsonb)
 from (select * from whatnext_private.evolution_records where (p_time is null and p_id is null) or
 (p_time is not null and p_id is not null and (created_at,id)<(p_time,p_id)) order by created_at desc,id desc limit 101) e
$$;
