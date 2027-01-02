-- Reference metadata only. The existing hosted catalog was populated from the
-- pinned RePoE PoE2 snapshot documented in ART_SOURCES.md. No image bytes,
-- player profiles, or game-client files are stored here.
create table if not exists public.navigator_game_catalog (
  kind text primary key check (kind in ('bases','uniques','gems')),
  revision text not null check (revision ~ '^[0-9a-f]{40}$'),
  source_url text not null,
  payload jsonb not null check (jsonb_typeof(payload) = 'object'),
  updated_at timestamptz not null default now()
);
alter table public.navigator_game_catalog enable row level security;
revoke all on public.navigator_game_catalog from public, anon, authenticated;
