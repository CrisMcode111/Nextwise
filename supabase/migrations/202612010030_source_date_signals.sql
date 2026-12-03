-- Only structured availability and references are retained: no URL, quote,
-- date value, project content or user identity is copied into the case.
create table whatnext_private.case_source_refs (
  case_id uuid not null references whatnext_private.investigation_cases(id),
  recommendation_id uuid not null references whatnext_private.recommendation_refs(id) on delete cascade,
  primary key(case_id,recommendation_id)
);
alter table whatnext_private.case_source_refs enable row level security;
revoke all on whatnext_private.case_source_refs from public,anon,authenticated,service_role;

create function whatnext_private.source_date_signal() returns trigger
language plpgsql security definer set search_path = '' as $$
declare engine text; case_id uuid;
begin
  if new.source_date_available is distinct from false then return new; end if;
  select engine_version into strict engine from whatnext_private.discoveries where id=new.discovery_id;
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('evidence:missing_source_date:'||engine,0));
  select id into case_id from whatnext_private.investigation_cases
    where investigator='evidence' and trigger_code='missing_source_date' and engine_version=engine order by created_at,id limit 1;
  if case_id is null then
    insert into whatnext_private.investigation_cases(investigator,trigger_code,engine_version,observation)
      values('evidence','missing_source_date',engine,'A returned recommendation had no usable search-provider publication date. This is a review signal, not proof of a defect or of the development date.') returning id into case_id;
  end if;
  insert into whatnext_private.case_source_refs(case_id,recommendation_id) values(case_id,new.id) on conflict do nothing;
  return new;
end $$;
revoke all on function whatnext_private.source_date_signal() from public,anon,authenticated,service_role;
create trigger source_date_deterministic_signal after update of source_date_available on whatnext_private.recommendation_refs
  for each row when (old.source_date_available is distinct from new.source_date_available) execute function whatnext_private.source_date_signal();

create function whatnext_private.complete_with_source_metadata(p_user uuid,p_discovery uuid,p_attempt uuid,p_lease uuid,p_novelty text[],p_dates boolean[])
returns uuid[] language plpgsql security definer set search_path = '' as $$
declare ids uuid[]; i integer;
begin
  if p_dates is null or array_ndims(p_dates)>1 or cardinality(p_dates)<>cardinality(p_novelty)
    or exists(select 1 from unnest(p_dates) v where v is null) then return null; end if;
  ids:=whatnext_private.complete_with_refs(p_user,p_discovery,p_attempt,p_lease,p_novelty);
  if ids is null then return null; end if;
  for i in 1..cardinality(ids) loop
    update whatnext_private.recommendation_refs set source_date_available=p_dates[i] where id=ids[i];
  end loop;
  return ids;
end $$;
revoke all on function whatnext_private.complete_with_refs(uuid,uuid,uuid,uuid,text[]) from service_role;
revoke all on function whatnext_private.complete_with_source_metadata(uuid,uuid,uuid,uuid,text[],boolean[]) from public,anon,authenticated;
grant execute on function whatnext_private.complete_with_source_metadata(uuid,uuid,uuid,uuid,text[],boolean[]) to service_role;

alter function whatnext_private.admin_case_observations(uuid,timestamptz,uuid) rename to admin_feedback_case_observations;
revoke all on function whatnext_private.admin_feedback_case_observations(uuid,timestamptz,uuid) from public,anon,authenticated,service_role;
create function whatnext_private.admin_case_observations(p_case uuid,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb; trigger_name text;
begin
  if p_case is null or (p_time is null)<>(p_id is null) then return null; end if;
  select trigger_code into trigger_name from whatnext_private.investigation_cases where id=p_case;
  if not found then return null; end if;
  if trigger_name<>'missing_source_date' then return whatnext_private.admin_feedback_case_observations(p_case,p_time,p_id); end if;
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',r.id,'discovery_id',r.discovery_id,
    'recommendation_id',r.id,'event_type','source_metadata','evaluation','missing_source_date',
    'engine_version',r.engine_version,'created_at',r.created_at) order by r.created_at,r.id),'[]'::jsonb) into result
  from (select r.id,r.discovery_id,r.created_at,d.engine_version from whatnext_private.recommendation_refs r
    join whatnext_private.case_source_refs c on c.recommendation_id=r.id
    join whatnext_private.discoveries d on d.id=r.discovery_id
    where c.case_id=p_case and (p_time is null or (r.created_at,r.id)>(p_time,p_id))
    order by r.created_at,r.id limit 101) r;
  return result;
end $$;
revoke all on function whatnext_private.admin_case_observations(uuid,timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_case_observations(uuid,timestamptz,uuid) to service_role;
