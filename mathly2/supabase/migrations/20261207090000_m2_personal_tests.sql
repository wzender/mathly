-- Mathly 2: personal tests and reading a shared message. Safe to run again.
-- A student whose teacher announces tests in WhatsApp shares the message to Mathly (Android's share sheet) and adds the test for
-- themselves: an m2_tests row of their class with owner_id set. Only its owner sees it; the class's lists and teachers do not.
-- Reading the message (its date and lessons) is an AI call: m2_ai_usage.feature 'notice'.
-- Rollback: delete from public.m2_tests where owner_id is not null; alter table public.m2_tests drop column owner_id;
--           alter table public.m2_ai_usage drop constraint m2_ai_usage_feature_check;
--           alter table public.m2_ai_usage add constraint m2_ai_usage_feature_check check (feature in ('photo', 'check', 'worksheet', 'prompter'));
begin;
alter table public.m2_tests add column if not exists owner_id uuid;
create index if not exists m2_tests_owner on public.m2_tests (owner_id) where owner_id is not null;
alter table public.m2_ai_usage drop constraint if exists m2_ai_usage_feature_check;
alter table public.m2_ai_usage add constraint m2_ai_usage_feature_check
  check (feature in ('photo', 'check', 'worksheet', 'prompter', 'notice'));
commit;
