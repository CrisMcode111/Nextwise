-- Server-only lifecycle. Consuming an allowance precedes a provider request;
-- failures after that point are conservatively recorded as uncertain.
alter table whatnext_private.discoveries add column clarification_expires_at timestamptz;
alter table whatnext_private.discovery_attempts add column planning_calls smallint not null default 0 check (planning_calls between 0 and 1);
alter table whatnext_private.discovery_attempts add column assessment_calls smallint not null default 0 check (assessment_calls between 0 and 1);
alter table whatnext_private.discovery_attempts add column search_calls smallint not null default 0 check (search_calls between 0 and 3);

create function whatnext_private.claim_attempt(p_user uuid,p_discovery uuid,p_attempt uuid,p_lease uuid)
returns boolean language plpgsql security definer set search_path = '' as $$
declare d whatnext_private.discoveries%rowtype; a whatnext_private.discovery_attempts%rowtype;
begin
  perform 1 from whatnext_private.beta_settings where singleton and discovery_enabled and financial_exposure_accepted for update;
  if not found then return false; end if;
  select * into d from whatnext_private.discoveries where id=p_discovery and user_id=p_user for update;
  if not found or d.state <> 'reserved' or not exists(select 1 from whatnext_private.beta_users where user_id=p_user and status='admitted') then return false; end if;
  select * into a from whatnext_private.discovery_attempts where id=p_attempt and discovery_id=p_discovery for update;
  if not found or a.state <> 'reserved' or p_lease is null then return false; end if;
  update whatnext_private.discovery_attempts set state='running',lease_id=p_lease,lease_expires_at=clock_timestamp()+interval '3 minutes' where id=p_attempt;
  update whatnext_private.discoveries set state='running' where id=p_discovery;
  return true;
end $$;

create function whatnext_private.consume_stage(p_user uuid,p_discovery uuid,p_attempt uuid,p_lease uuid,p_stage text)
returns boolean language plpgsql security definer set search_path = '' as $$
declare d whatnext_private.discoveries%rowtype; a whatnext_private.discovery_attempts%rowtype;
begin
  perform 1 from whatnext_private.beta_settings where singleton and discovery_enabled and financial_exposure_accepted for update;
  if not found then return false; end if;
  select * into d from whatnext_private.discoveries where id=p_discovery and user_id=p_user for update;
  if not found or d.state <> 'running' or not exists(select 1 from whatnext_private.beta_users where user_id=p_user and status='admitted') then return false; end if;
  select * into a from whatnext_private.discovery_attempts where id=p_attempt and discovery_id=p_discovery for update;
  if not found or a.state <> 'running' or a.lease_id is distinct from p_lease or a.lease_expires_at <= clock_timestamp() then return false; end if;
  if p_stage='planning' and a.planning_calls < a.planning_allowance and d.planning_calls < 2 then
    update whatnext_private.discovery_attempts set planning_calls=planning_calls+1,usage_status='uncertain' where id=p_attempt;
    update whatnext_private.discoveries set planning_calls=planning_calls+1,usage_status='uncertain' where id=p_discovery;
  elsif p_stage='search' and a.planning_calls=1 and a.search_calls < a.search_allowance and d.search_calls < 3 and d.assessment_calls=0 then
    update whatnext_private.discovery_attempts set search_calls=search_calls+1,usage_status='uncertain' where id=p_attempt;
    update whatnext_private.discoveries set search_calls=search_calls+1,usage_status='uncertain' where id=p_discovery;
  elsif p_stage='assessment' and a.planning_calls=1 and a.assessment_calls < a.assessment_allowance and d.assessment_calls=0 and d.search_calls>0 then
    update whatnext_private.discovery_attempts set assessment_calls=assessment_calls+1,usage_status='uncertain' where id=p_attempt;
    update whatnext_private.discoveries set assessment_calls=assessment_calls+1,usage_status='uncertain' where id=p_discovery;
  else return false; end if;
  return true;
end $$;

create function whatnext_private.finish_attempt(p_user uuid,p_discovery uuid,p_attempt uuid,p_lease uuid,p_outcome text)
returns boolean language plpgsql security definer set search_path = '' as $$
declare d whatnext_private.discoveries%rowtype; a whatnext_private.discovery_attempts%rowtype;
begin
  select * into d from whatnext_private.discoveries where id=p_discovery and user_id=p_user for update;
  if not found or d.state <> 'running' then return false; end if;
  select * into a from whatnext_private.discovery_attempts where id=p_attempt and discovery_id=p_discovery for update;
  if not found or a.state <> 'running' or a.lease_id is distinct from p_lease or a.lease_expires_at <= clock_timestamp() then return false; end if;
  if p_outcome='clarification' and a.sequence=1 and a.planning_calls=1 and a.search_calls=0 and a.assessment_calls=0 then
    update whatnext_private.discoveries set state='awaiting_clarification',clarification_expires_at=clock_timestamp()+interval '30 minutes' where id=p_discovery;
    update whatnext_private.discovery_attempts set state='completed' where id=p_attempt;
  elsif p_outcome='completed' and a.planning_calls=1 then
    update whatnext_private.discoveries set state='completed',completed_at=clock_timestamp() where id=p_discovery;
    update whatnext_private.discovery_attempts set state='completed' where id=p_attempt;
  elsif p_outcome in ('failed','interrupted') then
    update whatnext_private.discoveries set state=p_outcome,completed_at=clock_timestamp() where id=p_discovery;
    update whatnext_private.discovery_attempts set state=p_outcome where id=p_attempt;
  else return false; end if;
  return true;
end $$;

create function whatnext_private.continue_discovery(p_user uuid,p_discovery uuid,p_digest bytea)
returns uuid language plpgsql security definer set search_path = '' as $$
declare d whatnext_private.discoveries%rowtype; new_attempt uuid;
begin
  perform 1 from whatnext_private.beta_settings where singleton and discovery_enabled and financial_exposure_accepted for update;
  if not found then return null; end if;
  select * into d from whatnext_private.discoveries where id=p_discovery and user_id=p_user for update;
  if not found or d.state <> 'awaiting_clarification' or d.clarification_expires_at <= clock_timestamp()
    or d.request_digest is distinct from p_digest or not exists(select 1 from whatnext_private.beta_users where user_id=p_user and status='admitted') then return null; end if;
  insert into whatnext_private.discovery_attempts(discovery_id,sequence,planning_allowance,assessment_allowance,search_allowance)
    values(p_discovery,2,1,1,3) returning id into new_attempt;
  update whatnext_private.discoveries set state='reserved',clarification_expires_at=null where id=p_discovery;
  return new_attempt;
end $$;

create function whatnext_private.reconcile_expired() returns integer
language plpgsql security definer set search_path = '' as $$
declare affected integer;
begin
  with expired as (update whatnext_private.discovery_attempts set state='interrupted',usage_status='uncertain'
    where state='running' and lease_expires_at <= clock_timestamp() returning discovery_id)
  update whatnext_private.discoveries set state='interrupted',usage_status='uncertain',completed_at=clock_timestamp()
    where id in (select discovery_id from expired) and state='running';
  get diagnostics affected = row_count;
  update whatnext_private.discoveries set state='interrupted',completed_at=clock_timestamp()
    where state='awaiting_clarification' and clarification_expires_at <= clock_timestamp();
  return affected;
end $$;

revoke all on function whatnext_private.claim_attempt(uuid,uuid,uuid,uuid) from public,anon,authenticated;
revoke all on function whatnext_private.consume_stage(uuid,uuid,uuid,uuid,text) from public,anon,authenticated;
revoke all on function whatnext_private.finish_attempt(uuid,uuid,uuid,uuid,text) from public,anon,authenticated;
revoke all on function whatnext_private.continue_discovery(uuid,uuid,bytea) from public,anon,authenticated;
revoke all on function whatnext_private.reconcile_expired() from public,anon,authenticated;
grant execute on function whatnext_private.claim_attempt(uuid,uuid,uuid,uuid) to service_role;
grant execute on function whatnext_private.consume_stage(uuid,uuid,uuid,uuid,text) to service_role;
grant execute on function whatnext_private.finish_attempt(uuid,uuid,uuid,uuid,text) to service_role;
grant execute on function whatnext_private.continue_discovery(uuid,uuid,bytea) to service_role;
grant execute on function whatnext_private.reconcile_expired() to service_role;
