-- Case reviews record human decisions, never automatic findings.
alter table whatnext_private.investigation_cases add column review_version bigint not null default 1;
alter table whatnext_private.investigation_cases add column reviewed_at timestamptz;
create function whatnext_private.admin_cases() returns jsonb
language sql security definer set search_path = '' as $$
 select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object('id',c.id,'investigator',c.investigator,
 'trigger',c.trigger_code,'engine_version',c.engine_version,'observation',c.observation,'hypothesis',c.hypothesis,
 'resolution',c.resolution,'status',c.review_status,'human_validated',c.human_validated,'version',c.review_version,
 'created_at',c.created_at,'feedback_count',(select count(*) from whatnext_private.case_feedback_refs r where r.case_id=c.id))
 order by c.created_at desc,c.id desc),'[]'::jsonb)
 from (select * from whatnext_private.investigation_cases order by created_at desc,id desc limit 100) c
$$;
create function whatnext_private.admin_review_case(p_actor uuid,p_case uuid,p_version bigint,p_status text,
 p_hypothesis text,p_resolution text,p_validated boolean) returns boolean
language plpgsql security definer set search_path = '' as $$
declare c whatnext_private.investigation_cases%rowtype;
begin
 if p_status is null or p_status not in ('open','under_review','confirmed','rejected','inconclusive','resolved') or p_validated is null
  or p_version is null or length(coalesce(p_hypothesis,''))>1000 or length(coalesce(p_resolution,''))>1000
  or (p_status in ('confirmed','resolved') and (not p_validated or nullif(pg_catalog.btrim(p_resolution),'') is null)) then return false; end if;
 select * into c from whatnext_private.investigation_cases where id=p_case for update;
 if not found or c.review_version<>p_version then return false; end if;
 update whatnext_private.investigation_cases set review_status=p_status,hypothesis=nullif(pg_catalog.btrim(p_hypothesis),''),
 resolution=nullif(pg_catalog.btrim(p_resolution),''),human_validated=p_validated,review_version=review_version+1,
 reviewed_at=pg_catalog.clock_timestamp() where id=p_case;
 insert into whatnext_private.admin_audit(actor_id,action,details) values(p_actor,'case_reviewed',
 pg_catalog.jsonb_build_object('case_id',p_case,'previous_status',c.review_status,'new_status',p_status,'previous_version',p_version));
 return true;
end $$;
revoke all on function whatnext_private.admin_cases() from public,anon,authenticated;
revoke all on function whatnext_private.admin_review_case(uuid,uuid,bigint,text,text,text,boolean) from public,anon,authenticated;
grant execute on function whatnext_private.admin_cases() to service_role;
grant execute on function whatnext_private.admin_review_case(uuid,uuid,bigint,text,text,text,boolean) to service_role;
