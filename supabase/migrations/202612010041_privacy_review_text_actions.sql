-- A reviewer acts on one exact, unambiguous fragment. The fragment and prior
-- text are deliberately not copied to the action ledger or administrator audit.
create table whatnext_private.privacy_review_text_actions (
  id uuid primary key default pg_catalog.gen_random_uuid(),
  review_id uuid not null,
  item_kind text not null,
  item_id uuid not null,
  action text not null check(action in ('redact','erase')),
  field_name text not null,
  rationale text not null check(pg_catalog.length(pg_catalog.btrim(rationale)) between 1 and 2000),
  reviewer uuid not null references auth.users(id),
  before_fingerprint text not null,
  after_fingerprint text not null,
  created_at timestamptz not null default pg_catalog.clock_timestamp(),
  foreign key(review_id,item_kind,item_id) references whatnext_private.privacy_erasure_review_items(review_id,item_kind,item_id)
);
alter table whatnext_private.privacy_review_text_actions enable row level security;
revoke all on whatnext_private.privacy_review_text_actions from public,anon,authenticated,service_role;

create function whatnext_private.admin_privacy_review_text(p_user uuid,p_kind text,p_item uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
  if p_user is null or p_kind is null or p_item is null or not exists(
    select 1 from whatnext_private.privacy_erasure_reviews r
    join whatnext_private.privacy_erasure_review_items i on i.review_id=r.id
    where r.user_id=p_user and i.item_kind=p_kind and i.item_id=p_item) then return null; end if;
  -- The displayed fields and fingerprint must describe the same version,
  -- including related-case associations used by the fingerprint.
  lock table whatnext_private.investigation_cases,whatnext_private.evolution_records,
    whatnext_private.evolution_related_cases in share mode;
  if p_kind='case' then
    select pg_catalog.jsonb_build_object('observation',observation,'hypothesis',hypothesis,'resolution',resolution)
      into result from whatnext_private.investigation_cases where id=p_item;
  elsif p_kind='evolution' then
    select pg_catalog.jsonb_build_object('generalized_finding',generalized_finding,'affected_component',affected_component,
      'baseline_version',baseline_version,'candidate_version',candidate_version,'evaluation_criteria',evaluation_criteria,
      'experiment_outcome',experiment_outcome,'rollback_reference',rollback_reference)
      into result from whatnext_private.evolution_records where id=p_item;
  else return null; end if;
  if result is null then return null; end if;
  return pg_catalog.jsonb_build_object('fields',result,'fingerprint',whatnext_private.privacy_review_fingerprint(p_kind,p_item),
    'actions',(select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('action',a.action,'field',a.field_name,
      'rationale',a.rationale,'reviewer',a.reviewer,'created_at',a.created_at) order by a.created_at desc,a.id desc),'[]'::jsonb)
      from (select a.* from whatnext_private.privacy_review_text_actions a
        join whatnext_private.privacy_erasure_reviews r on r.id=a.review_id
        where r.user_id=p_user and a.item_kind=p_kind and a.item_id=p_item
        order by a.created_at desc,a.id desc limit 100) a));
end $$;
revoke all on function whatnext_private.admin_privacy_review_text(uuid,text,uuid) from public,anon,authenticated;
grant execute on function whatnext_private.admin_privacy_review_text(uuid,text,uuid) to service_role;

create function whatnext_private.admin_privacy_apply_text(p_actor uuid,p_user uuid,p_kind text,p_item uuid,
  p_action text,p_field text,p_fragment text,p_rationale text,p_expected text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare v_review uuid; before_hash text; after_hash text; original text; revised text; pos integer; table_name text;
begin
  if p_actor is null or p_user is null or p_actor=p_user or p_item is null or p_action is null
    or p_action not in ('redact','erase') or p_fragment is null or pg_catalog.length(p_fragment) not between 1 and 500
    or p_rationale is null or pg_catalog.length(pg_catalog.btrim(p_rationale)) not between 1 and 2000
    or pg_catalog.strpos(p_rationale,p_fragment)>0
    or p_expected is null or pg_catalog.length(p_expected)<>64 then return false; end if;
  if p_kind='case' and p_field in ('observation','hypothesis','resolution') then
    table_name:='investigation_cases';
  elsif p_kind='evolution' and p_field in ('generalized_finding','affected_component','baseline_version',
    'candidate_version','evaluation_criteria','experiment_outcome','rollback_reference') then
    table_name:='evolution_records';
  else return false; end if;
  -- Match the erasure path's table order before taking the request row lock.
  lock table whatnext_private.investigation_cases,whatnext_private.evolution_records,
    whatnext_private.evolution_related_cases in share row exclusive mode;
  select r.id into v_review from whatnext_private.privacy_erasure_reviews r
    join whatnext_private.privacy_erasure_review_items i on i.review_id=r.id
    join whatnext_private.beta_users u on u.user_id=r.user_id
    where r.user_id=p_user and u.erasure_completed_at is null and i.item_kind=p_kind and i.item_id=p_item for update of r;
  if not found then return false; end if;
  execute pg_catalog.format('select %I from whatnext_private.%I where id=$1 for update',p_field,table_name)
    into original using p_item;
  if not found or original is null then return false; end if;
  before_hash:=whatnext_private.privacy_review_fingerprint(p_kind,p_item);
  if before_hash is distinct from p_expected then return false; end if;
  pos:=pg_catalog.strpos(original,p_fragment);
  if pos=0 or pg_catalog.strpos(pg_catalog.substr(original,pos+1),p_fragment)>0 then return false; end if;
  revised:=pg_catalog.substr(original,1,pos-1)||case when p_action='redact' then '[REDACTED]' else '' end||
    pg_catalog.substr(original,pos+pg_catalog.length(p_fragment));
  if revised=original then return false; end if;
  if p_kind='case' then
    execute pg_catalog.format('update whatnext_private.investigation_cases set %I=$1,review_version=review_version+1 where id=$2',p_field)
      using revised,p_item;
  else
    execute pg_catalog.format('update whatnext_private.evolution_records set %I=$1,record_version=record_version+1 where id=$2',p_field)
      using revised,p_item;
  end if;
  after_hash:=whatnext_private.privacy_review_fingerprint(p_kind,p_item);
  insert into whatnext_private.privacy_review_text_actions(review_id,item_kind,item_id,action,field_name,rationale,reviewer,before_fingerprint,after_fingerprint)
    values(v_review,p_kind,p_item,p_action,p_field,p_rationale,p_actor,before_hash,after_hash);
  -- Even if all requested fragments were changed, an explicit final decision
  -- is required. Other requests' decisions also become stale by fingerprint.
  delete from whatnext_private.privacy_review_decisions where review_id=v_review and item_kind=p_kind and item_id=p_item;
  insert into whatnext_private.admin_audit(actor_id,action,target_user_id,details)
    values(p_actor,'privacy_review_text_changed',p_user,pg_catalog.jsonb_build_object('decision',p_action,
      case when p_kind='case' then 'case_id' else 'record_id' end,p_item));
  return true;
end $$;
revoke all on function whatnext_private.admin_privacy_apply_text(uuid,uuid,text,uuid,text,text,text,text,text) from public,anon,authenticated;
grant execute on function whatnext_private.admin_privacy_apply_text(uuid,uuid,text,uuid,text,text,text,text,text) to service_role;

alter table whatnext_private.privacy_review_decisions drop constraint privacy_review_decisions_disposition_check;
alter table whatnext_private.privacy_review_decisions add constraint privacy_review_decisions_disposition_check
  check(disposition in ('retain','redact','erase'));
alter function whatnext_private.admin_privacy_review_decide(uuid,uuid,text,uuid,text,date,text,text)
  rename to admin_privacy_review_decide_before_text_actions;
revoke all on function whatnext_private.admin_privacy_review_decide_before_text_actions(uuid,uuid,text,uuid,text,date,text,text)
  from public,anon,authenticated,service_role;
create function whatnext_private.admin_privacy_review_decide(p_actor uuid,p_user uuid,p_kind text,p_item uuid,
  p_rationale text,p_review_date date,p_expected text,p_excerpt text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare reviewed_outcome text;
begin
  if not whatnext_private.admin_privacy_review_decide_before_text_actions(p_actor,p_user,p_kind,p_item,
    p_rationale,p_review_date,p_expected,p_excerpt) then return false; end if;
  update whatnext_private.privacy_review_decisions d set disposition=coalesce((
    select a.action from whatnext_private.privacy_review_text_actions a
    where a.review_id=d.review_id and a.item_kind=d.item_kind and a.item_id=d.item_id
      and a.after_fingerprint=d.source_fingerprint order by a.created_at desc,a.id desc limit 1),'retain')
    from whatnext_private.privacy_erasure_reviews r where r.id=d.review_id and r.user_id=p_user
      and d.item_kind=p_kind and d.item_id=p_item;
  select d.disposition into reviewed_outcome from whatnext_private.privacy_review_decisions d
    join whatnext_private.privacy_erasure_reviews r on r.id=d.review_id
    where r.user_id=p_user and d.item_kind=p_kind and d.item_id=p_item;
  if reviewed_outcome in ('redact','erase') then
    insert into whatnext_private.admin_audit(actor_id,action,target_user_id,details)
      values(p_actor,'privacy_review_text_finalized',p_user,pg_catalog.jsonb_build_object('decision',reviewed_outcome,
        case when p_kind='case' then 'case_id' else 'record_id' end,p_item));
  end if;
  return true;
end $$;
revoke all on function whatnext_private.admin_privacy_review_decide(uuid,uuid,text,uuid,text,date,text,text) from public,anon,authenticated;
grant execute on function whatnext_private.admin_privacy_review_decide(uuid,uuid,text,uuid,text,date,text,text) to service_role;

create or replace function whatnext_private.admin_privacy_review_page(p_user uuid,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
  if p_user is null or (p_time is null)<>(p_id is null) then return null; end if;
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',i.page_id,'item_id',i.item_id,'created_at',i.created_at,
    'kind',i.item_kind,'status',case when d.review_id is null or d.review_date<current_date
      or d.source_fingerprint is distinct from whatnext_private.privacy_review_fingerprint(i.item_kind,i.item_id)
      then 'pending' else case d.disposition when 'redact' then 'redacted' when 'erase' then 'erased' else 'retained' end end,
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

create or replace function whatnext_private.admin_privacy_review_export(p_user uuid,p_time timestamptz,p_id uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare result jsonb;
begin
  if p_user is null or (p_time is null)<>(p_id is null) then return null; end if;
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',i.page_id,'item_id',i.item_id,'created_at',i.created_at,
    'kind',i.item_kind,'status',case when d.review_id is null or d.review_date<current_date
      or d.source_fingerprint is distinct from whatnext_private.privacy_review_fingerprint(i.item_kind,i.item_id)
      then 'pending_review' when d.approved_excerpt is not null then 'reviewed_disclosure' when d.disposition='redact' then 'reviewed_redaction' when d.disposition='erase' then 'reviewed_erasure' else 'justified_omission' end,
    'excerpt',case when d.review_date>=current_date and d.source_fingerprint=whatnext_private.privacy_review_fingerprint(i.item_kind,i.item_id)
      then d.approved_excerpt else null end) order by i.created_at,i.page_id),'[]'::jsonb) into result
  from (select i.* from whatnext_private.privacy_erasure_review_items i
    join whatnext_private.privacy_erasure_reviews r on r.id=i.review_id
    where r.user_id=p_user and (p_time is null or (i.created_at,i.page_id)>(p_time,p_id))
    order by i.created_at,i.page_id limit 101) i
  left join whatnext_private.privacy_review_decisions d using(review_id,item_kind,item_id);
  return result;
end $$;
