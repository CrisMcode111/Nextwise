alter table whatnext_private.discovery_attempts add column created_at timestamptz not null default clock_timestamp();
create index attempts_running_expiry on whatnext_private.discovery_attempts(lease_expires_at) where state='running';
create index attempts_reserved_expiry on whatnext_private.discovery_attempts(created_at) where state='reserved';
create index discoveries_clarification_expiry on whatnext_private.discoveries(clarification_expires_at) where state='awaiting_clarification';

create or replace function whatnext_private.reconcile_expired() returns integer
language plpgsql security definer set search_path = '' as $$
declare affected integer;
begin
  with expired as (update whatnext_private.discovery_attempts set state='interrupted',usage_status='uncertain'
    where (state='running' and lease_expires_at <= clock_timestamp())
       or (state='reserved' and created_at <= clock_timestamp()-interval '3 minutes') returning discovery_id)
  update whatnext_private.discoveries set state='interrupted',usage_status='uncertain',completed_at=clock_timestamp()
    where id in (select discovery_id from expired) and state in ('reserved','running');
  get diagnostics affected = row_count;
  update whatnext_private.discoveries set state='interrupted',completed_at=clock_timestamp()
    where state='awaiting_clarification' and clarification_expires_at <= clock_timestamp();
  return affected;
end $$;
revoke all on function whatnext_private.reconcile_expired() from public,anon,authenticated;
grant execute on function whatnext_private.reconcile_expired() to service_role;
