-- Export decisions are separate from erasure decisions and from other exports.
-- Captured identifiers are not permission to disclose shared text.
revoke execute on function whatnext_private.admin_privacy_review_export(uuid,timestamptz,uuid) from service_role;
create table whatnext_private.privacy_export_requests (
  id uuid primary key default pg_catalog.gen_random_uuid(),
  user_id uuid not null references whatnext_private.beta_users(user_id),
  reviewer uuid not null references auth.users(id),
  created_at timestamptz not null default pg_catalog.clock_timestamp()
);
create table whatnext_private.privacy_export_items (
  request_id uuid not null references whatnext_private.privacy_export_requests(id),
  item_kind text not null check (item_kind in ('case','evolution')),
  item_id uuid not null,
  page_id uuid not null default pg_catalog.gen_random_uuid() unique,
  created_at timestamptz not null default pg_catalog.clock_timestamp(),
  primary key(request_id,item_kind,item_id)
);
create table whatnext_private.privacy_export_decisions (
  request_id uuid not null,
  item_kind text not null,
  item_id uuid not null,
  reviewer uuid not null references auth.users(id),
  rationale text not null check (pg_catalog.length(pg_catalog.btrim(rationale)) between 1 and 2000),
  review_date date not null,
  source_fingerprint text not null,
  approved_excerpt text check (approved_excerpt is null or pg_catalog.length(approved_excerpt) between 1 and 4000),
  decided_at timestamptz not null default pg_catalog.clock_timestamp(),
  primary key(request_id,item_kind,item_id),
  foreign key(request_id,item_kind,item_id) references whatnext_private.privacy_export_items(request_id,item_kind,item_id)
);
alter table whatnext_private.privacy_export_requests enable row level security;
alter table whatnext_private.privacy_export_items enable row level security;
alter table whatnext_private.privacy_export_decisions enable row level security;
revoke all on whatnext_private.privacy_export_requests,whatnext_private.privacy_export_items,
  whatnext_private.privacy_export_decisions from public,anon,authenticated,service_role;

create function whatnext_private.admin_start_privacy_export(p_actor uuid,p_user uuid) returns uuid
language plpgsql security definer set search_path = '' as $$
declare v_request uuid; page jsonb; item jsonb; cursor_time timestamptz; cursor_id uuid;
begin
  if p_actor is null or p_user is null or p_actor=p_user then return null; end if;
  perform 1 from whatnext_private.beta_settings where singleton for update;
  perform 1 from whatnext_private.beta_users where user_id=p_user and erasure_requested_at is null for update;
  if not found then return null; end if;
  perform 1 from whatnext_private.discoveries where user_id=p_user order by id for update;
  if exists(select 1 from whatnext_private.discoveries where user_id=p_user
      and state in ('reserved','running','awaiting_clarification')) then return null; end if;
  lock table whatnext_private.investigation_cases,whatnext_private.case_feedback_refs,whatnext_private.case_source_refs,
    whatnext_private.case_quotation_refs,whatnext_private.case_execution_signal_refs,
    whatnext_private.evolution_records,whatnext_private.evolution_related_cases in share mode;
  insert into whatnext_private.privacy_export_requests(user_id,reviewer) values(p_user,p_actor) returning id into v_request;
  loop
    page:=whatnext_private.admin_privacy_case_candidates(p_user,cursor_time,cursor_id);
    exit when pg_catalog.jsonb_array_length(page)=0;
    for item in select value from pg_catalog.jsonb_array_elements(page) loop
      insert into whatnext_private.privacy_export_items(request_id,item_kind,item_id)
        values(v_request,'case',(item->>'id')::uuid) on conflict do nothing;
      insert into whatnext_private.privacy_export_items(request_id,item_kind,item_id)
        select v_request,'evolution',value::uuid from pg_catalog.jsonb_array_elements_text(item->'evolution_ids') on conflict do nothing;
      cursor_time:=(item->>'created_at')::timestamptz; cursor_id:=(item->>'id')::uuid;
    end loop;
    exit when pg_catalog.jsonb_array_length(page)<101;
  end loop;
  insert into whatnext_private.admin_audit(actor_id,action,target_user_id,details)
    values(p_actor,'privacy_export_started',p_user,pg_catalog.jsonb_build_object('request_id',v_request));
  return v_request;
end $$;

create function whatnext_private.admin_privacy_export_text(p_user uuid,p_request uuid,p_kind text,p_item uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare fields jsonb;
begin
  if not exists(select 1 from whatnext_private.privacy_export_requests r
    join whatnext_private.privacy_export_items i on i.request_id=r.id
    where r.id=p_request and r.user_id=p_user and i.item_kind=p_kind and i.item_id=p_item) then return null; end if;
  lock table whatnext_private.investigation_cases,whatnext_private.evolution_records,whatnext_private.evolution_related_cases in share mode;
  if p_kind='case' then
    select pg_catalog.jsonb_build_object('observation',observation,'hypothesis',hypothesis,'resolution',resolution)
      into fields from whatnext_private.investigation_cases where id=p_item;
  elsif p_kind='evolution' then
    select pg_catalog.jsonb_build_object('generalized_finding',generalized_finding,'affected_component',affected_component,
      'baseline_version',baseline_version,'candidate_version',candidate_version,'evaluation_criteria',evaluation_criteria,
      'experiment_outcome',experiment_outcome,'rollback_reference',rollback_reference)
      into fields from whatnext_private.evolution_records where id=p_item;
  end if;
  if fields is null then return null; end if;
  return pg_catalog.jsonb_build_object('fields',fields,'fingerprint',whatnext_private.privacy_review_fingerprint(p_kind,p_item));
end $$;

create function whatnext_private.admin_privacy_export_page(p_user uuid,p_request uuid,p_time timestamptz,p_id uuid,p_disclose boolean) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb; candidate_page jsonb; candidate jsonb; related_id text; cursor_time timestamptz; cursor_id uuid;
begin
  if p_user is null or p_request is null or p_disclose is null or (p_time is null)<>(p_id is null)
    or not exists(select 1 from whatnext_private.privacy_export_requests where id=p_request and user_id=p_user) then return null; end if;
  if p_disclose then
    -- Check the entire request, not merely the requested page. A changed or
    -- undecided item blocks disclosure until a reviewer records a decision.
    perform 1 from whatnext_private.beta_users where user_id=p_user and erasure_requested_at is null for share;
    if not found or exists(select 1 from whatnext_private.discoveries where user_id=p_user
      and state in ('reserved','running','awaiting_clarification')) then return null; end if;
    lock table whatnext_private.investigation_cases,whatnext_private.case_feedback_refs,whatnext_private.case_source_refs,
      whatnext_private.case_quotation_refs,whatnext_private.case_execution_signal_refs,
      whatnext_private.evolution_records,whatnext_private.evolution_related_cases in share mode;
    perform 1 from whatnext_private.privacy_export_requests where id=p_request for update;
    -- New subject links created since capture require a new inventory. Never
    -- silently present the earlier inventory as covering the current records.
    loop
      candidate_page:=whatnext_private.admin_privacy_case_candidates(p_user,cursor_time,cursor_id);
      exit when pg_catalog.jsonb_array_length(candidate_page)=0;
      for candidate in select value from pg_catalog.jsonb_array_elements(candidate_page) loop
        if not exists(select 1 from whatnext_private.privacy_export_items
          where request_id=p_request and item_kind='case' and item_id=(candidate->>'id')::uuid) then return null; end if;
        for related_id in select value from pg_catalog.jsonb_array_elements_text(candidate->'evolution_ids') loop
          if not exists(select 1 from whatnext_private.privacy_export_items
            where request_id=p_request and item_kind='evolution' and item_id=related_id::uuid) then return null; end if;
        end loop;
        cursor_time:=(candidate->>'created_at')::timestamptz; cursor_id:=(candidate->>'id')::uuid;
      end loop;
      exit when pg_catalog.jsonb_array_length(candidate_page)<101;
    end loop;
    if exists(select 1 from whatnext_private.privacy_export_items i
      left join whatnext_private.privacy_export_decisions d using(request_id,item_kind,item_id)
      where i.request_id=p_request and (d.request_id is null or d.review_date<current_date
        or d.source_fingerprint is distinct from whatnext_private.privacy_review_fingerprint(i.item_kind,i.item_id))) then
      return null;
    end if;
  end if;
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',i.page_id,'item_id',i.item_id,
    'created_at',i.created_at,'kind',i.item_kind,
    'status',case when d.request_id is null or d.review_date<current_date
      or d.source_fingerprint is distinct from whatnext_private.privacy_review_fingerprint(i.item_kind,i.item_id)
      then 'pending_review' when d.approved_excerpt is null then 'justified_omission' else 'reviewed_disclosure' end,
    'fingerprint',case when not p_disclose then whatnext_private.privacy_review_fingerprint(i.item_kind,i.item_id) end,
    'excerpt',case when p_disclose and d.review_date>=current_date
      and d.source_fingerprint=whatnext_private.privacy_review_fingerprint(i.item_kind,i.item_id) then d.approved_excerpt end)
    order by i.created_at,i.page_id),'[]'::jsonb) into result
  from (select * from whatnext_private.privacy_export_items where request_id=p_request
    and (p_time is null or (created_at,page_id)>(p_time,p_id)) order by created_at,page_id limit 101) i
  left join whatnext_private.privacy_export_decisions d using(request_id,item_kind,item_id);
  return result;
end $$;

create function whatnext_private.admin_privacy_export_decide(p_actor uuid,p_user uuid,p_request uuid,p_kind text,p_item uuid,
  p_rationale text,p_review_date date,p_expected text,p_excerpt text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare fingerprint text;
begin
  if p_actor is null or p_user is null or p_actor=p_user or p_request is null or p_kind not in ('case','evolution')
    or p_item is null or p_rationale is null or pg_catalog.length(pg_catalog.btrim(p_rationale)) not between 1 and 2000
    or p_review_date is null or p_review_date<current_date
    or (p_excerpt is not null and pg_catalog.length(p_excerpt) not between 1 and 4000) then return false; end if;
  lock table whatnext_private.investigation_cases,whatnext_private.evolution_records,whatnext_private.evolution_related_cases in share mode;
  perform 1 from whatnext_private.privacy_export_requests r join whatnext_private.privacy_export_items i on i.request_id=r.id
    where r.id=p_request and r.user_id=p_user and i.item_kind=p_kind and i.item_id=p_item for update of r;
  if not found then return false; end if;
  fingerprint:=whatnext_private.privacy_review_fingerprint(p_kind,p_item);
  if fingerprint is null or fingerprint is distinct from p_expected then return false; end if;
  insert into whatnext_private.privacy_export_decisions(request_id,item_kind,item_id,reviewer,rationale,review_date,source_fingerprint,approved_excerpt)
    values(p_request,p_kind,p_item,p_actor,p_rationale,p_review_date,fingerprint,p_excerpt)
    on conflict(request_id,item_kind,item_id) do update set reviewer=excluded.reviewer,rationale=excluded.rationale,
      review_date=excluded.review_date,source_fingerprint=excluded.source_fingerprint,approved_excerpt=excluded.approved_excerpt,
      decided_at=pg_catalog.clock_timestamp();
  insert into whatnext_private.admin_audit(actor_id,action,target_user_id,details)
    values(p_actor,'privacy_export_decided',p_user,pg_catalog.jsonb_build_object('request_id',p_request));
  return true;
end $$;

revoke all on function whatnext_private.admin_start_privacy_export(uuid,uuid),
  whatnext_private.admin_privacy_export_text(uuid,uuid,text,uuid),
  whatnext_private.admin_privacy_export_page(uuid,uuid,timestamptz,uuid,boolean),
  whatnext_private.admin_privacy_export_decide(uuid,uuid,uuid,text,uuid,text,date,text,text) from public,anon,authenticated;
grant execute on function whatnext_private.admin_start_privacy_export(uuid,uuid),
  whatnext_private.admin_privacy_export_text(uuid,uuid,text,uuid),
  whatnext_private.admin_privacy_export_page(uuid,uuid,timestamptz,uuid,boolean),
  whatnext_private.admin_privacy_export_decide(uuid,uuid,uuid,text,uuid,text,date,text,text) to service_role;
