-- Mathly 2: the held grade's target per student and test (forecast.held). Additive; safe to run again.
-- The target opens 25 above the forecast when the test is set; the daily mission keeps it, a day without it loses a quarter of the gap.
-- `day`: the day the target is counted up to (the server brings it up to date once a day).
-- Rollback: drop table public.m2_held;
begin;
create table if not exists public.m2_held (
  user_id uuid not null,
  test_id bigint not null references public.m2_tests(id) on delete cascade,
  target real not null check (target >= 0 and target <= 100),
  day date not null,
  updated_at timestamptz not null default now(),
  primary key (user_id, test_id)
);
alter table public.m2_held enable row level security;
revoke all on public.m2_held from public, anon, authenticated;
grant all on public.m2_held to service_role;
commit;
