# AMC Guide

## AMC 10, AMC 12 & AIME prep

AMC Guide is a study site for the American Mathematics Competitions, in the spirit
of amcstep.com: tagged practice problems, a review log that brings mistakes back
on a schedule, timed mock contests, a topic map, a catalogue of every official
paper, a study plan to contest day, and search across all of it.

| Page | Path | What it does |
| --- | --- | --- |
| Dashboard | `/dashboard` | Today's plan, the next problem, projected score vs goal, progress by category |
| Review | `/review` | Weak topics: twelve problems from your four weakest topics (first-try accuracy), drawn from every imported official paper and, when ticked, the AMC Guide and Step mocks, pitched where you get about two in three right, walked one after another (`backend/amc/weak.py`). Then Wrong problems, the error log: misses return after 3, 10 and 21 days until mastered |
| Problems | `/problems`, `/problems/:id` | Every problem in contest order (mock #1 to #25), with a chooser down the left for source (AMC Guide Mock sets, Step problems, official papers), contest, mock set, year, problem number, rating 1-12 (the AoPS rating times 2: an AMC 10 #1 is a 2, the hardest AIME problem a 12), topic, technique and status; answer to unlock the solution, key insight and trap |
| Guide | `/guide`, `/guide/:subject` | First under Practice: what to learn and in what order, one subject at a time, each at its own address. Eight levels from the first problems on the AMC 10 to the last on the AIME, sorted by difficulty, subtopic or technique (`?by=`). Each entry opens its own page (algebra in `backend/amc/guide.py`; the other four subjects' entries in `backend/amc/guide_outlines.py` and their problems in `backend/amc/guide_samples.py`; every sample answer worked out again in `tests/test_amc_guide.py` and `tests/test_amc_guide_samples.py`) |
| Guide entry | `/guide/:subject/:entry` | One entry: the idea explained, with when to use it and what to watch for (`backend/amc/guide_explain.py`), its formulas, the worked example, four practice sets of its own problems (warm-up, practice, timed and stretch, run as `/practice/guide~<entry>`), its subtopic's sets, the problems here on it at its level and a step either side, and where it sits in its subtopic |
| Topics | `/topics`, `/topics/:id` | 63 topics in 5 categories and 92 techniques in 5 strategy families, each with key ideas and its problems. At the top, four position drills (`backend/amc/drills.py`): twenty problems that sat at #1-10, 11-15, 16-20 or 21-25 on real papers of the student's contest (newest first, the plan's mock papers dealt last), on one clock timed from the student's own pace for those problems at their level, run through the practice set page |
| Mock Contests | `/mock-contests` | Ten AMC Guide Mock sets each for the AMC 10, AMC 12 and AIME (plus the original Step Mocks), in real problem order at real difficulty, sat on an exam screen with a cover page and bubble answer sheet (official papers too), graded 6 / 1.5 / 0 with a report. The clock only counts time with the window in front: it pauses when you switch tabs, apps or windows. A sitting in progress is kept on the account (`amc_sittings`), so it resumes after a reload or on another device |
| Past Contests | `/contests`, `/contests/:id` | Every official AMC 10/12 and AIME from 2000 to 2026, which can be imported one at a time (paste the AoPS page source and answer key) or many at once ("Import many papers": open a batch link, copy the page, paste) and then read whole like the AoPS problems page, practiced, graded and timed in-site. Text copied from the rendered AoPS page works too. A paper's page shows where you stand on each problem and, folded away, its answer key and AMC Guide's own worked solutions (`backend/amc/official_solutions.py`, written so far for the 2026 AMC 10A, 10B and 12A, the 2025 AMC 10A, 10B, 12A and 12B, the 2024 AMC 10A, 10B, 12A and 12B, the 2023 AMC 10A, 10B, 12A and 12B, the 2022 AMC 10A, 10B, 12A and 12B, the 2021 AMC 10A, 10B, 12A and 12B, the 2021 Fall AMC 10A, 10B, 12A and 12B, the 2020 AMC 10A, 10B, 12A and 12B, the 2019 AMC 10A and 10B, the 2018 AMC 10A and 10B, the 2017 AMC 10A and 10B, the 2016 AMC 10A and 10B, the 2015 AMC 10A and 10B, the 2014 AMC 10A and 10B, the 2013 AMC 10A and 10B, and the 2012 AMC 10B); figures can be stored as SVG and are drawn in place of the Asymptote note. Before the first sitting a paper's problems, key and solutions are locked behind a card that offers the timed contest or a confirmed unlock (kept on the account, `amc_unlocks`), so it can still be sat cold. Papers in AMC Guide head the list as cards |
| Posts | `/posts` | Temporary: post AMC 10, AMC 12 and AIME problems one at a time, or a whole test with its answer key (paste the test and key, "Read the test" splits it into its 25 or 15 problems to check and give solutions; the key grid marks what is still missing), with answers and solutions written in LaTeX as on AoPS (`<math>` and `\[ \]` pasted from the wiki work, and a pasted choices line is split into the five choices). A live preview draws it in Computer Modern, the font AoPS's LaTeX uses. Saved to `amc_posts` and shared by every account; only the author or temu can edit or delete |
| Study Plan | `/study-plan` | Contest, date, goal, hours and the weekdays to study become a week-by-week plan (Foundations, Core, Contest mode, Taper). Topics are scheduled by expected score gain (`backend/amc/planning.py`: contest frequency, mastery, improvement potential, feasibility at the student's level, recency and how many topics build on it), the most valuable coming back spaced out, and each is trained the way its kind of weakness wants (conceptual: theory and introductory problems; execution: accuracy drills; speed: timed sets; recognition: mixed sets; retention: spaced review), read from the student's own answers. Each topic is practised at a mix of five difficulty levels (fundamental, standard, challenging, very hard AMC / AIME entry, advanced AIME) that moves up as it improves and with a higher goal, and today's practice says how many at each level. The plan starts from where the student is: recent sittings (adjusted for each paper's difficulty) blended with the score model, or the last score they gave, against the goal; a big gap means more weeks on skills, a small one more timed papers. Each week carries on from where the last one ended (`amc_plan_weeks`), no two weeks are the same pair of topics, and each week brings one earlier topic back for a short spaced set; mocks come every other week, weekly in Contest mode and the last six weeks, and two a week in the three before the taper. The plan form asks which weekdays are study days and which are break days, how many topics to take on each week (one to four, two unless chosen), and whether drills are focused (each set one topic) or mixed (each set the week's topics shuffled together with their names hidden, `/practice/mix~a~b`, `backend/amc/practice.py` `build_mixed`). It also asks how strong they are in each subject (with an optional note on each), which leans on priorities until their own answers take over. Practising a topic (`/practice/:topic`, `backend/amc/practice.py`) hands them eight problems from that topic only, picked differently to learn the ideas, drill accuracy, work at contest pace, recognise it with its name hidden, or revisit old problems. Tell it more (experience, last score, strong/weak topics, resources, constraints) and the AI coach writes a personal plan; its follow-up questions refine it, and its topic order leads the weeks. Any day from today on is a study day or a break day, switched with the Study and Break buttons on it. Clicking a day changes it further: filled up (about twice a day's time), given one set more or fewer, made a mock day (the week's mock moves off a day made a break day), or put back to the plan (`amc_plan_day_edits`, applied by `backend/amc/engine.py` `week_days`). This week's sets can be dragged to another place or another day, and today's list, the mocks and the days' times follow (`amc_plan_layouts`, applied by `arrange`) |
| Resources | `/resources`, `/resources/:id` (`/techniques` redirects) | Last under Prep, in two views. **Contests, forums & books** (`?view=links`, `frontend/src/pages/amc/resourceLinks.ts`): the MAA's contest, registration, policy and invitational pages; past papers and solutions (AoPS Wiki AMC and AIME pages, historical cutoffs, Contest Collections, HMMT, MATHCOUNTS); mock contests and forums (the AoPS Mock Contests forum, the Mock AMC and Mock AIME lists, Contests & Programs); practice (Alcumus, AoPS videos, Evan Chen's handouts); and books (the AoPS series, Engel, Zeitz), each with what it is for. **Formulas & techniques**, the formula sheet: 143 techniques (formulas, identities and tricks) in seven subjects (algebra, number theory, counting & probability, geometry, trigonometry, statistics & misc, general problem solving), each subject a list running from the basics to the advanced tools of the late AMC 12 and AIME (`backend/amc/techniques.py`); filter by words or by level. Each row opens the technique's own page: its formulas, when to use it, a worked example with the solution folded away (`backend/amc/technique_examples.py`, every answer recomputed in `tests/test_amc_techniques.py`), up to three of its problems to try (unsolved and easiest first) and the easier and harder techniques beside it. All 92 techniques the problems are tagged with are on it, and the bank's and official papers' problems are also tagged with the other entries they use (`backend/amc/sheet_tags.json`) |
| Search | `/search`, top bar / ⌘K | Problems, topics, contests and pages |

The content lives in `backend/amc/` (`bank.py` is the problem bank, `sets/` the
thirty AMC Guide Mock papers with `sets/ratings.py` each problem's own reviewed
rating, `scale.py` AMC Guide's 1-12 scale (the AoPS 0.5-6 rating times 2, so 12 is
the hardest AIME problem) and the rating by problem number on a real paper,
`catalog.py` the topics and contests, `engine.py` the rules), the API in
`backend/api/amc.py`, the tables in `data/sql/amc.sql`, and the pages in
`frontend/src/pages/amc/`. The Step Mock and AMC Guide Mock problems are original. Only the `temu` account (or the
accounts in `AMC_IMPORTERS`) can bring official papers in. Official MAA
problems are imported by pasting (`backend/amc/official.py` explains why the
server can't fetch them) and live only in the install's database. `tests/test_amc_bank.py` recomputes every
answer that can be brute-forced, and `tests/test_amc_sets.py` recomputes every
AMC Guide Mock answer. Everything an account does is stored in the database, never only in the
browser: `tests/test_browser_storage.py` lists the few browser-storage writes
allowed (caches and per-tab conveniences) and fails on a new one.

The same rating, out of 12, leads the dashboard and sits at the top of every
problem in a practice, review or weak-topics set; the set's report shows what
the set moved it by. Under it, "What does my rating correspond to scorewise?"
(`/rating`, `backend/amc/results.py` `latest_cutoffs`) draws, for the AMC 10,
AMC 12 and AIME, a gauge of the score the account's rating is expected to get
against the latest A and B papers' average, top 25%, 10%, 5% and 2.5% (the
2025 AMC 10A/10B and 12A/12B, the 2026 AIME I/II, averaged; the AIME's top 25%
and 10% estimated, since it publishes neither) and the fixed AIME cutoff, with
the rating each cutoff takes. Every past score is first put on those papers for
its own paper's difficulty (`results.on_latest`): an official paper from the
MAA's figures for the same share of students, an AMC Guide mock from its
problems' reviewed ratings.

The score model (`backend/amc/smart.py`) needs no key. It gives:
your rating out of 12 (`smart.current_rating`: one fit over your sets, every
answer outside a sitting, and your recent contest results, each contest answer
counting five times a set answer and the contests at most 80% of it; a timed
sitting read answer by answer at each problem's own rating, a logged score as
the answers its rating would give; recent ones weighted more), predicted scores for all three contests with an 80% range and your
chance of reaching the goal or cutoff, the same prediction at your own pace
against the clock (and the points the clock costs), how far into a paper you
are usually right, topics ranked by the points they would add, technique
strengths, careless misses, time sinks, rushed answers and timed mocks that
fall short of the model, a weekly trend, and problems to do next that you get
right half to three-quarters of the time. The dashboard's projected score is
the same model. Each AMC Guide Mock says how it plays against a real paper; the
review in `sets/ratings.py` found them easier, most of all the AIME sets.

Once there are timed sittings, the projected score, the study plan's starting
point and the Score Plan read them two ways (`backend/amc/mockscore.py`
`combined`): their totals, each put on the latest A and B papers for how hard
its own paper was, and their answers problem by problem at each problem's own
rating, allowing for slips, so a sitting whose right answers were the harder
problems (and whose misses were easy ones) reads higher than one with the same
total on the easiest ones.

Every set walked one problem after another (a topic's practice set, a review
set, the weak-topics set) is recorded as dealt in `amc_set_runs`, and each answer
in it carries the set's id (`amc_attempts.set_id`). When the set ends, its report
(`backend/amc/setreport.py`) is read from those rows alone: what you got right,
what you missed with your answer beside the right one, what was left unanswered
(its answer not shown), slips, slow answers and stretches, how many the model
expected, your level in each topic before and after, and what the study plan now
asks for. A
problem answered again a week or more after the try before it counts toward
your level at half the weight of a first try (`smart.ability_points`), so a
topic put right in a spaced or accuracy set rises in the plan, and an answer in
a mixed set (topic hidden) counts as unlabelled when the plan looks for a
recognition weakness.

Today's checklist (on the dashboard and the study plan) ticks and unticks by
hand, even an item whose problems are all done. Once every item is ticked,
"Mark the day complete" asks to confirm and stores the day (`amc_plan_days`);
unticking anything reopens it. `backend/amc/consistency.py` reads the last two
weeks of study days, counted from the first day ever marked complete:
complete, partly done (something answered) or missed. It sizes the days ahead
to that, the full plan at 80% kept, then 85%, 70% and at least 60% of the
planned minutes, a step up when every day is kept with well over the planned
time, and back to full after three complete study days in a row. The sets get
smaller, not fewer, and the dashboard shows the fortnight as a strip with one
sentence on what it changes.

The AI layer (`backend/amc/ai.py`, endpoints in `backend/api/amc_ai.py`) uses
**Gemini** whenever `GEMINI_API_KEY` is set (model `GEMINI_MODEL`, default
`gemini-3.8-flash`, falling back through newer Flash and Flash-Lite models when
Google answers that one is busy or rate-limited), then **Grok** when
`XAI_API_KEY` is set (model `GROK_MODEL`, default `grok-4.7`), and otherwise
Groq with `GROQ_API_KEY` (model `GROQ_MODEL`). It
powers the AI coach on Insights and the study plan, hints (three levels, never
the answer), "Explain my mistake" after a wrong answer, and new problems:
"More like this" or "Write me a new problem for my weakest topic"
(`backend/amc/create.py`) has the model write a problem, then solve it again
blind, and keeps it only if both answers agree. Answers are cached (table
`amc_ai`) and each account gets `AI_DAILY_LIMIT` model calls a day (default
80). Without a key every page still works, with the numbers.

For a local account with some history on it:

    .venv-fastapi/bin/python scripts/seed_amc_demo.py

Or eight weeks of simulated AMC 10 history (practice, reviews, seven sittings
including three older official papers, a study plan) on an existing account
that has no AMC rows yet (`--replace` to reseed, `--clear` to remove):

    .venv-fastapi/bin/python scripts/seed_amc_history.py --user myles

The official AMC 12 papers not yet imported (2000-2019 in a fresh database)
can be filled in from the Hugging Face dataset `edev2000/amc12-full` (problem
text, answer key and diagrams), through the same parser and checks as a pasted
paper; papers already imported are left alone (`--dry-run` to check only):

    .venv-fastapi/bin/python scripts/import_amc12_hf.py --user myles

The AMC 10 has no such dataset. `scripts/import_amc10_hf.py` gathers the
missing papers (2000-2012A) problem by problem from `pkuAI4M/AOPS`, the AMC 10
rows of `furonghuang-lab/Easy2Hard-Bench` (matched to the same year's AMC 12
twin or to NuminaMath for their choices, their value answers picking the
letter) and saves what it finds: about 445 of the 575 problems, one paper
whole. A part-imported paper's page says how many of its problems are in and
links each one to practise; it becomes a sittable contest once pasting its
AoPS page fills it in:

    .venv-fastapi/bin/python scripts/import_amc10_hf.py --user myles --cache /tmp/amc10-rows

Every AIME from 2000 I to 2025 II comes whole from `allenai/aime-2022-2025`,
`gneubig/aime-1983-2024` and, for the problems those two leave out,
`pkuAI4M/AOPS`, with answers checked across them:

    .venv-fastapi/bin/python scripts/import_aime_hf.py --user myles

Every official paper's real results (mean, AIME floor, honor rolls, students;
for the AIME the USAMO/USAJMO index cutoffs) are in `backend/amc/results.py`,
from the AoPS wiki's historical results. A sitting or logged score is read
against its own paper: the margin over that year's AIME floor, about what share
of the real field it beat, and the same result on a typical recent paper (where
100 qualifies on the AMC 10 and 85 on the AMC 12, the floors fixed since 2026).
Best, average and improvement use that adjusted
score, so a hard year is not read as a slump; a paper's page shows how it went.

The productivity app this grew out of is described below; its pages are no
longer routed (their old URLs redirect to the dashboard).

## The original productivity app

### Overview

AMC Guide is a gamified productivity and self-improvement platform designed to help students and lifelong learners build consistent habits, track meaningful progress, and stay motivated over long periods of time. Instead of acting as a simple to-do list, AMC Guide combines productivity, analytics, and progression systems into a unified dashboard that encourages continuous growth.

The project was built with the goal of making productivity feel rewarding while still providing detailed insights into performance, consistency, and long-term improvement.

---

# Features

## Dashboard

The dashboard serves as the central hub of the application.

Features include:

* Personalized welcome screen
* Daily task overview
* XP and level progression
* Daily statistics
* Growth summaries
* Quick access to all major sections
* Responsive card-based layout

---

## Task Management

AMC Guide includes a full task management system that allows users to organize their work efficiently.

Features include:

* Create tasks
* Edit existing tasks
* Delete tasks
* Task priorities
* Categories
* Due dates
* Estimated completion times
* Task descriptions
* Completion tracking
* Automatic XP rewards
* Daily task statistics

---

## Calendar

The calendar provides a visual planning interface for scheduling work.

Features include:

* Monthly calendar view
* Daily schedules
* Time-block planning
* Calendar task synchronization
* Scheduled task display
* Daily workload visualization
* Automatic updates when tasks are completed

---

## XP & Leveling System

Productivity is rewarded through a progression system.

Features include:

* XP earned from completing tasks
* User leveling
* Progress bars
* Automatic level calculation
* Daily XP tracking
* Lifetime XP tracking
* XP history

The leveling system is designed to encourage consistency instead of short bursts of productivity.

---

## Analytics

One of AMC Guide's primary focuses is long-term progress tracking.

Analytics include:

* Daily XP
* Weekly XP
* Monthly XP
* Growth charts
* Productivity trends
* Historical performance
* Task completion statistics
* Average XP per task
* Total completed tasks
* Total hours worked

Interactive charts allow users to visualize improvements over time rather than relying on isolated daily performance.

---

## Growth Ratings

AMC Guide evaluates multiple aspects of productivity through an overall Growth Rating.

Current categories include:

* Productivity
* Quality
* Consistency
* Efficiency
* Overall Growth Score

The system is designed to reward sustainable habits rather than excessive workloads.

---

## Streak System

Users are rewarded for maintaining consistent habits.

Features include:

* Daily streak tracking
* One forgiven day a month, once a run is a week old
* Longest streak
* Streak history
* Consecutive productivity rewards

---

## Search

The magnifier in the top bar searches two things at once:

* **Tasks** — the account's own work, matched on the server
* **Components** — the containers the app is made of: every page, every tab
  inside Analytics and the Calendar, and every section of Settings

It takes you to the closest match as you type, and the `›` arrow walks the
rest — each step moves the page behind the panel, so nothing has to be
confirmed with Enter. That is what makes it useful for the thing a search box
is usually no help with: reaching a control without knowing which screen it is
on. Typing "dark mode" lands on Settings → Appearance; "percentile" lands on
the Records tab of Analytics.

Focus never leaves the box, so the keyboard is the whole control:

| Key | Does |
| --- | --- |
| Down / Up | the next and previous match |
| Right / Left | the same, from the end and the start of the text |
| Enter | close; you are already there |
| Escape | close, and stay where you were |

A task match goes to where the task actually is. One the calendar draws opens
the Day view on its day, scrolled to the block and ringed for a moment; one
nobody put on the calendar opens the tasks page, which reveals the row — the
heading it is under, past the draw limit, or behind a filter — and marks it.
Only unfinished tasks are searched: what this panel does with a match is take
you to it, and a finished task is not somewhere to be taken.

---

## Notifications

The bell in the top bar is the one part of AMC Guide that speaks first. Nothing is
sent on a schedule — the app reads your own record when you open it and says
what is true, so a quiet week is a quiet bell.

Six kinds, each with its own switch in Settings:

* **Tasks** — work past its date, work due today, work due tomorrow
* **Calendar** — what is on today, and the block about to start within the hour
* **Analytics** — a weekly summary against the week before, a gap of four days
  or more with nothing on it, and the day you beat your own best
* **Goals** — a goal past its date, one due inside a week, one finished but
  still open
* **Streak** — a live streak with nothing on the board yet today, and the days
  worth marking
* **Progress** — a level reached, a badge earned, a record set

They arrive as a pop-up at the corner of the page and stay in the bell. Each
one can be deleted, and there is a Delete all — and a deleted notification does
not come back: the situation behind it is remembered as answered, so the bell
stays quiet until something genuinely new happens.

Everything can be turned off: the whole feature, the on-screen pop-ups alone,
or any one of the six kinds.

---

## Themes & Personalization

Users can customize the appearance of the application.

Features include:

* Multiple built-in themes
* Modern minimal UI
* Responsive layout
* Personalized dashboard experience

---

## Data Tracking

AMC Guide stores and tracks a wide variety of productivity metrics.

Tracked data includes:

* Daily XP
* Total XP
* Levels
* Task history
* Completion history
* Daily statistics
* Productivity history
* Growth history
* Calendar events
* Streak information

---

# Accounts & Sign-In

Pages that show personal data — Dashboard, Calendar, Goals and Growth — need an
account. A signed-out visitor who opens one is sent to the home page with the
account popup already open, and finishing the flow drops them on the page they
were originally after.

The popup walks one path:

```
                       ┌──────────── Welcome ────────────┐
                    Log In                         Create Account
                       │                                 │
                       │                     Name · E-mail · Password
                       │                        (password strength)
                       │                                 │
                       │                      verification e-mail sent
                       │                         "check your inbox"
                       │                            verify e-mail
                       └────────────────┬────────────────┘
                                Complete Profile
                     (username optional · theme · daily goal)
                                        │
                                    Dashboard
```

Accounts created before this flow still work: they sign in with their username,
and their stored password is upgraded to a hash the first time they do.

## Optional credentials

Everything below is optional — the app runs without any of it. Copy
`.env.example` to `.env` and fill in only what you want.

**Sending real verification e-mail.** Without mail credentials the app is in dev
mode: the verification link is printed to the server console *and* shown in the
popup, so the flow can be walked start to finish on a laptop with no mail
account. Set `MAIL_USERNAME` and `MAIL_PASSWORD` and it sends over SMTP instead,
with no code change. For Gmail, that password is an **App Password**: Google
Account → Security → 2-Step Verification (must be on) → App passwords → create
one for "Mail". Recipients can be on any provider — Gmail, Outlook, anything.

**Sign in with Google.** The "Continue with Google" button only appears once
`GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` are set, so nothing looks broken
until then. To create them:

1. Open <https://console.cloud.google.com/> and make (or pick) a project.
2. APIs & Services → OAuth consent screen → External → fill in the app name and
   your e-mail → add yourself under Test users.
3. APIs & Services → Credentials → Create credentials → OAuth client ID →
   Web application.
4. Under *Authorised redirect URIs* add exactly:
   `http://127.0.0.1:5050/auth/google/callback`
5. Copy the client ID and client secret into `.env`, then restart the app.

Signing in with Google needs no verification e-mail — Google has already proved
the address — so it goes straight to Complete Profile.

---

# Technology Stack

Frontend

* React
* TypeScript
* Vite
* CSS

Backend

* Python
* FastAPI
* Uvicorn

Storage

* PostgreSQL when `DATABASE_URL` is set (see `.env.example`); the tables are
  created on first start from the same schema as below
* SQLite (`data/summit.db`, built from `data/sql/`) otherwise, and for the test
  suite — `scripts/migrate_to_postgres.py` copies a SQLite file into Postgres
* `SUMMIT_TEST_DATABASE_URL=postgresql://localhost/summit_test pytest` runs the
  suite against a throwaway Postgres database instead

Safety

* **Daily backups.** While the app runs it copies the database once a day to
  `data/backups/` (`auto-` and the date), checks the copy, and keeps the last
  seven. Set `SUMMIT_BACKUPS=0` to turn this off.
  `.venv-fastapi/bin/python scripts/restore_backup.py` lists them and puts one
  back. A backup holds every account, so keep it private.
* **`/api/health`** answers 200 when the database does and 503 when it does not.
* **Crashes** are answered with a short error id; the same id is in the server's
  log with the details.
* **Security**: rate limits (`backend/middleware/limit.py`), a check that a
  change was asked for by this site (`origin.py`), host names, body sizes and
  crashes (`safety.py`), the response headers (`headers.py`) and a log of failed
  sign-ins and refusals (`security_log.py`). `tests/test_security.py`,
  `tests/test_isolation.py`, `tests/test_bad_input.py` and
  `tests/test_failsafes.py` attack each of them.

Visualization

* Chart.js

Interactive API documentation is generated from the code and served at
`/docs` while the app is running.

---

# Design Philosophy

AMC Guide is built around four core ideas:

### Consistency over intensity

Long-term habits are more valuable than occasional bursts of productivity.

### Progress should be measurable

Users should be able to see how they have improved over weeks, months, and years.

### Productivity should feel rewarding

Gamification encourages users to return every day while maintaining meaningful progress.

### Simplicity first

The interface prioritizes clarity and usability without sacrificing functionality.

---

# Current Status

AMC Guide is currently under active development.

Completed areas include:

* Dashboard
* Task management
* Calendar
* XP system
* Leveling system
* Growth analytics
* Charts
* Theme system
* Responsive interface
* Productivity tracking
* Statistics
* Data persistence

Features currently being expanded include:

* Advanced analytics
* Growth Ratings
* Automation tools
* Smarter productivity insights
* Improved account management
* Additional personalization options

---

# Future Roadmap

Planned features include:

* User authentication
* Cloud synchronization
* Cross-device support
* Advanced goal tracking
* AI-powered productivity recommendations
* Achievement system
* Habit tracking
* Scheduled reminders (the app has no job runner; notifications are read from
  the record when you open it rather than sent at a time)
* Data export
* Team workspaces
* Enhanced analytics dashboard

---

# Project Vision

AMC Guide aims to become more than a productivity app.

The long-term vision is to create a platform that helps users understand how they spend their time, identify patterns in their work, and continuously improve through meaningful data and consistent habits.

Rather than simply checking off tasks, AMC Guide is designed to help users build discipline, maintain motivation, and visualize personal growth over months and years.
