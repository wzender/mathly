-- Mathly 2: what a student shared from the teacher's WhatsApp (shared.py). Additive; safe to run again.
-- A row is a draft while the student checks the AI's reading, then saved: homework (a worksheet with a due day, its exercises solved on
-- the board as photographed questions) or a test's material (kept on the personal test's card, its sample exercises solvable).
-- pictures: the shared pages (m2_pictures ids, kind 'page'); exercises: the AI's reading, kept on the server (answers and steps are never
-- sent to the browser before a check); questions: the m2_photo_questions made from them when saved. Only the student sees a row.
-- Rollback: drop table public.m2_shared;
begin;
create table if not exists public.m2_shared (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  subject_id text not null default 'math',
  state text not null default 'draft' check (state in ('draft', 'saved')),
  kind text not null default 'other' check (kind in ('test', 'homework', 'material', 'other')),
  title text not null default '' check (char_length(title) <= 120),
  note text not null default '' check (char_length(note) <= 500),
  text text not null default '' check (char_length(text) <= 4000),
  due_date date,
  test_id bigint references public.m2_tests(id) on delete set null,
  pictures text[] not null default '{}',
  exercises jsonb not null default '[]',
  questions text[] not null default '{}',
  created_at timestamptz not null default now(),
  removed_at timestamptz
);
create index if not exists m2_shared_user on public.m2_shared (user_id, created_at desc) where removed_at is null;
create index if not exists m2_shared_pictures on public.m2_shared using gin (pictures);

alter table public.m2_shared enable row level security;
revoke all on public.m2_shared from public, anon, authenticated;
grant all on public.m2_shared to service_role;
commit;
