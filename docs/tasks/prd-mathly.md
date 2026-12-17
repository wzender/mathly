# PRD: Mathly – Skill Mastery and Test Readiness

## 1. Introduction / Overview

Mathly is a math practice app for middle- and high-school students and their teachers.
Students often finish a topic without really mastering it, and then arrive at the school test unprepared:
they never practiced mixing topics, never worked under time pressure, and don't know where their gaps are.

This document describes the **whole app**, to be built from scratch. It is written so that a complete OpenSpec
specification can be derived from it, one capability per requirement group (see Appendix A).

The app has five roles (see 4.1):

- **Students** practice on **the path**, a self-paced route through every skill, drawn as a trail of stars
  (Duolingo-like). Each skill opens an **exercise screen** with a **smart board** for working out solutions.
  When the teacher sets a real test, **the test countdown** plans the student's last weeks before it:
  finish the path, take two exercise tests, take one simulation test, and review what failed.
  Students can also get help with a photographed problem and have handwritten answers checked, always through their teacher.
- **Teachers** give and check assignments, set tests, review the AI's checks of their students' work, and see the
  progress of the classes they teach, per skill and per lesson.
- **Managers** create the classes: name, teacher and students.
- **Admins** give roles to accounts.
- **Developers** (the app's operators) have every permission and the developer tools.

Everything described here that is not about **quizzes and tests** (4.9–4.13) has a working reference
implementation in the earlier app, called **mathly1** (the code in `app/` and `static/`). Requirements marked
*Reference* name the place to read its behavior. Only the **exercise bank** and the **smart board** are
reused as files (see 7.1); everything else is rebuilt.

### Glossary

| Term | Hebrew | Meaning |
|---|---|---|
| skill | מיומנות | A specific topic, e.g. פירוק טרינום. Shown on the path as a star |
| exercise | תרגיל | A question on a certain topic. Can be either open-ended or multiple choice |
| lesson | שיעור | A set of skills, e.g. טכניקה אלגברית 1. Shown on the path as a hub with its skills around it |
| class | כיתה | A named group of students with one teacher. Every class studies the whole course |
| quiz | בוחן | A test on a single lesson. Can be retaken; best grade wins; each retake draws new questions. It is the only quiz type (no one-time summary quiz); its best grade is the lesson's grade |
| exercise test | מבחן תרגול | A practice test on a set of lessons, with no time limit. Can be retaken; best grade wins |
| simulation test | מבחן סימולציה | A timed test on a set of lessons. One time only |
| test | מבחן | The real-life test. Appears in the app as a date + the lessons it covers + number of questions and time limit (default 12 questions, 45 minutes). Set by the teacher |
| smart board | לוח | The drawing board on which a student or teacher writes and draws a solution |
| comet | שביט | A rare shooting star that crosses the screen during practice and can be caught for the collection |
| AI queue | תור ה־AI | The list of a class's student requests (a photographed problem, an answer to check) that wait for the teacher to send them to the AI or decline them |
| student / teacher / manager / admin / developer | תלמיד / מורה / מנהל כיתות / מנהל הרשאות / מפתח | The five roles (see 4.1) |

## 2. Goals

1. Help every student **master each skill**: mastery is proven, not assumed (3 correct in a row, no hints).
2. Help every student **get ready for the real test**: on the test day, the student has mastered the covered skills,
   practiced mixed and timed questions, and taken one full simulation.
3. Give the teacher a clear, per-student picture of **which skills and lessons** each student has covered.
4. Make practice something students come back to: a clear path, instant feedback, a daily goal, a streak and a collection.
5. Give students help and feedback on written work without students ever calling the AI themselves, and keep the AI's cost under the teacher's and the class's control.

## 3. User Stories

**Student**
- As a student, I want to sign in with my Google account and land on my path, so I can start without setting anything up.
- As a student, I want to see all my lessons as a trail of stars, with the next skill marked, so I always know where to continue.
- As a student, I want to open any lesson at any time, so I can follow what my class is learning.
- As a student, I want instant feedback on every answer, and when I'm wrong I want to know *what* my mistake was and get a different question, so I really learn it and don't just memorize the answer.
- As a student, I want a help button with the explanation and a solved example, so I can get unstuck.
- As a student, I want to solve on a smart board beside or over the question, so I can work out a full solution and hand it in.
- As a student, I want to photograph a problem I'm stuck on and get hints one at a time, so I can learn instead of just copying the answer.
- As a student, I want my handwritten answer checked, and to ask my teacher to look again if I disagree.
- As a student, I want to see how many days are left until my test, how ready I am, and what to do today, so I don't have to plan by myself.
- As a student, I want to practice with mixed tests before the real test, so the real test doesn't surprise me.
- As a student, I want one full simulation of the real test, so I know where I stand while there is still time to fix gaps.
- As a student, I want to catch comets and fill my collection of stars and constellations, so practice feels like a game.

**Teacher**
- As a teacher, I want to sign in and see my classes and their students' progress, so I know where each student stands.
- As a teacher, I want to give an assignment from a file, from a photo, or by writing it on the smart board, so I can use whatever material I already have.
- As a teacher, I want one inbox of everything my students handed in that waits for me, so I don't miss anything.
- As a teacher, I want to review my students' AI requests and send the good ones, so students get help while I keep control and the cost stays low.
- As a teacher, I want to check submitted work and give a grade and feedback, and to see the AI's suggested grade first.
- As a teacher, I want to add and remove the students of my own class, so a new student can start without waiting for a manager.
- As a teacher, I want to set a test date and the lessons it covers, so the app prepares my students for it.
- As a teacher, I want to see who has taken the simulation test.
- As a teacher, I want each student's progress per lesson, so I can see at a glance which lessons the class struggles with.
- As a teacher, I want to see how much of each lesson each student has covered.

**Manager**
- As a manager, I want to create a class with its teacher and its students, so a new group can start practicing.
- As a manager, I want to edit or delete a class and set its daily AI budget, so I can keep rosters and costs right.

**Admin**
- As an admin, I want to give an account a role, or take it away, so the right people can do their jobs.

**Developer**
- As a developer, I want every permission, so I can help whoever cannot get in or do something.
- As a developer, I want to see what the AI costs, so the budget stays predictable.
- As a developer, I want my own tools (a text prompter and a lab), so I can prepare and test.

## 4. Functional Requirements

Requirements are grouped; each id (for example `ACC-3`) is stable and is what OpenSpec requirements refer to.

### 4.1 Accounts, sign-in and roles (ACC)

*Reference: `static/index.html` (`#boot`, the sign-in page), `static/math.js` `boot()`, `app/access.py`, `app/auth.py`.*

- **ACC-1 Sign-in page.** Before sign-in the only screen is the sign-in page: the app's logo ("לומדים בכיף", the animated logo of mathly1) and mascot, one line of status text,
  and one button "כניסה עם Google". The app must not show or serve any student content, class or progress before sign-in.
- **ACC-2 Google sign-in.** Everyone signs in with their Google account. The session stays on the device,
  so the person does not sign in at every visit. Sign-out is available on every screen.
- **ACC-3 Roles.** There are five roles: **student**, **teacher**, **manager**, **admin**, **developer**. The server decides a signed-in email's roles on every request, never the device:
  - developer: the email is in the app's developer list (a setting);
  - teacher: the email is in the app's teacher list (a setting), or is named as a class's teacher, or was given the role (ADM-1);
  - manager and admin: the role was given to the account (ADM-1); the app's settings can name the first admins;
  - student: any other email.
  One person may hold more than one role and then gets the screens of each.
- **ACC-4 Permissions.**

  | Role | Can |
  |---|---|
  | student | use the path and everything of their own: answers, grades, assignments, requests |
  | teacher | see the progress, results, grades, assignments, tests and AI queue of the students of the classes they teach, and nobody else's; add and remove the students of those classes (TCH-9) |
  | manager | create, edit and delete classes, set a class's AI budget, and see the list of classes and students. No learning data |
  | admin | give and take away roles of accounts. No learning data |
  | developer | everything, for every class and every account, plus the developer tools (4.20) |
- **ACC-5 Student in no class.** A signed-in student who is in no class sees a message that their account is not in a class and to ask their teacher or a manager to add them, with the email they signed in with,
  and nothing else. When no class exists yet, the same message shows.
- **ACC-6 First sign-in.** The first time a student signs in, their account is linked to the entry the manager made for their email.
- **ACC-7 Failure messages.** When the sign-in service cannot be reached, the page says so and lets the person try again.
  When a session has expired, the person is returned to the sign-in page with a short message.
- **ACC-8 Every request is checked.** The server checks the sign-in and the role on every request except the health check; a request without a valid sign-in, or outside the caller's permissions, is refused.
- **ACC-9 Role switcher.** A person with more than one role gets a chip for each role in the header, each opening that role's home; a developer gets all five; a person with one role sees no chips.
  The last role chosen is remembered on the device. A link or a reload lands on the screen it points to, and switching role clears the address.

### 4.2 Classes (CLS)

*Reference: `static/math.js` `manageClasses`, `drawManagedClasses`, `openClassEditor`; `app/main.py` `/api/classes`.*

- **CLS-1 Who manages classes.** Only a manager (and a developer) can create, edit and delete classes. They do it in the classes screen (MGR-1).
  A class's teacher can also add and remove the students of that class, and nothing else about it (TCH-9).
- **CLS-2 A class** has: a **name** (1–80 characters, unique ignoring case), its **students** (email addresses), one **teacher** (an email address), an **AI switch** (off for a new class; see AI-10) and a **daily AI budget** (a number of AI checks a day, default 150, used only while the AI is on).
- **CLS-3 Adding students.** The manager (or the class's teacher) pastes email addresses, one per line (commas and spaces also separate them). Repeated addresses are ignored and
  invalid ones are reported. A student may belong to more than one class.
- **CLS-4 The teacher.** A class has at most one teacher, given by email. A teacher is never also a student of the same class. A teacher may teach several classes.
- **CLS-5 Editing.** The manager can change a class's name, students, teacher and AI budget. Removing a student from a class does not delete that student's progress.
- **CLS-6 Deleting.** The manager can delete a class after confirming. Deleting a class does not delete its students' progress.
- **CLS-7 Class list.** The list shows, for each class, its name, number of students and their emails, and its teacher, with shortcuts to edit and delete.
- **CLS-8 Lessons in the path.** A class has no chosen lessons: it chooses the **subjects** it studies (math for a new class; SUB-4) and studies every published lesson of them. A student in at least one class sees every published lesson of the subjects of their classes; a class's old stored lessons are ignored.
  Within those lessons everything is open (PTH-4).

### 4.3 The exercise bank (BNK)

- **BNK-1 Content.** The app's content is the exercise bank described in 7.1: lessons, skills, questions and mistakes.
  Every question has exactly one correct choice; every wrong choice names a mistake; every mistake has a name and a tip.
  **Questions after the class's book (16.12.2026).** The class studies "מתמטיקה משולבת" ט׳, the blue track (Weizmann Institute, stweizmann.proj.ac.il/math-rehovot). 194 original questions were written after its units for the test of 28.12 (unit 5 → t; 22 → t2, r; 6–8 → q; 23–24 → q2; 19–20 → g): the book's task types, level and terms, never its exercises or wording (the book is copyrighted and its files are for those who bought it). Each carries `"book": {"unit": N}` and shows "📘 בספר: יחידה N" under the question. The practice tests and simulations take them first (after the least-used rule: `exam._Picker` `preferred`, `Bank.book_keys`); lesson practice keeps the first 10 questions of each skill, so it is unchanged. Their levels are in `content/difficulty.json`. The parallelogram (g) also has 18 original questions after the review exercises of בני גורן הנדסה ב׳, pp. 80–84 (the test's note sends the class there): angles and sides from the perimeter or a ratio, a bisector making an isosceles triangle, a midpoint and an extended side, the diagonals, and when a quadrilateral is a parallelogram with counterexamples. They carry `"book": {"title": "בני גורן הנדסה ב׳", "pages": "80–84"}` and show "📘 בני גורן הנדסה ב׳, עמ׳ 80–84". With the publisher's written permission (בני גורן – הוצאה לאור: photographing and scanning the owned books and copying, adapting and presenting their questions and exercises, also with digital and AI tools, for non-commercial study, practice and teaching), 17 of the review exercises themselves (pp. 80–82: 2א–ה, 3א–ב, 4, 5, 6ב, 7, 8א–ב, 9, 13, 14ב, 16) are in the bank as multiple-choice questions, each with `"book": {"title", "pages", "exercise"}` and "📘 בני גורן הנדסה ב׳, עמ׳ N, תרגיל X". Mathly must stay non-commercial for this use. The review's proofs (pp. 81–84: 6א, 8א, 9, 10, 12, 14א, 15, 16, 17, 18, 26, 27, 28) are the parallelogram lesson's written worksheet (the unit's `quiz` with a `title`: "דף עבודה: הוכחות במקבילית (בני גורן)", 13 questions, 100 points, each with its `book` reference): the teacher gives it like a lesson's written quiz ("בוחן כתוב או דף עבודה מהמאגר"), and the students write the proofs and hand them in.
- **BNK-2 Checked when the app starts.** The bank is checked when the server starts (unique ids, one correct choice per question,
  every mistake and skill referred to exists). A broken bank stops the server from starting and says what is wrong.
- **BNK-3 Math and figures.** Math written as `$…$` in the bank is shown as formulas. Questions that have a figure (geometry) or a graph show it.
- **BNK-4 No answers on the device.** A practice question sent to the device carries no sign of which choice is correct.
  The server grades.
- **BNK-6 Ten practice questions.** Practice on the exercise screen uses 10 questions per skill: the first 10 of the skill's questions in the bank (five skills have 30). The other questions stay in the bank and are still drawn by quizzes, exercise tests and the simulation.
- **BNK-5 Bank content tools.** A tool lists what the bank still lacks (see 7.3).
- **BNK-7 Lessons in the database.** Besides the math content file, lessons can be kept in the database (SUB-3). Once published they join the bank after the file's lessons, in subject then lesson order, with the same checks; a published lesson that fails them is left out and logged, and the server still starts. Their skills and mistakes get ids made by the server (`w<lesson>_<n>`, `w<lesson>_m<n>`) that are never reused, so mastery, review and grades keep pointing at the right skill after an edit or a reorder.

### 4.3a Subjects (SUB)

- **SUB-1 A subject** has a name (1–60 characters, unique ignoring case), an icon from a fixed set and its lessons in order. Math is a subject from the start: it owns the content file's lessons in the file's order, and it cannot be renamed or deleted.
- **SUB-2 Who manages them.** A manager or a developer creates subjects, renames them, changes their icon and orders their lessons in the manager's "מקצועות" tab (MGR-4). A subject with a published lesson cannot be deleted; deleting an empty subject deletes its drafts with it.
- **SUB-3 Lessons in the database.** A lesson of a subject is a draft until it is published; a draft never reaches a student. A developer can load a lesson as JSON in the lesson document's shape (`mathly2/bank.py`); it is saved as a draft after the bank's checks.
- **SUB-4 Classes study subjects.** The class editor chooses the subjects a class studies (math is ticked for a new class). Removing a subject from a class, unpublishing a lesson or moving a lesson never deletes progress.
- **SUB-6 Worksheet → lesson (WKS).** In the subjects tab a manager or a developer uploads a worksheet (one PDF up to 20 pages, 1–10 photos, or one Word document; up to 15 MB; at most 20 a day each) for an existing or a new subject. The files are kept in the private bucket `m2-worksheets`. The AI (given only the worksheet and the subject's name) drafts one lesson in the background: a name, its skills, 8–12 multiple-choice questions per skill (the sheet's own, marked "מהדף", and similar new ones, marked "נכתב על ידי AI"), and for every wrong choice a mistake with a name and a tip. The cost is recorded under "worksheet". A failure says why in words (unreadable sheet, missing key, no credit, overloaded…) with "נסו שוב", which needs no new upload; a draft cut short by a restart can be retried.
- **SUB-7 The lesson editor.** The draft opens beside the worksheet's pages (a Word document's text too). Everything can be changed, added, deleted and reordered: the lesson's name, skills, questions, choices, the right choice, and the mistakes with their names and tips. Every change is saved a moment after the last keystroke. A question a person edits or adds is marked "נכתב על ידי אדם", and each question has a preview as students see it.
- **SUB-5 Without the migration.** Until the subjects migration is applied, the app serves the content file's math lessons only and the subjects tab says the migration is needed.

### 4.4 The path (PTH)

*Reference: `static/math.js` `pathView`, `orbitRing`, `status`/`next`; `static/math-sky.js` (the owl, the spark/star); the `.mx-trail` / `.mx-star` styles in `static/math.css`.*

The path is the student's main screen: a trail of stars.

- **PTH-1 Layout.** Every lesson is a **hub** that shows its name and "mastered of total". The lesson's skills sit around the hub in a **ring**,
  in order, numbered from the top and clockwise. The hubs are joined by a vertical **trail** from a start marker (with the mascot) to an end marker.
  After a lesson's ring comes its **quiz** (4.9) as a node on the trail.
- **PTH-2 Stars and states.** Each skill is a star showing its state: **not started**, **learning** or **mastered** (4.7).
  A mastered skill looks clearly different from the other two. The state is also shown with a symbol and a word under the star
  ("○ לא התחלת", "◐ בלמידה", "✓ נשלטה"), never by color alone. A mastered star that has faded (MST-8) shows its dimmed look and the word "דועך" as well.
- **PTH-3 Next skill.** One skill is marked as the suggested next, with the mascot perched on its star: the unmastered skill the student answered most recently,
  or else the first unmastered skill in the bank's order. When everything is mastered nothing is marked. The marker is a suggestion: it never locks, hides or reorders anything.
- **PTH-4 All open.** The student can open any lesson, and any skill inside it, at any time, in any order. Nothing is ever locked.
- **PTH-5 Opening a skill.** Tapping a star opens that skill's exercise screen (4.5) over the path. Closing it returns to the path with the star updated.
  When the path opens, it scrolls to the next skill.
- **PTH-6 Top of the path.** The path shows today's progress toward the daily goal and the current streak (MST-6).
- **PTH-7 Accessibility.** Each star is a control whose accessible name is its number, the skill's name and its state in words. It can be reached and opened from the keyboard.
  Animations stop when the device asks for reduced motion. The path is dark, like the rest of the app.
- **PTH-9 Choosing a subject.** After sign-in a student first sees the subjects of their classes as cards (as in mathly1), each with an icon, the subject's name
  and a bar "N מתוך M מיומנויות" (skills mastered of all that subject's skills in the student's lessons): one card per subject of the student's classes, math first, named "מתמטיקה כיתה ט - מצוינות". Each subject has its own home, path, grades and collection (`#/subject/<id>`); the path, its next skill and the home's tests are that subject's only.
  Tapping a card opens that subject's home (STU-1, as in mathly1), and the tab bar leads from there to the path, the submissions, the grades and the collection; the subject's screens have a way back to the subjects. A reload or a link to a skill (`#/skill/…`) opens its path directly.
- **PTH-10 Completed lessons.** A lesson is **completed** when every one of its skills is mastered (about 50 exercises: five skills of ten questions), or when its quiz was passed (QZ-7). The hub says "הושלם".
- **PTH-11 The curriculum.** Each lesson may have a **date** by which it should be completed, one curriculum for the whole school, set by a manager (MGR-3). The path marks every lesson that should be finished by now: its date has passed and it is not completed. The hub shows a marker and "היה אמור להסתיים ב־<date>", and the top of the path says how many lessons are behind. A lesson without a date, with a date ahead, or completed is not marked. Nothing is locked (PTH-4).
  **A student who joined mid-year (14.12.2026)**: a student added to a class 14 days or more after its first student joined it (the class members' `added_at`) is a late joiner; a lesson whose date came before the day they joined is a **catch-up** (השלמה), never behind: it is not counted, not marked ⏰, not in closing the gaps, and never the next step or the play button (the current material comes first). Once today's goal is reached, home offers one catch-up at a time, the earliest not completed, in a quiet card ("📚 המשימה של היום הושלמה! רוצה להשלים שיעור אחד מלפני שהצטרפת?"), with no count of what is left. Catch-ups never cost stars (answers only add). The teacher's card shows "הצטרף/ה ב־<date>" beside the lateness (only lessons missed since joining) and, in its sheet, "📚 השלמות מלפני שהצטרף/ה: X מתוך Y הושלמו · לא נספרות כפיגור"; the per-lesson view marks ⚠ only real lateness. A student in several classes is a late joiner only if late in all of them; a teacher previewing a class sees no catch-ups.
- **PTH-8 Phone first.** The path fits a 360px-wide screen without sideways scrolling, including the lesson with the most skills.

### 4.5 The exercise screen (EXR)

*Reference: `static/math.js` `open()` and `answer()` (the skill sheet), `choiceButtons`, `figures`, `autoAdvance`.*

The exercise screen is where a student practices one skill.

- **EXR-1 Layout.** It opens as a sheet over the path. The header shows the lesson's name, the skill's name, a completed mark when the skill is mastered,
  a button for the smart board (4.6), a help button "?" and a close button. Under the header is the skill's short explanation.
- **EXR-2 The question.** The sheet shows one question at a time: its text with formulas, its figure or graph if it has one, and its choices.
  The choices appear in a new random order each time the question is shown. A line "question n of N" and a row of N dots show how far the student is in the round of the skill's practice questions (BNK-6: at most 10): a dot is filled for a right answer, marked for a wrong one, and empty for a question not answered yet.
- **EXR-3 Answering.** The student taps a choice. The server grades it and the sheet answers at once. While the server is checking, the tapped choice shows a spinner, a line says "בודקים…" and the other choices are dimmed and cannot be tapped; with reduced motion the words stay and the spinner is still.
- **EXR-4 A right answer.** A right answer gets a short celebration (an animation; sound and vibration where the device allows) and the count of right answers in a row.
  After a short countdown the next question appears; the student can skip the countdown or cancel it.
- **EXR-5 A wrong answer.** A wrong answer is quiet. The feedback names the specific mistake attached to the chosen choice in the bank (its name and its tip,
  for example "טעות סימן באיבר האמצעי"), talks about the mistake and not about the student, and does **not** reveal the correct answer. The chosen choice is marked on the choice itself with a symbol and a word ("✗ לא נכון"), not by colour alone; no other choice is marked.
  When the mistake names a skill to go back to, the feedback links to it. The next question is a **different** question on the same skill (a skill with one question repeats it).
- **EXR-6 Which question comes next.** Practice on a skill is a **round**: the skill's practice questions (at most 10), each shown once in a random order (EXR-12). The next question is one of the round that was not answered yet; a wrong question does not come back in the round.
- **EXR-7 Help.** The help button shows the skill's explanation and, where the bank has one, a solved example. Opening help before answering means that answer **does not count**
  toward mastery (it neither counts nor breaks the run; see MST-3). It still counts toward the daily goal.
  Help is a ladder: the "?" gives instant help (explanation and solved example); if that is not enough, its last line offers "עדיין תקועים? צלמו" and opens photo help (STU-6) when the class has the AI on.
- **EXR-8 AI chat (💬).** When the AI key is set, "💬" in the header of the exercise screen and of the rounds (a lesson round from home, a mistakes round, a round on the go) opens a conversation with the AI tutor about the question on screen (practice questions only: not in quizzes, the written simulation or the exercise tests). In a round, an answer given after asking does not count for mastery (the round asks whether the student asked about that question today before answering). Before answering, the tutor guides without saying which choice is right, and that answer **does not count** for mastery (as with help). After answering, it may explain the right answer and the mistake (the server decides which, from the question on screen). The conversation stays with its question and starts again with the next one; while the chat is open, a right answer waits for "לשאלה הבאה" instead of the countdown. At most 30 messages a student a day; no name goes to the AI. The conversations are kept (a row a student, question and day) and the class's teacher reads them in the "AI" tab ("שיחות עם ה־AI בתרגול"): by student and by day, week or month, each with the skill, the question, whether it was asked before answering, and the messages; the chat tells the student that the teacher sees it. Needs the migration `20261127090000_m2_tutor_chats.sql` (the daily limit is counted there); before it is run, the chat works and nothing is kept.
- **EXR-9 Easy to hard.** Every bank question has a difficulty: 1 easy (one step or direct recall), 2 medium (a standard procedure of 2–3 steps, one theorem with one inference, a short word problem), 3 hard (4+ steps, two ideas together, a non-trivial word problem, a chain of theorems), decided once by hand-checked criteria into `content/difficulty.json` (a worksheet's question counts as medium). A skill's practice round and a lesson round go from easy to hard (random within a level).
- **EXR-8 Related skills.** The sheet shows the skills this one requires and the skills it opens, as tappable chips. They are links, not locks.
- **EXR-9 Resuming.** Reopening a skill continues with the question that was on screen.
- **EXR-10 Skills without questions.** A skill with no questions says there is no practice for it yet, and cannot be mastered.
- **EXR-11 Comets.** Comets can cross the exercise screen (CMT-1).
- **EXR-12 Rounds.** After the last answer of a round (EXR-6) the sheet shows the result "N מתוך 10" and, for each wrong answer, the question, the mistake's name and tip and a link to the skill to go back to (never the correct answers). It offers "סבב חדש" (all the questions again in a new order) and a way back to the path. The server remembers the round: leaving and coming back continues it, and a finished round shows its result until a new one starts. Mastery (MST-2) is counted across rounds.

### 4.6 The smart board (BRD)

*Reference (kept as files): `static/math-board.js`, `static/board-math.js`, `static/vendor/mathlive/`. It exposes `window.MathlyBoard`.*

- **BRD-1 Where it is available.** On the exercise screen, in quizzes and tests, in assignments the student hands in, and where the teacher writes an assignment.
  A button in the sheet's header opens it.
- **BRD-2 Placement.** On a desktop screen the board sits **beside** the exercise; the device remembers whether it is on.
  On a phone or tablet it opens **full screen** over the exercise from the same button, and closes back to the question.
- **BRD-3 Tools.** Move; **pen** (three ink colors; follows pen pressure); straight **line**; **circle** (dragged from its center);
  **angle** (pointing at a corner where two lines meet shows the arc; a click adds it and asks for its words; a number gets a degree sign;
  one, two or three arcs or a right-angle square); typed **math** (a math keyboard set up for ninth grade: digits, x and y, fractions, powers, roots, brackets, absolute value,
  ± ≤ ≥ ≠, π, degrees, angle and triangle signs, and a letters tab); **eraser** (three sizes); **undo**; and **clear**. Holding the **right mouse button** (or a pen's barrel button) erases with the current eraser size whatever tool is chosen, and letting go returns to that tool; the context menu does not open on the board.
- **BRD-4 Everything is an object.** Every pen stroke, line, circle, angle and formula on the board can be selected, moved and erased.
- **BRD-5 Snapping.** Line ends and circle centers snap to ends and centers already drawn, so a triangle closes neatly; lines that meet that way move together.
  The eraser removes the lines and circles it touches and cuts pen strokes.
- **BRD-6 The question on the board.** The question (its text and figures) appears at the top of the board by itself the first time a question's sketch is shown, and the "השאלה" button places a copy again. The eraser and "clear" leave it alone; select it and delete it instead, and a deleted copy does not come back by itself.
- **BRD-7 Endless paper.** The paper grows downward and to the right. The mouse wheel scrolls it (sideways with Shift or a trackpad); two fingers scroll in any direction while one finger draws;
  dragging empty paper with the move tool scrolls too.
- **BRD-8 Pen and palm.** Once a pen has touched the screen, a single finger is ignored. While the pen writes (and a moment after) every touch is ignored, and a wide contact is treated as a palm.
- **BRD-9 Sketches stay local.** Each question keeps its own sketch as long as the page is open. Nothing is sent anywhere unless the student hands it in.
- **BRD-10 Handing in.** Where a question needs a written solution (assignments), the sketch becomes a picture that the student hands in from the board (see ANS-1).
- **BRD-11 Calculator.** A scientific calculator (the layout of a Casio fx-991ES PLUS, with SHIFT functions) opens on a panel over a corner of the paper from a toolbar button.
  It is available everywhere the board is, including quizzes, exercise tests and the simulation.
- **BRD-12 Labels.** Every tool has a Hebrew label and a line icon; the board works with touch, pen and mouse.

### 4.7 Skill states, mastery, daily goal and collection (MST)

*Reference for fading and the collection: `static/math-sky.js`.*

- **MST-1 Skill states.** Every skill, for every student, is in exactly one state: **not started** (no answers yet), **learning** (at least one answer, not yet mastered)
  or **mastered** (met MST-2).
- **MST-2 Mastery.** A skill becomes **mastered** when the student answers 3 questions on it correctly in a row, each on the first try and without opening help
  (or asking the AI), on any days: one day is enough. (Until 4.12.2026 the answers had to fall on 2 different days; a student who finished a skill in
  one day saw it stay "learning" with no word why. The migration `20261204090000_m2_one_day_mastery.sql` marks mastered every skill whose last 3
  counted answers are right.)
- **MST-3 Help does not break the run.** An answer given after opening help is skipped for mastery: it neither counts toward the 3 nor breaks the run.
  A wrong answer restarts the run.
- **MST-4 Mastery does not decay.** A mastered skill stays mastered. It does not need re-mastering over time, even after later wrong answers.
  The readiness meter, the exercise tests and the teacher's progress by lesson all use this state.
- **MST-5 The server decides.** The server stores the date of every answer (the calendar day in Israel, decided by the server, never by the device) and decides mastery from it.
- **MST-6 Daily goal and streak.** 5 correct answers in a day make a streak day. The path shows today's count and the number of days in a row.
  A streak is kept through the morning of a new day and counted up to yesterday until the new day's 5 are reached.
- **MST-7 Collection.** A collection screen shows what the student achieved: each mastered skill as a star, each completed lesson (all of its skills mastered)
  as a constellation drawn from its stars, and the comets caught (CMT-3).
- **MST-8 Fading stars.** A mastered skill the student has not answered for 14 days has a **faded** star: it dims and says "דועך". One answer on the skill (correct or not) relights it.
  Fading is only a review cue: the skill is still mastered (MST-4), so the readiness meter, the teacher's progress and exercise tests are unchanged.

### 4.8 Comets (CMT)

*Reference: `static/math-sky.js` (`COMETS`, `cometDue`, `catchComet`).*

- **CMT-1 A comet crosses.** After a right answer on the exercise screen a comet may cross the screen for a few seconds. At most one comet comes in a day.
  The first comet comes surely the first time the student reaches the daily goal (MST-6), which can happen in the first session, so the reward arrives early;
  after that each right answer has a small chance (about 12%) while there are comets left to catch.
- **CMT-2 Catching.** Tapping the comet while it crosses catches it. A caught comet is one the student does not yet have, picked at random. The catch shows the comet's name and a short fact.
  Comets stop when the student has all of them. Comets never change a skill's state, a grade or the streak.
- **CMT-3 The comets.** There are twelve: π, Fibonacci, the golden ratio, infinity, e, √2, zero, Pythagoras, primes, Pascal's triangle, Euler's formula and the Möbius strip.
  Each has a symbol, a name and a fact in Hebrew. The collection shows each caught comet with its fact, and each missing one as "?" with "עוד לא נתפס".
- **CMT-4 Reduced motion.** With reduced motion, a comet does not cross; the student is offered it once as a tappable item.

### 4.9 Quizzes (בוחן) (QZ)

- **QZ-1 Quiz per lesson.** Every lesson has one quiz: the lesson's "boss level", a node on the trail after the lesson's ring. It is always open (PTH-4). The student can retake it at any time;
  the best grade counts, and the quiz's best grade is the lesson's grade.
- **QZ-2 Format.** A quiz is **15 multiple-choice questions** drawn from the bank questions of the lesson's skills, at least one per skill and the rest spread evenly across the skills, with **no time limit** (only the simulation is timed). It is **passed** with a grade of at least 87 (13 right out of 15); a pass stays whatever a later retake scores (QZ-7).
  The quiz stays open until the student hands it in; unanswered questions then count as wrong. Skill names are not shown and there is no feedback until the end.
  The smart board and the calculator are available.
- **QZ-3 Retakes draw new questions.** Each retake prefers questions the student has not had in earlier attempts at this lesson's quiz, the least-used first. While the lesson has enough unused questions (four skills of ten give two quizzes in a row without a repeat), none repeats; after that the least-used come first.
- **QZ-7 Passing.** A quiz is passed with a grade of at least 87 (13 of 15). Passing completes the lesson (PTH-10) and does not change any skill's mastery.
- **QZ-4 After a quiz.** The student sees the grade, the skills where points were lost (each linked to its star, so they can practice before retaking) and, for each missed question, the name and tip of the mistake they made (as in EXR-5).
  The correct answers are never shown, so a retake tests understanding and not memory.
- **QZ-5 Grades on the server.** Quiz grades are computed and stored on the server.
- **QZ-6 Written quizzes.** The four written quizzes authored in the bank (four written questions, 100 points, 45 minutes) are not lesson quizzes. A teacher can give one to a class as an assignment (TCH-2).

### 4.10 Test countdown (TST)

- **TST-1 Setting a test.** The teacher sets a test: date + the lessons it covers (+ an optional note), plus the real test's **number of questions** and **time limit**.
  A test covers lessons of **one subject** the class studies (SUB-4): a class with several subjects picks the subject first, and the test shows only on that subject's home.
  These start with defaults (12 questions, 45 minutes) that the teacher can change.
- **TST-2 Tests on request.** From the moment a test is set, the student can ask, at any time until the test, for a **practice test** (EXT) or a **simulation test** (SIM), as many as they like. There is no fixed plan and no window: the readiness number (RDY-1) is what the student works to raise.
- **TST-2a The teacher's plan (16.12.2026).** With the test, the teacher can set a plan: up to 12 days before it, each with a **practice test** or a **simulation** (one a day, none in the past, all before the test). "✨ הצעה אוטומטית" fills a practice test every week (counted back from 9 days before), simulations 7 and 3 days before and a practice test 2 days before (the ones not past, at most 12). A test set without a plan gets this plan from the day it is set, so the student learns on it from the start (`realtests.suggested_plan`); an empty plan means none. Moving the test earlier drops the days after it. On a planned day the student's daily mission is that activity: home's readiness shows "👉 היום בתוכנית", the test's page says "היום: מבחן סימולציה (או N סבבים)" and outlines its button, handing it in that day keeps the day's stars whatever the answers (`forecast.stars` `met`), the 18:00 reminder names it and links to it, and the test's page lists the plan with ✓ for what was done. The teacher's test row lists the plan with how many students did each past day. Stored in `m2_tests.plan` (migration `20261216090000_m2_test_plan.sql`); before it a test has no plan and everything else works.
- **TST-3 Home screen.** The home screen shows the nearest test in one compact block. It has the readiness number with its level and the days left (a link to the test's page), a thin bar, and two buttons, **📝 מבחן תרגול** and **⏱ מבחן סימולציה**. Each button shows the most it can add to the number now ("+30", "+60").
  When several tests are coming up, the block is the **closest** one; the others are on its page.

### 4.11 Exercise tests (מבחן תרגול) (EXT)

- **EXT-1 On request, in three modes.** The student asks for a practice test on the test's page and picks a mode:
  - **balanced (מאוזן)**: all the covered material evenly;
  - **focused (ממוקד)**: 15 questions only from the "weak" skills;
  - **manual (בחירה ידנית)**: the skills the student checks.

  An open practice test of the same mode resumes; a manual one is always new.
- **EXT-2 Teacher can assign one.** The teacher can send an exercise test to the whole class as an assignment (built with the assignments, stage 6): it shows in "המשימות שלי", opens the exercise test and counts as done when the student has taken it; it is not handed in as a picture.
- **EXT-3 Retakes.** The student can take as many practice tests as they like. Each draws the least-used questions first.
- **EXT-4 Like the simulation.** Exercise tests have the same number of questions as the simulation (that is, as the real test, TST-1) but no time limit,
  mix questions from all covered lessons, and do not show the skill name. Feedback comes **only at the end**, not after each question.
- **EXT-5 Question mix.** A balanced test spreads its questions over all covered skills, not-started ones included. A focused test takes them only from the "weak" skills, one per skill round after round. A "weak" skill is one that lost points in this test's practice tests or simulations, or one in the "learning" state.
  A manual test takes them only from the skills the student picked.
- **EXT-6 Result links back.** After an exercise test, the system shows the weak skills it found and links each one to its star on the path.
- **EXT-7 Grades on the server.** Exercise test grades are computed and kept on the server.

### 4.12 Simulation test (מבחן סימולציה) (SIM)

- **SIM-1 On request, no choice.** The student can ask for a simulation at any time, as many times as they like (an open one resumes). The student has no control over its material.
- **SIM-2 Like the real test.** The simulation covers all the lessons of the real test, with the number of questions and the time limit the teacher set for it (TST-1),
- **SIM-6 Medium and up, harder in the simulation.** Practice tests (balanced, focus, by choice) take medium and hard questions only, 40% of them hard (spread over the test); the simulation 1.5 times as many hard ones (60%). Easy questions come in only when the material has too few others to fill the test; when it has too few hard ones, medium ones fill in.
  no skill names, and no feedback until the end.
- **SIM-3 Written, like a real exam.** The simulation has no choices. Each question is answered on its board; when the right answer is a plain number (5, x = 5, 70°, 1/4) a box takes the final answer too. After the hand-in it is **בבדיקה**: the AI checks each board (it gets the right answer, which the student never sees, and the typed answer) and gives full, half or no points; an empty board is 0. The grade, the readiness gain, the review list and the mistakes round come once it is checked. The teacher sees each board with the right and typed answers and the AI's verdict, and their points replace the AI's; their check is final. Without the AI the simulation waits for the teacher.
- **SIM-4 Server timer.** The timer is kept on the server, so refreshing or closing the app does not reset it. The grade is stored on the server.
- **SIM-5 After the simulation,** the result lists the skills that lost points (they feed the focused practice test, EXT-5), offers to answer the wrong questions again, and shows what the simulation added to the readiness number (RDY-5).

### 4.13 Grades and readiness meter (GRD, RDY)

- **GRD-1 One scale.** Every grade (quiz, exercise test, simulation, assignment) is a whole number from 0 to 100. In a multiple-choice quiz or test every question is worth the same, and the grade is the share of right answers, rounded. In the written simulation (SIM-3) a question is worth 1, ½ or 0 points and the grade is their share.
  Teachers' grades for assignments are on the same scale.
- **GRD-2 When time ends.** Only the simulation is timed. When its timer ends it is submitted as it stands, and unanswered questions count as wrong.
  Leaving the screen does not stop the timer.
- **RDY-1 Readiness meter.** For each upcoming test, the system shows the student (and the teacher) one **readiness number from 0 to 100**, with its level and a bar. Levels: 0–39 "מתחילים", 40–69 "בדרך", 70–84 "כמעט שם", 85–100 "מוכנים". Beside it, the app shows the points to the next level.
- **RDY-2 Deepening, then tests.** Deepening sets where the number starts: the share of the test's skills mastered (0–100) closes 20% of the gap from 0, so all of the material mastered starts it at 20. Then each handed-in practice test or simulation, oldest first, when its grade is above the number:

  `number = number + GAIN × (grade − number)`

  GAIN is 0.6 for a simulation, 0.3 for a practice test and 0.15 for a manual practice test.
- **RDY-3 Never down, never above the grades.** A grade at or below the number changes nothing, so the number never drops, and it can only approach the grades actually earned.
- **RDY-4 The number explains itself.** The test's page says how to raise it: mastering the test's skills in deepening raises the start (up to 20, with how much it gives now); a practice test closes 30% of the gap, a simulation 60%, a manual one 15%; a lower grade does not lower it.
- **RDY-6 Forecast grade (הציון הצפוי).** For each upcoming test, a forecast of the grade "if the test were today", from everything the student did on its skills: each skill's chance of a right answer starts from its state (not started 30%, learning 50%, mastered 85%) and moves with the latest answers on it (the newest weigh most; answers in practice tests and the simulation weigh double); a mastered skill stays at 75% or more and a faded one loses a tenth. The forecast is the mean over the test's skills, with a range that narrows with practice (±25 with no answers). It is honest: right answers raise it, wrong ones lower it. The student sees it as a game, in place of the readiness number on home (the readiness number stays on the test's page): until 15 answers on the test's material, "מגלים את הליגה שלך" with a bar that only fills and no grade (as placement matches in games: a low first guess is never shown); then a league by the forecast (🌙 ירח below 55, 🪐 כוכב לכת 55, ⭐ כוכב 70, 🌌 גלקסיה 85) with the points to the next one and a bar across the league; the student never sees the forecast grade itself (a low number discourages), only "+N" when it rose. The reveal and every move up are cheered; a league is kept through a dip of under 3 points; a drop is shown quietly. It shows after every lesson round and on the test's page; only the teacher's tests tab shows the numbers (the grade and its range).
- **RDY-5 Make raising it rewarding.**
  - The number counts up from the last visit with a "+N" badge.
  - Every button to a test shows the most it can add now.
  - A test's result opens with its gain (a big "+N" and the bar growing), "🎉 רמה חדשה" when the level changed, the points to the next level, and buttons to another simulation or practice test.
  - The test's page lists every test handed in with its grade and what it added.

### 4.14 Handwritten answers and phone photos (ANS, PSH)

*Reference: `static/answer-scans.js`, `app/answer_scans.py`, `app/answer_routes.py`, `app/answer_cleanup.py`, `app/push.py`, `static/service-worker.js`.*

- **ANS-1 Handing in a written answer.** A written answer is handed in as a picture: from the smart board (BRD-10), or by photographing the paper. On a phone the camera opens;
  on a computer the student uploads an image or asks their own phone to take the photo (ANS-2).
- **ANS-2 Photo request to the phone.** The computer creates a photo request for one answer. The student's phone, signed in to the same account, shows the request's window with a **4-digit code**
  that the student matches against the computer; the student photographs the answer there. The computer shows the request's state: waiting for the phone, uploading, received, failed, expired or replaced by a newer request.
  A request expires after a while and a newer request for the same answer replaces an older one.
- **ANS-3 Where the pictures live.** Answer pictures are kept in private storage tied to the account and are read only by the server. The server removes, every hour, pictures no answer refers to.
  Pictures are kept until the end of the school year (31 August) and then removed; the grade and the teacher's comment stay. A teacher of the class, a manager or a developer can delete a student's pictures earlier on request.
- **PSH-1 Notification to the phone.** A phone can turn notifications on. When the computer asks for a photo of an answer, the phone is notified even if the app is closed; tapping the notification opens the app on the request's window.
- **PSH-2 Which devices.** Only phones subscribe; the computer that made the request gets no notification. A subscription the push service no longer knows is deleted. On an iPhone, notifications work only from the app added to the home screen (iOS 16.4 or later).
  The server's push key is a setting; changing it drops every subscription, and each phone turns notifications on again.

### 4.15 The AI (AI)

*Reference: `app/math_photo.py`, `app/answer_grading.py`, `app/ai_queue.py`, `app/ai_batches.py`, `app/teacher_ai.py`, `app/ai_usage.py`, `app/teacher_review.py`, `app/homework_grading.py`.*

- **AI-1 Students never call the AI.** A student's request (a photographed problem, or an answer to check) becomes a request in the AI queue of the class's teacher. The teacher looks at the picture and either sends it to the AI or declines it
  with an optional note. The student's page shows the request waiting (it looks for the answer every few seconds while it is open), and then its result or the teacher's note. The student can cancel a waiting request.
  A student has at most 5 requests waiting at once and at most 20 photos a day.
  A student in more than one class chooses which teacher a request goes to, defaulting to the teacher of the class with the nearest upcoming test and then to the one used last. The request counts against that class's budget.
- **AI-2 Who sends straight.** A teacher or a developer sends without the queue when the request is their own. Everyone else's requests wait in the queue; a teacher sees the queue of their classes' students and a developer sees every queue.
- **AI-11 How it runs.** A send marks the request "processing" and returns at once; the AI is called from a small background pool and the pages look again every few seconds while open. After a server restart, requests that were being processed wait again. A help photo is stored privately like an answer picture and is deleted when the AI has answered, or the request is declined or cancelled; after a failure it is kept for the retry. Settings: `ANTHROPIC_API_KEY` (without it a send fails with "missing key") and `MATH_MODEL` (optional).
- **AI-3 Photographed-problem help.** The student photographs a problem. The AI reads it and solves it, and answers in a fixed shape: the problem as it read it (so the student can check the reading), the solution as steps, each with a **hint** that does not give the step away and the step itself,
  the final answer, and the skill on the path that the problem practises (linked to its star). The page shows the hints one by one, and the steps and the answer only when the student asks for them. The photo is sent to the AI and is not kept.
  The AI is told the subject (the subject of the skill the student was on, or of the home the photo was sent from) and gets only that subject's skills, so it names a skill of that subject. Math keeps its own wording.
- **AI-4 Checking handwritten answers.** The AI checks a saved handwritten answer against the question as it was when the student answered it (a stored copy, so later changes to the bank do not change an old grade), and returns a score and a comment.
  This is a **suggestion** to the teacher. Where an answer's score is used, the teacher's score wins over the AI's. The AI's check is never edited: the teacher's review is kept next to it, the latest review counts, and older ones stay as history.
- **AI-5 Asking the teacher to look again.** A student who disagrees with a check asks the teacher to look again; there is at most one open request per answer and five per student. Saving a review closes the request.
- **AI-6 Budgets.** Each class has a daily number of AI checks of its students' work (CLS-2), counted by the Israel date and taken in one step in the database, so two batches at once never pass it. A check that fails, or whose picture the AI could not read, is given back.
  A teacher also has a personal allowance of 3 AI requests a day for their own use (a problem they photograph, an answer of their own they check, or a student's request they send). Developers have no limit. Students are not counted.
- **AI-7 Batches.** A teacher can send every pending check of one scope in a single action, oldest first: one assignment's submissions, or the single answers waiting. When the budget is short it sends what is left and the rest stays pending for the next day.
- **AI-8 When the AI fails.** The people who can fix it (the teacher who sent it, a developer) see what happened and what to do for each cause: missing key, invalid key, no permission, model not found, no credit, rate limit, overloaded, no connection, refused, cut short, or an unusable answer, with the technical detail.
  The student sees a short "try again later".
- **AI-9 Usage and cost.** Every AI call records its tokens and an estimated cost. Developers can see the totals (DEV-4).
- **AI-10 Privacy.** The AI is **off for a class** until a manager switches it on for that class, which the school does only after it has confirmed that families agree to an outside AI looking at their children's work.
  A student of a class with the AI off sees no AI buttons. Nothing that names a student (name or email) is sent to the AI: only the picture and the question. Before a first photo the student sees a reminder not to write their name or personal details in it.

### 4.16 Student screens (STU)

A tab bar at the bottom of the screen leads between them: home, path (named "העמקה": going deeper, skill by skill), submissions (STU-7), grades, collection and review (STU-8).

- **STU-1 Home** (15.12.2026) is two things only. (1) **Today's skill**: one big button to a skill of the lesson the curriculum dates put the student in today (the current lesson, else the next): one in learning, else not started, else fading; it opens the skill's practice (`#/skill/…`), with "הנושא עכשיו: <lesson> · m/t מיומנויות". Without dates it is the path's next skill; with every skill mastered, a crown. (2) **Readiness**, only when the nearest test is 14 days away or closer: the readiness number, its level, the days left and "התוכנית done/total", and under it **today's step of the plan**, straight to it (or "✓ היום בתוכנית בוצע"). The plan is one plan for the test, day by day (`home.js planDays`), from the first day counted (`forecast.daily_log`, up to two weeks back) to the day before the test: on a day the teacher's plan has a practice test or a simulation, that; on every other day a **practice for the test**: the daily mission (a round of 10 answers a day, two in the last week, three in the last three days: `forecast.mission_rounds`) in the test's lesson that adds the most to the forecast grade (`forecast.boost`, else its first lesson), done when that day's answers reach it. Tapping the readiness opens it (`plansheet.js`): the days gone by folded with how many were done, then today (👉) and the days to come; each day ✓ done, — missed or ○ to come, and every day's step can be done now with its button ("להתחיל" today, "להשלים" a missed day, "להקדים" a coming one, "שוב" a done one), and "בוצעו X מתוך Y ימים". **A daily proof** (16.12.2026): when a lesson of the test has a written worksheet with reference answers (the parallelogram's בני גורן proofs), every practice day from 16.12.2026 on also has one proof, beside the round, and the day is done when both are (`realtests.proof_pool`, `card()["proofs"]`). The proof of a day is made on asking (`POST /api/tests/{id}/daily-proof` with the day: the one already made for that day, else the next worksheet question not given yet; any day before the test, so a missed day is made up and a coming one done early) as a photographed question without a picture (`photoq.py`: state ready, the claim/reason table, the figure and the book's page and exercise kept in `review`), solved in its table and checked by the AI against the reference answer like any photographed question. Home's step today has two buttons ("🎯 סבב", "✍️ הוכחה"), the plan a ✍️ button on each day whose proof is not checked yet, with its grade when it is. Without the AI it is refused (503); when the worksheet is used up, the days left need the round alone. Since 17.12.2026 it is **a written question**, not only a proof: the algebra and quadratics lessons have their own worksheets (a unit's `sheet`, original questions with a reference answer and steps: t 8, t2 9, q 8, q2 8, r 8), solved on the board with a final-answer box where the answer is a number and checked by the AI the same way; the parallelogram's proofs keep the claim/reason table. The test's lessons take turns (the first question of each lesson, then the second...), and home and the plan say "שאלה כתובה". Everything else moved: the lessons' rounds, the play button, completing the lessons left, the catch-ups and a link to each coming test (the far ones too) to the העמקה tab (the path); the week's investment to the grades tab; the stars, the daily mission and "איך מעלים את הציון" to the test's page. A lesson's round and closing the gaps open over the path and return to it. The welcome sheet on a new visit is gone.
  **The week's investment (16.12.2026).** Home shows "💪 השקעה השבוע: N/100" folded under the lessons: the last 7 days' active days (5 for 40 points), minutes (90 for 35) and answers (70 for 25), as the teacher's card (`progress.investment`), read from that week alone. Opened, it lists each part with its target. It shows effort, not ability, so it climbs with every day of practice.
  **A photo of the work in the help conversation (13.12.2026).** In a photographed question's help (💬 עזרה), "📷" beside the message box sends a photo of what the student wrote on paper (with the typed words, if any); the AI tutor reads it and says what is right, where a mistake is, and the next step, never beyond the steps already revealed before the check. It counts as one message. The tutor no longer says it cannot see pictures: without one, it asks for a photo with 📷.
  **Photographed questions (שאלה מצולמת).** "📸 צילום" (beside the tests in the test strip, or "📸 צילום שאלה" in the status row with no test) opens a sheet: the student photographs a question with the phone (the 4-digit code, as for an assignment's answer) or from this device; the AI (Gemini) reads it at once (no teacher's approval: at most 5 photos a student a day), keeps its answer and steps for the check, and suggests its skill or "external". The student sees it like any question, may change the skill, solves it on the board (a box for a plain-number answer) and hands in (at most 3 times); the AI gives a grade 0–100, a verdict and feedback on the way; then the full solution shows. After its first check the question waits for the class's teacher (the "AI" tab, "שאלות מצולמות"), who may fix its wording, answer and skill and approve it into the class's bank or reject it; the class's other students solve approved questions from the same sheet ("שאלות מהכיתה"). Without the AI key the button is hidden. Needs the migration `20261125090000_m2_photo_questions.sql`. **Help (עזרה)**: "💬 עזרה" on a photographed question opens a conversation with the AI tutor and a ladder of hints, each lowering the grade the question can still reach (shown): "🧭 איך מתחילים?" (a direction, 90), "👣 הצעד הבא" (the first step 75, each further one 10 less), "📖 הפתרון המלא" (40). A free question costs nothing; before the full solution the tutor guides and never gives the answer or steps not yet revealed; after the check it explains the grade, the board and the solution. At most 15 messages a question and 40 a day; the teacher sees the conversation. When the Gemini key is set, "📸" replaces the old photo help (the teacher-queue sheet) on home and on the exercise screen. Needs the migration `20261126090000_m2_photo_help.sql`. **Display**: the photo shows open above the question (up to 30% of the screen; tap to enlarge, the summary hides it), so the student can compare it with what the AI read. The AI is told to write math as plain symbols (△ ∠ ⊥ ° √ ²) and to copy every given, including what is in brackets; LaTeX it writes anyway (\triangle, \frac, ^\circ, \text …) is shown as those symbols (mathtext.py), also for questions already kept, and an empty "()" is dropped. **Sub-parts (סעיפים)**: a question with sub-parts is read whole (the givens, then each part on its own line, "א. …"), like an exam question: one board for all parts, a final-answer box for each part whose answer is a plain number (with its letter; "∠B = __ °", "BP = __ ס\"מ"), one grade for the whole question (equal weight a part) and a verdict and one sentence of feedback a part. The answer is kept as a line a part; no migration. **Claim/reason table (טענה/נימוק)**: when the AI marks a question as geometry solved by claims and reasons (a proof, or finding an angle or a length by theorems), the student solves it in a table, one for each part: "#", "טענה", "נימוק", three rows to start, "+ שורה" and ✕, a bar of symbols (∠ △ ⊥ ∥ ≅ ∼ ° = ≠ ½ √ ²) that writes where the caret is, and a list of common reasons (with free text allowed). The table is required and the board optional (for a sketch and side calculations). The AI checks each row (the claim, and that its reason is a precise given, definition or theorem) and points to rows by number; "👣 הצעד הבא" fills the next row. The rows stay in the browser while being written; the handed-in table is kept in the question's review and shown to the teacher and the tutor. A classmate's copy from the bank has the table too. No migration.
  **Quick practice (תרגול מהיר, once "תרגול בנסיעה").** A big "⚡ תרגול מהיר" button on home (only when the student's lessons have 10 or more such questions) opens a round of 10 questions that need no board: a student who knows the topic picks the answer in their head within about 30 seconds (a definition, a property, which statement is true, reading a figure or graph, one simple step). They were classified once, by those criteria, into `content/onthego.json` (755 of the bank's 1,050); a worksheet lesson has none until classified. The round has no board button, takes at most 2 questions a skill, puts unmastered skills and the nearest test's lessons first and the least-seen questions first; each answer is a practice answer (mastery, the daily goal, the review list, the forecast). It ends with the score, what was mastered, what to strengthen and "עוד תרגול מהיר". Needs the migration `20261122090000_m2_round_kinds.sql` (which also lets the mistakes round be stored).
  **The simple home (after a UI and a game-design review).** Home is, in this order: the nearest test's card with (1) the days to the test | the estimated grade | the grade tomorrow without today's mission (or, when that loss is a point or less, today's mission in answers; "✓ הציון נשמר" once done), (2) the phase line with today's mission ("📅 יש זמן להתכונן · משימת היום: סבב אחד"), (3) "📈 איך מעלים את הציון?", a hairline, (4) completing the lessons left ("3 שיעורים להשלמה · 30 שאלות · 90+ סוגר שיעור" with "עזרו לי להשלים"; with none, "✓ אין מה להשלים · כל השיעורים בקצב"), (5) practice test | simulation; then (6) the current lesson, the one gold button; and all the lessons folded in one line ("כל השיעורים ⭐ x/72"). Without a test: a quiet line, then (4) and (6). Off home: the stars, crowns, streak and daily-goal chips; quick practice (in the "איך מעלים" sheet); the photographed question and the older photo help (at the top of "הגשות"); new assignments (a count on the "הגשות" tab, ⚠ when one is late); the welcome's strip (the sheet stays).
  **Only the teacher adds tests (15.12.2026; replaces the personal tests below).** A student shares and saves worksheets and homework only: the share's form has no "📅 מבחן"; a message that announces a test is saved as a worksheet or reminder, with the note "את המבחן עצמו מוסיפה המורה". The server refuses saving a test or its material (403) and `POST /api/my-tests` is gone; home no longer offers "המורה הודיעה על מבחן? הוסיפו אותו". The personal tests students added before are shown to no one and deleted by the migration `20261215090000_m2_no_personal_tests.sql`. The paragraphs below on personal tests are history.
  **A test from the teacher's WhatsApp (share.js, shared.py).** Many teachers announce tests in WhatsApp, not in Mathly. On Android, with Mathly added to the home screen, the student long-presses the message (or its photo), taps "שיתוף" and picks "לומדים בכיף" (the manifest's share_target; the service worker, registered on every visit, keeps what was shared and opens #/share). Anywhere, they can paste the message on the same page, reached from home's "אין מבחן קרוב · המורה הודיעה על מבחן? הוסיפו אותו". The AI reads it (feature "notice", at most 10 a day; only the message, today's date and the lessons' names are sent): is it a test, its day, which of the class's lessons. The student checks the day and the topics and taps "הוספת המבחן לבית": a personal test (m2_tests.owner_id), on their home and in their forecast like a class test, its practice tests and simulations included, seen by nobody else (not classmates, not the teacher's lists); its card says "הוספתם את המבחן הזה מהודעה של המורה" and can remove it. At most 6 coming personal tests. Without the AI the same form is filled by hand. A shared photo can instead be solved as a photographed question ("זו שאלה לפתור"). Migration 20261207090000.
  **Worksheets, homework and a test's material from WhatsApp.** What the teacher sends is mostly worksheets, homework and material for a test, as photos or PDFs. Sharing them (one or more photos, or a PDF of up to 10 pages; the page also takes picked files and pasted text) uploads the pages (the student's pictures, kind "page"), and the AI (Gemini, as for a photographed question) reads the message and the pages into a draft kept on the server: what it is (a test, its material, homework, other), a title, the day, the class's lessons, and every exercise with its answer and steps (never sent to the browser before a check). The student picks "📝 שיעורי בית / דף עבודה" or "📅 מבחן" (the AI's guess first) and checks the details. **Homework** goes to "הגשות" under "📩 מהמורה בוואטסאפ" (first when Mathly's teachers gave no assignments), with its due day and "2/8 תרגילים · ממוצע 85"; its page lists the pages (tap to enlarge) and the exercises, each opening as a photographed question on the board with its page above it, graded with feedback and help, and back to the homework when closed. **A test with its material** becomes a personal test whose card keeps the pages and the sample exercises. Exercises from a share do not count in the five photographed questions a day and do not go to the teacher's bank. Removing a personal test removes its material. Migration 20261208090000 (m2_shared).
  **The evening reminder (reminders.py).** At 18:00 Israel time each student whose phone has notifications on gets at most one notification, and only with a reason: a coming test with today's mission not done ("⏳ עוד 5 ימים למבחן · נשארו 16 תשובות למשימת היום. בלעדיהן הציון המשוער יורד מ־85 ל־80."), homework from WhatsApp due tomorrow with exercises left ("📝 שיעורי בית למחר · דף 3 · נשארו 2 תרגילים", opening its page), or, with no coming test, a day without a single answer ("💪 עוד לא תרגלת היום · סבב קצר של 10 שאלות שומר על הקצב"). The server checks every five minutes between 18:00 and 20:30 (a server asleep at 18:00 still reminds when it wakes) and claims each student and day in m2_reminders before sending, so never twice. It needs push on (VAPID_PRIVATE_KEY) and the student's "הפעלת התראות" on "הגשות"; the morning report shows whether push is on and how many phones are subscribed. Migration 20261209090000.
  **The welcome (welcome.js).** On a new visit (the tab's session) home opens a sheet, "שלום! 👋 מה עושים היום?", with two tasks: completing the lessons left (the closing-the-gaps test, with how many questions; the student's screens never say "פיגור" but "להשלמה") or, with nothing left, a compliment ("כל השיעורים בקצב!"); and what raises the readiness for the nearest test most (the best round with its points, else a practice test; without a test, the current lesson). A task tapped opens; "אחר כך" or ✕ closes. A browser driven by tests sees no sheet unless it asks (window.__welcome).
  **Home's big buttons (replaced the next step card).** Under the status line: "▶ השיעור הנוכחי" (the lesson whose date is current, with its date; a round left open comes first; without dates the next lesson), "🧩 השלמת פערים" when lessons are behind, and "⚡ תרגול מהיר" and "📸 צילום שאלה" side by side. The current lesson is not repeated in the lessons below. Without dates, the lessons show the row of six around the next one and fold the rest ("שאר השיעורים"). **Closing the gaps (מבחן השלמת פיגור)**: a practice test (the quiz sheet: answered one by one with no word on right or wrong, handed in, then graded), on the lessons behind the curriculum, the earliest first: 2 medium or hard questions on each skill of each lesson (exam.draw_focus), at most 30 questions (the lessons that do not fit come in the next one); untimed and without the board. After the hand-in each lesson has its own score, and each lesson at 90 or more has every skill marked mastered, so it is completed and no longer behind; "מבחן נוסף על מה שנשאר" draws the ones left. The wrong questions go to the review list (as a practice test's). The home's button says how many questions (2 a skill, at most 30). **On the student's grades page** (ציונים) each closing-the-gaps test handed in is listed ("מבחני השלמת פערים": the date, how many questions were answered if it was handed in midway, the grade and each lesson's score). **The teacher sees it**: the student's card (תלמידים) shows the latest test handed in ("📝 מבחן השלמת פערים · 4.12: 100"), and its details list every quiz and test handed in over the last 30 days (closing the gaps with each lesson's score and ✓ when it closed); the activity view counts it with the tests. Needs the migration `20261128090000_m2_gaps_round.sql`. **Five stars as the hero (replaced the held grade, 9.12.2026; five in halves since 13.12.2026)**: the nearest test's block shows the days left and five stars, not a grade. A test starts with 5 stars (tests set before 10.12.2026 start with 5 on that day); each day the daily mission is done (1 round of 10 answers, 2 in the last week, 3 in the last three days) they are kept; a day with less than half of it done loses half a star while more than a week is left and a star in the last week; at least half done loses half of that (nothing far from the test, half a star in the last week); every two rounds beyond the mission give half a star back (at most 5). Stars move in halves. Partial stars are drawn filled in part. They are counted afresh from the test's start each time (one light read of the answers per day), so each day's change is known. The forecast grade is only on the test's page (and the teacher's), where a card "⭐ הכוכבים שלך" lists what each day of the last two weeks added to the forecast (the grade without that day's answers, handed-in tests and mastered skills against the grade now, with what was done: rounds, quick practice, closing the gaps, practice tests) and what it did to the stars. The 18:00 reminder says how many stars go without the mission. Beside it, what today decides: "✓ הכוכבים נשמרו" once today's mission is done, else "בלי המשימה −1 ★". The days count from the test being set (or 25.11.2026, when this began). The teacher still sees the forecast. **"📈 איך מעלים את הציון?"** (a button in the test block, with how many points the best rounds add) opens a sheet of the ways to raise it, each with what it does and a link to it: today's mission (done, or how many answers are left and the grade tomorrow without it), the rounds that add the most (forecast.boost, a lesson each with its points), closing the gaps (when lessons are behind), a practice test (its answers count double) and the simulation, and quick practice. The phases (📅 more than 14 days, ⏳ 8–14, 🔥 4–7, 🚀 1–3 with a gentle pulse, 💪 the day) set the colours and the mission ("היום: 2 סבבים · 7/20 תשובות"). The test's page keeps the leagues. **Look (after a design review)**: one primary action in gold (the current lesson); closing the gaps a quiet "catch-up" card (a warm edge, no 3D); quick practice and the photo neutral tiles; three blocks (actions, the test, the lessons) 16px apart; the status items plain text and only the assignment chip a pill (44px to tap); the current lesson, when shown below, a quiet one-line row; on a phone the home's header hides the email and fits one row. **Updates reach open apps**: the page asks for its files with the build's version (a hash of the static files) and every answer carries X-Mathly-Build; an app left open after an update reloads itself at the next change of screen. **While the site updates** (the host builds and restarts it), the host answers 502/503/504 without the server's JSON, or the connection fails: the request never reached the server, so the app sends it again (also a change) over about half a minute (1, 2, 4, 8 and 15 seconds) with a note "⏳ האתר מתעדכן, עוד רגע…"; if the update takes longer it says "האתר מתעדכן כרגע. נסו שוב בעוד דקה.". A 503 from the server itself (with its reason) is not sent again, and the sign-in shows its real reason instead of always "שירות ההתחברות לא זמין". **Lighter on the database**: a tab in the background no longer asks for photo requests every 5 seconds (coming back into view, or a notification, looks at once); the held grade counts the day of each answer with one light read on the answers' index (`answers_per_day`), not the m2_daily_practice view, which times every answer.
  When the curriculum gives the lessons dates, the current lesson (the first whose date is today or later) is shown on its own with its date, and the lessons whose date has passed (with how many are behind) and the coming ones are folded under it, each with its count.
- **STU-9 Lesson round (סבב שיעור).** At most 10 questions from the lesson's skills that are not mastered, at most 3 from each (a lesson with one skill left is a round of 3); a lesson with every skill mastered draws 10 from all of them. Instant feedback as on the exercise screen (EX); every answer is a practice answer of its skill (mastery, daily goal, review list). The result shows the score, the lesson's stars, the skills mastered in the round and those one good day away, and each mistake's name and tip; never the right answers.
- **STU-10 The way on the board (הדרך).** Every answer (practice, lesson rounds, lesson quizzes, exercise tests, the simulation) keeps a picture of the question's board when something is written on it; in quizzes and tests a choice needs the way on the board first. The teacher's "בדיקת דרך" tab lists the handed-in quizzes and tests of their students; each question shows the choices (the right one marked), the student's choice and board, and points for the way (automatic, 0, ½, full) that recompute the grade. Work pictures are private to the student and their teachers and follow the answer pictures' retention. After a practice test or the simulation, an AI (Gemini, one request per test, no names) reviews the way per question and the result shows "משוב על הדרך" (a verdict, a feedback line and a tip, never the right answer); the teacher sees it as a suggestion.
- **STU-2 Path:** see 4.4.
- **STU-3 Grades:** all quiz (best grade), exercise test, simulation and assignment grades.
- **STU-4 Collection:** see MST-7.
- **STU-5 Assignments.** The student opens an assignment, works on it (on the smart board, or by photographing paper; ANS-1) and hands it in; they see the teacher's grade and note, or that it was sent back for correction.
- **STU-8 Review tab (חזרה).** Every wrong answer goes to the student's review list: in path practice, in a lesson quiz, in a practice test and in the simulation; a question left unanswered when a quiz or a test is submitted or times out also goes there. A question already in the list is not added again. Answers given before the tab existed are not added.
  The tab says how many questions wait and shows **every waiting question as a card, grouped by skill**: a heading per skill (with its lesson and how many cards it holds), the skills in the bank's order and each skill's cards oldest first; a skill with nothing waiting has no heading. A card is answered in place. A **right** answer marks it done and removes the question (and the skill's heading when it was the last). A **wrong** answer keeps it, names the mistake and its tip (as in EXR-5), never shows the right choice, and offers "נסו שוב"; the right choice is not sent to the page before the answer.
  Redoing a question here is **practice only**: it does not change a skill's mastery, a grade, the readiness meter or a practice round; each right answer counts toward the daily goal (MST-6). An empty list says there is nothing to review.
- **STU-7 Submissions tab (הגשות).** Lists every assignment from the student's teachers, grouped by state: new, sent back for correction, handed in and waiting for a check, and checked (with the grade and note). Each opens its page; one past its due date and not handed in is marked "באיחור". The switch for phone notifications (PSH-1) is at the bottom of this tab, not on home.
- **STU-6 Photo help.** A camera button lets the student photograph a problem (AI-3). Pressing it opens the device's camera or gallery. The picture is shrunk on the device and its metadata is dropped before it is sent
  (JPEG, PNG or WebP). A sheet then shows the student's picture and the request's state, and the hints once the teacher has sent it.
  The button appears in two places, and only for students of a class with the AI on (AI-10):
  - on the **exercise screen**, in the header beside the "?" help; a request made there also tells the teacher which skill the student was on;
  - on the **home screen**, as a card "תקועים על תרגיל? צלמו אותו" that also shows the student's open requests and their state.
  It is not on the path, which stays a clean trail. The sheet says plainly that the teacher sees the picture first, so the student knows the answer is not instant.
  *mathly1 has no visible entry for this today (checked in a local run with sign-in off); this is new UI.*

### 4.17 Teacher screens (TCH)

- **TCH-1 Teacher home.** A teacher's home lists the classes they teach, each with its students and a shortcut to its progress. A teacher does not see the student path as their main screen. A teacher who teaches no class is told that a manager chooses who teaches each class. Each tab of the teacher's screen shows how many items are in it: classes, tests, assignments, and submissions waiting in the inbox.
- **TCH-2 Give an assignment.** The teacher creates an assignment (title, note, due date) and loads its content from:
  - the computer (file upload: PDF or images);
  - a photo taken with the device camera;
  - the smart board: the teacher writes or draws the assignment, and it is saved as the assignment's page(s);
  - one of the written quizzes authored in the bank (QZ-6).
- **TCH-3 Choosing who gets it.** An assignment goes to the whole class (or one class of those the teacher teaches).
- **TCH-4 Inbox and checking.** One inbox lists everything the teacher's students handed in that waits for them, oldest first: assignment submissions not checked yet (a returned one waits for the student)
  and open requests to look again (AI-5). The teacher opens each, sees the AI's suggested score and comment (AI-4) if there is one, gives a grade (0–100) and a note, or sends it back for correction.
- **TCH-5 AI queue.** The teacher sees their classes' AI requests (AI-1), with the picture, and sends or declines each, or sends a whole batch (AI-7). It is an **"AI" tab** on the teacher's screen with the number of waiting requests, and it also has the teacher's own photo help (AI-2) and what is being worked on, what failed and why (AI-8). A student asking to look again (AI-5) appears in the inbox (TCH-4), not here.
- **TCH-6 Tests tab.** The teacher sets a test (TST-1) and sees, for each test, which students have taken a simulation and which have not, and each student's readiness with how many practice tests and simulations they took and their best grades.
- **TCH-7 Class progress, by lesson.** The teacher sees progress **per lesson, never per skill**.
  - Rows: students. Columns: lessons.
  - Each cell is short and shows three things only: a **progress bar** with the percent of the lesson's skills mastered written on it; the student's best quiz (בוחן) grade as a **bare number** (a dash for none, without the word); and, in the current period, a **warning mark** (⚠) when the lesson is behind the curriculum (PTH-11) and not completed. The lesson's state in words (הושלם PTH-10, בלמידה, לא התחילו, בפיגור) is the cell's accessible name, and a completed lesson's bar is gold.
  - Tabs for the period: **Sep–Dec** and **Jan–Jun**. A period shows the lessons of that period (by the lesson's date in the curriculum, PTH-11, else the last month of the bank's month for it), and states as they were at the end of the period (or today, for the current period). The current period opens first.
  - Where: a "התקדמות" tab on the teacher's screen (with its number: the students of the teacher's classes), also reached from a shortcut on each class card; one class at a time, with a picker when the teacher has several. Only the class's teacher and a developer can read it (never a manager or an admin).
  - The table scrolls inside its own frame with the student column fixed; the page does not scroll sideways. A student who has not signed in yet is all "not started".
- **TCH-8 (merged into TCH-7).** The coverage view is the progress by lesson above; there is no separate per-skill heat map.
- **TCH-10 Readiness per student.** For the class's nearest coming test: each student's readiness number and word (RDY), mastery percent, practice-test average and simulation grade, a dash for what is missing; a class with no coming test says so.
- **TCH-9 Roster of my class.** For each class they teach, the teacher can paste email addresses to add students and can remove a student (CLS-3, CLS-5). They cannot change the class's name, lessons, teacher or AI budget,
  and a teacher cannot add themselves as a student. Removing a student does not delete their progress.

### 4.18 Manager screens (MGR)

- **MGR-1 Classes.** The manager's home lists all classes (CLS-7) with a button for a new class, and an editor for creating and changing a class (CLS-2 – CLS-6). When a save is refused (for example the teacher is also one of the students), the editor says why right above the save button, in view, and keeps what was typed.
- **MGR-3 Curriculum.** A tab "תכנית לימודים" lists every published lesson grouped by subject (each subject's lessons in its order), with the bank's month as a hint and a date the manager can set, change or clear (PTH-11).
- **MGR-2 Students.** A list of all students with the classes each belongs to.
- **MGR-4 Subjects.** A tab "מקצועות" lists every subject with its icon and its lessons (draft, published, being prepared or failed), with a form for a new subject, renaming, deleting an empty subject and moving lessons up and down (SUB-1 – SUB-3).

### 4.19 Admin screens (ADM)

- **ADM-1 Roles.** An admin sees the accounts the app knows (students from classes, teachers, managers, admins) and can give an account the role student, teacher, manager or admin, or take it away. The developer role is never given here; it comes only from the app's settings.
  Roles belong to an **email address**, so an admin can type an email that has never signed in and give it a role; the role takes effect at that person's first sign-in.
  The last admin cannot take away their own admin role. A role change shows within 30 seconds.
- **ADM-2 Own access.** A page shows the signed-in account's own roles and permissions.

### 4.20 Developer tools (DEV)

*Reference: `app/prompter.py`, `static/prompter.js`, and the management sheet in `static/math.js`.*

- **DEV-1 Every permission.** A developer can open any class's progress, tests, assignments, inbox and AI queue, as the class's teacher can, and everything managers and admins can do.
  **Suggestions and feedback (הצעות ומשוב).** Everyone signed in has "💡" (הצעה או משוב) in the header: a sheet with the kind (💡 רעיון, 🐞 משהו לא עובד, 💬 אחר) and up to 2,000 characters; the screen they were on goes with it; at most 20 a person a day. The developer's screen has a "הצעות ומשוב" card: the open ones first, each with who (email and roles), when and from which screen, and "✓ טופל" (handled ones fold under "טופלו"). Needs the migration `20261123090000_m2_feedback.sql`.
  **תצוגה ככיתה.** A developer or a teacher who is in no class sees a picker on top of the student screens and can view them as a class (a developer any class, a teacher the classes they teach): its tests, assignments, subjects and photo help, as its students see them. Progress, stars and readiness stay their own. A student cannot pick another class.
- **DEV-2 Prompter (פרומפטר).** A developer writes or pastes a text and shows it full screen as a scrolling teleprompter. Saved texts (a title up to 120 characters; up to 200 texts) belong to the account and are on every device; what is being edited is also kept in the browser, so nothing is lost before it is saved.
  Keys: space starts and stops, ↑/↓ change speed, +/− change size, M mirrors, F is full screen, Esc leaves; the mouse and a presentation remote work too.
  A saved text can have an **outline (ראשי פרקים)**: on request the AI rewrites the text as the same slides with two to four very short topic reminders each, once; it is kept with the text and can be edited. Changing the text without sending an outline drops the outline, so a stale one is never shown.
  In Mathly2 the prompter is a card on the developer's home, below the activity chart: the saved texts (last changed first), the editor (title, text, outline), and save, delete, new, show the text or the outline full screen, and "ראשי פרקים עם AI". A text is up to 100,000 characters and an empty title is the first line. The outline's AI usage is recorded as `prompter`. Needs the migration `20261119090000_m2_prompter.sql` (the table `m2_prompter_texts`; it also lets worksheet drafting's usage be recorded).
  **Libretto (ליברטו).** A text whose first line is "Libretto" is shown for following an opera from the audience: one line at a time, the Italian above the English, dim amber on a black screen with no buttons, moved on by a tap, the space bar or a presentation remote, never by itself. A line is `NAME: Italian || English`; Act/Atto/Quadro lines are headings. The brightness and size can be changed, and the place in each libretto is kept. A button on the card adds Puccini's La bohème (Italian by Illica and Giacosa, 1896, public domain, from opera-guide.ch; a new English translation; stage directions left out) as a saved text: `mathly2/static/libretti/la-boheme.txt`.
- **DEV-3 Lab (מעבדה).** A developers-only area for testing and development tools. In mathly1 it is an empty page that says tools will be added; the same here, until the first tool is chosen.
- **DEV-4 AI usage.** A page shows the AI's calls and estimated cost (AI-9): by day, by class and by kind of call.
- **DEV-5 System status (מצב המערכת).** The developer's home starts with a status card: one overall state (תקין, שימו לב, תקלה), the running version (short commit) with the change's name (its commit title), the date of the last update and when the server started, and one row per part: the database (asked directly, with how long it took), sign-in, the question bank, AI help, phone notifications, answer pictures and the hourly cleanup. A key is reported as set or not set, never shown. A row "טבלאות במסד הנתונים" asks the database for every table, view and column the recent migrations add and names the migrations still to run; a row says whether the Gemini key (photographed questions, the check of the way) is set. The morning report carries the same list (`schema_missing`). "בדיקה מחדש" checks again.
  The Hugging Face sync writes the version, its date and its title (`mathly2/version.json`) when it deploys; a local checkout reads them from git.
- **DEV-6 Activity (פעילות).** Below the status card, a chart shows how many different people were active on each of the last 7 days (or 30, by a toggle), oldest on the left: active means they answered a practice question or started a quiz or a test that Israel day. Above it: today's count, the number of different people over the range, and the range's practice answers and started quizzes and tests. Each column shows its day's numbers on hover or focus, and the same numbers are in a table. Only counts are shown, never who. Needs the migration `20261116090000_m2_activity.sql` (the view `m2_activity`).
- **TCH-CARDS Students as cards (תלמידים).** The progress tab opens on "תלמידים": a line for the class (how many practised this week, the average investment, the average readiness and the days to the nearest test), then a card a student (one column on a phone, two or three on a computer), sorted by "צריכים תשומת לב" (the lower of investment and readiness first), investment, readiness or name. Each card: the investment score and the readiness (the forecast grade for the class's nearest test) big and coloured by level, and the week in one line (exercises, percent right, time, active days, a bar a day), with "לא נכנס/ה" and "⏰ N בפיגור". The investment score (0–100) is the last 7 days: active days (5 for 40 points), time (90 minutes for 35) and exercises (70 for 25), each up to its target. A tap opens the student's sheet: the investment's parts against their targets; the readiness (the forecast with its range, mastery of the test's material, the best practice test and simulation, the readiness index); the last 7 days day by day and the totals since the school year began; the lessons behind and started (the rest counted in one line). From `GET /api/classes/{id}/students` (progress.py class_students). The other views (לפי שיעור, מוכנות למבחן, פעילות) stay.
- **TCH-PARENTS Parents (הורים, 14.12.2026).** A parent follows one student's progress and investment, read only. The student's teacher adds the parent's email at the end of the student's sheet ("👪 הורים": the parents with ✕, and an email to add; at most 4; not the student's own email). From their next sign-in (a Google account with that email, within half a minute) the parent has the role "הורה" and its screen: each child linked to them with, for each class the child is in, the same card the teacher sees (investment, the last 7 days, readiness for the nearest test, the last test handed in) and its sheet (without the parents box). A parent sees no other student, cannot practise and changes nothing; a parent with no other role is not a student. Removing the link takes the role and the child away. From `GET /api/parent/children` (parents.py, progress.student_cards for that student only); the teacher's `GET/POST/DELETE /api/classes/{id}/parents` (the student by email; only a student of a class they teach). Needs the migration `20261214090000_m2_parents.sql`; before it, no one is a parent and sign-in works as before.
- **TCH-ACT Activity (פעילות).** The progress tab has a third view, "פעילות" (the class's teacher, and the developer for every class): for each student, over the last 7, 14 or 30 days, the exercises (every practice answer: the exercise screen, rounds, on the go, the review), the estimated time, the active days and the share right; since the school year began, the exercises and the time; the last active day; the days as small bars, which open a day-by-day table (exercises, right, time, quizzes and tests handed in). Time is an estimate: within a day, the gap since the previous answer counts up to 3 minutes, a gap of more than 5 minutes is a break and the first answer after it counts 1 minute; a quiz or test counts from its start to its hand-in (at most 2 hours). The most active students come first. Needs the migration `20261124090000_m2_daily_practice.sql`.
- **DEV-7 Morning report (דוח בוקר).** `GET /api/dev/report?day=` (yesterday by default) gives one Israel day in counts only: practice answers and how many were right, the people who practised, the rounds, quizzes and tests started and finished by kind, each class's students, active students and answers, and the week up to that day. The developer reads it, or a scheduled job with `Authorization: Bearer <REPORT_TOKEN>` (a secret in the Space's settings; without it only the developer can). **Connecting with sign-in (14.12.2026, as in ihki)**: `/mcp` is the same server for a client given only its address: without a token it answers 401 with `WWW-Authenticate: Bearer resource_metadata=".../.well-known/oauth-protected-resource/mcp"`, which names Supabase's OAuth 2.1 server (`<SUPABASE_URL>/auth/v1`); the client registers itself, the teacher signs in with Google and approves on `/oauth/consent` (Hebrew; only a teacher or a developer, checked by `/api/oauth/eligibility`), and the token is checked with Supabase and the roles decided afresh on every call (a removed role stops it at once). A teacher reads only the classes they teach; a developer every class; a student or a parent cannot connect. A fifth tool, `get_class_students`, gives the teacher's cards (investment, readiness, lateness, catch-ups, tests handed in); `get_student_progress` adds the five stars of the student's next test, the investment, catch-ups and the parents. Supabase (Authentication): the OAuth server on with dynamic client registration and the authorization path `/oauth/consent`; the Site URL the app's address (and it among the redirect URLs, for the consent page's Google sign-in); an asymmetric signing key. `MCP_PUBLIC_URL` overrides the address (default: the Space's host). A scheduled task sends the developer a summary every morning.
- **DEV-8 Progress over MCP.** `POST /api/dev/mcp` is a read-only MCP server with the tools `list_classes`, `get_class_progress`, `get_class_activity` and `get_student_progress` (one student by email, in each of their classes), giving what the teacher's progress and activity screens give. The developer calls it, or an MCP client with `Authorization: Bearer <MCP_TOKEN>` (a secret in the Space's settings; without it only the developer can). **Connecting with sign-in (14.12.2026, as in ihki)**: `/mcp` is the same server for a client given only its address: without a token it answers 401 with `WWW-Authenticate: Bearer resource_metadata=".../.well-known/oauth-protected-resource/mcp"`, which names Supabase's OAuth 2.1 server (`<SUPABASE_URL>/auth/v1`); the client registers itself, the teacher signs in with Google and approves on `/oauth/consent` (Hebrew; only a teacher or a developer, checked by `/api/oauth/eligibility`), and the token is checked with Supabase and the roles decided afresh on every call (a removed role stops it at once). A teacher reads only the classes they teach; a developer every class; a student or a parent cannot connect. A fifth tool, `get_class_students`, gives the teacher's cards (investment, readiness, lateness, catch-ups, tests handed in); `get_student_progress` adds the five stars of the student's next test, the investment, catch-ups and the parents. Supabase (Authentication): the OAuth server on with dynamic client registration and the authorization path `/oauth/consent`; the Site URL the app's address (and it among the redirect URLs, for the consent page's Google sign-in); an asymmetric signing key. `MCP_PUBLIC_URL` overrides the address (default: the Space's host). **Tests (16.12.2026):** a sixth tool, `get_class_tests`, gives a class's tests as on the teacher's tests tab (the coming ones, or every one with `past`): date, lessons, length, the plan of practice tests and simulations with how many did each day, and each student's forecast and readiness. `/api/dev/mcp` also takes the key in its own header, `X-MCP-Token`, for a client that already sends another key to the app.

## 5. Non-Goals (Out of Scope)

- Subjects other than math (the subject cards are built for them, but only math has content).
- Locked lessons or a forced order of lessons.
- Mastery that really decays: a faded star is only a cue (MST-8).
- Worked-example and faded-example stages before practice (the help button's explanation and solved example replace them).
- A one-time summary quiz (בוחן מסכם).
- Grading the real school test or importing its grades; a calendar of school tests (the teacher's test, TST-1, replaces it).
- Spaced-review cards, misconception-pattern cards, a teacher's preview of the student screens, monitoring dashboards, and a video library.
- Student-to-student features (chat, leaderboards).
- Students calling the AI directly.

## 6. Design Considerations

- Hebrew, right-to-left. Works on phones first; the teacher, manager, admin and developer views (progress by lesson, classes, roles) must also work well on a computer.
- The look follows the path's "sky" theme: a dark-blue night with aurora and starlight accents, gold for mastery, and an owl mascot that perches on the next skill. The app is always dark, as mathly1 is: the page background is a dark night with two soft glows and small fixed stars; it does not move. There is no light mode.
- A button whose action takes longer than about a third of a second shows it (a spinner, a second press ignored), everywhere in the app; with reduced motion it shows "…".
- Math is written in `$…$` text in the exercise bank; the app must render it as formulas.
- State and result never rely on color alone: every state has a symbol or a word (stars, progress cells, feedback).
- Mastered skills must look clearly different from "learning" and "not started" ones.
- Touch targets are at least 44px. Animations (stars, celebrations, comets) respect the device's reduced-motion setting.
- The "one task for today" on home is a single, obvious button.
- The smart board works with touch, pen and mouse, and keeps working when the device rotates.

## 7. Technical Considerations

### 7.1 What is kept as files

**Exercise bank** – `app/math_algebra9.json` (9th grade algebra/geometry):
- `units`: 24 lessons (id, name, month, and for 4 of them a written `quiz` of four questions with points, 45 minutes and the skills each question tests; used as assignable material, QZ-6).
- `skills`: 96 skills (id, lesson, name, short name, description, prerequisites, month, `questions`).
- `questions`: 1,050 multiple-choice questions, 410 with a geometry figure and 53 with a graph. Each wrong choice has a `mistake` id. One skill (`a_30_side`) has no multiple-choice question, only an open-ended `sample` question.
- `mistakes`: 244 mistakes, each with a name and a tip; 40 also name a skill to go back to (`back`).

**Smart board** – `static/math-board.js` (the board), `static/board-math.js` (typed math on the board) and
`static/vendor/mathlive/` (the math keyboard library, MIT license, loaded by board-math.js).
It exposes `window.MathlyBoard` and turns a sketch into a picture for handing in.

### 7.2 Behavior to port from mathly1

Rebuilt, not copied as a whole; read the places named in each requirement group. The notes in this document come from reading mathly1's code; the one claim also checked by running it (locally, sign-in off) is that mathly1 has no visible photo-help entry.

| Area | Where in mathly1 |
|---|---|
| Sign-in page and session | `static/index.html`, `static/math.js` `boot()` |
| Roles and permissions | `app/access.py`, `app/auth.py` |
| Classes | `static/math.js` `manageClasses`…, `app/main.py` `/api/classes` |
| The path, stars, fading, comets | `static/math.js` `pathView`, `orbitRing`; `static/math-sky.js`; `static/math.css` |
| Exercise screen | `static/math.js` `open`, `answer`, `choiceButtons`, `figures` (geometry figures and graphs) |
| Handwritten answers and phone photos | `static/answer-scans.js`, `app/answer_scans.py`, `app/answer_routes.py`, `app/push.py`, `static/service-worker.js` |
| The AI | `app/math_photo.py`, `app/answer_grading.py`, `app/ai_queue.py`, `app/ai_batches.py`, `app/teacher_ai.py`, `app/ai_usage.py`, `app/teacher_review.py`, `app/teacher_inbox.py` |
| Prompter | `app/prompter.py`, `static/prompter.js` |

### 7.3 Notes for the build

- **Stack and hosting.** FastAPI (Python), Supabase (sign-in and storage), plain JavaScript modules in the browser, one Docker container run as a **Hugging Face Space**, replacing mathly1's.
  Settings come from, in order, real environment variables, the app's own `.env` if it has one, and the repository's `.env` (the one mathly1 uses, with the same keys); earlier sources win. With Supabase unset, local development uses an in-memory store and a "dev only" email sign-in, and a half-configured server refuses to start.
  The app page and its styles and scripts are sent with `Cache-Control: no-cache`, so after an update every device gets the new version without clearing its cache (an unchanged file is still answered from the cache). The page declares mathly1's icon (`static/icons/`), shown in the browser tab.
  The server reads the same fact once per request, makes independent database reads at the same time, and reuses its connections: a student's screen waits for the database at most 3 times in a row and a practice answer at most 4 (each call to a remote database costs about 0.4 seconds).
  The server remembers the classes, their students, the roles, the tests and the assignments for at most 30 seconds (`MATHLY_CACHE_SECONDS`, 0 turns it off) and forgets them at once when the app changes one; a screen opened again shows what it last knew and refreshes it, without redrawing over something being typed. One server process is assumed.
  Further settings: the AI key and model (`ANTHROPIC_API_KEY`, `MATH_MODEL`), the push keys (`VAPID_PRIVATE_KEY`, `VAPID_SUBJECT`), the private bucket for answer pictures, and the teacher and developer email lists.
- **Server decides.** Correctness of answers, the date of each answer, mastery, grades, the budgets, and the simulation timer are decided and stored on the server.
  Grades that matter cannot be changed from the device.
- **Content gaps in the bank.** The app needs content the bank does not have yet:
  - nothing for lesson quizzes: they are drawn from the existing questions (QZ-2);
  - one skill has no multiple-choice question;
  - a **solved example for the help button: none of the 96 skills has one** (every skill has an explanation; the single `sample` is an open question);
  - a skill to go back to for 204 of the 244 mistakes;
  - enough questions per skill for "a different question" and for retakes that draw new questions.
  A drafting tool can write solved examples with AI for a teacher to approve.
- **Database problems.** When the database cannot be reached, or refuses a request that is not a conflict the person caused, the person sees a message saying so, with a hint that migrations may be missing, and the reason goes to the server log. It is never reported as a different problem, such as a name already in use.
- **Start empty.** The app starts with no students, classes or progress; nothing is imported from mathly1.
- **Fallback to mathly1.** mathly1's database must keep working untouched, so the Space can be switched back to mathly1 and its students find their data as they left it.
  The app therefore only **adds** its own tables (named with an `m2_` prefix, as the migrations do) and never changes, empties or deletes any table, policy or storage bucket that mathly1 uses.
  Sign-in accounts are the Supabase project's, so the same Google accounts work in both. mathly1's code stays in the repository (tagged) so its image can be redeployed.
  mathly2 uses mathly1's Supabase project, with the `m2_` tables beside the old ones. Before the Space is switched, mathly1's own uncommitted work is committed and tagged so the fallback is exactly what ran before.

## 8. Success Metrics

- ≥ 90% of students take the simulation test before each real test.
- On test day, students have mastered on average ≥ 80% of the covered skills.
- ≥ 75% of students take both exercise tests before each real test.
- Teachers open the progress view at least once a week.
- The AI's estimated cost stays within each class's daily budget on every day.

## 9. Open Questions

None. Every question raised so far is decided below; new ones are added here as they come up.

### Decisions already taken

- Math only. The app starts empty (no data import). Google sign-in.
- A real test defaults to 12 questions and 45 minutes. The calculator is allowed in quizzes, exercise tests and the simulation.
- A class's teacher adds and removes the students of their own class; managers do everything else about classes.
- The developer lab starts empty.
- The app runs as a Hugging Face Space, replacing mathly1. **mathly1's database is kept unchanged** so the Space can be switched back to mathly1 at any time (see 7.3, Fallback).
  mathly2 uses mathly1's Supabase project, with its own `m2_` tables beside the old ones.
- Lesson quizzes are 10 multiple-choice questions drawn from the bank, 15 minutes, 0–100; the four authored written quizzes become assignable material.
- Readiness is one 0–100 number from mastery (50), exercise tests (20) and the simulation (30), capped at 80 until the simulation is taken.
- Photo help has two entries (exercise screen and home), is routed to a teacher the student chooses when they are in several classes, and works only in classes where a manager has switched the AI on.
- Roles are keyed by email, so an admin can give a role before the person's first sign-in. The Hebrew role names are מנהל כיתות (manager) and מנהל הרשאות (admin).
- The first comet arrives with the first daily goal reached.
- Answer pictures are kept until 31 August of the school year; no names or emails are sent to the AI.
- A class's teacher is never also one of its students: a refused save says why, in view, and keeps what was typed.
- Settings are read from the environment, then `mathly2/.env`, then the repository's `.env`.
- Five roles: student, teacher, manager (creates classes), admin (gives roles to accounts, sees no learning data), developer (everything and the developer tools).
- Mastery is the 3-correct-on-2-days rule with no decay; fading stars are only a visual review cue; the worked-example and faded-example stages are not part of the app.
- The AI is always reached through the teacher; a class has a daily budget.
- Stack: FastAPI + Supabase + plain JavaScript, in this repository, new folder.

## Appendix A. OpenSpec changes and capabilities

The OpenSpec plan in `openspec/changes/` follows this table: one change per stage, built and archived in order. Each capability belongs to exactly one change.
Screens for the student, teacher and manager: `docs/mockups/mathly2-screens.html`.

| Stage | Change | Capabilities | Requirements |
|---|---|---|---|
| 1 | `rebuild-foundation` | `app-basics`, `accounts-and-classes`, `exercise-bank` (existing, modified) | 6 and 7.3 (look, server decisions, fallback), ACC, ADM, CLS, MGR, TCH-1, TCH-9, BNK |
| 2 | `add-learning-core` | `skill-mastery`, `exercise-screen`, `learning-path`, `smart-board` | MST-1 – MST-5, EXR, PTH (without the quiz node and the daily goal), BRD |
| 3 | `add-rewards` | `rewards` | MST-6 – MST-8, CMT, PTH-6 |
| 4 | `add-lesson-quizzes` | `lesson-quizzes`, `grades` | QZ, GRD, STU-3 |
| 5 | `add-test-readiness` | `real-tests`, `test-countdown`, `exercise-tests`, `simulation-test`, `readiness-meter`, `student-home` | TST, TCH-6, EXT, SIM, RDY, STU-1 |
| 6 | `add-written-work` | `written-answers`, `assignments` | ANS, PSH, TCH-2 – TCH-4, STU-5, QZ-6 |
| 7 | `add-ai-help` | `ai-help` | AI, STU-6, TCH-5 |
| 8 | `add-class-progress-views` | `class-progress-views` | TCH-7, TCH-8 |
| 9 | `add-developer-tools` | `developer-tools` | DEV-1 – DEV-4 |
| 10 | `launch-on-space` | none (operations only) | 7.3 Fallback |
