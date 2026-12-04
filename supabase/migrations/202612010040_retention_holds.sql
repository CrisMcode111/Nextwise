-- Explicit, reviewed holds remain in force until an authorized release. A past
-- review date never silently permits deletion.
create table whatnext_private.retention_holds (
  id uuid primary key default pg_catalog.gen_random_uuid(),
  discovery_id uuid not null references whatnext_private.discoveries(id),
  category text not null check(category in ('accounting','security','legal')),
  rationale text not null check(pg_catalog.length(pg_catalog.btrim(rationale)) between 1 and 2000),
  reviewer uuid not null references auth.users(id),
  review_date date not null,
  created_at timestamptz not null default pg_catalog.clock_timestamp(),
  released_at timestamptz,
  released_by uuid references auth.users(id),
  check ((released_at is null)=(released_by is null))
);
create unique index retention_holds_active on whatnext_private.retention_holds(discovery_id,category) where released_at is null;
alter table whatnext_private.retention_holds enable row level security;
revoke all on whatnext_private.retention_holds from public,anon,authenticated,service_role;

create function whatnext_private.admin_set_retention_hold(p_actor uuid,p_discovery uuid,p_category text,
  p_active boolean,p_rationale text,p_review_date date) returns boolean
language plpgsql security definer set search_path = '' as $$
declare subject uuid; changed integer;
begin
  if p_actor is null or p_discovery is null or p_category not in ('accounting','security','legal') or p_active is null then return false; end if;
  select user_id into subject from whatnext_private.discoveries where id=p_discovery for update;
  if not found or subject=p_actor then return false; end if;
  if p_active then
    if p_rationale is null or pg_catalog.length(pg_catalog.btrim(p_rationale)) not between 1 and 2000
      or p_review_date is null or p_review_date<current_date then return false; end if;
    insert into whatnext_private.retention_holds(discovery_id,category,rationale,reviewer,review_date)
      values(p_discovery,p_category,p_rationale,p_actor,p_review_date) on conflict do nothing;
  else
    update whatnext_private.retention_holds set released_at=pg_catalog.clock_timestamp(),released_by=p_actor
      where discovery_id=p_discovery and category=p_category and released_at is null;
  end if;
  get diagnostics changed = row_count;
  if changed=0 then return false; end if;
  insert into whatnext_private.admin_audit(actor_id,action,target_user_id,details)
    values(p_actor,case when p_active then 'retention_hold_added' else 'retention_hold_released' end,subject,
      pg_catalog.jsonb_build_object('category',p_category));
  return true;
end $$;
revoke all on function whatnext_private.admin_set_retention_hold(uuid,uuid,text,boolean,text,date) from public,anon,authenticated;
grant execute on function whatnext_private.admin_set_retention_hold(uuid,uuid,text,boolean,text,date) to service_role;

create function whatnext_private.admin_retention_holds_page(p_user uuid,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
  if p_user is null or (p_time is null)<>(p_id is null) then return null; end if;
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',h.id,'discovery_id',h.discovery_id,
    'category',h.category,'rationale',h.rationale,'reviewer',h.reviewer,'review_date',h.review_date,
    'created_at',h.created_at,'released_at',h.released_at,'released_by',h.released_by)
    order by h.created_at,h.id),'[]'::jsonb) into result from (
      select h.* from whatnext_private.retention_holds h join whatnext_private.discoveries d on d.id=h.discovery_id
      where d.user_id=p_user and (p_time is null or (h.created_at,h.id)>(p_time,p_id))
      order by h.created_at,h.id limit 101) h;
  return result;
end $$;
revoke all on function whatnext_private.admin_retention_holds_page(uuid,timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_retention_holds_page(uuid,timestamptz,uuid) to service_role;

create or replace function whatnext_private.admin_expire_feedback(p_actor uuid) returns integer
language plpgsql security definer set search_path = '' as $$
declare discovery_ids uuid[]; event_ids uuid[]; removed integer;
begin
  if p_actor is null then raise exception 'missing actor'; end if;
  select pg_catalog.array_agg(id order by id) into discovery_ids from (
    select d.id from whatnext_private.discoveries d
    join whatnext_private.beta_users u on u.user_id=d.user_id
    where u.erasure_requested_at is null
      and not exists(select 1 from whatnext_private.retention_holds h where h.discovery_id=d.id and h.released_at is null)
      and exists (select 1 from whatnext_private.feedback_events f where f.discovery_id=d.id
        and f.created_at < pg_catalog.clock_timestamp()-interval '90 days')
    order by d.id limit 10 for update of d skip locked
  ) locked;
  if discovery_ids is null then return 0; end if;
  select pg_catalog.array_agg(id order by created_at,id) into event_ids from (
    select f.id,f.created_at from whatnext_private.feedback_events f
    join whatnext_private.beta_users u on u.user_id=f.user_id
    where f.discovery_id=any(discovery_ids) and u.erasure_requested_at is null
      and not exists(select 1 from whatnext_private.retention_holds h where h.discovery_id=f.discovery_id and h.released_at is null)
      and f.created_at < pg_catalog.clock_timestamp()-interval '90 days'
    order by f.created_at,f.id limit 100
  ) expired;
  if event_ids is null then return 0; end if;
  delete from whatnext_private.feedback_current where event_id=any(event_ids);
  delete from whatnext_private.case_feedback_refs where feedback_id=any(event_ids);
  delete from whatnext_private.feedback_events where id=any(event_ids);
  get diagnostics removed = row_count;
  insert into whatnext_private.admin_audit(actor_id,action,details)
    values(p_actor,'expired_feedback_removed',pg_catalog.jsonb_build_object('count',removed));
  return removed;
end $$;

create or replace function whatnext_private.admin_erase_account_batch(p_actor uuid,p_user uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare u whatnext_private.beta_users%rowtype; v_review_id uuid; page jsonb; item jsonb;
  cursor_time timestamptz; cursor_id uuid;
begin
  if p_actor is null or p_user is null then return null; end if;
  perform 1 from whatnext_private.beta_settings where singleton for update;
  select * into u from whatnext_private.beta_users where user_id=p_user for update;
  if not found then return null; end if;
  if u.erasure_completed_at is not null then
    return pg_catalog.jsonb_build_object('status','completed','removed',0);
  end if;
  -- Serialize the request itself with feedback expiration, including while an
  -- execution must finish before the final inventory can be captured.
  perform 1 from whatnext_private.discoveries where user_id=p_user order by id for update;
  if u.erasure_requested_at is null then
    update whatnext_private.beta_users set status='revoked',erasure_requested_at=pg_catalog.clock_timestamp(),
      modified_at=pg_catalog.clock_timestamp() where user_id=p_user;
    insert into whatnext_private.admin_audit(actor_id,action,target_user_id,details)
      values(p_actor,'account_erasure_started',p_user,pg_catalog.jsonb_build_object('previous',u.status,'new','revoked'));
  end if;
  if exists(select 1 from whatnext_private.discoveries where user_id=p_user
      and state in ('reserved','running','awaiting_clarification')) then
    return pg_catalog.jsonb_build_object('status','pending_execution','removed',0);
  end if;
  -- Feedback cleanup already locks discovery rows before its deletes. Taking
  -- the same locks first serializes capture with that operation. Table locks
  -- freeze association edits until capture and any detachment both commit.
  lock table whatnext_private.investigation_cases,whatnext_private.case_feedback_refs,whatnext_private.case_source_refs,
    whatnext_private.case_quotation_refs,whatnext_private.case_execution_signal_refs,
    whatnext_private.evolution_records,whatnext_private.evolution_related_cases in share mode;
  insert into whatnext_private.privacy_erasure_reviews(user_id) values(p_user)
    on conflict(user_id) do update set user_id=excluded.user_id returning id into v_review_id;
  loop
    page:=whatnext_private.admin_privacy_case_candidates(p_user,cursor_time,cursor_id);
    exit when pg_catalog.jsonb_array_length(page)=0;
    for item in select value from pg_catalog.jsonb_array_elements(page) loop
      insert into whatnext_private.privacy_erasure_review_items values(v_review_id,'case',(item->>'id')::uuid)
        on conflict do nothing;
      insert into whatnext_private.privacy_erasure_review_items(review_id,item_kind,item_id)
        select v_review_id,'evolution',value::uuid from pg_catalog.jsonb_array_elements_text(item->'evolution_ids')
        on conflict do nothing;
      cursor_time:=(item->>'created_at')::timestamptz; cursor_id:=(item->>'id')::uuid;
    end loop;
    exit when pg_catalog.jsonb_array_length(page)<101;
  end loop;
  -- Decisions must be current for the exact shared record before detachment.
  if exists(select 1 from whatnext_private.privacy_erasure_review_items i
    left join whatnext_private.privacy_review_decisions d using(review_id,item_kind,item_id)
    where i.review_id=v_review_id and (d.review_id is null or d.review_date<current_date
      or d.source_fingerprint is distinct from whatnext_private.privacy_review_fingerprint(i.item_kind,i.item_id))) then
    return pg_catalog.jsonb_build_object('status','pending_review','removed',0);
  end if;
  if exists(select 1 from whatnext_private.retention_holds h join whatnext_private.discoveries d on d.id=h.discovery_id
      where d.user_id=p_user and h.released_at is null) then
    return pg_catalog.jsonb_build_object('status','pending_retention','removed',0);
  end if;
  return whatnext_private.admin_erase_account_batch_before_privacy_review(p_actor,p_user);
end $$;
