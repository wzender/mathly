-- Mathly 2: only the teacher adds tests (15.12.2026). Deletes the personal tests students added (m2_tests.owner_id).
-- Their material in m2_shared stays (test_id is set to null by its foreign key), an assignment tied to one goes with it (cascade),
-- and m2_held rows go with it (cascade). Safe to run again. No rollback: the deleted tests are gone.
begin;
delete from public.m2_tests where owner_id is not null;
commit;
