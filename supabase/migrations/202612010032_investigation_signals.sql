-- Counts refer only to comparisons made within one execution. Source URLs,
-- metadata values, recommendation text and stable fingerprints are not stored.
create table whatnext_private.case_execution_signal_refs (
  case_id uuid not null references whatnext_private.investigation_cases(id),
  discovery_id uuid not null references whatnext_private.discoveries(id),
  signal_count smallint not null check (signal_count between 1 and 14),
  primary key (case_id, discovery_id)
);
alter table whatnext_private.case_execution_signal_refs enable row level security;
revoke all on whatnext_private.case_execution_signal_refs from public,anon,authenticated,service_role;

create function whatnext_private.complete_with_investigation_signals(p_user uuid,p_discovery uuid,p_attempt uuid,p_lease uuid,
  p_novelty text[],p_dates boolean[],p_quote_failures integer,p_metadata_conflicts integer,p_repeated_references integer)
returns uuid[] language plpgsql security definer set search_path = '' as $$
declare ids uuid[]; engine text; case_id uuid; signal text; category text; n integer; description text;
begin
  if p_metadata_conflicts is null or p_metadata_conflicts not between 0 and 14
     or p_repeated_references is null or p_repeated_references not between 0 and 2 then return null; end if;
  ids:=whatnext_private.complete_with_evidence_signals(p_user,p_discovery,p_attempt,p_lease,p_novelty,p_dates,p_quote_failures);
  if ids is null then return null; end if;
  select engine_version into strict engine from whatnext_private.discoveries where id=p_discovery;
  for signal,category,n,description in values
    ('inconsistent_source_metadata','evidence',p_metadata_conflicts,'The same source URL had conflicting usable search-provider publication dates within one discovery. This does not establish which date is correct.'),
    ('repeated_recommendation_reference','blind_spot',p_repeated_references,'At least two otherwise eligible candidates referenced the same source within one discovery. This is a review signal, not proof of duplicate recommendations.')
  loop
    if n=0 then continue; end if;
    perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(category||':'||signal||':'||engine,0));
    select id into case_id from whatnext_private.investigation_cases where investigator=category
      and trigger_code=signal and engine_version=engine order by created_at,id limit 1;
    if case_id is null then
      insert into whatnext_private.investigation_cases(investigator,trigger_code,engine_version,observation)
        values(category,signal,engine,description) returning id into case_id;
    end if;
    insert into whatnext_private.case_execution_signal_refs(case_id,discovery_id,signal_count)
      values(case_id,p_discovery,n) on conflict do nothing;
  end loop;
  return ids;
end $$;
revoke all on function whatnext_private.complete_with_evidence_signals(uuid,uuid,uuid,uuid,text[],boolean[],integer) from service_role;
revoke all on function whatnext_private.complete_with_investigation_signals(uuid,uuid,uuid,uuid,text[],boolean[],integer,integer,integer) from public,anon,authenticated;
grant execute on function whatnext_private.complete_with_investigation_signals(uuid,uuid,uuid,uuid,text[],boolean[],integer,integer,integer) to service_role;

create function whatnext_private.erase_execution_signal_links() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  delete from whatnext_private.case_execution_signal_refs where discovery_id in
    (select id from whatnext_private.discoveries where user_id=new.user_id);
  return new;
end $$;
revoke all on function whatnext_private.erase_execution_signal_links() from public,anon,authenticated,service_role;
create trigger erase_execution_signal_links after update of erasure_completed_at on whatnext_private.beta_users
  for each row when (old.erasure_completed_at is null and new.erasure_completed_at is not null)
  execute function whatnext_private.erase_execution_signal_links();

alter function whatnext_private.admin_case_observations(uuid,timestamptz,uuid) rename to admin_previous_case_observations;
revoke all on function whatnext_private.admin_previous_case_observations(uuid,timestamptz,uuid) from public,anon,authenticated,service_role;
create function whatnext_private.admin_case_observations(p_case uuid,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb; trigger_name text;
begin
  if p_case is null or (p_time is null)<>(p_id is null) then return null; end if;
  select trigger_code into trigger_name from whatnext_private.investigation_cases where id=p_case;
  if not found then return null; end if;
  if trigger_name not in ('inconsistent_source_metadata','repeated_recommendation_reference') then
    return whatnext_private.admin_previous_case_observations(p_case,p_time,p_id);
  end if;
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',d.id,'discovery_id',d.id,
    'recommendation_id',null,'event_type','execution_signal','evaluation',trigger_name,
    'signal_count',d.signal_count,'engine_version',d.engine_version,'created_at',d.created_at)
    order by d.created_at,d.id),'[]'::jsonb) into result
  from (select d.id,d.created_at,d.engine_version,r.signal_count from whatnext_private.discoveries d
    join whatnext_private.case_execution_signal_refs r on r.discovery_id=d.id
    where r.case_id=p_case and (p_time is null or (d.created_at,d.id)>(p_time,p_id))
    order by d.created_at,d.id limit 101) d;
  return result;
end $$;
revoke all on function whatnext_private.admin_case_observations(uuid,timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_case_observations(uuid,timestamptz,uuid) to service_role;
