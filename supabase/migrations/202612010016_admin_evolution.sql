-- Evolution records refer to investigated evidence; approval is a human owner action.
alter table whatnext_private.evolution_records add column record_version bigint not null default 1;
create function whatnext_private.admin_evolutions() returns jsonb
language sql security definer set search_path = '' as $$
 select coalesce(pg_catalog.jsonb_agg(pg_catalog.to_jsonb(e) order by e.created_at desc,e.id desc),'[]'::jsonb)
 from (select * from whatnext_private.evolution_records order by created_at desc,id desc limit 100) e
$$;
create function whatnext_private.admin_create_evolution(p_actor uuid,p_case uuid,p_type text,p_finding text,
 p_component text,p_baseline text,p_candidate text,p_criteria text,p_outcome text,p_rollback text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare result uuid;
begin
 if p_case is null or not exists(select 1 from whatnext_private.investigation_cases where id=p_case)
 or p_type is null or length(pg_catalog.btrim(p_type)) not between 1 and 100
 or p_finding is null or length(pg_catalog.btrim(p_finding)) not between 1 and 1000
 or length(coalesce(p_component,''))>200 or length(coalesce(p_baseline,''))>100 or length(coalesce(p_candidate,''))>100
 or length(coalesce(p_criteria,''))>1000 or length(coalesce(p_outcome,''))>1000 or length(coalesce(p_rollback,''))>200 then return null; end if;
 insert into whatnext_private.evolution_records(case_id,record_type,generalized_finding,affected_component,baseline_version,candidate_version,evaluation_criteria,experiment_outcome,rollback_reference)
 values(p_case,p_type,p_finding,p_component,p_baseline,p_candidate,p_criteria,p_outcome,p_rollback) returning id into result;
 insert into whatnext_private.admin_audit(actor_id,action,details) values(p_actor,'evolution_created',pg_catalog.jsonb_build_object('record_id',result,'case_id',p_case));
 return result;
end $$;
create function whatnext_private.admin_decide_evolution(p_actor uuid,p_record uuid,p_version bigint,p_decision text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare e whatnext_private.evolution_records%rowtype;
begin
 if p_decision is null or p_decision not in ('approved','rejected') or p_version is null then return false; end if;
 select * into e from whatnext_private.evolution_records where id=p_record for update;
 if not found or e.record_version<>p_version or e.approval_state<>'draft' then return false; end if;
 if p_decision='approved' and (not exists(select 1 from whatnext_private.investigation_cases where id=e.case_id and human_validated and review_status in ('confirmed','resolved'))
  or nullif(pg_catalog.btrim(e.affected_component),'') is null or nullif(pg_catalog.btrim(e.baseline_version),'') is null
  or nullif(pg_catalog.btrim(e.candidate_version),'') is null or nullif(pg_catalog.btrim(e.evaluation_criteria),'') is null
  or nullif(pg_catalog.btrim(e.experiment_outcome),'') is null or nullif(pg_catalog.btrim(e.rollback_reference),'') is null) then return false; end if;
 update whatnext_private.evolution_records set approval_state=p_decision,record_version=record_version+1 where id=p_record;
 insert into whatnext_private.admin_audit(actor_id,action,details) values(p_actor,'evolution_decided',pg_catalog.jsonb_build_object('record_id',p_record,'decision',p_decision,'previous_version',p_version));
 return true;
end $$;
revoke all on function whatnext_private.admin_evolutions() from public,anon,authenticated;
revoke all on function whatnext_private.admin_create_evolution(uuid,uuid,text,text,text,text,text,text,text,text) from public,anon,authenticated;
revoke all on function whatnext_private.admin_decide_evolution(uuid,uuid,bigint,text) from public,anon,authenticated;
grant execute on function whatnext_private.admin_evolutions() to service_role;
grant execute on function whatnext_private.admin_create_evolution(uuid,uuid,text,text,text,text,text,text,text,text) to service_role;
grant execute on function whatnext_private.admin_decide_evolution(uuid,uuid,bigint,text) to service_role;
