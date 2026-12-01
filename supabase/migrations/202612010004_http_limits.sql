-- A deliberately conservative global limit, not a per-user fairness mechanism.
-- No client IP or authentication data is stored.
create table whatnext_private.http_rate_windows (
  route text not null check (route in ('auth_start','auth_callback','auth_refresh','auth_logout','admission','discover','feedback','github')),
  window_start timestamptz not null,
  uses integer not null check (uses between 1 and 60),
  primary key(route,window_start)
);
alter table whatnext_private.http_rate_windows enable row level security;
revoke all on whatnext_private.http_rate_windows from public,anon,authenticated;

create function whatnext_private.take_http_allowance(p_route text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare n integer; current_window timestamptz := date_trunc('minute',clock_timestamp());
begin
  if p_route not in ('auth_start','auth_callback','auth_refresh','auth_logout','admission','discover','feedback','github') then return false; end if;
  delete from whatnext_private.http_rate_windows where route=p_route and window_start < current_window-interval '1 day';
  insert into whatnext_private.http_rate_windows(route,window_start,uses) values(p_route,current_window,1)
  on conflict(route,window_start) do update set uses=whatnext_private.http_rate_windows.uses+1
    where whatnext_private.http_rate_windows.uses < 60
  returning uses into n;
  return n is not null;
end $$;
revoke all on function whatnext_private.take_http_allowance(text) from public,anon,authenticated;
grant execute on function whatnext_private.take_http_allowance(text) to service_role;
