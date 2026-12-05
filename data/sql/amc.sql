-- The AMC prep tables: what an account has answered, what it has to review,
-- the mock contests it has sat, and its study plan.
--
-- The problems themselves are not here. They are content, versioned with the
-- code in backend/amc/bank.py and backend/amc/catalog.py, so a problem's id is
-- the only thing these tables hold about it.

-- One row per answer submitted: on a problem page, in a review session, or as
-- part of a mock contest. Never edited. `source` says which; 'reveal' is
-- "show me the solution" before answering, which counts as a miss.
CREATE TABLE IF NOT EXISTS amc_attempts (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users (username) ON DELETE CASCADE,
    problem_id  TEXT NOT NULL,
    answer      TEXT DEFAULT '',
    correct     INTEGER NOT NULL DEFAULT 0,
    seconds     INTEGER DEFAULT 0,
    source      TEXT NOT NULL DEFAULT 'practice',
    at          TEXT NOT NULL,
    -- The set it was answered in (amc_set_runs.id), or '' for a problem
    -- answered on its own. What a set's report is read from.
    set_id      TEXT DEFAULT '',
    -- How sure the student said they were before it was checked: 'certain',
    -- 'somewhat' or 'guessed', '' when they did not say (backend/amc/confidence.py).
    confidence  TEXT DEFAULT '',
    CHECK (source IN ('practice', 'review', 'mock', 'reveal'))
);

CREATE INDEX IF NOT EXISTS amc_attempts_user_idx ON amc_attempts (user_id, problem_id);
CREATE INDEX IF NOT EXISTS amc_attempts_set_idx ON amc_attempts (user_id, set_id);

-- One row per set of problems walked one after another: a topic's practice
-- set (kind 'practice', with its `mode`), a review set ('review') or the weak
-- topics set ('weak'). `problems` is the JSON list of ids in the order the set
-- was dealt, fixed when it starts, so the report at the end is about the
-- problems actually done even though the practice picker would pick others
-- once those are answered. `seconds` is the whole set's clock, if it has one.
-- The answers are amc_attempts rows carrying this `set_id`.
CREATE TABLE IF NOT EXISTS amc_set_runs (
    id           TEXT PRIMARY KEY,
    user_id      TEXT NOT NULL REFERENCES users (username) ON DELETE CASCADE,
    kind         TEXT NOT NULL DEFAULT 'practice',
    topic        TEXT DEFAULT '',
    mode         TEXT DEFAULT '',
    title        TEXT DEFAULT '',
    problems     TEXT NOT NULL DEFAULT '[]',
    seconds      INTEGER,
    started_at   TEXT NOT NULL,
    finished_at  TEXT DEFAULT '',
    time_up      INTEGER NOT NULL DEFAULT 0,
    -- The problems passed over with Skip, as a JSON list of ids. An answer
    -- given later in the set (going back to one) counts instead.
    skipped      TEXT DEFAULT '[]',
    CHECK (kind IN ('practice', 'review', 'weak'))
);

CREATE INDEX IF NOT EXISTS amc_set_runs_user_idx ON amc_set_runs (user_id, started_at);

-- Why a miss happened, in the student's own words: picked after a wrong answer
-- (or a blank in a sitting) from five reasons. `ref` is the amc_attempts row
-- the miss was, or for a sitting's blank (no attempt) 'mock:<mock id>:<number>'.
-- `number` is where the problem sits on its paper (0 when it has none) and
-- `level` the paper's contest, so the reasons can be read by stretch of the
-- paper. Read by backend/amc/misses.py and, joined to the attempts, by the
-- weakness kinds in backend/amc/planning.py.
CREATE TABLE IF NOT EXISTS amc_miss_reasons (
    user_id     TEXT NOT NULL REFERENCES users (username) ON DELETE CASCADE,
    ref         TEXT NOT NULL,
    problem_id  TEXT NOT NULL,
    reason      TEXT NOT NULL,
    source      TEXT NOT NULL DEFAULT 'practice',
    number      INTEGER NOT NULL DEFAULT 0,
    level       TEXT DEFAULT '',
    at          TEXT NOT NULL,
    PRIMARY KEY (user_id, ref, problem_id),
    CHECK (reason IN ('concept', 'careless', 'misread', 'time', 'guess', 'method')),
    CHECK (source IN ('practice', 'review', 'mock'))
);

CREATE INDEX IF NOT EXISTS amc_miss_reasons_user_idx ON amc_miss_reasons (user_id, at);

-- The tutor's runs (backend/amc/tutor.py): a miss worked back through one step
-- at a time, after the miss that is amc_attempts row `attempt_id` (a later miss
-- of the same problem starts a new run). `reason` is the miss reason it followed ('reveal' for a reveal,
-- '' for none given) and `given` the wrong answer. `diagnosis` is what that
-- answer said before any step ('slip', 'step:<i>' or ''). `steps` is the JSON
-- list of marks, one per step of the write-up: 'right' or 'wrong' for a number
-- asked for, 'had' or 'missed' for a step read, '' for one not reached; and
-- `broken` the first step missed (-1 for none). `twins` is the JSON list of
-- problems dealt to do alone, each {id, why, at, result}, where `result` is
-- 'passed' or 'failed' from the student's next answer to it. `outcome` is
-- 'passed' (a twin solved), 'failed' (two missed), 'closed' (put away before
-- either) or '' while it is open.
CREATE TABLE IF NOT EXISTS amc_tutor_runs (
    id           TEXT PRIMARY KEY,
    user_id      TEXT NOT NULL REFERENCES users (username) ON DELETE CASCADE,
    problem_id   TEXT NOT NULL,
    attempt_id   TEXT NOT NULL DEFAULT '',
    technique    TEXT DEFAULT '',
    reason       TEXT DEFAULT '',
    given        TEXT DEFAULT '',
    diagnosis    TEXT DEFAULT '',
    steps        TEXT NOT NULL DEFAULT '[]',
    broken       INTEGER NOT NULL DEFAULT -1,
    twins        TEXT NOT NULL DEFAULT '[]',
    stage        TEXT NOT NULL DEFAULT 'idea',
    outcome      TEXT DEFAULT '',
    started_at   TEXT NOT NULL,
    updated_at   TEXT NOT NULL,
    CHECK (stage IN ('idea', 'steps', 'twin', 'done')),
    CHECK (outcome IN ('', 'passed', 'failed', 'closed'))
);

CREATE INDEX IF NOT EXISTS amc_tutor_runs_user_idx ON amc_tutor_runs (user_id, problem_id, started_at);

-- The placement check at sign-up (backend/amc/placement.py): one row per
-- account. `answers` is the JSON list of problems answered in order, each
-- {id, answer ('' for "Not sure"), correct, seconds}; `next_id` the problem
-- dealt and waiting. The answers are also amc_attempts rows, which is what the
-- level and the study plan read; this row is the check itself.
CREATE TABLE IF NOT EXISTS amc_placements (
    user_id      TEXT PRIMARY KEY REFERENCES users (username) ON DELETE CASCADE,
    level        TEXT NOT NULL,
    answers      TEXT NOT NULL DEFAULT '[]',
    next_id      TEXT DEFAULT '',
    started_at   TEXT NOT NULL,
    finished_at  TEXT DEFAULT '',
    theta        REAL,
    CHECK (level IN ('AMC 10', 'AMC 12', 'AIME'))
);

-- A day of the study plan the student marked complete: every item on that
-- day's checklist ticked, then confirmed (the dashboard's "Mark the day
-- complete"). Unticking an item that day removes the row again. Kept for good,
-- unlike amc_plans.checks (the last two weeks of ticks): it is the record of
-- how often the plan is kept, which backend/amc/consistency.py reads to size
-- the days ahead. `items` and `minutes` are the checklist as it was.
CREATE TABLE IF NOT EXISTS amc_plan_days (
    user_id       TEXT NOT NULL REFERENCES users (username) ON DELETE CASCADE,
    day           TEXT NOT NULL,
    items         INTEGER NOT NULL DEFAULT 0,
    minutes       INTEGER NOT NULL DEFAULT 0,
    completed_at  TEXT NOT NULL,
    PRIMARY KEY (user_id, day)
);

-- A week of the study plan as it ended: its focus topics and how each was
-- trained, JSON [{"id", "mode"}]. This week's row follows the plan while the
-- week is on (backend/amc/plan_view.py); once the week is over it stays as it
-- was, and the plan carries on from it (backend/amc/engine.py plan_weeks), so
-- the week after picks up where this one left off rather than dealing the
-- same topics again. `week` is the week's Monday. Kept until the plan is
-- deleted or its contest changes.
CREATE TABLE IF NOT EXISTS amc_plan_weeks (
    user_id   TEXT NOT NULL REFERENCES users (username) ON DELETE CASCADE,
    week      TEXT NOT NULL,
    focus     TEXT NOT NULL DEFAULT '[]',
    kept_at   TEXT NOT NULL,
    PRIMARY KEY (user_id, week)
);

-- A day of the study plan the student changed from what the plan dealt
-- (backend/amc/engine.py `week_days` applies it). `kind` is what the day
-- became: 'rest', 'study' (a normal study day, from a rest day or a mock
-- day), 'fill' (a full day, about twice the usual time) or 'mock' (a timed
-- paper that day), or '' for the plan's own kind of day; `extra` is sets
-- added (or, below zero, taken off) on top of it. Deleting the row puts the
-- day back to the plan.
CREATE TABLE IF NOT EXISTS amc_plan_day_edits (
    user_id     TEXT NOT NULL REFERENCES users (username) ON DELETE CASCADE,
    day         TEXT NOT NULL,
    kind        TEXT NOT NULL DEFAULT '',
    extra       INTEGER NOT NULL DEFAULT 0,
    updated_at  TEXT NOT NULL,
    PRIMARY KEY (user_id, day)
);

-- A week of the study plan whose sets the student dragged to another place or
-- day (backend/amc/engine.py `arrange` applies it). `week` is the week's
-- Monday; `layout` is JSON: {"days": {date: [set ids, in order]}, "off": [ids
-- taken off]}. A day not listed is as the plan dealt it.
CREATE TABLE IF NOT EXISTS amc_plan_layouts (
    user_id     TEXT NOT NULL REFERENCES users (username) ON DELETE CASCADE,
    week        TEXT NOT NULL,
    layout      TEXT NOT NULL DEFAULT '{}',
    updated_at  TEXT NOT NULL,
    PRIMARY KEY (user_id, week)
);

-- The error log. A missed problem comes back after 3, 10 and 21 days; a right
-- answer on a due review moves it up a stage, a wrong one sends it back to
-- the start, and passing stage 3 marks it mastered (backend/amc/engine.py).
CREATE TABLE IF NOT EXISTS amc_reviews (
    user_id     TEXT NOT NULL REFERENCES users (username) ON DELETE CASCADE,
    problem_id  TEXT NOT NULL,
    stage       INTEGER NOT NULL DEFAULT 0,
    due         TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'active',
    note        TEXT DEFAULT '',
    misses      INTEGER NOT NULL DEFAULT 1,
    added_at    TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    -- Set when the problem was put on hold as out of reach ("Too
    -- challenging?"): it is never due until the account's level comes near
    -- it (backend/amc/reach.py). Read back as status 'parked'. `parked_level`
    -- is the level it was put on hold at.
    parked_at   TEXT,
    parked_level REAL,
    PRIMARY KEY (user_id, problem_id),
    CHECK (status IN ('active', 'mastered'))
);

-- A contest sat in the app (kind 'mock', graded here) or a past contest taken
-- elsewhere whose score the account wrote down (kind 'logged').
-- `answers` is JSON: {"1": "C", "2": "", ...} for a mock, '{}' for a log.
CREATE TABLE IF NOT EXISTS amc_mocks (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users (username) ON DELETE CASCADE,
    contest_id  TEXT NOT NULL,
    kind        TEXT NOT NULL DEFAULT 'mock',
    answers     TEXT DEFAULT '{}',
    score       REAL NOT NULL DEFAULT 0,
    correct     INTEGER DEFAULT 0,
    wrong       INTEGER DEFAULT 0,
    blank       INTEGER DEFAULT 0,
    seconds     INTEGER DEFAULT 0,
    note        TEXT DEFAULT '',
    at          TEXT NOT NULL,
    CHECK (kind IN ('mock', 'logged'))
);

CREATE INDEX IF NOT EXISTS amc_mocks_user_idx ON amc_mocks (user_id, contest_id);

-- One study plan per account. The weeks are generated from these settings and
-- the account's results every time the plan is read, so they never go stale;
-- only the settings and today's ticks are stored. `checks` is JSON:
-- {"2026-11-12": ["review", "practice"]}.
CREATE TABLE IF NOT EXISTS amc_plans (
    user_id     TEXT PRIMARY KEY REFERENCES users (username) ON DELETE CASCADE,
    target      TEXT NOT NULL DEFAULT 'AMC 10',
    exam_date   TEXT NOT NULL,
    goal_score  REAL NOT NULL DEFAULT 105,
    hours       INTEGER NOT NULL DEFAULT 5,
    checks      TEXT DEFAULT '{}',
    -- What the student told the coach (JSON) and the plan it wrote (JSON).
    -- See backend/amc/coach.py.
    details     TEXT DEFAULT '{}',
    coach       TEXT DEFAULT '',
    coach_at    TEXT DEFAULT '',
    coach_by    TEXT DEFAULT '',
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    CHECK (target IN ('AMC 10', 'AMC 12', 'AIME'))
);

-- Official contest problems, imported by pasting the AoPS page source and the
-- answer key (backend/amc/official.py). Shared by every account on this
-- install, so keyed by contest and number rather than by user. The text is the
-- MAA's; it lives in this database, not in the repository.
CREATE TABLE IF NOT EXISTS amc_official (
    contest_id   TEXT NOT NULL,
    number       INTEGER NOT NULL,
    statement    TEXT NOT NULL,
    choices      TEXT,
    answer       TEXT NOT NULL,
    diagram      TEXT DEFAULT '',
    topic        TEXT DEFAULT '',
    imported_by  TEXT DEFAULT '',
    imported_at  TEXT NOT NULL,
    PRIMARY KEY (contest_id, number)
);

-- What the AI layer (backend/amc/ai.py) has answered: a cache, so the same hint
-- or the same day's analysis is asked for once, and a log the daily limit is
-- counted from. `user_id` is '' for answers shared by every account (a hint
-- for a problem). `payload` is the JSON the model returned, after checking.
CREATE TABLE IF NOT EXISTS amc_ai (
    id          TEXT PRIMARY KEY,
    user_id     TEXT DEFAULT '',
    kind        TEXT NOT NULL,
    cache_key   TEXT NOT NULL,
    payload     TEXT NOT NULL,
    provider    TEXT DEFAULT '',
    at          TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS amc_ai_key_idx ON amc_ai (kind, cache_key);
CREATE INDEX IF NOT EXISTS amc_ai_user_idx ON amc_ai (user_id, at);

-- Problems the AI wrote on request ("more like this", a practice set). Shared
-- by every account, like amc_official. A problem is only stored after a second,
-- independent solve agreed with its answer (backend/amc/create.py). `choices`
-- and `solution` are JSON.
CREATE TABLE IF NOT EXISTS amc_generated (
    id          TEXT PRIMARY KEY,
    created_by  TEXT DEFAULT '',
    level       TEXT NOT NULL,
    topic       TEXT NOT NULL,
    technique   TEXT NOT NULL,
    rating      REAL NOT NULL,
    statement   TEXT NOT NULL,
    choices     TEXT,
    answer      TEXT NOT NULL,
    solution    TEXT NOT NULL,
    insight     TEXT DEFAULT '',
    trap        TEXT DEFAULT '',
    based_on    TEXT DEFAULT '',
    provider    TEXT DEFAULT '',
    created_at  TEXT NOT NULL
);

-- Problems and solutions people post by hand (backend/amc/posts.py), written
-- in LaTeX the way AoPS writes them. Shared by every account; only the author
-- (or an importer account) may edit or delete one. `choices` is JSON, or
-- NULL for an AIME problem, whose answer is an integer 0-999.
CREATE TABLE IF NOT EXISTS amc_posts (
    id          TEXT PRIMARY KEY,
    author      TEXT NOT NULL,
    level       TEXT NOT NULL,
    title       TEXT DEFAULT '',
    statement   TEXT NOT NULL,
    choices     TEXT,
    answer      TEXT NOT NULL,
    solution    TEXT DEFAULT '',
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS amc_posts_created_idx ON amc_posts (created_at);

-- A timed contest in progress (frontend/src/pages/amc/TakeMock.tsx): the
-- answers and flags so far and the seconds of contest time used. One per
-- account and contest; handing it in or leaving it deletes the row. Kept on
-- the account rather than in the browser so a sitting resumes on any device.
-- `answers` is JSON {"1": "C", ...}, `flags` a JSON list of problem numbers,
-- `confidence` JSON {"1": "certain", ...} for the answers marked with one.
CREATE TABLE IF NOT EXISTS amc_sittings (
    user_id     TEXT NOT NULL REFERENCES users (username) ON DELETE CASCADE,
    contest_id  TEXT NOT NULL,
    used        REAL NOT NULL DEFAULT 0 CHECK (used >= 0),
    answers     TEXT NOT NULL DEFAULT '{}',
    flags       TEXT NOT NULL DEFAULT '[]',
    started_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    confidence  TEXT DEFAULT '{}',
    PRIMARY KEY (user_id, contest_id)
);

-- Official papers the account unlocked by hand before sitting them (the
-- contest page's "Unlock the problems"). Sitting or answering a paper unlocks
-- it anyway; this row is only for a read-through before any sitting.
CREATE TABLE IF NOT EXISTS amc_unlocks (
    user_id     TEXT NOT NULL REFERENCES users (username) ON DELETE CASCADE,
    contest_id  TEXT NOT NULL,
    at          TEXT NOT NULL,
    PRIMARY KEY (user_id, contest_id)
);
