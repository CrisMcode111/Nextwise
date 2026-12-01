-- The HTTP server verifies the immutable owner before calling this function.
-- Registration, discovery and financial acceptance remain separate gates.
alter table whatnext_private.admin_audit add column details jsonb;
create function whatnext_private.admin_update_limits(p_actor uuid,p_version bigint,p_capacity integer,
  p_user_day integer,p_user_month integer,p_global_day integer,p_global_month integer) returns boolean
language plpgsql security definer set search_path = '' as $$
declare s whatnext_private.beta_settings%rowtype;
begin
  if p_version is null or p_capacity is null or p_user_day is null or p_user_month is null or p_global_day is null or p_global_month is null
    or p_capacity not between 0 and 10000 or p_user_day not between 0 and 10000 or p_user_month not between 0 and 10000
    or p_global_day not between 0 and 100000 or p_global_month not between 0 and 100000 then return false; end if;
  select * into strict s from whatnext_private.beta_settings where singleton for update;
  if s.version<>p_version then return false; end if;
  update whatnext_private.beta_settings set max_admitted=p_capacity,user_daily=p_user_day,user_monthly=p_user_month,
    global_daily=p_global_day,global_monthly=p_global_month,version=version+1,modified_at=pg_catalog.clock_timestamp() where singleton;
  insert into whatnext_private.admin_audit(actor_id,action,details) values(p_actor,'limits_updated',
    pg_catalog.jsonb_build_object('previous',pg_catalog.jsonb_build_array(s.max_admitted,s.user_daily,s.user_monthly,s.global_daily,s.global_monthly),
      'new',pg_catalog.jsonb_build_array(p_capacity,p_user_day,p_user_month,p_global_day,p_global_month),'previous_version',s.version));
  return true;
end $$;
revoke all on function whatnext_private.admin_update_limits(uuid,bigint,integer,integer,integer,integer,integer) from public,anon,authenticated;
grant execute on function whatnext_private.admin_update_limits(uuid,bigint,integer,integer,integer,integer,integer) to service_role;
