-- Provider-reported tokens are observations, not confirmed charges. Missing
-- fields stay null and the discovery remains financially uncertain.
create table whatnext_private.model_usage_reports (
  attempt_id uuid not null references whatnext_private.discovery_attempts(id),
  stage text not null check (stage in ('planning','assessment')),
  input_tokens integer check (input_tokens >= 0),
  output_tokens integer check (output_tokens >= 0),
  cached_input_tokens integer check (cached_input_tokens >= 0 and cached_input_tokens <= input_tokens),
  received_at timestamptz not null default pg_catalog.clock_timestamp(),
  primary key(attempt_id,stage)
);
alter table whatnext_private.model_usage_reports enable row level security;
revoke all on whatnext_private.model_usage_reports from public,anon,authenticated,service_role;

create function whatnext_private.record_model_usage(p_user uuid,p_discovery uuid,p_attempt uuid,p_lease uuid,
  p_stage text,p_input integer,p_output integer,p_cached integer) returns boolean
language plpgsql security definer set search_path = '' as $$
declare d whatnext_private.discoveries%rowtype; a whatnext_private.discovery_attempts%rowtype;
begin
  if p_stage not in ('planning','assessment') or (p_input is not null and p_input<0)
    or (p_output is not null and p_output<0) or (p_cached is not null and (p_cached<0 or p_input is null or p_cached>p_input)) then return false; end if;
  select * into d from whatnext_private.discoveries where id=p_discovery and user_id=p_user for update;
  if not found or d.state<>'running' then return false; end if;
  select * into a from whatnext_private.discovery_attempts where id=p_attempt and discovery_id=p_discovery for update;
  if not found or a.state<>'running' or a.lease_id is distinct from p_lease or a.lease_expires_at<=pg_catalog.clock_timestamp()
    or (p_stage='planning' and a.planning_calls<>1) or (p_stage='assessment' and a.assessment_calls<>1) then return false; end if;
  insert into whatnext_private.model_usage_reports(attempt_id,stage,input_tokens,output_tokens,cached_input_tokens)
    values(p_attempt,p_stage,p_input,p_output,p_cached) on conflict do nothing;
  return found;
end $$;
revoke all on function whatnext_private.record_model_usage(uuid,uuid,uuid,uuid,text,integer,integer,integer) from public,anon,authenticated;
grant execute on function whatnext_private.record_model_usage(uuid,uuid,uuid,uuid,text,integer,integer,integer) to service_role;

create function whatnext_private.admin_model_usage_overview() returns jsonb
language sql security definer set search_path = '' as $$
  select pg_catalog.jsonb_build_object(
    'authorized_model_calls',(select coalesce(sum(planning_calls+assessment_calls),0) from whatnext_private.discoveries),
    'responses_recorded',count(*), 'input_tokens_reported',sum(input_tokens),
    'output_tokens_reported',sum(output_tokens), 'cached_input_tokens_reported',sum(cached_input_tokens),
    'missing_input_reports',count(*)-count(input_tokens),'missing_output_reports',count(*)-count(output_tokens),
    'missing_cached_reports',count(*)-count(cached_input_tokens))
  from whatnext_private.model_usage_reports
$$;
revoke all on function whatnext_private.admin_model_usage_overview() from public,anon,authenticated;
grant execute on function whatnext_private.admin_model_usage_overview() to service_role;
