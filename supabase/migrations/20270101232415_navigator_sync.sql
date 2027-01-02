create schema if not exists navigator_private;
create extension if not exists pgcrypto with schema extensions;
revoke all on schema navigator_private from public, anon, authenticated;
create table if not exists navigator_private.keys (singleton boolean primary key check(singleton), secret bytea not null);
insert into navigator_private.keys values(true, extensions.gen_random_bytes(32)) on conflict do nothing;
create table if not exists navigator_private.nonces(id text primary key, created_at timestamptz not null default now());
create table if not exists navigator_private.pairs(hash bytea primary key, steam_id text not null, expires_at timestamptz not null);
create table if not exists navigator_private.devices(hash bytea primary key, steam_id text not null, expires_at timestamptz not null);
create table if not exists navigator_private.profiles(
 steam_id text not null, id uuid not null, version integer not null check(version>0),
 document jsonb not null, updated_at timestamptz not null default now(), primary key(steam_id,id)
);
alter table navigator_private.keys enable row level security;
alter table navigator_private.nonces enable row level security;
alter table navigator_private.pairs enable row level security;
alter table navigator_private.devices enable row level security;
alter table navigator_private.profiles enable row level security;
revoke all on all tables in schema navigator_private from public, anon, authenticated;
create or replace function navigator_private.sync(request_text text, request_sig text)
 returns jsonb language plpgsql security definer set search_path = '' as $$
declare
 r jsonb; sid text; act text; code text; token text; pid uuid; v integer; d jsonb;
 response jsonb; expires timestamptz; oldrow navigator_private.profiles%rowtype;
begin
 if request_text is null or octet_length(request_text)>1048576 or request_sig is null
    or request_sig !~ '^[0-9a-f]{64}$' or
    extensions.digest(convert_to(request_sig,'UTF8'),'sha256') is distinct from
    extensions.digest(convert_to(encode(extensions.hmac(convert_to(request_text,'UTF8'),
      (select secret from navigator_private.keys where singleton),'sha256'),'hex'),'UTF8'),'sha256') then
   return jsonb_build_object('status',403,'body',jsonb_build_object('error','forbidden'));
 end if;
 r:=request_text::jsonb; act:=r->>'action';
 if jsonb_typeof(r)<>'object' or coalesce(r->>'nonce','') !~ '^[0-9a-f]{32}$'
    or coalesce(r->>'ts','') !~ '^\d{13}$'
    or abs(extract(epoch from clock_timestamp())*1000-(r->>'ts')::numeric)>60000 then
   return jsonb_build_object('status',403,'body',jsonb_build_object('error','expired'));
 end if;
 delete from navigator_private.nonces where created_at < now()-interval '2 minutes';
 insert into navigator_private.nonces(id) values(r->>'nonce') on conflict do nothing;
 if not found then return jsonb_build_object('status',403,'body',jsonb_build_object('error','replay')); end if;
 if act='pair_exchange' then
   code:=r->>'code';
   if coalesce(code,'') !~ '^[0-9a-f]{32}$' then return jsonb_build_object('status',400,'body',jsonb_build_object('error','invalid-code')); end if;
   select steam_id into sid from navigator_private.pairs where hash=extensions.digest(code,'sha256') and expires_at>now();
   if sid is not null then
     perform pg_advisory_xact_lock(hashtextextended(sid,0));
     delete from navigator_private.pairs where hash=extensions.digest(code,'sha256') and steam_id=sid and expires_at>now() returning steam_id into sid;
   end if;
   if sid is null then return jsonb_build_object('status',401,'body',jsonb_build_object('error','invalid-code')); end if;
   token:=encode(extensions.gen_random_bytes(32),'hex');
   insert into navigator_private.devices values(extensions.digest(token,'sha256'),sid,now()+interval '30 days');
   return jsonb_build_object('status',200,'body',jsonb_build_object('deviceToken',token));
 end if;
 if r ? 'deviceToken' then
   token:=r->>'deviceToken';
   if coalesce(token,'') ~ '^[0-9a-f]{64}$' then
     select steam_id into sid from navigator_private.devices where hash=extensions.digest(token,'sha256') and expires_at>now();
   end if;
 else
   sid:=r->>'steamId';
 end if;
 if coalesce(sid,'') !~ '^7656119\d{10}$' then return jsonb_build_object('status',401,'body',jsonb_build_object('error','unauthorized')); end if;
 perform pg_advisory_xact_lock(hashtextextended(sid,0));
 if token is not null and not exists(select 1 from navigator_private.devices where hash=extensions.digest(token,'sha256') and steam_id=sid and expires_at>now()) then return jsonb_build_object('status',401,'body',jsonb_build_object('error','unauthorized')); end if;
 if act='pair_create' and token is null then
   delete from navigator_private.pairs where steam_id=sid or expires_at<=now();
   code:=encode(extensions.gen_random_bytes(16),'hex'); expires:=now()+interval '10 minutes';
   insert into navigator_private.pairs values(extensions.digest(code,'sha256'),sid,expires);
   response:=jsonb_build_object('code',code,'expiresAt',expires);
 elsif act='revoke_devices' and token is null then
   delete from navigator_private.devices where steam_id=sid;
   delete from navigator_private.pairs where steam_id=sid;
   response:='{}';
 elsif act='device_revoke' and token is not null then
   delete from navigator_private.devices where hash=extensions.digest(token,'sha256') and steam_id=sid;
   response:='{}';
 elsif act='list' then
   select jsonb_build_object('profiles',coalesce(jsonb_agg(jsonb_build_object('id',id,'name',document->>'name','version',version,'updatedAt',updated_at) order by updated_at desc),'[]')) into response from navigator_private.profiles where steam_id=sid;
 elsif act in ('get','put') then
   if coalesce(r->>'id','') !~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' then return jsonb_build_object('status',400,'body',jsonb_build_object('error','invalid-id')); end if;
   pid:=(r->>'id')::uuid;
   if act='get' then
     select * into oldrow from navigator_private.profiles where steam_id=sid and id=pid;
     if not found then return jsonb_build_object('status',404,'body',jsonb_build_object('error','not-found')); end if;
   else
     d:=r->'document';
     if coalesce(r->>'expectedVersion','') !~ '^\d{1,9}$' or jsonb_typeof(d) is distinct from 'object' or d->>'format' is distinct from 'poe2-navigator-profile' or d->>'version' is distinct from '1' or coalesce(length(d->>'name'),0) not between 1 and 64 or jsonb_typeof(d->'name') is distinct from 'string' or jsonb_typeof(d->'progress') is distinct from 'object' or octet_length(d::text)>524288 then
       return jsonb_build_object('status',400,'body',jsonb_build_object('error','invalid-document'));
     end if;
     v:=(r->>'expectedVersion')::integer;
     if v=0 then
       if (select count(*) from navigator_private.profiles where steam_id=sid)>=100 then return jsonb_build_object('status',409,'body',jsonb_build_object('error','profile-limit')); end if;
       insert into navigator_private.profiles values(sid,pid,1,d,now()) on conflict do nothing returning * into oldrow;
     else
       update navigator_private.profiles set version=version+1,document=d,updated_at=now() where steam_id=sid and id=pid and version=v returning * into oldrow;
     end if;
     if not found then return jsonb_build_object('status',409,'body',jsonb_build_object('error','conflict')); end if;
   end if;
   response:=jsonb_build_object('profile',jsonb_build_object('id',oldrow.id,'version',oldrow.version,'document',oldrow.document,'updatedAt',oldrow.updated_at));
 else return jsonb_build_object('status',400,'body',jsonb_build_object('error','invalid-action'));
 end if;
 return jsonb_build_object('status',200,'body',response);
exception when invalid_text_representation or numeric_value_out_of_range then
 return jsonb_build_object('status',400,'body',jsonb_build_object('error','invalid-request'));
end $$;
revoke all on function navigator_private.sync(text,text) from public, anon, authenticated;
grant usage on schema navigator_private to anon;
grant execute on function navigator_private.sync(text,text) to anon;
create or replace function public.navigator_sync(request_text text,request_sig text)
returns jsonb language sql security invoker set search_path='' as $$
 select navigator_private.sync(request_text,request_sig)
$$;
revoke all on function public.navigator_sync(text,text) from public, anon, authenticated;
grant execute on function public.navigator_sync(text,text) to anon;
