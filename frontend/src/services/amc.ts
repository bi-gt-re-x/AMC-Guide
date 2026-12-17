/**
 * The AMC prep API (backend/api/amc.py): dashboard, problems, review, topics,
 * contests, study plan and search. Every call is for the signed-in account.
 */
import { del, get, post, put } from './api';

export type Level = 'AMC 10' | 'AMC 12' | 'AIME';
export type Status = 'new' | 'solved' | 'missed' | 'review';
export type CategoryId = 'algebra' | 'number-theory' | 'counting' | 'geometry' | 'misc';

export interface ProblemSummary {
  id: string;
  level: Level;
  topic: string;
  topic_name: string;
  category: CategoryId;
  difficulty: number;
  /** AMC Guide's 1-12 rating: the AoPS competition rating times 2. */
  rating?: number | null;
  technique_name: string;
  preview: string;
  source: string;
  /** A compact label, such as M10-2·5. */
  short?: string;
  /** The contest it first appears in, and its number there. */
  contest_id?: string | null;
  number?: number | null;
  status: Status;
  attempts: number;
}

export interface Source {
  contest: string;
  name: string;
  number: number;
}

export interface Problem {
  id: string;
  level: Level;
  topic: string;
  topic_name: string;
  category: CategoryId;
  category_name: string;
  also: { id: string; name: string }[];
  technique: string;
  technique_name: string;
  difficulty: number;
  /** AMC Guide's 1-12 rating: the AoPS rating times 2 (an AMC 10 #1 is 2, the hardest AIME problem 12). */
  rating?: number | null;
  /** The AoPS competition rating it comes from. */
  aops?: number | null;
  statement: string;
  choices: string[] | null;
  format: 'choice' | 'integer';
  /** An integer-answer (AIME) problem's five choices for practice, or null. */
  int_choices?: string[] | null;
  sources: Source[];
  /** An imported official problem (backend/amc/official.py). */
  official?: boolean;
  /** Whether a worked solution exists, said before it is revealed. Official
   *  problems have one when AMC Guide has written it (backend/amc/official_solutions.py). */
  has_solution?: boolean;
  /** A drawn figure (`<svg ...>`), Asymptote source, 'image', or '' when there is no diagram. */
  diagram?: string;
  /** The problem's page on the AoPS wiki (official problems only). */
  aops_url?: string | null;
  /** Written by the AI and kept after an independent second solve agreed. */
  ai?: boolean;
  /** A new version of a bank problem: the one it varies, and where that one appears. */
  variant_of?: { id: string; name: string | null; number: number | null } | null;
  answer?: string | number;
  /** Answers the contest accepted besides `answer` (nearly always none). */
  also_accepted?: string[];
  /** Numbered steps; null for an official problem AMC Guide has not written up. */
  solution?: string[] | null;
  insight?: string | null;
  trap?: string | null;
}

export interface ReviewItem extends ProblemSummary {
  stage: number;
  due: string;
  /** 'parked': on hold as too challenging, until the account's level nears it. */
  review_status: 'active' | 'mastered' | 'parked';
  note: string;
  misses: number;
  overdue: boolean;
  is_due: boolean;
  /** Its topic: problems missed first time, and tried, by this account. */
  topic_missed: number;
  topic_tried: number;
  /** When it was put on hold, if it is. */
  parked_at?: string | null;
  /** Set on the queue's `parked` list: the level now and the one it returns at. */
  reach?: Reach;
}

/**
 * Where a problem sits against the account's level, on the 1-12 scale
 * (backend/amc/reach.py). `out_of_reach` offers "Too challenging?". A problem
 * on hold rated above the level comes back once `level` reaches `returns_at`;
 * one rated at or below it comes back after `returns_in_days`, on `returns_on`.
 */
export interface Reach {
  level: number;
  rating: number | null;
  near: number;
  out_of_reach: boolean;
  returns_at: number | null;
  returns_in_days?: number | null;
  returns_on?: string | null;
}

/** When a problem on hold comes back, in a few words: "in 9 days (Dec 10)", or "when your level reaches about 6.3". */
export function holdReturn(r: Reach): string {
  if (r.returns_at != null) return `when your level here reaches about ${r.returns_at}`;
  if (r.returns_in_days != null) {
    return `in ${r.returns_in_days} days${r.returns_on ? ` (${shortDate(r.returns_on)})` : ''}`;
  }
  return 'later';
}

export interface Category {
  id: CategoryId;
  name: string;
  color: string;
  blurb: string;
  problems: number;
  attempted: number;
  solved: number;
  accuracy: number | null;
}

export interface TopicStats {
  problems: number;
  attempted: number;
  solved: number;
  first_right: number;
  review: number;
  accuracy: number | null;
  mastery: number;
  /** Problems whose first try had an answer in it (a solution shown first does not count). */
  answered?: number;
  /** Of those, the share right first time; null until one is answered. */
  first_try?: number | null;
}

/** One problem as a pill: a short label, coloured by status. */
export interface Pill {
  id: string;
  short: string;
  difficulty: number;
  rating?: number | null;
  status: Status;
  /** Full source and a preview, for the tooltip. */
  title: string;
}

export interface StrategyGroup {
  id: string;
  name: string;
  idea: string;
  pills: Pill[];
}

export interface StrategyFamily {
  id: string;
  name: string;
  color: string;
  blurb: string;
  problems: number;
  solved: number;
  techniques: (StrategyGroup & {
    solved: number; topics: { id: string; name: string }[];
    /** First-try accuracy, as on a topic (TopicStats.first_try). */
    answered?: number; first_try?: number | null;
  })[];
}

/** One line of the Techniques page (backend/amc/techniques.py). */
export interface TechniqueEntry {
  /** Its address: /techniques/<id>. */
  id: string;
  /** Its place in its subject, 1 the easiest. */
  number: number;
  name: string;
  /** 1 the basics, 2 core contest tools, 3 advanced (TechniqueTier). */
  tier: number;
  /** TeX in `$...$`, rendered with MathText. */
  formulas: string[];
  tip: string;
  /**
   * The problems that use this entry and the account's solved ones: those of the bank's
   * technique it is, or, for an entry that is none, its own (backend/amc/sheet_tags.json,
   * `id` then being the entry's id). Null when no problem uses it.
   */
  technique: { id: string; name: string; problems: number; solved: number } | null;
  /** A worked example (backend/amc/technique_examples.py), shown on the technique's page. */
  example: { problem: string; answer: string; steps: string[] } | null;
}

export interface TechniqueTier {
  tier: number;
  name: string;
  blurb: string;
}

/** A problem of the bank offered to try on a technique's page. */
export interface TechniqueTry {
  id: string;
  short: string;
  rating: number | null;
  topic_name: string;
  source: string;
  preview: string;
  solved: boolean;
}

/** The Guide (backend/amc/guide.py): one rung of the ladder from the first AMC 10 problems to the last AIME ones. */
export interface GuideLevel {
  level: number;
  name: string;
  where: string;
  ratings: [number, number];
}

export interface GuideEntry {
  id: string;
  number: number;
  level: number;
  name: string;
  topic: { id: string; name: string };
  /** Its page on the formula sheet (/resources/:id). */
  sheet: { id: string; name: string } | null;
  learn: string[];
  /** Our own problem on the technique, with its solution. */
  sample: { problem: string; steps: string[]; answer: string };
  tries: TechniquePage['tries'];
}

/** An entry's explanation on its own page (backend/amc/guide_explain.py). */
export interface GuideExplain {
  idea: string;
  /** The signs that a problem wants it. */
  when: string[];
  /** The mistake to watch for. */
  trap: string;
}

/** One of an entry's four practice sets (backend/amc/guide.py SETS), as it would be dealt now. */
export interface GuideSet {
  mode: StudyMode;
  title: string;
  about: string;
  count: number;
  /** The set's clock, or null when it is untimed. */
  minutes: number | null;
  /** The Guide level its problems come from. */
  level: number;
}

export interface GuideEntryBrief {
  id: string;
  name: string;
  level: number;
  topic: { id: string; name: string };
}

/** GET /api/amc/guide/:id: one Guide entry's own page (/guide/:subject/:entry). */
export interface GuideEntryPage {
  subject: { id: CategoryId; name: string; color: string };
  level: GuideLevel & { goal: string };
  entry: Omit<GuideEntry, 'tries' | 'topic' | 'sheet'> & {
    explain: GuideExplain;
    topic: { id: string; name: string; summary: string };
    sheet: { id: string; name: string; formulas: string[]; tip: string } | null;
  };
  /** The id its sets go by on the practice set page (/practice/:id). */
  set_id: string;
  sets: GuideSet[];
  /** The bank's problems on it: up to twenty at its level, a few a level below and above. */
  problems: Record<'level' | 'below' | 'above', (ProblemSummary & { level_of: number })[]>;
  /** Solved, of the bank's problems at its level. */
  progress: { solved: number; total: number };
  prev: GuideEntryBrief | null;
  next: GuideEntryBrief | null;
  /** Every entry of its subtopic, in order, this one with them. */
  ladder: GuideEntryBrief[];
}

export interface GuideSubject {
  id: string;
  name: string;
  color: string;
  blurb: string;
  /** What each level is for in this subject, in level order. */
  goals: string[];
  entries: GuideEntry[];
}

/** GET /api/amc/techniques/:id: one technique's page. */
export interface TechniquePage {
  entry: TechniqueEntry;
  tier: TechniqueTier;
  section: { id: string; name: string; color: string; blurb: string; count: number };
  tries: TechniqueTry[];
  previous: { id: string; name: string } | null;
  next: { id: string; name: string } | null;
}

export interface TechniqueSection {
  id: string;
  name: string;
  color: string;
  blurb: string;
  entries: TechniqueEntry[];
}

export interface Topic extends TopicStats {
  id: string;
  category: CategoryId;
  name: string;
  weight: number;
  levels: Level[];
  summary: string;
  ideas: string[];
  /** The Ideas card: what to do, when, and a worked example (backend/amc/ideas.py). */
  playbook?: PlaybookMove[];
  /** The mistake that costs the most points on this topic. */
  trap?: string;
  pills?: Pill[];
}

export interface PlaybookMove {
  move: string;
  when: string;
  example: string;
}

/** A problem on a topic page's strategy list: a pill plus what the row shows. */
export interface TopicRow extends Pill {
  source: string;
  statement: string;
}

/** One problem of a posted test: its text, choices, answer and solution. */
export interface PostProblem {
  statement: string;
  /** Five choices for the AMC; null for an AIME problem. */
  choices: string[] | null;
  /** A letter A-E, or the AIME integer. */
  answer: string;
  solution: string;
}

/**
 * Something posted by hand (backend/amc/posts.py): one problem with its answer
 * and solution, or a whole test whose `problems` carry theirs and whose `key`
 * is the answer key.
 */
export interface Post extends PostProblem {
  id: string;
  kind: 'problem' | 'test';
  author: string;
  level: Level;
  title: string;
  /** A test's problems, in order; null for a single problem. */
  problems: PostProblem[] | null;
  /** A test's answers, in order; null for a single problem. */
  key: string[] | null;
  created_at: string;
  updated_at: string;
  can_edit: boolean;
}

export interface PostDraft extends PostProblem {
  kind?: 'problem' | 'test';
  level: Level;
  title: string;
  problems?: PostProblem[] | null;
}

/** One of the up-to-three problems a topic page suggests doing next. */
export interface NextPick extends ProblemSummary {
  kind: 'retry' | 'next' | 'stretch';
  reason: string;
}

export interface MockBrief {
  id: string;
  contest_id: string;
  name: string;
  level: Level | '';
  kind: 'mock' | 'logged';
  score: number;
  correct: number;
  wrong: number;
  blank: number;
  seconds: number;
  note: string;
  at: string;
  max?: number;
  /** Read against the paper's real results (backend/amc/results.py); null for a mock set. */
  standing?: Standing | null;
  /** The same result on the latest A and B papers, for every paper and mock set (results.on_latest). */
  adjusted?: number;
}

/** A score read against the official paper it was sat on. */
export interface Standing {
  score: number;
  /** Under that year's scoring (a blank was 2.5 until 2006). */
  scored_as: number;
  /** The same result on the latest A and B papers (I and II on the AIME). */
  adjusted: number;
  /** About what share of the real field it beat, 0-100. */
  percentile: number | null;
  /** "Top N%". */
  top: number | null;
  floor: number | null;
  vs_floor: number | null;
  award: string;
  mean: number | null;
  students: number | null;
}

/** One official paper's published results. */
export interface PaperResults {
  mean?: number;
  median?: number;
  floor?: number;
  floor_pct?: number;
  top25?: number;
  top10?: number;
  hr?: number;
  top2_5?: number;
  dhr?: number;
  students?: number;
  top5?: number;
  top1?: number;
  usamo?: number | Record<string, number>;
  usajmo?: number | Record<string, number>;
  blank_points: number;
}

export interface TodayItem {
  key: string;
  label: string;
  /** One line under the label: how big, how fast, and why. */
  detail?: string;
  /** About how long it takes. */
  minutes?: number;
  to: string;
  done: boolean;
  progress?: number;
  goal?: number;
}

/** Today on the plan: marked complete, or ready to be (every item ticked). */
export interface PlanDay {
  date: string;
  complete: boolean;
  completed_at: string | null;
  ready: boolean;
}

/** How often the plan has been kept, and how big the days ahead are (backend/amc/consistency.py). */
export interface Consistency {
  window: number;
  rate: number | null;
  /** The share of the planned minutes each day now holds. */
  load: number;
  status: 'new' | 'on-track' | 'lighter' | 'ahead';
  minutes: number;
  adjusted: number;
  study_days: number;
  complete: number;
  partial: number;
  missed: number;
  extra: number;
  run: number;
  avg_minutes: number | null;
  trend: 'up' | 'down' | 'flat' | null;
  before_rate: number | null;
  days: { date: string; study: boolean; status: 'complete' | 'partial' | 'missed' | 'rest' | 'extra'; minutes: number }[];
  text: string;
}

/** How a topic is trained, from its kind of weakness (backend/amc/planning.py). */
export type StudyMode = 'learn' | 'accuracy' | 'timed' | 'mixed' | 'spaced' | 'practice' | 'challenge';
export type WeaknessKindId = 'conceptual' | 'execution' | 'speed' | 'recognition' | 'retention';

/** One of the five difficulty levels, and a practice mix across them. */
export interface DifficultyLevel { level: number; name: string; means: string; ratings: number[]; top: number; typical: number }
export type DifficultyMix = { level: number; share: number }[];
export interface DifficultyPlan { ceiling: number; mix: DifficultyMix; levels: DifficultyLevel[] }

/** A topic's handpicked practice set (backend/amc/practice.py). */
export interface PracticeSetPayload {
  topic: { id: string; name: string; category: CategoryId };
  mode: StudyMode;
  title: string;
  instructions: string;
  seconds: number | null;
  /** The whole set's time on the clock (seconds a problem times the set's size), or null for an untimed set. */
  total_seconds: number | null;
  size: number;
  hide_topic: boolean;
  level: Level;
  mix: DifficultyMix;
  suggested: StudyMode;
  modes: { id: StudyMode; title: string }[];
  problems: (ProblemSummary & { level_of: number })[];
  /** A position drill's own facts, when the set is one (backend/amc/drills.py). */
  drill?: DrillSummary;
  /** A mixed drill's topics, when the set is one: the week's topics shuffled together (backend/amc/practice.py). */
  mixed?: { topics: { id: string; name: string; category: CategoryId }[] };
  /** The Guide entry, when the set is one of its four (backend/amc/guide.py). */
  guide?: { entry: string; name: string; subject: CategoryId; subject_name: string; level: number };
}

/**
 * A position drill (backend/amc/drills.py): twenty problems from one stretch
 * of real papers (#1-10, 11-15, 16-20, 21-25), on one clock at the student's
 * own pace for those problems.
 */
export interface DrillSummary {
  id: string;
  name: string;
  from: number;
  to: number;
  level: Level;
  count: number;
  about: string;
  total_seconds: number;
  /** The drill's clock at the student's pace, and at contest pace. */
  minutes: number;
  contest_minutes: number;
  /** About how many the student can expect to get right. */
  expected: number;
  rating: [number, number] | null;
}

/** One topic's study priority: expected points from studying it, and why. */
export interface StudyPriority {
  id: string;
  name: string;
  category: CategoryId;
  priority: number;
  /** About how many points a few weeks on it would add. */
  gain: number;
  factors: {
    frequency: number; share: number; mastery: number | null; answered: number; right: number;
    level: number | null; feasibility: number; recency: number; days_since: number | null;
    importance: number; builds: number; mock_lost?: number; mock_missed?: number;
  };
  kinds: Partial<Record<WeaknessKindId, { score: number; evidence: string; count: number }>>;
  kind: WeaknessKindId | null;
  mode: StudyMode;
  mode_label: string;
  why: string;
  /** What difficulty to practise it at. */
  mix: DifficultyMix;
}

/** One kind of weakness, the topics showing it, and how to train it. */
export interface WeaknessKind {
  id: WeaknessKindId;
  name: string;
  mode: StudyMode;
  means: string;
  approach: string;
  count: number;
  topics: { id: string; name: string; category: CategoryId; evidence: string; score: number }[];
}

/** One of the topics the student gets right least often (backend/amc/planning.py `weakest`). */
export interface WeakestTopic {
  id: string; name: string; category: CategoryId; kind: WeaknessKindId | null; answered: number; right: number;
}

export interface PlanWeek {
  number: number;
  start: string;
  end: string;
  phase: 'Foundations' | 'Core' | 'Contest mode' | 'Taper';
  note: string;
  focus: { id: string; name: string; category: CategoryId; mode?: StudyMode; mode_label?: string; gain?: number;
           mix?: DifficultyMix; reason?: string }[];
  problems: number;
  mock: boolean;
  /** Every mock the week holds is sat. */
  mock_done: boolean;
  /** How many timed mocks the week holds (0-2), and how many of them are sat. */
  mocks?: number;
  mocks_done?: number;
  /** A topic from an earlier week, back for one short spaced set this week. */
  revisit?: { id: string; name: string; category: CategoryId; mode?: StudyMode; mode_label?: string;
              mix?: DifficultyMix; reason?: string } | null;
  /** How its sets are drawn: one topic a set, or the week's topics shuffled together. */
  drills?: DrillStyle;
  current: boolean;
  past: boolean;
  /** Distinct problems answered that week; on past weeks and this one only. */
  answered?: number;
  /** The week's seven days, Monday first, each sized to the plan's minutes a study day. */
  days?: PlanDay[];
}

/** One thing on a day of the plan: a review set, a practice or challenge set, the key ideas, a mock. */
export interface PlanBlock {
  /** The day it was dealt on and its place there: what moving it is told by. */
  id?: string;
  kind: 'review' | 'practice' | 'challenge' | 'read' | 'mock';
  label: string;
  detail: string;
  minutes: number;
  to: string;
  count?: number;
  mode?: StudyMode;
  topic?: string;
  /** A mixed drill's topics (its `topic` is then the drill's id, 'mix~…'). */
  topics?: string[];
  /** The topic's name, for a set or its key ideas; the paper's, for a mock. */
  name?: string;
  done?: boolean;
  /** A mock's paper: its contest id, and whether it is an official one. */
  contest?: string;
  official?: boolean;
  /** A set the student added to the day, beyond the plan's. */
  added?: boolean;
}

/** What a day of the plan can be changed to (POST /api/amc/plan/day/edit). */
export type DayAction = 'rest' | 'study' | 'fill' | 'mock' | 'more' | 'less' | 'reset';

/** How the student changed a day: what it became, and sets added (or taken off, below zero). */
export interface DayEdit { kind: '' | 'rest' | 'study' | 'fill' | 'mock'; extra: number;
  /** Sets were dragged onto the day, off it or about it. */
  moved?: boolean }

export interface PlanDay {
  date: string;
  weekday: 'Mon' | 'Tue' | 'Wed' | 'Thu' | 'Fri' | 'Sat' | 'Sun';
  rest: boolean;
  /** Whether the plan itself had it as a rest day, before any change. */
  planned_rest?: boolean;
  /** The student's change to the day, if any. */
  edit?: DayEdit | null;
  minutes: number;
  blocks: PlanBlock[];
  today: boolean;
  past: boolean;
}

/**
 * The rating out of 12 every page shows (backend/amc/smart.py `current_rating`):
 * one fit over the sets (every answer outside a sitting) and the recent contest
 * results, each contest answer counting five times a set answer and contests at
 * most 80% (`contest_share` is what they carried). With no
 * contest result yet it is the sets' alone (`contest_share` 0).
 */
export interface Rating {
  /** On the 1-12 scale, to one decimal. */
  value: number;
  out_of: 12;
  /** The level the contest results say, or null with none in the last six months. */
  contests: number | null;
  /** The level the sets (and other answers outside a sitting) say, or null with none. */
  sets: number | null;
  /** The contests' share of the evidence (0-0.8 with sets; 1 with no set answer; 0 with no contest). */
  contest_share: number;
  /** How many contest results count. */
  sittings: number;
  /** Problems answered so far. */
  answered: number;
}

/** One of the latest A and B papers' cutoffs (backend/amc/results.py `latest_cutoffs`). */
export interface RatingCutoff {
  /** 'mean', 'top25', 'top10', 'hr' / 'top5', 'top2_5', or 'aime' for the AIME cutoff. */
  key: string;
  label: string;
  /** Share of students above it, in %, or null for the AIME cutoff. */
  top: number | null;
  /** On the latest A and B papers, averaged. */
  score: number;
  /** The rating whose expected score that is. */
  rating: number;
  /** How many of the latest papers publish it (0 when estimated, or the fixed AIME cutoff). */
  papers: number;
  /** No paper publishes it (the AIME's top 25% and 10%): estimated between its neighbours. */
  estimated: boolean;
}

/** What a rating comes to on one contest. */
export interface RatingScaleContest {
  level: Level;
  max: number;
  /** [rating, expected score] every quarter point from 0 to 12. */
  curve: [number, number][];
  cutoffs: RatingCutoff[];
  /** The papers the cutoffs come from: the latest A and B (I and II) with published statistics. */
  papers: string[];
  /** The expected score at the account's rating. */
  you: number;
}

export interface RatingScale {
  rating: Rating;
  contests: RatingScaleContest[];
  target: Level;
}

export interface Dashboard {
  rating: Rating;
  stats: {
    solved: number;
    attempted: number;
    total: number;
    accuracy: number | null;
    streak: number;
    due: number;
    in_review: number;
    mastered: number;
    minutes: number;
    mocks: number;
  };
  target: Level;
  goal: number;
  /** Null until `projection_min` problems have been answered. */
  projected: Record<Level, number | null>;
  projection_min: number;
  categories: Category[];
  weakest: {
    id: string; name: string; category: CategoryId; mastery: number; accuracy: number | null;
    attempted: number; first_right: number;
  }[];
  next_problem: ProblemSummary | null;
  performance: RecentPerformance;
  plan: null | {
    target: Level;
    exam_date: string;
    goal_score: number;
    days_left: number;
    week: PlanWeek | null;
    today: TodayItem[];
    day: PlanDay;
    consistency: Consistency;
  };
  last_mock: MockBrief | null;
  /** The placement check, offered to a new account that has not taken it. */
  placement?: { offer: boolean; size: number };
}

export interface PerformanceWindow {
  answered: number;
  correct: number;
  accuracy: number | null;
  revealed: number;
  minutes: number;
  avg_seconds: number | null;
  days: number;
  hardest: { id: string; rating: number; short: string } | null;
}

export interface ScorePoint {
  id: string;
  contest_id: string;
  name: string;
  level: Level | '';
  kind: 'mock' | 'logged';
  score: number;
  max: number | null;
  at: string;
  /** The score on the latest A and B papers: through the MAA's figures, or a mock set's problem ratings. */
  adjusted: number;
  top: number | null;
  floor: number | null;
  vs_floor: number | null;
  award: string;
}

export interface Note {
  tone: 'up' | 'down' | 'flat';
  text: string;
}

/** The dashboard's recent performance: this week against last. */
export interface RecentPerformance {
  /** The last 7 days, ending today (rolling, not a calendar week). */
  this_week: PerformanceWindow;
  /** The 7 days before those. */
  last_week: PerformanceWindow;
  days: { date: string; answered: number; correct: number }[];
  mocks: ScorePoint[];
  notes: Note[];
  /** The last 7 days against the 7 before, in one sentence. */
  summary: { tone: 'up' | 'down' | 'flat'; text: string };
  /** The newest score, and its change from the one before by the difficulty-adjusted score. */
  latest: (ScorePoint & { change: number | null; change_text: string }) | null;
}

export interface ProblemFilters {
  level?: string;
  category?: string;
  topic?: string;
  difficulty?: string;
  status?: string;
  technique?: string;
  q?: string;
  sort?: string;
  source?: string;
  /** Whole rating steps, comma separated: "3" covers 3 and 3.5. */
  rating?: string;
  /** Problem number within its contest, a past paper's year, or a mock contest id. */
  number?: string;
  year?: string;
  mock?: string;
}

export interface ProblemList {
  problems: ProblemSummary[];
  total: number;
  counts: Record<Status, number>;
  /** Problems in each whole rating step, "1" to "10". */
  rating_counts: Record<string, number>;
  kinds: Record<'summit' | 'step' | 'official' | 'ai', number>;
  mocks: { id: string; name: string; level: Level; family: 'summit' | 'step'; set: number | null }[];
  years: { year: number; count: number }[];
  families: { id: string; name: string; techniques: { id: string; name: string }[] }[];
  official: number;
  topics: { id: string; name: string; category: CategoryId }[];
  categories: Category[];
  techniques: { id: string; name: string }[];
}

export interface ProblemDetail {
  problem: Problem;
  status: Status;
  /** `set_id`: the stored set (amc_set_runs.id) it was answered in, '' for none. */
  attempts: {
    id?: string; answer: string; correct: boolean; at: string; source: string; seconds: number; set_id?: string;
    miss_reason?: MissReasonId | null;
  }[];
  /** The last answer, when it was a miss: why and what next. */
  miss?: MissState | null;
  /** Shown as an answer is marked Certain, where Certain has often been wrong. */
  confidence_nudge?: string | null;
  review: ReviewItem | null;
  /** Whether it is out of reach of the account's level for now. */
  reach: Reach;
  related: ProblemSummary[];
  /** The topic Previous and Next walk, when the problem was opened from one. */
  topic?: string | null;
  prev: string | null;
  next: string | null;
  /** Where it sits in the filtered list it was opened from, if it was. */
  position?: { at: number; of: number } | null;
}

/** The placement check at sign-up (backend/amc/placement.py). */
export interface PlacementResult {
  theta: number;
  se: number;
  /** On the 1-12 scale, to the half. */
  level: number;
  right: number;
  answered: number;
  blank: number;
  /** The last problem number on a typical paper they'd more likely than not get right. */
  reach: number;
  contest: Level;
  subjects: { id: CategoryId; name: string; right: number; total: number }[];
  summary: string;
  strongest: string | null;
  weakest: string | null;
}

export interface PlacementState {
  level: Level;
  answered: number;
  total: number;
  /** The problem to answer now: no answer, no source, no rating. */
  problem: Pick<Problem, 'id' | 'statement' | 'choices' | 'format' | 'topic_name' | 'category' | 'category_name'> | null;
  done: boolean;
  result: PlacementResult | null;
}

/** Why a miss happened (backend/amc/misses.py). */
export type MissReasonId = 'concept' | 'careless' | 'misread' | 'time' | 'guess' | 'method';

/** How sure an answer is, said before it is checked (backend/amc/confidence.py). */
export type ConfidenceId = 'certain' | 'somewhat' | 'guessed';

export interface MissChoice { id: MissReasonId; label: string; means: string }

/** A problem suggested after a miss. */
export interface MissProblem {
  id: string;
  short: string;
  rating: number | null;
  topic_name: string;
  source: string;
  preview: string;
  /** Why this one: "Uses casework", "A related idea: …". */
  why?: string;
}

/** What to do after a miss put down to a reason. */
export interface MissStep {
  reason: MissReasonId;
  label: string;
  title: string;
  body: string;
  /** The technique's idea, when the method was the gap. */
  idea: { technique: string; name: string; text: string } | null;
  problems: MissProblem[];
  /** A practice set to go to. */
  action: { label: string; to: string } | null;
  more: { label: string; to: string } | null;
}

/** The last answer's miss, on the problem page: why, if said, and the next step. */
export interface MissState {
  attempt_id: string;
  reason: MissReasonId | null;
  choices: MissChoice[];
  step: MissStep | null;
}

/** The tutor (backend/amc/tutor.py): a miss worked back through one step at a time. */
export interface TutorStep {
  /** The step as the write-up has it. */
  text: string;
  /** The number the step works out, asked for before it is read: the step
   *  with that number boxed out, and the number ("32", "2/3"). */
  check: { prompt: string; value: string } | null;
}

export interface TutorLesson {
  technique: { id: string; name: string; idea: string } | null;
  insight: string | null;
  trap: string | null;
  steps: TutorStep[];
  /** What the wrong answer says before any step: a usual slip, or what step `step` works out. */
  diagnosis: { kind: 'slip' } | { kind: 'step'; step: number; value: string } | null;
  /** No write-up: the solutions on AoPS. */
  aops_url: string | null;
}

export type TutorMark = 'right' | 'wrong' | 'had' | 'missed' | '';
export type TutorStage = 'idea' | 'steps' | 'twin' | 'done';

export interface TutorTwin extends MissProblem {
  /** From the student's own next answer to it. */
  result: '' | 'passed' | 'failed';
}

export interface TutorRun {
  id: string;
  problem_id: string;
  stage: TutorStage;
  /** One mark per step of the write-up. */
  steps: TutorMark[];
  broken: number | null;
  twins: TutorTwin[];
  outcome: '' | 'passed' | 'failed' | 'closed';
  /** Another twin is on offer after the last was missed. */
  can_retry: boolean;
}

export interface AttemptReply {
  correct: boolean;
  given: string;
  problem: Problem;
  review: { stage: number; due: string; status: string } | null;
  moved: boolean;
  /** The set the answer was counted in ('' when it was not: no set, or one already over). */
  set_id?: string;
  /** Seconds it took (kept by the page, so a set reopened shows the time it was answered in). */
  seconds?: number;
  /** The answer's id, to say why it was missed. */
  attempt_id?: string;
  /** The reasons to choose from, on a miss; null when right. */
  reasons?: MissChoice[] | null;
}

/** A set walked one problem after another, as stored (backend/amc/setreport.py). */
export type SetKind = 'practice' | 'review' | 'weak';

/** One line of a set: what it was and how it went. */
export interface SetBrief {
  id: string;
  kind: SetKind;
  mode: string;
  title: string;
  topic: string;
  topic_name: string;
  started_at: string;
  finished_at: string;
  time_up: boolean;
  total: number;
  right: number;
  wrong: number;
  revealed: number;
  /** Passed over with Skip (and not answered after). */
  skipped: number;
  /** Neither answered nor skipped: the set was left, or its clock ran out. */
  unanswered: number;
  answered: number;
  accuracy: number | null;
  /** Every problem answered or skipped, or the set ended. */
  finished: boolean;
}

/** How a problem went in a set. 'skipped' was passed over with Skip;
 *  'unanswered' was never reached (left, or the clock ran out). */
export type SetResult = 'right' | 'wrong' | 'revealed' | 'skipped' | 'unanswered';

/** One problem of a finished set, as it went in that set. */
export interface SetReportRow {
  n: number;
  id: string;
  source: string;
  topic: string;
  topic_name: string;
  category: CategoryId;
  technique_name: string;
  rating: number;
  level_of: number;
  result: SetResult;
  /** What was given, as '(C)' or '42'; '' when revealed, skipped or unanswered. */
  given: string;
  /** The answer; '' when skipped or unanswered, so it is not given away. */
  answer: string;
  seconds: number;
  /** Seconds a problem this hard should take this student at contest pace. */
  par: number;
  slow: boolean;
  over_pace: boolean;
  /** The model's chance of a right answer for this student before the set. */
  chance: number;
  careless: boolean;
  stretch: boolean;
  seen_before: boolean;
  before: 'right' | 'missed' | null;
  review: { due: string; stage: number; status: string } | null;
}

export interface SetReport extends SetBrief {
  seconds: number | null;
  per_problem: number | null;
  used: number;
  expected: number;
  verdict: string;
  notes: { kind: 'careless' | 'revealed' | 'slow' | 'stretch' | 'skipped' | 'unanswered'; text: string; ids: string[] }[];
  problems: SetReportRow[];
  right_ids: string[];
  missed_ids: string[];
  skipped_ids: string[];
  unanswered_ids: string[];
  level: { before: number; after: number; moved: number };
  topics: { id: string; name: string; category: CategoryId; total: number; right: number;
            before: number | null; after: number | null; moved: number | null }[];
  next: {
    topic: string; topic_name: string; mode: StudyMode; mode_title: string;
    kind: string | null; kind_name: string | null; approach: string | null; evidence: string | null;
    mastery: number | null; answered: number; mix: string; rank: number; of: number; href: string;
  }[];
}

/** A set as it is dealt, to be recorded (POST /api/amc/sets). */
export interface NewSet {
  kind: SetKind;
  problems: string[];
  topic?: string;
  mode?: string;
  title?: string;
  /** The whole set's clock, if it has one. */
  seconds?: number | null;
}

export interface SetModeStats {
  id: string;
  title: string;
  sets: number;
  right: number;
  answered: number;
  dealt: number;
  accuracy: number | null;
}

export interface ReviewQueue {
  due: ReviewItem[];
  upcoming: ReviewItem[];
  mastered: ReviewItem[];
  /** On hold as too challenging, closest to coming back first. */
  parked: ReviewItem[];
  forecast: { date: string; count: number }[];
  by_topic: { name: string; count: number }[];
  intervals: number[];
}

/** One problem in the weak-topics bank, with the topic that put it there. */
export interface WeakProblem extends ProblemSummary {
  weak_topic: string;
  weak_topic_name: string;
  /** The modelled chance of a first-try right answer (backend/amc/smart.py). */
  chance: number;
}

/** Twelve problems from the weakest topics (backend/amc/weak.py). */
export interface WeakBank {
  target: Level;
  mocks: boolean;
  draw: number;
  size: number;
  topics: {
    id: string; name: string; attempted: number; first_right: number;
    /** Problems in the topic got wrong first time. */
    missed: number;
    accuracy: number | null; in_review: number; picked: number;
  }[];
  problems: WeakProblem[];
  pool: { official: number; mock: number };
}

export interface Format {
  count: number;
  minutes: number;
  max: number;
  scoring: string;
}

export interface MockContest extends Format {
  id: string;
  name: string;
  level: Level;
  blurb: string;
  /** 'summit': the five full sets per contest; 'step': the original warm-up mocks. */
  family: 'summit' | 'step';
  set: number | null;
  attempts: number;
  best: number | null;
  /** Mean rating of its problems against a real paper's, on the 1-12 scale. */
  difficulty?: MockDifficulty | null;
}

export interface MockDifficulty {
  average: number;
  real: number;
  /** Negative: plays easier than a real paper. */
  vs_real: number;
}

export interface PastContest extends Format {
  id: string;
  name: string;
  year: number;
  level: Level;
  paper: string;
  season: string;
  problems_url: string;
  answers_url: string;
  logged?: MockBrief | null;
  /** How many of its problems have been imported (count = all of them). */
  imported?: number;
  /** How many of its problems have an AMC Guide write-up. */
  written?: number;
  /** Scores logged or sittings taken on it, and the best of them. */
  sittings?: number;
  best?: number | null;
}

export interface ContestList {
  mocks: MockContest[];
  years: { year: number; contests: PastContest[] }[];
  history: MockBrief[];
  formats: Record<Level, Format>;
  imported: number;
  /** Whether this account may import papers (only `temu`). */
  can_import: boolean;
}

/** How a problem of a paper stands: right first time, right after a miss, missed and still open, or untouched. */
export type ContestProgress = 'first' | 'fixed' | 'open' | 'new';

/** One line of an official paper's answer key, with AMC Guide's write-up when there is one. */
export interface KeyRow {
  number: number;
  id: string;
  answer: string;
  solution: string[] | null;
  insight: string | null;
  trap: string | null;
}

export interface ContestDetail {
  contest: (MockContest & { kind: 'mock' }) | (Omit<PastContest, 'imported'> & { kind: 'past'; imported: boolean });
  problems: (Problem & { number: number; status: Status; progress: ContestProgress })[];
  history: MockBrief[];
  /** Whether this account may import or remove the paper (only `temu`). */
  can_import: boolean;
  /** An official paper this account unlocked by hand before sitting it. */
  unlocked?: boolean;
  /** The timed sitting in progress on this paper, kept on the account. */
  sitting?: SittingState | null;
  /** How the paper went for real: mean, AIME floor, honor rolls (official papers). */
  results?: PaperResults | null;
  /** An official paper only part brought in: the numbers of the problems that
   *  are (each can be practised; the paper is sat once all of them are in). */
  partial?: number[];
  /** The score plan in a line, for the cover page (null before there is one). */
  score_plan?: { level: Level; goal: number; stretches: Pick<PlanStretch, 'zone' | 'label' | 'from' | 'to' | 'minutes'>[] } | null;
}

/** A timed contest in progress, as the server keeps it (table `amc_sittings`). */
export interface SittingState {
  /** Seconds of contest time used so far: only time spent on the sitting page. */
  used: number;
  answers: Record<string, string>;
  flags: number[];
  /** How sure each answer is, for the ones marked. */
  confidence?: Record<string, ConfidenceId>;
  started_at?: string;
  updated_at?: string;
}

export interface MockRow {
  number: number;
  problem_id: string;
  given: string;
  answer: string | number;
  result: 'correct' | 'wrong' | 'blank';
  topic: string;
  topic_name: string;
  difficulty: number;
  rating?: number | null;
  statement: string;
  solution: string[] | null;
  insight: string | null;
  trap: string | null;
  choices: string[] | null;
  diagram: string;
  /** Why it was missed, if said; and the reasons that fit (fewer for a blank). Null when right. */
  miss_reason?: MissReasonId | null;
  reasons?: MissChoice[] | null;
  /** Where the score plan the student had that day put this problem (null: no plan yet). */
  plan_zone?: PlanZone | null;
}

/** Where the score plan puts a problem (backend/amc/scoreplan.py). */
export type PlanZone = 'bank' | 'work' | 'sure' | 'later' | 'skip';

export interface PlanStretch {
  zone: PlanZone;
  label: string;
  means: string;
  from: number;
  to: number;
  minutes: number;
  /** The chances in the stretch, whole percents. */
  low: number;
  high: number;
}

export interface ScorePlan {
  level: Level;
  goal: number;
  max: number;
  count: number;
  /** The fewest right answers the goal takes, with 0-3 wrong ones (one row on the AIME). */
  arithmetic: { right: number; wrong: number; blank: number; score: number }[];
  /** The level (1-12) whose best play expects the goal; null if none does. */
  needs: number | null;
  /**
   * How the level was read from the sittings (backend/amc/mockscore.py): the
   * level their scores on the latest papers show, how far which problems were
   * right (each at its own difficulty) moves it, and how many answers that read.
   */
  reading?: { scores: number; shift: number; answers: number } | null;
  qualify?: number | null;
  goals: number[];
  line: number;
  zones: Record<PlanZone, { label: string; means: string }>;
  /** False until there is enough to draw it (`answered` of `needed`). */
  ready: boolean;
  answered?: number;
  needed?: number;
  /** Drawn at the level the sittings showed, or at the practice level. */
  source?: 'sittings' | 'practice';
  sittings?: number;
  theta?: number;
  practice?: number;
  positions?: { number: number; zone: PlanZone; chance: number; minutes: number }[];
  stretches?: PlanStretch[];
  aim?: number;
  banked?: number;
  worked?: number;
  expected_right?: number;
  minutes?: number;
  limit?: number;
  pace_answers?: number;
  /** The plan by subject: each number's zone for a problem in that subject, at the level in it. */
  subjects?: PlanSubject[];
  /** How far up the paper each topic with enough answers is worth working, furthest first. */
  topics?: PlanTopic[];
  /** The last number a typical problem is worth working (bank or work), to read `topics` against. */
  work_to?: number;
  /** Only from a sitting: what following the plan scores, and its chance of the goal. */
  expected?: number;
  chance?: number;
  /** Only from a sitting: the middle 80% of outcomes, low to high. */
  range?: [number, number];
  /** Only from a sitting: what makes the range as wide as it is, each in points (one standard deviation). */
  spread?: { luck: number; level: number; paper: number; form: number | null; sittings: number };
  answer_all?: number;
  headline?: string;
}

export interface PlanSubject {
  id: CategoryId;
  name: string;
  /** The level in the subject against the overall one, in rating points. */
  offset: number;
  level: number;
  answers: number;
  /** Enough answers to tell this subject's level apart from the overall one. */
  told: boolean;
  cells: { number: number; zone: PlanZone; chance: number }[];
  stretches: PlanStretch[];
  work_to: number;
  answer_to: number;
}

export interface PlanTopic {
  id: string;
  name: string;
  subject: CategoryId;
  offset: number;
  answers: number;
  work_to: number;
  answer_to: number;
}

/** A timed sitting against the plan the student had that day. */
export interface PlanReview {
  level: Level;
  source: 'sittings' | 'practice';
  theta: number;
  guesses: number[];
  slips: { number: number; result: 'wrong' | 'blank'; chance: number }[];
  past_line: number[];
  left: number[];
  lost_guessing: number;
  lost_slips: number;
  score: number;
  plan_score: number;
  banked_score: number;
  goal: number;
  headline: string;
}

export interface ScorePlanPayload {
  target: Level;
  default_goal: number;
  plan: ScorePlan;
  sittings: (MockBrief & { review: PlanReview })[];
  /** What to do, in a glance; null before there is a plan. */
  strategy?: ExamStrategy | null;
  execution?: ExecutionAnalysis | null;
  confidence?: ConfidenceAnalysis | null;
}

/** The exam strategy (backend/amc/execution.py `strategy`). */
export interface ExamStrategy {
  rows: { id: 'secure' | 'solve' | 'selective' | 'skip'; name: string; questions: string; strategy: string; minutes: number | null }[];
  position: { average: number | null; estimate: number | null; target: number };
  opportunity: { kind: 'sit' | 'execution' | 'guessing' | 'learn' | 'grow'; text: string; points: number | null };
  action: { text: string; links: { label: string; to: string; title?: string }[] };
}

/** One problem missed in a recent timed sitting. */
export interface ExecutionMistake {
  mock_id: string;
  mock: string;
  at: string;
  number: number;
  problem_id: string;
  topic: string;
  topic_name: string;
  subject: CategoryId;
  result: 'wrong' | 'blank';
  zone: PlanZone | null;
  /** One the plan counted on. */
  expected: boolean;
  /** The kind of error the student said it was; null until they say. */
  type: MissReasonId | null;
  type_label: string | null;
  choices: MissChoice[];
  lost: number;
}

/** What keeps going wrong in the recent sittings (backend/amc/execution.py `analysis`). */
export interface ExecutionAnalysis {
  sittings: number;
  mistakes: ExecutionMistake[];
  types: { id: MissReasonId; label: string; phrase: string; count: number; lost: number; numbers: number[] }[];
  lost: number;
  unmarked: { count: number; lost: number };
  trends: { id: CategoryId; name: string; before: number; now: number; change: 'up' | 'down' | 'same' }[];
  /** Where the most points are to be won back; the strategy's opportunity says the same. */
  focus: 'execution' | 'guessing' | 'learn' | null;
  title: string | null;
  body: string | null;
  summary: string | null;
  advice: { text: string; to: string | null; label: string | null }[];
}

/** How sure they said they were against how often they were right (backend/amc/confidence.py). */
export interface ConfidenceAnalysis {
  tagged: number;
  needed: number;
  ready: boolean;
  kind: 'over' | 'under' | 'steady' | null;
  headline: string | null;
  advice: string | null;
  levels: { id: ConfidenceId; label: string; count: number; right: number; accuracy: number | null }[];
  topics: { id: string; name: string; count: number; claimed: number; right: number; kind: 'over' | 'under' }[];
  recheck: { id: string; short: string; topic_name: string }[];
}

export interface MockResult {
  result: MockBrief & Format;
  contest: { id: string; name: string; level: Level; official: boolean };
  rows: MockRow[];
  report: {
    topics: { topic: string; name: string; total: number; correct: number; lost: number }[];
    bands: { label: string; correct: number; total: number; lost: number }[];
  };
  attempts: MockBrief[];
  /** The sitting against the score plan; null when there was too little before it. */
  plan?: PlanReview | null;
}

export type SubjectStrength = 'weak' | 'ok' | 'strong';
export type DrillStyle = 'focused' | 'mixed';

export interface PlanDetails {
  experience?: 'first' | 'taken' | 'qualified';
  /** School grade, '6'-'12' or 'Other'. */
  grade?: string;
  last_score?: number;
  days_per_week?: number;
  /** The weekdays studied, 0 = Monday, when chosen (then `days_per_week` is how many). */
  study_days?: number[];
  /** How many focus topics a week (1-4; two when not chosen). */
  topics_per_week?: number;
  /** Each set one topic ('focused', the default), or the week's topics shuffled together ('mixed'). */
  drill_style?: DrillStyle;
  strong?: string[];
  weak?: string[];
  /** How strong they feel in each subject, and anything more on it (both optional). */
  subjects?: Partial<Record<CategoryId, SubjectStrength>>;
  subject_notes?: Partial<Record<CategoryId, string>>;
  resources?: string;
  notes?: string;
  /** Read-only: the answers filled in from the account's record, and where each came from. */
  filled?: Partial<Record<'last_score' | 'experience' | 'days_per_week' | 'subjects' | 'strong' | 'weak', string>>;
}

export interface PlanSettings {
  target: Level;
  exam_date: string;
  goal_score: number;
  hours: number;
  details?: PlanDetails;
}

/** The AI coach's plan (backend/amc/coach.py). */
export interface CoachPlan {
  summary: string;
  starting_point: string;
  /** Three to five tasks for the current week (older plans have none). */
  this_week?: string[];
  phases: { name: string; weeks: string; goal: string; focus_topics: string[]; routine: string }[];
  weekly_schedule: { day: string; task: string; minutes: number }[];
  milestones: { week: number; target: string }[];
  focus_order: string[];
  tips: string[];
  questions: string[];
}

export interface PlanPayload {
  plan: null | (PlanSettings & {
    days_left: number;
    created_at: string;
    updated_at: string;
    details: PlanDetails;
    coach: CoachPlan | null;
    coach_at: string;
    coach_by: string;
  });
  /** Whether an AI model is configured, and which one. */
  ai: { available: boolean; label: string };
  weeks?: PlanWeek[];
  today?: TodayItem[];
  projected?: number | null;
  coverage?: { id: string; name: string; category: CategoryId; mastery: number; weight: number; attempted?: number }[];
  priorities?: StudyPriority[];
  kinds?: WeaknessKind[];
  /** The five weakest topics, or none until enough questions are answered. */
  weakest?: WeakestTopic[];
  difficulty?: DifficultyPlan;
  /** Where the student starts against the goal, from their scores and answers. */
  start?: {
    current: number | null; from: string; goal: number; gap: number | null; weeks: number | null;
    per_week: number | null; stage: 'far' | 'near' | 'there' | 'unknown'; summary: string;
  };
  defaults: { dates: Record<Level, string>; goals: Record<Level, number> };
  /** Where the student is working now, which the plan is built from. */
  level?: PlanLevel;
  day?: PlanDay;
  consistency?: Consistency;
}

export interface PlanLevel {
  level: number;
  name: string;
  means: string;
  /** Distinct problems answered: how much the level rests on. */
  measured: number;
  goal_level: number;
  goal_name: string;
  mix: DifficultyMix;
  recent: { answered: number; right: number; accuracy: number | null };
  before: { answered: number; right: number; accuracy: number | null };
  pace: { per_week: number; planned: number } | null;
}

// ---------------------------------------------------------------------------
// Smart insights and the AI layer (backend/amc/smart.py, backend/api/amc_ai.py)
// ---------------------------------------------------------------------------
export interface AIStatus {
  available: boolean;
  provider: string;
  label: string;
  used_today: number;
  limit: number;
  setup: string;
}

export interface ContestForecast {
  expected: number;
  low: number;
  high: number;
  target: number | null;
  chance: number | null;
  reach: number;
  count: number;
  /** Expected score working through the paper at the student's own pace, in the time limit. */
  timed: number;
  /** The last problem reached in the time limit at that pace. */
  reached: number;
  /** Points the clock costs: untimed minus timed. */
  speed_cost: number;
}

export interface TopicAbility {
  id: string;
  name: string;
  category: CategoryId;
  weight: number;
  answered: number;
  right: number;
  theta: number | null;
  se: number | null;
  relevant: boolean;
  priority: number;
  /** Points on the student's contest from bringing this topic up to their level. */
  points: number;
}

export interface PatternRow {
  kind: 'careless' | 'slow' | 'rushed' | 'revealed' | 'pressure';
  count: number;
  text: string;
  problems: { id: string; short: string; topic: string; rating: number }[];
}

export interface SmartStats {
  level: Level;
  goal: number;
  answered: number;
  confident: boolean;
  theta: number;
  se: number;
  band: string;
  contests: Record<Level, ContestForecast>;
  topics: TopicAbility[];
  techniques: { id: string; name: string; answered: number; theta: number }[];
  focus: TopicAbility[];
  strong: TopicAbility[];
  patterns: PatternRow[];
  trend: { week_end: string; answered: number; theta: number | null }[];
  mocks: null | { taken: number; scores: { contest: string; score: number; at: string }[]; blank_rate: number | null; by_fifth: (number | null)[] };
  next_problems: { id: string; short: string; topic: string; topic_name: string; rating: number; chance: number }[];
  review_due: number;
  /** Seconds the student takes on a first try: at their level, two points easier, two harder; contest pace. */
  pace: { timed_answers: number; at_level: number; easy: number; hard: number; contest: number };
  /** Timed mocks against what the model expects for those exact papers. */
  mock_check: null | { taken: number; gap: number; recent: { contest: string; score: number; expected: number }[] };
}

export interface Diagnosis {
  headline: string;
  diagnosis: string;
  strengths: string[];
  weaknesses: string[];
  this_week: { action: string; why: string; minutes: number; topic: string; topic_name: string }[];
  contest_strategy: string;
}

export interface InsightsPayload {
  stats: SmartStats;
  ai: AIStatus;
  diagnosis: Diagnosis | null;
  diagnosis_at: string | null;
}

/** A solution written by the AI for an official problem AMC Guide has not
 *  written up, kept only if it reached the official answer (backend/amc/writeups.py). */
export interface WrittenSolution {
  solution: string[];
  insight: string;
  trap: string;
}

export interface Explanation {
  likely_mistake: string;
  habit: string;
  right_approach: string;
  given: string;
}

export interface ImportBatch {
  url: string;
  label: string;
  contests: string[];
}

export interface BundleRow {
  id: string;
  name: string;
  problems: number;
  count: number;
  answers: number;
  complete: boolean;
  diagrams: number;
  issues: string[];
  saved: boolean;
}

export interface ImportPreview {
  preview: {
    number: number;
    statement: string;
    choices: string[] | null;
    diagram: boolean;
    topic: string;
    answer: string | number | null;
  }[];
  issues: string[];
  saved: boolean;
  count: number;
  diagrams: number;
  /** Every problem and answer found: it can be saved (missing choices are only a warning). */
  complete?: boolean;
}

export interface SearchResults {
  query: string;
  problems: { id: string; level: Level; topic_name: string; difficulty: number; rating?: number | null; preview: string; source: string }[];
  topics: { id: string; name: string; summary: string; category_name: string }[];
  contests: { id: string; name: string; level: Level; kind: 'mock' | 'past' }[];
  pages: { name: string; to: string }[];
}

export const amc = {
  dashboard: () => get<Dashboard>('/api/amc/dashboard'),
  ratingScale: () => get<RatingScale>('/api/amc/rating/scale'),
  /** The four position drills for the account's contest (backend/amc/drills.py). */
  drills: () => get<{ drills: DrillSummary[]; level: Level }>('/api/amc/drills'),
  topicSet: (topic: string, mode: string, n?: number | null) =>
    get<PracticeSetPayload>(`/api/amc/topics/${encodeURIComponent(topic)}/set?mode=${encodeURIComponent(mode)}${n ? `&n=${n}` : ''}`),
  insights: () => get<InsightsPayload>('/api/amc/insights'),
  diagnose: (refresh = false) =>
    post<{ diagnosis: Diagnosis; at: string; cached: boolean }>('/api/amc/insights/ai', { refresh }),
  aiStatus: () => get<AIStatus>('/api/amc/ai/status'),
  hint: (id: string, level: number) =>
    post<{ hint: string; level: number }>(`/api/amc/ai/hint/${encodeURIComponent(id)}`, { level }),
  /** Have an official problem's missing solution written while it is being worked on; says only whether it is ready. */
  prepareSolution: (id: string) =>
    post<{ ready: boolean }>(`/api/amc/ai/solution/${encodeURIComponent(id)}/prepare`, {}),
  /** That solution, once the problem has been answered. */
  solution: (id: string) => post<WrittenSolution>(`/api/amc/ai/solution/${encodeURIComponent(id)}`, {}),
  explain: (id: string) => post<Explanation>(`/api/amc/ai/explain/${encodeURIComponent(id)}`, {}),
  posts: (level = '', kind = '') =>
    get<{ posts: Post[]; levels: Level[] }>('/api/amc/posts', { ...(level ? { level } : {}), ...(kind ? { kind } : {}) }),
  parseTest: (level: Level, problems: string, key: string) =>
    post<{ problems: PostProblem[]; issues: string[] }>('/api/amc/posts/parse', { level, problems, key }),
  createPost: (draft: PostDraft) => post<{ post: Post }>('/api/amc/posts', draft),
  editPost: (id: string, draft: PostDraft) => put<{ post: Post }>(`/api/amc/posts/${encodeURIComponent(id)}`, draft),
  deletePost: (id: string) => del<object>(`/api/amc/posts/${encodeURIComponent(id)}`),
  splitChoices: (statement: string) =>
    post<{ statement: string; choices: string[] }>('/api/amc/posts/split', { statement }),
  createProblem: (body: { like?: string; level?: string; topic?: string; technique?: string; rating?: number }) =>
    post<{ id: string }>('/api/amc/ai/create', body),
  problems: (filters: ProblemFilters) => get<ProblemList>('/api/amc/problems', { ...filters }),
  /**
   * One problem. `walk` says which list its Previous and Next step through:
   * `{ topic }` from a topic, `{ list: '1', ...filters }` from the Problems
   * page (the filtered list, in its order), nothing for the problem's own paper.
   */
  problem: (id: string, walk: Record<string, string> = {}) =>
    get<ProblemDetail>(`/api/amc/problems/${encodeURIComponent(id)}`, walk),
  attempt: (id: string, answer: string, seconds: number, source: 'practice' | 'review' = 'practice', setId = '',
            confidence: ConfidenceId | '' = '') =>
    post<AttemptReply>(`/api/amc/problems/${encodeURIComponent(id)}/attempt`,
      { answer, seconds, source, set_id: setId, ...(confidence ? { confidence } : {}) }),
  placement: () => get<{ placement: PlacementState | null; offer: boolean; size: number }>('/api/amc/placement'),
  startPlacement: (level: Level) => post<{ placement: PlacementState }>('/api/amc/placement/start', { level }),
  /** Answer the problem dealt ('' for "Not sure"); replies with the next, or the result. */
  answerPlacement: (problemId: string, answer: string, seconds: number) =>
    post<{ placement: PlacementState; stale?: boolean }>('/api/amc/placement/answer',
      { problem_id: problemId, answer, seconds }),
  /** Finish now with what has been answered (or, never begun, decline it). */
  stopPlacement: () => post<{ placement: PlacementState }>('/api/amc/placement/stop'),
  /** Why a wrong answer happened ('' takes it back); replies with the next step. */
  missReason: (attemptId: string, reason: MissReasonId | '') =>
    post<{ reason: MissReasonId | null; step: MissStep | null }>(
      `/api/amc/attempts/${encodeURIComponent(attemptId)}/reason`, { reason }),
  /** The same for a mock's wrong answer or blank, by its number on the paper. */
  mockMissReason: (mockId: string, number: number, reason: MissReasonId | '') =>
    post<{ reason: MissReasonId | null; step: MissStep | null }>(
      `/api/amc/mocks/${encodeURIComponent(mockId)}/reason`, { number, reason }),
  /** The tutor after this problem's latest miss: whether there is anything to
   *  work through, and the run begun on it (with its lesson while open). */
  tutor: (id: string) =>
    get<{ teachable: boolean; run: TutorRun | null; lesson: TutorLesson | null }>(
      `/api/amc/problems/${encodeURIComponent(id)}/tutor`),
  /** Begin (or pick up) working back through the latest miss. */
  startTutor: (id: string) =>
    post<{ run: TutorRun; lesson: TutorLesson }>(`/api/amc/problems/${encodeURIComponent(id)}/tutor`, {}),
  /** Save a run's stage and marks, deal a twin, or put it away. `none_left`:
   *  a twin was asked for and none is left within reach. */
  saveTutor: (runId: string, body: { stage?: TutorStage; steps?: TutorMark[]; twin?: boolean; close?: boolean }) =>
    post<{ run: TutorRun; none_left: boolean }>(`/api/amc/tutor/${encodeURIComponent(runId)}`, body),
  reveal: (id: string, setId = '') =>
    post<{ problem: Problem }>(`/api/amc/problems/${encodeURIComponent(id)}/reveal`, { set_id: setId }),
  /** Record a set as it is dealt; its answers then carry the id it returns. */
  startSet: (set: NewSet) =>
    post<{ id: string; problems: string[] }>('/api/amc/sets', set),
  setReport: (id: string) => get<{ report: SetReport }>(`/api/amc/sets/${encodeURIComponent(id)}`),
  finishSet: (id: string, timeUp = false) =>
    post<{ report: SetReport }>(`/api/amc/sets/${encodeURIComponent(id)}/finish`, { time_up: timeUp }),
  sets: (limit = 20) => get<{ sets: SetBrief[]; by_mode: SetModeStats[] }>('/api/amc/sets', { limit }),
  /**
   * Record a set, or null when it cannot be (offline, an error). Never throws:
   * a set that cannot be recorded is still walked, and the problem page tries
   * again at its first answer.
   */
  recordSet: async (set: NewSet): Promise<string | null> => {
    try {
      const reply = await amc.startSet(set);
      return reply.success ? reply.id : null;
    } catch {
      return null;
    }
  },
  /** Pass over one of a set's problems, so it counts as skipped; false when
   *  that could not be saved. Never throws: moving on matters more. */
  skipInSet: async (id: string, problemId: string): Promise<boolean> => {
    try {
      return (await post<{ skipped: string[] }>(`/api/amc/sets/${encodeURIComponent(id)}/skip`,
                                                { problem_id: problemId })).success;
    } catch {
      return false;
    }
  },
  /** End a set on the account; false when that could not be saved. Never throws. */
  closeSet: async (id: string, timeUp = false): Promise<boolean> => {
    try {
      return (await amc.finishSet(id, timeUp)).success;
    } catch {
      return false;
    }
  },
  review: () => get<ReviewQueue>('/api/amc/review'),
  weakBank: (mocks: boolean, draw = 0) =>
    get<WeakBank>('/api/amc/review/weak', { mocks: mocks ? 1 : 0, draw }),
  addReview: (id: string) => post<object>(`/api/amc/review/${encodeURIComponent(id)}`),
  removeReview: (id: string) => del<object>(`/api/amc/review/${encodeURIComponent(id)}`),
  /** "Too challenging?": on hold in the review log until the level nears it. */
  parkReview: (id: string) =>
    post<{ reach: Reach; review: ReviewItem }>(`/api/amc/review/${encodeURIComponent(id)}/park`),
  noteReview: (id: string, note: string) => post<object>(`/api/amc/review/${encodeURIComponent(id)}/note`, { note }),
  topics: () => get<{ categories: (Category & { topics: Topic[] })[] }>('/api/amc/topics'),
  topic: (id: string) =>
    get<{
      topic: Topic & { category_name: string };
      problems: ProblemSummary[];
      siblings: { id: string; name: string }[];
      techniques: { id: string; name: string; count: number }[];
      by_strategy: (Omit<StrategyGroup, 'pills'> & { pills: TopicRow[] })[];
      next: NextPick[];
    }>(`/api/amc/topics/${encodeURIComponent(id)}`),
  strategies: () => get<{ families: StrategyFamily[]; untagged: number }>('/api/amc/strategies'),
  guide: () => get<{ levels: GuideLevel[]; subjects: GuideSubject[] }>('/api/amc/guide'),
  guideEntry: (id: string) => get<GuideEntryPage>(`/api/amc/guide/${encodeURIComponent(id)}`),
  techniques: () => get<{ tiers: TechniqueTier[]; sections: TechniqueSection[] }>('/api/amc/techniques'),
  technique: (id: string) => get<TechniquePage>(`/api/amc/techniques/${encodeURIComponent(id)}`),
  contests: () => get<ContestList>('/api/amc/contests'),
  contest: (id: string) => get<ContestDetail>(`/api/amc/contests/${encodeURIComponent(id)}`),
  contestKey: (id: string) => get<{ key: KeyRow[]; written: number }>(`/api/amc/contests/${encodeURIComponent(id)}/key`),
  submit: (id: string, answers: Record<string, string>, seconds: number, confidence: Record<string, ConfidenceId> = {}) =>
    post<{ id: string }>(`/api/amc/contests/${encodeURIComponent(id)}/submit`, { answers, seconds, confidence }),
  saveSitting: (id: string, sitting: Pick<SittingState, 'used' | 'answers' | 'flags' | 'confidence'>) =>
    put<{ sitting: SittingState }>(`/api/amc/contests/${encodeURIComponent(id)}/sitting`, sitting),
  discardSitting: (id: string) => del<object>(`/api/amc/contests/${encodeURIComponent(id)}/sitting`),
  unlock: (id: string, on: boolean) =>
    put<{ unlocked: boolean }>(`/api/amc/contests/${encodeURIComponent(id)}/unlock`, { on }),
  mock: (id: string) => get<MockResult>(`/api/amc/mocks/${encodeURIComponent(id)}`),
  scorePlan: (level?: Level, goal?: number) =>
    get<ScorePlanPayload>('/api/amc/score-plan', { ...(level ? { level } : {}), ...(goal != null ? { goal } : {}) }),
  deleteMock: (id: string) => del<object>(`/api/amc/mocks/${encodeURIComponent(id)}`),
  importContest: (id: string, problems: string, key: string, save: boolean) =>
    post<ImportPreview>(`/api/amc/contests/${encodeURIComponent(id)}/import`, { problems, key, save }),
  removeImport: (id: string) => del<object>(`/api/amc/contests/${encodeURIComponent(id)}/import`),
  importBatches: () => get<{ batches: ImportBatch[]; missing: number; total: number }>('/api/amc/official/batches'),
  importBundle: (text: string, save: boolean) =>
    post<{ contests: BundleRow[]; saved: number }>('/api/amc/official/import', { text, save }),
  logScore: (id: string, score: number, note: string) =>
    post<object>(`/api/amc/contests/${encodeURIComponent(id)}/log`, { score, note }),
  plan: () => get<PlanPayload>('/api/amc/plan'),
  savePlan: (settings: PlanSettings) => put<PlanPayload>('/api/amc/plan', settings),
  clearPlan: () => del<object>('/api/amc/plan'),
  check: (key: string, done: boolean) => post<PlanPayload>('/api/amc/plan/check', { key, done }),
  /** Mark today complete (every item ticked) or reopen it. */
  markDay: (done: boolean) => post<PlanPayload>('/api/amc/plan/day', { done }),
  /** Change one day of the plan, today or later: rest, study, fill, mock, one set more or fewer, or back. */
  editDay: (date: string, action: DayAction) => post<PlanPayload>('/api/amc/plan/day/edit', { date, action }),
  /** Move a set to another place on its day or another day of its week, today or later. */
  moveBlock: (block: string, date: string, index: number) =>
    post<PlanPayload>('/api/amc/plan/day/move', { block, date, index }),
  /** Trade two days of one week, sets and rest and all. */
  swapDays: (date: string, to: string) => post<PlanPayload>('/api/amc/plan/day/swap', { date, to }),
  coach: (answers: Record<string, string> = {}) =>
    post<PlanPayload>('/api/amc/plan/coach', { answers }, undefined),
  search: (q: string, limit = 20) => get<SearchResults>('/api/amc/search', { q, limit }),
};

/** Fired when an answer, a mock or a plan change moves the dashboard's numbers. */
/** The top of AMC Guide's rating scale (backend/amc/scale.py): the AoPS rating times 2, so 12 is the hardest AIME problem. */
export const RATING_TOP = 12;

export const AMC_CHANGED = 'summit:amc-changed';

export function announceAmcChanged(): void {
  window.dispatchEvent(new Event(AMC_CHANGED));
}

export const CATEGORY_TONE: Record<CategoryId, string> = {
  algebra: 'blue',
  'number-theory': 'amber',
  counting: 'green',
  geometry: 'rose',
  misc: 'slate',
};

/**
 * The colour a topic or strategy card wears for how often its problems are
 * right first time (blanks left out): 80-100% blue, 65-80% green, 40-65%
 * orange, below 40% red, and none until something has been answered. Each
 * band includes its lower edge, so 80% is blue and 65% green.
 */
export type AccuracyBand = 'blue' | 'green' | 'orange' | 'red' | 'none';

export function accuracyBand(share: number | null | undefined): AccuracyBand {
  if (share == null) return 'none';
  if (share >= 0.8) return 'blue';
  if (share >= 0.65) return 'green';
  if (share >= 0.4) return 'orange';
  return 'red';
}

export function pct(value: number | null | undefined): string {
  return value == null ? '—' : `${Math.round(value * 100)}%`;
}

export function shortDate(iso: string): string {
  const d = new Date(`${iso.slice(0, 10)}T12:00:00`);
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
}
