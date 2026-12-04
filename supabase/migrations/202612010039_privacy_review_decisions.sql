-- Decisions are request-specific. An approved excerpt is supplied by the
-- reviewer; the application never derives one from shared free text.
alter table whatnext_private.privacy_erasure_review_items
  add column created_at timestamptz not null default pg_catalog.clock_timestamp(),
  add column page_id uuid not null default pg_catalog.gen_random_uuid() unique;
create table whatnext_private.privacy_review_decisions (
  review_id uuid not null,
  item_kind text not null,
  item_id uuid not null,
  disposition text not null check (disposition in ('retain')),
  rationale text not null check (pg_catalog.length(pg_catalog.btrim(rationale)) between 1 and 2000),
  review_date date not null,
  reviewer uuid not null references auth.users(id),
  decided_at timestamptz not null default pg_catalog.clock_timestamp(),
  source_fingerprint text not null,
  approved_excerpt text check (approved_excerpt is null or pg_catalog.length(approved_excerpt) between 1 and 4000),
  primary key(review_id,item_kind,item_id),
  foreign key(review_id,item_kind,item_id) references whatnext_private.privacy_erasure_review_items(review_id,item_kind,item_id)
);
alter table whatnext_private.privacy_review_decisions enable row level security;
revoke all on whatnext_private.privacy_review_decisions from public,anon,authenticated,service_role;

create function whatnext_private.privacy_review_fingerprint(p_kind text,p_id uuid) returns text
language plpgsql stable security definer set search_path = '' as $$
declare payload jsonb;
begin
  if p_kind='case' then
    select pg_catalog.to_jsonb(c) into payload from whatnext_private.investigation_cases c where c.id=p_id;
  elsif p_kind='evolution' then
    select pg_catalog.to_jsonb(e)||pg_catalog.jsonb_build_object('related_case_ids',
      coalesce((select pg_catalog.jsonb_agg(r.case_id order by r.case_id)
        from whatnext_private.evolution_related_cases r where r.evolution_id=e.id),'[]'::jsonb))
      into payload from whatnext_private.evolution_records e where e.id=p_id;
  end if;
  if payload is null then return null; end if;
  return pg_catalog.encode(pg_catalog.sha256(pg_catalog.convert_to(payload::text,'UTF8')),'hex');
end $$;
revoke all on function whatnext_private.privacy_review_fingerprint(text,uuid) from public,anon,authenticated,service_role;

create function whatnext_private.admin_privacy_review_decide(p_actor uuid,p_user uuid,p_kind text,p_item uuid,
  p_rationale text,p_review_date date,p_expected text,p_excerpt text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare v_review uuid; fingerprint text;
begin
  if p_actor is null or p_user is null or p_actor=p_user or p_kind not in ('case','evolution')
    or p_item is null or p_rationale is null or pg_catalog.length(pg_catalog.btrim(p_rationale)) not between 1 and 2000
    or p_review_date is null or p_review_date<current_date
    or (p_excerpt is not null and pg_catalog.length(p_excerpt) not between 1 and 4000) then return false; end if;
  select r.id into v_review from whatnext_private.privacy_erasure_reviews r
    join whatnext_private.privacy_erasure_review_items i on i.review_id=r.id
    where r.user_id=p_user and i.item_kind=p_kind and i.item_id=p_item for update of r;
  if not found then return false; end if;
  fingerprint:=whatnext_private.privacy_review_fingerprint(p_kind,p_item);
  if fingerprint is null or fingerprint is distinct from p_expected then return false; end if;
  insert into whatnext_private.privacy_review_decisions(review_id,item_kind,item_id,disposition,rationale,review_date,reviewer,source_fingerprint,approved_excerpt)
    values(v_review,p_kind,p_item,'retain',p_rationale,p_review_date,p_actor,fingerprint,p_excerpt)
    on conflict(review_id,item_kind,item_id) do update set rationale=excluded.rationale,review_date=excluded.review_date,
      reviewer=excluded.reviewer,decided_at=pg_catalog.clock_timestamp(),source_fingerprint=excluded.source_fingerprint,
      approved_excerpt=excluded.approved_excerpt;
  insert into whatnext_private.admin_audit(actor_id,action,target_user_id,details)
    values(p_actor,'privacy_review_retention_decided',p_user,pg_catalog.jsonb_build_object('decision','retain'));
  return true;
end $$;
revoke all on function whatnext_private.admin_privacy_review_decide(uuid,uuid,text,uuid,text,date,text,text) from public,anon,authenticated;
grant execute on function whatnext_private.admin_privacy_review_decide(uuid,uuid,text,uuid,text,date,text,text) to service_role;

create function whatnext_private.admin_privacy_review_page(p_user uuid,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
  if p_user is null or (p_time is null)<>(p_id is null) then return null; end if;
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',i.page_id,'item_id',i.item_id,'created_at',i.created_at,
    'kind',i.item_kind,'status',case when d.review_id is null or d.review_date<current_date
      or d.source_fingerprint is distinct from whatnext_private.privacy_review_fingerprint(i.item_kind,i.item_id)
      then 'pending' else 'retained' end,
    'fingerprint',whatnext_private.privacy_review_fingerprint(i.item_kind,i.item_id),
    'review_date',d.review_date,'reviewer',d.reviewer,'rationale',d.rationale,
    'disclosure',case when d.approved_excerpt is null then 'omitted' else 'approved' end)
    order by i.created_at,i.page_id),'[]'::jsonb) into result
  from (select i.* from whatnext_private.privacy_erasure_review_items i
    join whatnext_private.privacy_erasure_reviews r on r.id=i.review_id
    where r.user_id=p_user and (p_time is null or (i.created_at,i.page_id)>(p_time,p_id))
    order by i.created_at,i.page_id limit 101) i
  left join whatnext_private.privacy_review_decisions d using(review_id,item_kind,item_id);
  return result;
end $$;
revoke all on function whatnext_private.admin_privacy_review_page(uuid,timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_privacy_review_page(uuid,timestamptz,uuid) to service_role;

create function whatnext_private.admin_privacy_review_export(p_user uuid,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
  if p_user is null or (p_time is null)<>(p_id is null) then return null; end if;
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',i.page_id,'item_id',i.item_id,'created_at',i.created_at,
    'kind',i.item_kind,'status',case when d.review_id is null or d.review_date<current_date
      or d.source_fingerprint is distinct from whatnext_private.privacy_review_fingerprint(i.item_kind,i.item_id)
      then 'pending_review' when d.approved_excerpt is null then 'justified_omission' else 'reviewed_disclosure' end,
    'excerpt',case when d.review_date>=current_date and d.source_fingerprint=whatnext_private.privacy_review_fingerprint(i.item_kind,i.item_id)
      then d.approved_excerpt else null end) order by i.created_at,i.page_id),'[]'::jsonb) into result
  from (select i.* from whatnext_private.privacy_erasure_review_items i
    join whatnext_private.privacy_erasure_reviews r on r.id=i.review_id
    where r.user_id=p_user and (p_time is null or (i.created_at,i.page_id)>(p_time,p_id))
    order by i.created_at,i.page_id limit 101) i
  left join whatnext_private.privacy_review_decisions d using(review_id,item_kind,item_id);
  return result;
end $$;
revoke all on function whatnext_private.admin_privacy_review_export(uuid,timestamptz,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_privacy_review_export(uuid,timestamptz,uuid) to service_role;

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
  return whatnext_private.admin_erase_account_batch_before_privacy_review(p_actor,p_user);
end $$;
