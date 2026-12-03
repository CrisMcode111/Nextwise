-- A count and a discovery reference are sufficient for review; do not retain
-- the rejected quotation, source text, URL, prompt, or project context.
create table whatnext_private.case_quotation_refs (
  case_id uuid not null references whatnext_private.investigation_cases(id),
  discovery_id uuid not null references whatnext_private.discoveries(id),
  failure_count smallint not null check(failure_count between 1 and 3),
  primary key(case_id,discovery_id)
);
alter table whatnext_private.case_quotation_refs enable row level security;
revoke all on whatnext_private.case_quotation_refs from public,anon,authenticated,service_role;

create function whatnext_private.complete_with_evidence_signals(p_user uuid,p_discovery uuid,p_attempt uuid,p_lease uuid,
  p_novelty text[],p_dates boolean[],p_quote_failures integer) returns uuid[]
language plpgsql security definer set search_path = '' as $$
declare ids uuid[]; engine text; case_id uuid;
begin
  if p_quote_failures is null or p_quote_failures not between 0 and 3 then return null; end if;
  ids:=whatnext_private.complete_with_source_metadata(p_user,p_discovery,p_attempt,p_lease,p_novelty,p_dates);
  if ids is null then return null; end if;
  if p_quote_failures>0 then
    select engine_version into strict engine from whatnext_private.discoveries where id=p_discovery;
    perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('evidence:quotation_validation_failure:'||engine,0));
    select id into case_id from whatnext_private.investigation_cases where investigator='evidence'
      and trigger_code='quotation_validation_failure' and engine_version=engine order by created_at,id limit 1;
    if case_id is null then
      insert into whatnext_private.investigation_cases(investigator,trigger_code,engine_version,observation)
        values('evidence','quotation_validation_failure',engine,'One or more candidate quotations did not match their supplied source excerpts. Matching does not establish source truth; review is required.') returning id into case_id;
    end if;
    insert into whatnext_private.case_quotation_refs(case_id,discovery_id,failure_count)
      values(case_id,p_discovery,p_quote_failures);
  end if;
  return ids;
end $$;
revoke all on function whatnext_private.complete_with_source_metadata(uuid,uuid,uuid,uuid,text[],boolean[]) from service_role;
revoke all on function whatnext_private.complete_with_evidence_signals(uuid,uuid,uuid,uuid,text[],boolean[],integer) from public,anon,authenticated;
grant execute on function whatnext_private.complete_with_evidence_signals(uuid,uuid,uuid,uuid,text[],boolean[],integer) to service_role;

create function whatnext_private.erase_quotation_links() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  delete from whatnext_private.case_quotation_refs where discovery_id in
    (select id from whatnext_private.discoveries where user_id=new.user_id);
  return new;
end $$;
revoke all on function whatnext_private.erase_quotation_links() from public,anon,authenticated,service_role;
create trigger erase_quotation_links after update of erasure_completed_at on whatnext_private.beta_users
  for each row when (old.erasure_completed_at is null and new.erasure_completed_at is not null)
  execute function whatnext_private.erase_quotation_links();

alter function whatnext_private.admin_case_observations(uuid,timestamptz,uuid) rename to admin_nonquotation_case_observations;
revoke all on function whatnext_private.admin_nonquotation_case_observations(uuid,timestamptz,uuid) from public,anon,authenticated,service_role;
create function whatnext_private.admin_case_observations(p_case uuid,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb; trigger_name text;
begin
  if p_case is null or (p_time is null)<>(p_id is null) then return null; end if;
  select trigger_code into trigger_name from whatnext_private.investigation_cases where id=p_case;
  if not found then return null; end if;
  if trigger_name<>'quotation_validation_failure' then return whatnext_private.admin_nonquotation_case_observations(p_case,p_time,p_id); end if;
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',d.id,'discovery_id',d.id,
    'recommendation_id',null,'event_type','evidence_validation','evaluation','quotation_validation_failure',
    'failure_count',d.failure_count,'engine_version',d.engine_version,'created_at',d.created_at)
    order by d.created_at,d.id),'[]'::jsonb) into result
  from (select d.id,d.created_at,d.engine_version,r.failure_count from whatnext_private.discoveries d
    join whatnext_private.case_quotation_refs r on r.discovery_id=d.id
    where r.case_id=p_case and (p_time is null or (d.created_at,d.id)>(p_time,p_id))
    order by d.created_at,d.id limit 101) d;
  return result;
end $$;
revoke all on function whatnext_private.admin_case_observations(uuid,timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_case_observations(uuid,timestamptz,uuid) to service_role;
