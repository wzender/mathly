-- Mathly 2: the evening reminder (reminders.py). Additive; safe to run again.
-- One row per student and Israel day the reminder was sent (or decided against): the server claims the row before sending, so a restart
-- or a second server never sends the same evening twice.
-- Rollback: drop table public.m2_reminders;
begin;
create table if not exists public.m2_reminders (
  user_id uuid not null,
  day date not null,
  kind text not null default '' check (char_length(kind) <= 40),
  sent_at timestamptz not null default now(),
  primary key (user_id, day)
);
alter table public.m2_reminders enable row level security;
revoke all on public.m2_reminders from public, anon, authenticated;
grant all on public.m2_reminders to service_role;
commit;
