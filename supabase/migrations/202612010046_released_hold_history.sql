-- Keep the reviewed exception and release history when its discovery expires.
alter table whatnext_private.retention_holds add column original_discovery_id uuid;
alter table whatnext_private.retention_holds add column subject_user_id uuid;
update whatnext_private.retention_holds h set original_discovery_id=h.discovery_id,subject_user_id=d.user_id
  from whatnext_private.discoveries d where d.id=h.discovery_id;
alter table whatnext_private.retention_holds alter column original_discovery_id set not null;
alter table whatnext_private.retention_holds alter column subject_user_id set not null;
alter table whatnext_private.retention_holds drop constraint retention_holds_discovery_id_fkey;
alter table whatnext_private.retention_holds alter column discovery_id drop not null;
alter table whatnext_private.retention_holds add constraint retention_holds_discovery_id_fkey
  foreign key(discovery_id) references whatnext_private.discoveries(id) on delete set null;
create function whatnext_private.retention_hold_subject() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  new.original_discovery_id:=new.discovery_id;
  select user_id into strict new.subject_user_id from whatnext_private.discoveries where id=new.discovery_id;
  return new;
end $$;
revoke all on function whatnext_private.retention_hold_subject() from public,anon,authenticated,service_role;
create trigger retention_hold_subject_before_insert before insert on whatnext_private.retention_holds
  for each row execute function whatnext_private.retention_hold_subject();

create or replace function whatnext_private.admin_retention_holds_page(p_user uuid,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
  if p_user is null or (p_time is null)<>(p_id is null) then return null; end if;
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',h.id,'discovery_id',h.original_discovery_id,
    'category',h.category,'rationale',h.rationale,'reviewer',h.reviewer,'review_date',h.review_date,
    'created_at',h.created_at,'released_at',h.released_at,'released_by',h.released_by)
    order by h.created_at,h.id),'[]'::jsonb) into result from (
      select * from whatnext_private.retention_holds where subject_user_id=p_user
      and (p_time is null or (created_at,id)>(p_time,p_id)) order by created_at,id limit 101) h;
  return result;
end $$;
