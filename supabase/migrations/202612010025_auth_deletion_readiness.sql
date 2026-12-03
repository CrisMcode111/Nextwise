-- Retain the quota/accounting tombstone while allowing a separately authorized
-- Supabase Auth deletion. The API never accepts an identity from the client.
alter table whatnext_private.beta_users add column auth_user_id uuid;
update whatnext_private.beta_users set auth_user_id=user_id;
alter table whatnext_private.beta_users drop constraint beta_users_user_id_fkey;
alter table whatnext_private.beta_users add constraint beta_users_auth_user_id_fkey
  foreign key(auth_user_id) references auth.users(id) on delete set null;
alter table whatnext_private.beta_users add constraint beta_users_auth_identity_check
  check(auth_user_id is null or auth_user_id=user_id);
alter table whatnext_private.beta_users add column auth_deletion_prepared_at timestamptz;
create function whatnext_private.protect_auth_detachment() returns trigger
language plpgsql security definer set search_path = '' as $$
declare s whatnext_private.beta_settings%rowtype; today date; month_start date;
begin
  if old.auth_user_id is not null and new.auth_user_id is null then
    select * into strict s from whatnext_private.beta_settings where singleton for update;
    today := (pg_catalog.clock_timestamp() at time zone s.quota_timezone)::date;
    month_start := pg_catalog.date_trunc('month',today::timestamp)::date;
    if old.erasure_completed_at is null or old.auth_deletion_prepared_at is null or old.status<>'revoked'
       or exists(select 1 from whatnext_private.discoveries where user_id=old.user_id and
          (state in ('reserved','running','awaiting_clarification') or quota_day>=today or quota_month>=month_start)) then
      raise exception 'account is not ready for identity deletion';
    end if;
  end if;
  return new;
end $$;
revoke all on function whatnext_private.protect_auth_detachment() from public,anon,authenticated,service_role;
create trigger beta_users_protect_auth_detachment before update of auth_user_id on whatnext_private.beta_users
for each row execute function whatnext_private.protect_auth_detachment();
-- Historical audit entries remain, but the optional subject reference must not
-- prevent an Auth identity deletion. Actor references remain protected.
alter table whatnext_private.admin_audit drop constraint admin_audit_target_user_id_fkey;
alter table whatnext_private.admin_audit add constraint admin_audit_target_user_id_fkey
  foreign key(target_user_id) references auth.users(id) on delete set null;

-- New admissions need a linked Auth identity; a deleted identity cannot be
-- re-admitted by passing its old UUID to the privileged function.
create or replace function whatnext_private.admit(p_user uuid) returns text
language plpgsql security definer set search_path = '' as $$
declare s whatnext_private.beta_settings%rowtype; u whatnext_private.beta_users%rowtype;
begin
  select * into strict s from whatnext_private.beta_settings where singleton for update;
  insert into whatnext_private.beta_users(user_id,auth_user_id) values(p_user,p_user) on conflict do nothing;
  select * into strict u from whatnext_private.beta_users where user_id=p_user for update;
  if u.auth_user_id is null then return 'revoked'; end if;
  if s.registration_enabled then
    update whatnext_private.beta_users set status='admitted', admitted_at=pg_catalog.clock_timestamp(), modified_at=pg_catalog.clock_timestamp()
      where user_id in (select user_id from whatnext_private.beta_users where status='waiting' and auth_user_id is not null
        order by queued_at,user_id limit greatest(0,s.max_admitted-(select count(*)::integer from whatnext_private.beta_users where status='admitted')));
  end if;
  return (select status from whatnext_private.beta_users where user_id=p_user);
end $$;

create function whatnext_private.admin_prepare_auth_deletion(p_actor uuid,p_user uuid) returns text
language plpgsql security definer set search_path = '' as $$
declare s whatnext_private.beta_settings%rowtype; u whatnext_private.beta_users%rowtype; today date; month_start date;
begin
  if p_actor is null or p_user is null or p_actor=p_user then return 'unavailable'; end if;
  select * into strict s from whatnext_private.beta_settings where singleton for update;
  select * into u from whatnext_private.beta_users where user_id=p_user for update;
  if not found or u.erasure_completed_at is null or u.status<>'revoked' then return 'unavailable'; end if;
  if u.auth_user_id is null then return 'identity_absent'; end if;
  if exists(select 1 from whatnext_private.admin_audit where actor_id=p_user) then return 'actor_review_required'; end if;
  today := (pg_catalog.clock_timestamp() at time zone s.quota_timezone)::date;
  month_start := pg_catalog.date_trunc('month',today::timestamp)::date;
  if exists(select 1 from whatnext_private.discoveries where user_id=p_user and
    (state in ('reserved','running','awaiting_clarification') or quota_day>=today or quota_month>=month_start)) then
    return 'quota_period_active';
  end if;
  if u.auth_deletion_prepared_at is null then
    update whatnext_private.beta_users set auth_deletion_prepared_at=pg_catalog.clock_timestamp() where user_id=p_user;
    insert into whatnext_private.admin_audit(actor_id,action,target_user_id)
      values(p_actor,'auth_deletion_prepared',p_user);
  end if;
  return 'ready';
end $$;
revoke all on function whatnext_private.admin_prepare_auth_deletion(uuid,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_prepare_auth_deletion(uuid,uuid) to service_role;
