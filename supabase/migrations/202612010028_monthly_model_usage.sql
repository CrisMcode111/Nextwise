-- Quota-month usage is context for review, not an invoice or a spending cap.
alter function whatnext_private.admin_billing_observation(text,date) rename to admin_billing_observation_base;
revoke all on function whatnext_private.admin_billing_observation_base(text,date) from public,anon,authenticated,service_role;

create function whatnext_private.admin_billing_observation(p_provider text,p_month date) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb; usage jsonb;
begin
  result:=whatnext_private.admin_billing_observation_base(p_provider,p_month);
  if result is null or p_provider<>'openai' then return result; end if;
  select pg_catalog.jsonb_build_object(
    'responses_recorded',count(*),
    'input_tokens_reported',sum(r.input_tokens),
    'output_tokens_reported',sum(r.output_tokens),
    'cached_input_tokens_reported',sum(r.cached_input_tokens),
    'missing_input_reports',count(*)-count(r.input_tokens),
    'missing_output_reports',count(*)-count(r.output_tokens),
    'missing_cached_reports',count(*)-count(r.cached_input_tokens)) into usage
  from whatnext_private.model_usage_reports r
  join whatnext_private.discovery_attempts a on a.id=r.attempt_id
  join whatnext_private.discoveries d on d.id=a.discovery_id
  where d.quota_month=p_month;
  return result || pg_catalog.jsonb_build_object('quota_month_model_usage',usage);
end $$;
revoke all on function whatnext_private.admin_billing_observation(text,date) from public,anon,authenticated;
grant execute on function whatnext_private.admin_billing_observation(text,date) to service_role;
