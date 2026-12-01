-- A case is a review queue item, not an automatic finding or defect.
create table whatnext_private.case_feedback_refs (
  case_id uuid not null references whatnext_private.investigation_cases(id),
  feedback_id uuid not null references whatnext_private.feedback_events(id),
  primary key(case_id,feedback_id)
);
alter table whatnext_private.case_feedback_refs enable row level security;
revoke all on whatnext_private.case_feedback_refs from public,anon,authenticated;

create function whatnext_private.feedback_signal() returns trigger
language plpgsql security definer set search_path = '' as $$
declare category text; signal text; case_id uuid;
begin
  if new.event_type <> 'reason' then return new; end if;
  case new.evaluation
    when 'insufficient_evidence' then category:='evidence'; signal:='insufficient_evidence';
    when 'not_relevant' then category:='relevance'; signal:='relevance_concern';
    when 'already_implemented' then category:='relevance'; signal:='already_implemented';
    when 'too_expensive' then category:='relevance'; signal:='cost_concern';
    when 'too_complex' then category:='relevance'; signal:='complexity_concern';
    when 'insufficient_novelty' then category:='blind_spot'; signal:='insufficient_novelty';
    else return new;
  end case;
  -- Serialize matching signals; each feedback observation remains separately linked.
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(category||':'||signal||':'||new.engine_version,0));
  select id into case_id from whatnext_private.investigation_cases
    where investigator=category and trigger_code=signal and engine_version=new.engine_version
    order by created_at,id limit 1;
  if case_id is null then
    insert into whatnext_private.investigation_cases(investigator,trigger_code,engine_version,observation)
      values(category,signal,new.engine_version,'A user submitted the structured signal '||signal||'. Review is required; this is not a confirmed defect.')
      returning id into case_id;
  end if;
  insert into whatnext_private.case_feedback_refs(case_id,feedback_id) values(case_id,new.id) on conflict do nothing;
  return new;
end $$;
revoke all on function whatnext_private.feedback_signal() from public,anon,authenticated,service_role;
create trigger feedback_deterministic_signal after insert on whatnext_private.feedback_events
  for each row execute function whatnext_private.feedback_signal();
