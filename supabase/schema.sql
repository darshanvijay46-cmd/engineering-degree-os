-- Run this once in the Supabase SQL Editor for your project.
-- The app uses the server-side service role key; do not expose it in a browser.
create table if not exists public.degree_os_data (
    dataset text primary key,
    rows jsonb not null default '[]'::jsonb,
    updated_at timestamptz not null default now(),
    constraint degree_os_data_rows_array check (jsonb_typeof(rows) = 'array')
);

alter table public.degree_os_data enable row level security;

grant usage on schema public to service_role;
grant select, insert, update, delete on table public.degree_os_data to service_role;
