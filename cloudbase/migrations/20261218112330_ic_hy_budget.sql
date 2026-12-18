-- One transaction per admission. No issue, query, visitor address or model output stored.
create schema if not exists ic_agent;
revoke all on schema ic_agent from public, anon, authenticated;
create table ic_agent.jobs (
  task uuid primary key, booked timestamptz not null default now(),
  visitor text not null, net text not null, state text not null default 'reserved',
  input_tokens int, output_tokens int
);
revoke all on ic_agent.jobs from public, anon, authenticated;
create function public.ic_hy4_budget(job uuid, visitor_hash text, net_hash text,
    result text, number_in int, number_out int) returns boolean
language plpgsql security definer set search_path = pg_catalog as $$
declare
  today timestamptz := date_trunc('day',now() at time zone 'Asia/Shanghai') at time zone 'Asia/Shanghai';
begin
  if result in ('ok','fallback') then
    update ic_agent.jobs set state=result,input_tokens=number_in,output_tokens=number_out
      where task=job and state='reserved' and visitor=visitor_hash and net=net_hash;
    return found;
  end if;
  if result is distinct from 'reserve' or visitor_hash !~ '^[a-f0-9]{64}$'
    or net_hash !~ '^[a-f0-9]{64}$' then return false; end if;
  perform pg_advisory_xact_lock(89461532);
  if (select count(*)>=30
     or count(*) filter (where booked>=today)>=10
     or count(*) filter (where booked>=today and (visitor=visitor_hash or net=net_hash))>=5
     or count(*) filter (where booked>now()-interval '15 seconds' and (visitor=visitor_hash or net=net_hash))>0
     or count(*) filter (where state='reserved' and booked>now()-interval '120 seconds')>=2
     from ic_agent.jobs) then return false; end if;
  insert into ic_agent.jobs(task,visitor,net) values(job,visitor_hash,net_hash);
  return true;
end $$;
revoke all on function public.ic_hy4_budget(uuid,text,text,text,int,int) from public,anon,authenticated;
grant execute on function public.ic_hy4_budget(uuid,text,text,text,int,int) to service_role;
