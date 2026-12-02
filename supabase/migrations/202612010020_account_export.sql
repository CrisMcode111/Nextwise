-- Export only the specified account and explicitly selected application fields.
create function whatnext_private.admin_account_export(p_user uuid,p_kind text,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
 if p_user is null or (p_time is null)<>(p_id is null) then return null; end if;
 if p_kind='account' then
   if p_time is not null then return null; end if;
   select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('user_id',u.user_id,'status',u.status,'queued_at',u.queued_at,'admitted_at',u.admitted_at,'modified_at',u.modified_at)),'[]'::jsonb) into result from whatnext_private.beta_users u where u.user_id=p_user;
 elsif p_kind='discoveries' then
   select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',d.id,'created_at',d.created_at,'completed_at',d.completed_at,'quota_day',d.quota_day,'quota_month',d.quota_month,'engine_version',d.engine_version,'language',d.language,'state',d.state,'usage_status',d.usage_status,'planning_calls',d.planning_calls,'assessment_calls',d.assessment_calls,'search_calls',d.search_calls,'confirmed_cost_microusd',d.confirmed_cost_microusd,'estimated_cost_microusd',d.estimated_cost_microusd) order by d.created_at,d.id),'[]'::jsonb) into result
   from (select * from whatnext_private.discoveries where user_id=p_user and (p_time is null or (created_at,id)>(p_time,p_id)) order by created_at,id limit 101) d;
 elsif p_kind='feedback' then
   select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',f.id,'discovery_id',f.discovery_id,'recommendation_id',f.recommendation_id,'event_type',f.event_type,'evaluation',f.evaluation,'comment',f.comment,'engine_version',f.engine_version,'created_at',f.created_at) order by f.created_at,f.id),'[]'::jsonb) into result
   from (select * from whatnext_private.feedback_events where user_id=p_user and (p_time is null or (created_at,id)>(p_time,p_id)) order by created_at,id limit 101) f;
 else return null; end if;
 return result;
end $$;
revoke all on function whatnext_private.admin_account_export(uuid,text,timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_account_export(uuid,text,timestamptz,uuid) to service_role;
