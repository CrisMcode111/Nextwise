-- A low explicit feasibility rating is an observation for human review, not
-- evidence that any recommendation is infeasible. Retain each feedback link.
create function whatnext_private.feasibility_feedback_signal() returns trigger
language plpgsql security definer set search_path = '' as $$
declare case_id uuid;
begin
  if new.event_type <> 'feasibility' or new.evaluation not in ('1','2') then return new; end if;
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('relevance:low_feasibility:'||new.engine_version,0));
  select id into case_id from whatnext_private.investigation_cases
    where investigator='relevance' and trigger_code='low_feasibility' and engine_version=new.engine_version
    order by created_at,id limit 1;
  if case_id is null then
    insert into whatnext_private.investigation_cases(investigator,trigger_code,engine_version,observation)
      values('relevance','low_feasibility',new.engine_version,
        'A user rated discovery feasibility 1 or 2 out of 5. Review is required; this is not a confirmed defect.')
      returning id into case_id;
  end if;
  insert into whatnext_private.case_feedback_refs(case_id,feedback_id) values(case_id,new.id) on conflict do nothing;
  return new;
end $$;
revoke all on function whatnext_private.feasibility_feedback_signal() from public,anon,authenticated,service_role;
create trigger feasibility_deterministic_signal after insert on whatnext_private.feedback_events
  for each row execute function whatnext_private.feasibility_feedback_signal();
