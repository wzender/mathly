-- Mathly 2: a test's plan (16.12.2026). The days the teacher set a practice test or a simulation before the test, as
-- [{"day": "YYYY-MM-DD", "kind": "practice" | "simulation"}]. On such a day it is the student's daily mission. Safe to run again.
-- Rollback: alter table public.m2_tests drop column if exists plan;
begin;
alter table public.m2_tests add column if not exists plan jsonb not null default '[]'::jsonb;
alter table public.m2_tests drop constraint if exists m2_tests_plan_array;
alter table public.m2_tests add constraint m2_tests_plan_array check (jsonb_typeof(plan) = 'array' and jsonb_array_length(plan) <= 12);
commit;
notify pgrst, 'reload schema';
