-- Mathly 2: mastery in one day (learning.py MASTERY_DAYS = 1). Until now the last 3 right answers had to fall on 2 different days, so a
-- student who finished a skill in one day saw it stay "learning". This marks mastered, once, every skill whose last 3 counted answers
-- (not given with help) are all right. Safe to run again: it only touches skills not mastered yet.
-- Rollback: none needed (mastery never decays); to undo exactly, keep the list this returns before running it.
begin;

update public.m2_skill_progress p
   set mastered_at = now(), started_at = coalesce(p.started_at, now())
 where p.mastered_at is null
   and (select count(*) = 3 and bool_and(last3.correct)
          from (select a.correct from public.m2_answers a
                 where a.user_id = p.user_id and a.skill_id = p.skill_id and a.counted
                 order by a.id desc limit 3) as last3);

commit;
