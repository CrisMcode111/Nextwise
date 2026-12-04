-- Preserve the identity of potentially shared material before the legacy
-- erasure function removes its subject links. Review rows contain identifiers
-- only; their presence does not authorize disclosure or alteration of text.
create table whatnext_private.privacy_erasure_reviews (
  id uuid primary key default pg_catalog.gen_random_uuid(),
  user_id uuid not null unique references whatnext_private.beta_users(user_id),
  created_at timestamptz not null default pg_catalog.clock_timestamp()
);
create table whatnext_private.privacy_erasure_review_items (
  review_id uuid not null references whatnext_private.privacy_erasure_reviews(id),
  item_kind text not null check (item_kind in ('case','evolution')),
  item_id uuid not null,
  primary key(review_id,item_kind,item_id)
);
alter table whatnext_private.privacy_erasure_reviews enable row level security;
alter table whatnext_private.privacy_erasure_review_items enable row level security;
revoke all on whatnext_private.privacy_erasure_reviews,whatnext_private.privacy_erasure_review_items
  from public,anon,authenticated,service_role;

alter function whatnext_private.admin_erase_account_batch(uuid,uuid) rename to admin_erase_account_batch_before_privacy_review;
revoke all on function whatnext_private.admin_erase_account_batch_before_privacy_review(uuid,uuid)
  from public,anon,authenticated,service_role;

create function whatnext_private.admin_erase_account_batch(p_actor uuid,p_user uuid) returns jsonb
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
  lock table whatnext_private.case_feedback_refs,whatnext_private.case_source_refs,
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
  -- Fail closed until the request-specific review and its decision enforcement
  -- are available. Never infer that shared free text may be erased or shared.
  if exists(select 1 from whatnext_private.privacy_erasure_review_items where review_id=v_review_id) then
    return pg_catalog.jsonb_build_object('status','pending_review','removed',0);
  end if;
  return whatnext_private.admin_erase_account_batch_before_privacy_review(p_actor,p_user);
end $$;
revoke all on function whatnext_private.admin_erase_account_batch(uuid,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_erase_account_batch(uuid,uuid) to service_role;

-- Retention cannot remove evidence while an erasure review is being prepared.
-- The second statement rechecks the request after discovery locks are held.
create or replace function whatnext_private.admin_expire_feedback(p_actor uuid) returns integer
language plpgsql security definer set search_path = '' as $$
declare discovery_ids uuid[]; event_ids uuid[]; removed integer;
begin
  if p_actor is null then raise exception 'missing actor'; end if;
  select pg_catalog.array_agg(id order by id) into discovery_ids from (
    select d.id from whatnext_private.discoveries d
    where exists (select 1 from whatnext_private.feedback_events f
      where f.discovery_id=d.id and f.created_at < pg_catalog.clock_timestamp()-interval '90 days')
    order by d.id limit 10 for update of d skip locked
  ) locked;
  if discovery_ids is null then return 0; end if;
  select pg_catalog.array_agg(id order by created_at,id) into event_ids from (
    select f.id,f.created_at from whatnext_private.feedback_events f
    join whatnext_private.beta_users u on u.user_id=f.user_id
    where f.discovery_id=any(discovery_ids) and u.erasure_requested_at is null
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
