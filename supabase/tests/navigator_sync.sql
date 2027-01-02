begin;
create function pg_temp.nav_call(a text,sid text,extra jsonb default '{}'::jsonb) returns jsonb
language plpgsql as $$
declare t text;
begin
 t:=(jsonb_build_object('action',a,'steamId',sid,'ts',floor(extract(epoch from clock_timestamp())*1000)::bigint,
     'nonce',encode(extensions.gen_random_bytes(16),'hex')) || extra)::text;
 return public.navigator_sync(t);
end $$;
do $$
declare a text:='76561198000000000'; b text:='76561198000000001';
 id text:='c62552f2-4ee3-4f69-950b-d98194d62401';
 doc jsonb:='{"format":"poe2-navigator-profile","version":1,"name":"Synthetic test","progress":{"selected":"altars","active":[],"done":[],"only_active":false,"altars":0},"build":null}';
 r jsonb; code text; token text; k text:=encode(extensions.gen_random_bytes(32),'hex');
begin
 if exists(select 1 from navigator_private.profiles where steam_id in(a,b)) then raise exception 'test identity already exists'; end if;
 if has_table_privilege('anon','navigator_private.profiles','SELECT') or has_table_privilege('authenticated','navigator_private.keys','SELECT') then raise exception 'private table exposed'; end if;
 perform set_config('request.headers',jsonb_build_object('x-navigator-server-key',repeat('0',64))::text,true);
 if (public.navigator_sync('{}')->>'status')::int<>403 then raise exception 'invalid key accepted'; end if;
 update navigator_private.keys set server_key_hash=extensions.digest(decode(k,'hex'),'sha256') where singleton;
 perform set_config('request.headers',jsonb_build_object('x-navigator-server-key',k)::text,true);
 r:=pg_temp.nav_call('put',a,jsonb_build_object('id',id,'expectedVersion',0,'document',doc));
 if (r->>'status')::int<>200 or (r->'body'->'profile'->>'version')::int<>1 then raise exception 'create failed'; end if;
 r:=pg_temp.nav_call('get',b,jsonb_build_object('id',id));
 if (r->>'status')::int<>404 then raise exception 'cross-account read'; end if;
 r:=pg_temp.nav_call('put',a,jsonb_build_object('id',id,'expectedVersion',0,'document',doc));
 if (r->>'status')::int<>409 then raise exception 'create conflict missed'; end if;
 r:=pg_temp.nav_call('put',a,jsonb_build_object('id',id,'expectedVersion',1,'document',doc));
 if (r->>'status')::int<>200 or (r->'body'->'profile'->>'version')::int<>2 then raise exception 'update failed'; end if;
 r:=pg_temp.nav_call('put',a,jsonb_build_object('id',id,'expectedVersion',1,'document',doc));
 if (r->>'status')::int<>409 then raise exception 'stale update accepted'; end if;
 r:=pg_temp.nav_call('pair_create',a); code:=r->'body'->>'code';
 if code is null then raise exception 'pair create failed'; end if;
 r:=pg_temp.nav_call('pair_exchange',null,jsonb_build_object('code',code)); token:=r->'body'->>'deviceToken';
 if token is null then raise exception 'pair exchange failed'; end if;
 r:=pg_temp.nav_call('pair_exchange',null,jsonb_build_object('code',code));
 if (r->>'status')::int<>401 then raise exception 'pair code reused'; end if;
 r:=pg_temp.nav_call('list',null,jsonb_build_object('deviceToken',token));
 if (r->>'status')::int<>200 or jsonb_array_length(r->'body'->'profiles')<>1 then raise exception 'device access failed'; end if;
 r:=pg_temp.nav_call('revoke_devices',a);
 if (r->>'status')::int<>200 then raise exception 'revoke failed'; end if;
 r:=pg_temp.nav_call('list',null,jsonb_build_object('deviceToken',token));
 if (r->>'status')::int<>401 then raise exception 'revoked device accepted'; end if;
end $$;
rollback;
