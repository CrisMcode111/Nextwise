-- Match the execution path's discovery-then-attempt lock order. Skip busy
-- discoveries and retry them on a later invocation; never refund allowances.
create or replace function whatnext_private.reconcile_expired() returns integer
language plpgsql security definer set search_path = '' as $$
declare candidate record; affected integer := 0; changed integer;
begin
  for candidate in
    select d.id,d.state from whatnext_private.discoveries d
    where (d.state in ('reserved','running') and exists (
      select 1 from whatnext_private.discovery_attempts a where a.discovery_id=d.id and
        ((a.state='running' and a.lease_expires_at<=pg_catalog.clock_timestamp()) or
         (a.state='reserved' and a.created_at<=pg_catalog.clock_timestamp()-interval '3 minutes'))))
      or (d.state='awaiting_clarification' and d.clarification_expires_at<=pg_catalog.clock_timestamp())
    order by d.id for update of d skip locked limit 100
  loop
    if candidate.state='awaiting_clarification' then
      update whatnext_private.discoveries set state='interrupted',completed_at=pg_catalog.clock_timestamp()
        where id=candidate.id and state='awaiting_clarification' and clarification_expires_at<=pg_catalog.clock_timestamp();
    else
      update whatnext_private.discovery_attempts set state='interrupted',usage_status='uncertain'
        where discovery_id=candidate.id and ((state='running' and lease_expires_at<=pg_catalog.clock_timestamp())
          or (state='reserved' and created_at<=pg_catalog.clock_timestamp()-interval '3 minutes'));
      get diagnostics changed = row_count;
      if changed>0 then
        update whatnext_private.discoveries set state='interrupted',usage_status='uncertain',completed_at=pg_catalog.clock_timestamp()
          where id=candidate.id and state in ('reserved','running');
        get diagnostics changed = row_count;
        affected:=affected+changed;
      end if;
    end if;
  end loop;
  return affected;
end $$;
