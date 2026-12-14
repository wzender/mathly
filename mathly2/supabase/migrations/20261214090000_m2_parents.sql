-- Mathly 2: parents (parents.py). A student's teacher links a parent's email; the parent then follows that student's progress, read only.
-- Additive; safe to run again. Rollback: drop table public.m2_parents;
begin;
create table if not exists public.m2_parents (
  student_email text not null,
  parent_email text not null,
  added_by text not null,
  added_at timestamptz not null default now(),
  primary key (student_email, parent_email),
  check (student_email <> parent_email)
);
create index if not exists m2_parents_parent on public.m2_parents (parent_email);
alter table public.m2_parents enable row level security;
revoke all on public.m2_parents from public, anon, authenticated;
grant all on public.m2_parents to service_role;
commit;
