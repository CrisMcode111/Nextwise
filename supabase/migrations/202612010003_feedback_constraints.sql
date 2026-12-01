-- Feedback is stored only against an owned, completed server discovery.
alter table whatnext_private.discoveries add constraint discoveries_id_owner_unique unique(id,user_id);
alter table whatnext_private.feedback_events add constraint feedback_owned_discovery
  foreign key(discovery_id,user_id) references whatnext_private.discoveries(id,user_id);
alter table whatnext_private.feedback_events add constraint feedback_event_type_check
  check (event_type in ('usefulness','relevance','novelty','feasibility','actionability','reason',
                        'remember','explore','dismiss','undo_dismiss','progress'));

create table whatnext_private.feedback_current (
  user_id uuid not null,
  discovery_id uuid not null,
  recommendation_id uuid,
  event_type text not null,
  event_id uuid not null references whatnext_private.feedback_events(id),
  unique nulls not distinct(user_id,discovery_id,recommendation_id,event_type),
  foreign key(discovery_id,user_id) references whatnext_private.discoveries(id,user_id),
  foreign key(recommendation_id,discovery_id) references whatnext_private.recommendation_refs(id,discovery_id)
);
alter table whatnext_private.feedback_current enable row level security;
revoke all on whatnext_private.feedback_current from public,anon,authenticated;

create function whatnext_private.record_feedback(p_user uuid,p_discovery uuid,p_recommendation uuid,
  p_type text,p_evaluation text,p_comment text,p_key uuid) returns uuid
language plpgsql security definer set search_path = '' as $$
declare d whatnext_private.discoveries%rowtype; existing whatnext_private.feedback_events%rowtype; new_event uuid;
begin
  if p_key is null or p_type is null or p_evaluation is null or length(p_comment)>500 then return null; end if;
  select * into d from whatnext_private.discoveries where id=p_discovery and user_id=p_user and state='completed' for update;
  if not found then return null; end if;
  if p_recommendation is not null and not exists(select 1 from whatnext_private.recommendation_refs where id=p_recommendation and discovery_id=p_discovery) then return null; end if;
  if p_type in ('usefulness','relevance','novelty','feasibility','actionability') then
    if p_recommendation is not null or p_evaluation not in ('1','2','3','4','5') then return null; end if;
  elsif p_type='reason' then
    if p_recommendation is null or p_evaluation not in ('already_known','already_implemented','not_relevant','too_expensive','too_complex','insufficient_evidence','insufficient_novelty','valuable') then return null; end if;
  elsif p_type in ('remember','explore','dismiss','undo_dismiss','progress') then
    if p_recommendation is null or p_evaluation not in ('yes','no') then return null; end if;
  else return null; end if;
  select * into existing from whatnext_private.feedback_events where user_id=p_user and idempotency_key=p_key;
  if found then
    if existing.discovery_id=p_discovery and existing.recommendation_id is not distinct from p_recommendation
      and existing.event_type=p_type and existing.evaluation=p_evaluation and existing.comment is not distinct from p_comment then return existing.id; end if;
    return null;
  end if;
  insert into whatnext_private.feedback_events(discovery_id,recommendation_id,user_id,event_type,evaluation,comment,engine_version,idempotency_key)
    values(p_discovery,p_recommendation,p_user,p_type,p_evaluation,p_comment,d.engine_version,p_key) returning id into new_event;
  insert into whatnext_private.feedback_current(user_id,discovery_id,recommendation_id,event_type,event_id)
    values(p_user,p_discovery,p_recommendation,p_type,new_event)
    on conflict(user_id,discovery_id,recommendation_id,event_type) do update set event_id=excluded.event_id;
  return new_event;
end $$;
revoke all on function whatnext_private.record_feedback(uuid,uuid,uuid,text,text,text,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.record_feedback(uuid,uuid,uuid,text,text,text,uuid) to service_role;

-- Store only the minimum evaluation metadata, in the same transaction as
-- completion, before a response containing recommendation IDs is returned.
create function whatnext_private.complete_with_refs(p_user uuid,p_discovery uuid,p_attempt uuid,p_lease uuid,p_novelty text[])
returns uuid[] language plpgsql security definer set search_path = '' as $$
declare n text; new_id uuid; ids uuid[] := '{}';
begin
  if p_novelty is null or cardinality(p_novelty)>3 or array_ndims(p_novelty)>1 then return null; end if;
  foreach n in array p_novelty loop
    if n is null or n not in ('recent_development','established_opportunity','novelty_unverified') then return null; end if;
  end loop;
  if not whatnext_private.finish_attempt(p_user,p_discovery,p_attempt,p_lease,'completed') then return null; end if;
  foreach n in array p_novelty loop
    insert into whatnext_private.recommendation_refs(discovery_id,novelty,quotation_matched)
      values(p_discovery,n,true) returning id into new_id;
    ids := array_append(ids,new_id);
  end loop;
  return ids;
end $$;
revoke all on function whatnext_private.complete_with_refs(uuid,uuid,uuid,uuid,text[]) from public,anon,authenticated;
grant execute on function whatnext_private.complete_with_refs(uuid,uuid,uuid,uuid,text[]) to service_role;
