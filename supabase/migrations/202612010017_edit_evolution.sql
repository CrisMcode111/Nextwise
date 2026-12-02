-- Only draft records may be edited; stale edits and post-decision changes are rejected.
create function whatnext_private.admin_edit_evolution(p_actor uuid,p_record uuid,p_version bigint,p_case uuid,p_type text,p_finding text,
 p_component text,p_baseline text,p_candidate text,p_criteria text,p_outcome text,p_rollback text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare e whatnext_private.evolution_records%rowtype;
begin
 if p_version is null or p_case is null or not exists(select 1 from whatnext_private.investigation_cases where id=p_case)
 or p_type is null or length(pg_catalog.btrim(p_type)) not between 1 and 100
 or p_finding is null or length(pg_catalog.btrim(p_finding)) not between 1 and 1000
 or length(coalesce(p_component,''))>200 or length(coalesce(p_baseline,''))>100 or length(coalesce(p_candidate,''))>100
 or length(coalesce(p_criteria,''))>1000 or length(coalesce(p_outcome,''))>1000 or length(coalesce(p_rollback,''))>200 then return false; end if;
 select * into e from whatnext_private.evolution_records where id=p_record for update;
 if not found or e.record_version<>p_version or e.approval_state<>'draft' then return false; end if;
 update whatnext_private.evolution_records set case_id=p_case,record_type=p_type,generalized_finding=p_finding,
 affected_component=p_component,baseline_version=p_baseline,candidate_version=p_candidate,evaluation_criteria=p_criteria,
 experiment_outcome=p_outcome,rollback_reference=p_rollback,record_version=record_version+1 where id=p_record;
 insert into whatnext_private.admin_audit(actor_id,action,details) values(p_actor,'evolution_edited',
 pg_catalog.jsonb_build_object('record_id',p_record,'previous_version',p_version,'previous_case_id',e.case_id,'case_id',p_case));
 return true;
end $$;
revoke all on function whatnext_private.admin_edit_evolution(uuid,uuid,bigint,uuid,text,text,text,text,text,text,text,text) from public,anon,authenticated;
grant execute on function whatnext_private.admin_edit_evolution(uuid,uuid,bigint,uuid,text,text,text,text,text,text,text,text) to service_role;
