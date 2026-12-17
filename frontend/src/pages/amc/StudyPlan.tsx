/**
 * The study plan: which contest, when, what score, how many hours a week. The
 * weeks are rebuilt from those four answers and your results every time the
 * page opens (backend/amc/engine.py plan_weeks), so the focus topics follow
 * your weak spots as they move: Foundations, Core, Contest mode, then a taper
 * in the exam's own week. Topics are scheduled by the points studying them
 * would add, each trained the way its kind of weakness wants
 * (backend/amc/planning.py).
 *
 * Any day from today on is a study day or a break day, switched with the
 * Study | Break buttons on it (`DayKind`); clicking the day (`DayMenu`) also
 * fills it up, given one set more or one fewer, made the
 * day of a mock, or put back to what the plan dealt
 * (POST /api/amc/plan/day/edit; backend/amc/engine.py week_days applies it).
 * The page opens with Your Exam Strategy (`Strategy`), the same card as the
 * Score Plan page's, for this plan's contest and goal.
 * This week's sets can be dragged to another place or day (`ThisWeek`;
 * POST /api/amc/plan/day/move; backend/amc/engine.py arrange applies it).
 *
 * Making the plan asks which weekdays are study days, how many topics a week,
 * and whether each set is one topic or the week's topics mixed together.
 */
import {
  createContext, useContext, useEffect, useRef, useState,
  type KeyboardEvent, type PointerEvent as ReactPointerEvent, type ReactNode,
  type RefObject,
} from 'react';
import { Link } from 'react-router-dom';
import { useNotice, ErrorState, Loading } from '@/components';
import { CategoryDot, Meter, PageHeader } from '@/components/Amc/bits';
import { useApi, useDocumentTitle } from '@/hooks';
import {
  amc,
  announceAmcChanged,
  shortDate,
  type CategoryId,
  type Level,
  type DrillStyle,
  type PlanDetails,
  type PlanPayload,
  type PlanSettings,
  type PlanLevel,
  type DayAction,
  type PlanBlock,
  type PlanDay,
  type PlanWeek,
  type SubjectStrength,
  type TodayItem,
} from '@/services/amc';
import { StrategyCard } from '@/components/Amc/ExamStrategy';
import { MixBar, ModeTag, PrioritiesCard, WeaknessKinds } from '@/components/Amc/Study';
import { ConsistencyStrip, isRestDay, TodayList } from './Dashboard';
import { activePracticeSet, isActiveSetLink, type PracticeSetState } from './practiceSetStore';
import { studyWeekdays } from '@/components/Settings/PlanRows';
import '@/styles/amc.css';

const LEVELS: Level[] = ['AMC 10', 'AMC 12', 'AIME'];
const MAX: Record<Level, number> = { 'AMC 10': 150, 'AMC 12': 150, AIME: 15 };

const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
/** The order a plan with no weekdays chosen takes study days in (backend/amc/engine.py STUDY_ORDER). */
const STUDY_ORDER = [5, 1, 3, 6, 0, 2, 4];
const TOPIC_COUNTS = [1, 2, 3, 4];
const DRILL_STYLES: { key: DrillStyle; label: string; hint: string }[] = [
  { key: 'focused', label: 'Focused', hint: 'Each set is one topic, named.' },
  { key: 'mixed', label: 'Mixed', hint: "Each set shuffles the week's topics together, names hidden, as on the day." },
];

/** The weekdays a plan studies when none are chosen: two to six, from the hours (backend/amc/engine.py study_schedule). */
export function defaultWeekdays(hours: number): number[] {
  const n = Math.min(6, Math.max(2, Math.round(hours) || 1));
  return STUDY_ORDER.slice(0, n).sort((a, b) => a - b);
}

const EXPERIENCE: { key: NonNullable<PlanDetails['experience']>; label: string }[] = [
  { key: 'first', label: 'First time' },
  { key: 'taken', label: 'Taken it before' },
  { key: 'qualified', label: 'Made the AIME before' },
];

/** What to do on contest day, above the plan for getting there. Nothing until
 *  there are enough answers to draw it from; the rest of the page never waits. */
function Strategy({ level, goal }: { level: Level; goal: number }) {
  const { data } = useApi(() => amc.scorePlan(level, goal), [level, goal]);
  return data?.strategy ? <StrategyCard strategy={data.strategy} more /> : null;
}

/** Topic chips that toggle membership of a list. */
function TopicPicker({
  topics,
  value,
  onChange,
  exclude,
}: {
  topics: { id: string; name: string; category: CategoryId }[];
  value: string[];
  onChange: (next: string[]) => void;
  exclude: string[];
}) {
  return (
    <div className="am-chips">
      {topics.filter((t) => !exclude.includes(t.id)).map((t) => {
        const on = value.includes(t.id);
        return (
          <button key={t.id} type="button" className={`am-chip${on ? ' is-on' : ''}`} aria-pressed={on}
                  onClick={() => onChange(on ? value.filter((x) => x !== t.id) : [...value, t.id])}>
            {t.name}
          </button>
        );
      })}
    </div>
  );
}

const STRENGTHS: { key: SubjectStrength; label: string }[] = [
  { key: 'weak', label: 'Weak' }, { key: 'ok', label: 'Okay' }, { key: 'strong', label: 'Strong' },
];

/**
 * How strong the student feels in each subject — a tap each — with an
 * optional box per subject for anything more ("fine until circles", "slow at
 * casework"). The plan leans on these while there are few answers, and the
 * answers take over as they come (backend/amc/planning.py `subject_lean`).
 */
export function SubjectStrengths({ categories, details, onChange }: {
  categories: { id: CategoryId; name: string }[];
  details: PlanDetails;
  onChange: (next: PlanDetails) => void;
}) {
  if (!categories.length) return null;
  const subjects = details.subjects ?? {};
  const notes = details.subject_notes ?? {};
  return (
    <div className="am-field am-field-wide">
      <span>How strong are you in each subject?</span>
      <div className="am-subjects">
        {categories.map((c) => (
          <div key={c.id} className="am-subject">
            <span className="am-subject-name"><CategoryDot category={c.id} /> {c.name}</span>
            <div className="am-seg" role="radiogroup" aria-label={`${c.name}: how strong`}>
              {STRENGTHS.map((s) => (
                <button key={s.key} type="button" role="radio" aria-checked={subjects[c.id] === s.key}
                        className={subjects[c.id] === s.key ? 'is-on' : ''}
                        onClick={() => onChange({ ...details, subjects: { ...subjects, [c.id]: subjects[c.id] === s.key ? undefined : s.key } })}>
                  {s.label}
                </button>
              ))}
            </div>
            <input className="am-input am-subject-note" maxLength={200} aria-label={`More on ${c.name} (optional)`}
                   placeholder="More on this (optional)" value={notes[c.id] ?? ''}
                   onChange={(e) => onChange({ ...details, subject_notes: { ...notes, [c.id]: e.target.value } })} />
          </div>
        ))}
      </div>
    </div>
  );
}

function PlanForm({
  initial,
  defaults,
  weekdays,
  onSaved,
  onCancel,
}: {
  initial: (PlanSettings & { details?: PlanDetails }) | null;
  defaults: PlanPayload['defaults'];
  /** The weekdays the plan studies now, or none for a new plan. */
  weekdays: number[];
  onSaved: (payload: PlanPayload, fresh: boolean) => void;
  onCancel?: () => void;
}) {
  const [form, setForm] = useState<PlanSettings>(
    initial
      ? { target: initial.target, exam_date: initial.exam_date, goal_score: initial.goal_score, hours: initial.hours }
      : { target: 'AMC 10', exam_date: defaults.dates['AMC 10'], goal_score: defaults.goals['AMC 10'], hours: 5 },
  );
  const [details, setDetails] = useState<PlanDetails>(initial?.details ?? {});
  // The study days: as chosen, as the plan has them now, or from the hours until a day is picked.
  const [days, setDays] = useState<number[] | null>(
    initial?.details?.study_days?.length ? initial.details.study_days : weekdays.length ? weekdays : null);
  const studyDays = days ?? defaultWeekdays(form.hours);
  const toggleDay = (i: number) => {
    const on = studyDays.includes(i);
    if (on && studyDays.length === 1) return;
    setDays(on ? studyDays.filter((d) => d !== i) : [...studyDays, i].sort((a, b) => a - b));
  };
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const { data: topicData } = useApi(() => amc.topics(), []);
  const { notify } = useNotice();
  const topics = (topicData?.categories ?? [])
    .flatMap((c) => c.topics)
    .filter((t) => t.levels.includes(form.target));

  const pick = (target: Level) =>
    setForm((f) => ({
      ...f,
      target,
      exam_date: initial?.target === target ? initial.exam_date : defaults.dates[target],
      goal_score: initial?.target === target ? initial.goal_score : defaults.goals[target],
    }));
  const set = <K extends keyof PlanDetails>(key: K, value: PlanDetails[K]) =>
    setDetails((d) => ({ ...d, [key]: value }));

  async function save() {
    setBusy(true);
    setMessage('');
    try {
      const reply = await amc.savePlan({ ...form, details: days ? { ...details, study_days: days } : details });
      if (reply.success) {
        announceAmcChanged();
        notify(initial ? 'Plan updated' : 'Plan built', { body: 'Your weeks are laid out below.' });
        onSaved(reply, !initial || initial.target !== form.target);
      } else setMessage(reply.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="am-card">
      <div className="am-card-head"><h2>{initial ? 'Edit your plan' : 'Build your plan'}</h2></div>
      <div className="am-form">
        <div className="am-field am-field-wide">
          <span>Contest</span>
          <div className="am-seg" role="group" aria-label="Contest">
            {LEVELS.map((l) => (
              <button key={l} type="button" className={form.target === l ? 'is-on' : ''} onClick={() => pick(l)}>{l}</button>
            ))}
          </div>
        </div>
        <label className="am-field">
          <span>Exam date</span>
          <input className="am-input" type="date" value={form.exam_date}
                 onChange={(e) => setForm({ ...form, exam_date: e.target.value })} />
        </label>
        <label className="am-field">
          <span>Goal score (of {MAX[form.target]})</span>
          <input className="am-input" type="number" min={1} max={MAX[form.target]} step={form.target === 'AIME' ? 1 : 1.5}
                 value={form.goal_score} onChange={(e) => setForm({ ...form, goal_score: Number(e.target.value) })} />
        </label>
        <label className="am-field">
          <span>Hours per week</span>
          <input className="am-input" type="number" min={1} max={40} value={form.hours}
                 onChange={(e) => setForm({ ...form, hours: Number(e.target.value) })} />
        </label>
        <div className="am-field am-field-wide">
          <span>Study days</span>
          <div className="am-plan-days" role="group" aria-label="Study days">
            {WEEKDAYS.map((name, i) => {
              const on = studyDays.includes(i);
              return (
                <button key={name} type="button" className={`am-plan-day${on ? ' is-on' : ''}`} aria-pressed={on}
                        aria-label={`${name}: ${on ? 'study day' : 'break day'}`} onClick={() => toggleDay(i)}>
                  <strong>{name}</strong>
                  <small>{on ? 'Study' : 'Break'}</small>
                </button>
              );
            })}
          </div>
          <small className="am-field-hint">
            Tap a day to make it a study day or a break day. {studyDays.length} study day{studyDays.length === 1 ? '' : 's'},
            about {Math.round((form.hours * 60) / studyDays.length / 5) * 5} minutes each.
          </small>
        </div>
        <div className="am-field">
          <span>Topics per week</span>
          <div className="am-seg" role="group" aria-label="Topics per week">
            {TOPIC_COUNTS.map((n) => (
              <button key={n} type="button" className={(details.topics_per_week ?? 2) === n ? 'is-on' : ''}
                      aria-pressed={(details.topics_per_week ?? 2) === n} onClick={() => set('topics_per_week', n)}>{n}</button>
            ))}
          </div>
        </div>
        <div className="am-field am-field-wide">
          <span>Drills</span>
          <div className="am-seg" role="group" aria-label="Drills">
            {DRILL_STYLES.map((s) => (
              <button key={s.key} type="button" className={(details.drill_style ?? 'focused') === s.key ? 'is-on' : ''}
                      aria-pressed={(details.drill_style ?? 'focused') === s.key} onClick={() => set('drill_style', s.key)}>
                {s.label}
              </button>
            ))}
          </div>
          <small className="am-field-hint">
            {DRILL_STYLES.find((s) => s.key === (details.drill_style ?? 'focused'))?.hint}
            {(details.drill_style ?? 'focused') === 'mixed' && (details.topics_per_week ?? 2) < 2
              ? ' With one topic a week there is nothing to mix, so its sets stay focused.' : ''}
          </small>
        </div>
      </div>

      <h3 className="am-form-sub">About you <span className="am-muted">(optional)</span></h3>
      <div className="am-form">
        <div className="am-field am-field-wide">
          <span>Experience</span>
          <div className="am-seg" role="group" aria-label="Experience">
            {EXPERIENCE.map((e) => (
              <button key={e.key} type="button" className={details.experience === e.key ? 'is-on' : ''}
                      onClick={() => set('experience', details.experience === e.key ? undefined : e.key)}>{e.label}</button>
            ))}
          </div>
        </div>
        <label className="am-field">
          <span>Last real score</span>
          <input className="am-input" type="number" min={0} max={MAX[form.target]} step={form.target === 'AIME' ? 1 : 1.5}
                 placeholder="If you have one" value={details.last_score ?? ''}
                 onChange={(e) => set('last_score', e.target.value ? Number(e.target.value) : undefined)} />
        </label>
        <label className="am-field">
          <span>Books, courses, sites</span>
          <input className="am-input" maxLength={300} placeholder="e.g. AoPS Intro to Counting, Alcumus"
                 value={details.resources ?? ''} onChange={(e) => set('resources', e.target.value)} />
        </label>
        <SubjectStrengths categories={topicData?.categories ?? []} details={details} onChange={setDetails} />
        <details className="am-field am-field-wide am-more">
          <summary>Specific topics you're strong or weak at <span className="am-muted">(optional)</span></summary>
          <div className="am-field am-field-wide">
            <span>Strong at</span>
            <TopicPicker topics={topics} value={details.strong ?? []} exclude={details.weak ?? []}
                         onChange={(v) => set('strong', v)} />
          </div>
          <div className="am-field am-field-wide">
            <span>Weak at</span>
            <TopicPicker topics={topics} value={details.weak ?? []} exclude={details.strong ?? []}
                         onChange={(v) => set('weak', v)} />
          </div>
        </details>
        <label className="am-field am-field-wide">
          <span>Anything else</span>
          <textarea className="am-input" maxLength={1000}
                    placeholder="Schedule limits, what usually goes wrong on contest day, other contests you're doing…"
                    value={details.notes ?? ''} onChange={(e) => set('notes', e.target.value)} />
        </label>
      </div>
      <p className="am-muted" style={{ fontSize: 12, lineHeight: 1.5, margin: '12px 0 0' }}>
        You qualify for the AIME with {defaults.goals['AMC 10']} on the AMC 10 or {defaults.goals['AMC 12']} on the AMC 12.
      </p>
      {message && <p className="am-error">{message}</p>}
      <div style={{ display: 'flex', gap: 8, marginTop: 16, flexWrap: 'wrap' }}>
        <button type="button" className="am-btn am-btn-primary" disabled={busy} onClick={() => void save()}>
          {initial ? 'Save changes' : 'Make my plan'}
        </button>
        {onCancel && <button type="button" className="am-btn am-btn-ghost" onClick={onCancel}>Cancel</button>}
      </div>
    </section>
  );
}

/**
 * The AI coach's plan, and the way to ask for it, refine it with answers to
 * its follow-up questions, or have it rewritten.
 */
/** Whether week `n` falls in a phase's "1-16" (or "17–34", or "49"). */
function inWeeks(range: string, n: number) {
  const [lo, hi] = range.split(/[-–]/).map((x) => parseInt(x, 10));
  if (lo == null || Number.isNaN(lo)) return false;
  return n >= lo && n <= (hi == null || Number.isNaN(hi) ? lo : hi);
}

function CoachCard({
  payload,
  busy,
  error,
  onRun,
}: {
  payload: PlanPayload;
  busy: boolean;
  error: string;
  onRun: (answers: Record<string, string>) => void;
}) {
  const written = payload.plan?.coach ?? null;
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const names = new Map((payload.coverage ?? []).map((t) => [t.id, t] as const));
  const answered = Object.values(answers).some((a) => a.trim());
  const thisWeek = payload.weeks?.find((w) => w.current)?.number ?? null;

  if (!payload.ai.available && !written) {
    return (
      <section className="am-card am-coach">
        <div className="am-card-head"><h2>Coach</h2></div>
        <p className="am-muted" style={{ margin: 0, fontSize: 13, lineHeight: 1.6 }}>
          To turn this on, add <code>GROQ_API_KEY</code> to <code>.env</code> (or <code>XAI_API_KEY</code> with{' '}
          <code>MILESTONE_PROVIDER=grok</code>) and restart the server.
        </p>
      </section>
    );
  }

  if (!written) {
    return (
      <section className="am-card am-coach">
        <div className="am-card-head"><h2>Coach</h2></div>
        <p style={{ margin: '0 0 12px', lineHeight: 1.6, color: 'var(--am-body)' }}>
          Get a plan written from your details and results: phases, a weekly routine and milestones.
        </p>
        {error && <p className="am-error">{error}</p>}
        <button type="button" className="am-btn am-btn-primary" disabled={busy} onClick={() => onRun({})}>
          {busy ? 'Writing your plan…' : 'Write my plan'}
        </button>
        {busy && <p className="am-muted" style={{ fontSize: 12, margin: '8px 0 0' }}>This can take up to a minute.</p>}
      </section>
    );
  }

  return (
    <section className="am-card am-coach">
      <div className="am-card-head">
        <h2>Coach's plan</h2>
        <span className="am-muted" style={{ fontSize: 12 }}>
          {payload.plan?.coach_at ? `Written ${shortDate(payload.plan.coach_at)}` : ''}
        </span>
      </div>
      <p className="am-coach-summary">{written.summary}</p>

      {(written.this_week?.length ?? 0) > 0 && (
        <>
          <h3 className="am-form-sub">This week</h3>
          <ol className="am-coach-now">{written.this_week!.map((t, i) => <li key={i}>{t}</li>)}</ol>
        </>
      )}

      <h3 className="am-form-sub">Phases</h3>
      <ol className="am-coach-phases">
        {written.phases.map((p, i) => {
          const isNow = thisWeek != null && inWeeks(p.weeks, thisWeek);
          return (
            <li key={i} className={`am-coach-phase${isNow ? ' is-now' : ''}`}>
              <div className="am-coach-phase-head">
                <strong>{p.name}</strong>
                <span className="am-muted">Weeks {p.weeks}{isNow ? ' · now' : ''}</span>
              </div>
              <p>{p.goal}</p>
              {isNow && p.focus_topics.length > 0 && (
                <div className="am-week-focus">
                  {p.focus_topics.map((id) => (
                    <Link key={id} className="am-tag" to={`/topics/${id}`}>
                      {names.get(id) && <CategoryDot category={names.get(id)!.category} />}{names.get(id)?.name ?? id}
                    </Link>
                  ))}
                </div>
              )}
              {isNow && p.routine && <p className="am-muted" style={{ fontSize: 13 }}>{p.routine}</p>}
            </li>
          );
        })}
      </ol>

      {(written.weekly_schedule.length > 0 || written.milestones.length > 0 || written.tips.length > 0) && (
        <details className="am-coach-more">
          <summary>A typical week, milestones and habits</summary>
          {written.weekly_schedule.length > 0 && (
            <ul className="am-coach-week">
              {written.weekly_schedule.map((d, i) => (
                <li key={i}><strong>{d.day}</strong><span>{d.task}</span><em>{d.minutes} min</em></li>
              ))}
            </ul>
          )}
          {written.milestones.length > 0 && (
            <ul className="am-list">
              {written.milestones.map((m, i) => (
                <li key={i}><span>{m.target}</span><span className="am-muted">Week {m.week}</span></li>
              ))}
            </ul>
          )}
          {written.tips.length > 0 && (
            <ul className="am-coach-tips">{written.tips.slice(0, 3).map((t, i) => <li key={i}>{t}</li>)}</ul>
          )}
        </details>
      )}

      {written.questions.length > 0 && (
        <div className="am-coach-questions">
          <h3 className="am-form-sub">The coach would like to know</h3>
          {written.questions.map((q) => (
            <label key={q} className="am-field">
              <span style={{ textTransform: 'none', letterSpacing: 0, fontSize: 13, color: 'var(--am-ink)' }}>{q}</span>
              <input className="am-input" value={answers[q] ?? ''}
                     onChange={(e) => setAnswers((a) => ({ ...a, [q]: e.target.value }))} />
            </label>
          ))}
        </div>
      )}

      {error && <p className="am-error">{error}</p>}
      <div style={{ display: 'flex', gap: 8, marginTop: 16, flexWrap: 'wrap' }}>
        {written.questions.length > 0 && (
          <button type="button" className="am-btn am-btn-primary" disabled={busy || !answered} onClick={() => onRun(answers)}>
            {busy ? 'Refining…' : 'Refine with my answers'}
          </button>
        )}
        <button type="button" className="am-btn" disabled={busy || !payload.ai.available} onClick={() => onRun({})}>
          {busy && written.questions.length === 0 ? 'Rewriting…' : 'Rewrite plan'}
        </button>
      </div>
    </section>
  );
}

type Phase = PlanWeek['phase'];
const PHASE_ABOUT: Record<Phase, string> = {
  Foundations: 'Learn each topic and work its easier problems untimed, with a mock every other week.',
  Core: 'Practise the topics again, faster, with a mock every other week.',
  'Contest mode': 'A timed mock each week, two in the last weeks; topics at contest pace and mixed together.',
  Taper: 'Light review, nothing new, rest.',
};
const phaseClass = (p: Phase) => `am-phase-${p.split(' ')[0]}`;

/** How many mocks a week holds: `mocks` from the plan, or one when only `mock` is said. */
const mockCount = (w: PlanWeek) => w.mocks ?? (w.mock ? 1 : 0);

/** The week's mocks in a few words: "Mock", "2 mocks", "1 of 2 mocks", "Mock done". */
function mockPill(w: PlanWeek) {
  const n = mockCount(w);
  const sat = w.mocks_done ?? (w.mock_done ? n : 0);
  if (w.mock_done) return n > 1 ? `${n} mocks done` : 'Mock done';
  if (n > 1) return sat ? `${sat} of ${n} mocks` : `${n} mocks`;
  return 'Mock';
}

/** The weeks in runs of one phase each, in order. */
function phaseRuns(weeks: PlanWeek[]) {
  const runs: { phase: Phase; weeks: PlanWeek[] }[] = [];
  for (const w of weeks) {
    const last = runs[runs.length - 1];
    if (last && last.phase === w.phase) last.weeks.push(w);
    else runs.push({ phase: w.phase, weeks: [w] });
  }
  return runs;
}

/**
 * The top of the plan: where you are and what this week is for, in words.
 * Weeks left and the phase, the score now against the goal, each focus topic
 * with how it is trained and why it was picked, and when the next phase starts.
 */
function NowCard({ payload, weeks, practice }: {
  payload: PlanPayload; weeks: PlanWeek[]; practice?: TodayItem;
}) {
  const plan = payload.plan!;
  const current = weeks.find((w) => w.current);
  const next = current ? weeks.find((w) => w.number > current.number && w.phase !== current.phase) : weeks[0];
  const now = payload.start?.current ?? payload.projected ?? null;
  const left = weeks.filter((w) => !w.past).length;
  const gap = now != null ? Math.round((plan.goal_score - now) * 2) / 2 : null;
  return (
    <section className="am-card am-now">
      <dl className="am-now-facts">
        <div>
          <dt>Time left</dt>
          <dd><strong>{left}</strong> week{left === 1 ? '' : 's'}</dd>
          <dd className="am-muted">{plan.days_left} days to the {plan.target}</dd>
        </div>
        <div>
          <dt>Score</dt>
          {now != null ? (
            <>
              <dd><strong>{now}</strong> now, goal {plan.goal_score}</dd>
              <dd className="am-muted">{gap! > 0 ? `${gap} points to go` : 'At your goal. Keep it there.'}</dd>
            </>
          ) : (
            <>
              <dd>Goal {plan.goal_score}</dd>
              <dd className="am-muted"><Link className="am-link" to="/mock-contests">Sit a timed mock</Link> to see where you start.</dd>
            </>
          )}
        </div>
        <div>
          <dt>This week</dt>
          {current ? (
            <>
              <dd><strong>{current.answered ?? 0}</strong> of {current.problems} problems</dd>
              <dd className="am-muted">
                Week {current.number}, {current.phase}{current.mock
                  ? (current.mock_done
                    ? (mockCount(current) > 1 ? ' · mocks done' : ' · mock done')
                    : (mockCount(current) > 1 ? ' · plus two timed mocks' : ' · plus a timed mock'))
                  : ''}
              </dd>
            </>
          ) : <dd className="am-muted">The plan starts {weeks[0] ? shortDate(weeks[0].start) : 'soon'}.</dd>}
        </div>
      </dl>

      {current && (
        <div className="am-now-focus">
          <h3 className="am-form-sub">What this week is for</h3>
          {current.focus.length ? (
            <ul>
              {current.focus.map((f) => (
                <li key={f.id}>
                  <Link className="am-now-topic" to={`/topics/${f.id}`}><CategoryDot category={f.category} />{f.name}</Link>
                  {f.mode_label && <span className="am-now-mode">{f.mode_label}</span>}
                  {f.reason && <span className="am-muted">{f.reason}</span>}
                </li>
              ))}
              {current.revisit && (
                <li>
                  <Link className="am-now-topic" to={`/topics/${current.revisit.id}`}>
                    <CategoryDot category={current.revisit.category} />{current.revisit.name}
                  </Link>
                  <span className="am-now-mode">revisit</span>
                  {current.revisit.reason && <span className="am-muted">{current.revisit.reason}</span>}
                </li>
              )}
            </ul>
          ) : <p className="am-muted">{current.note}</p>}
          <p className="am-now-phase">
            <strong>{current.phase}:</strong> {PHASE_ABOUT[current.phase]}
            {next && <span className="am-muted"> {next.phase} starts {shortDate(next.start)}.</span>}
          </p>
        </div>
      )}
      {practice && !practice.done && (
        <Link className="am-btn am-btn-primary am-week-start" to={practice.to}>Start today's set</Link>
      )}
    </section>
  );
}

/** Minutes as "5 h 30 min", "45 min". */
const hours = (m: number) => (m >= 60 ? `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ''}` : `${m} min`);

/** A block's kind in one word, for its pill. */
const PILL_KIND: Record<string, string> = {
  review: 'Review', read: 'Key ideas', mock: 'Mock', challenge: 'Challenge',
  learn: 'Learn', accuracy: 'Accuracy', timed: 'Timed', mixed: 'Mixed', spaced: 'Revisit', practice: 'Practice',
};

/** One thing on a day, as a pill: its kind, its topic, how many and how long. The detail is its tooltip. */
function BlockPill({ b, active }: { b: PlanBlock; active: boolean }) {
  const kind = b.kind === 'practice' ? b.mode ?? 'practice' : b.kind;
  const meta = [b.count && b.kind !== 'review' ? `${b.count}` : null, `${b.minutes}m`].filter(Boolean).join(' · ');
  return (
    <li>
      <Link className={`am-set-pill is-${kind}${active ? ' is-active' : ''}${b.done ? ' is-done' : ''}`} to={b.to}
            title={b.detail} aria-label={`${b.label}, ${b.minutes} minutes${active ? ', in progress' : ''}`}>
        <span className="am-set-pill-kind">{b.added ? '+ ' : ''}{PILL_KIND[kind] ?? 'Set'}</span>
        {b.name && <span className="am-set-pill-name">{b.name}</span>}
        <span className="am-set-pill-meta">{meta}</span>
        {active && <span className="am-set-pill-now">In progress</span>}
      </Link>
    </li>
  );
}

/** Changes a day of the plan (the page's `editDay`), or null where days are read-only. */
const DayEditContext = createContext<((date: string, action: DayAction) => Promise<void>) | null>(null);

/** What a day can be changed to from what it is now, in the order offered. */
export function dayActions(d: PlanDay): { action: DayAction; label: string; hint: string }[] {
  const mock = d.blocks.some((b) => b.kind === 'mock');
  const out: { action: DayAction; label: string; hint: string }[] = [];
  if (d.rest) {
    out.push({ action: 'study', label: 'Make it a study day', hint: 'A usual day of sets' });
    out.push({ action: 'fill', label: 'Fill it up', hint: 'About twice a usual day' });
    out.push({ action: 'mock', label: 'Sit a mock this day', hint: 'A full timed paper' });
  } else {
    out.push({ action: 'more', label: 'Add one more set', hint: 'Five more problems' });
    if (d.blocks.length > 1) out.push({ action: 'less', label: 'One set fewer', hint: 'The last set comes off' });
    if (!mock && d.edit?.kind !== 'fill') out.push({ action: 'fill', label: 'Fill it up', hint: 'About twice a usual day' });
    if (mock) out.push({ action: 'study', label: 'No mock this day', hint: 'A usual study day; the mock moves' });
    else out.push({ action: 'mock', label: 'Sit a mock this day', hint: 'A full timed paper' });
    out.push({ action: 'rest', label: 'Make it a break day', hint: mock ? 'Its mock moves to another day' : 'Nothing on it' });
  }
  if (d.edit) out.push({ action: 'reset', label: 'Back to the plan', hint: 'As the plan dealt it' });
  return out;
}

/** What the student changed a day to, in a word, for its head. */
function editNote(d: PlanDay): string | null {
  const e = d.edit;
  if (!e) return null;
  const kind = { rest: 'Break day', study: 'Study day', fill: 'Filled up', mock: 'Mock day', '': '' }[e.kind];
  const extra = e.extra ? `${e.extra > 0 ? '+' : '−'}${Math.abs(e.extra)} set${Math.abs(e.extra) === 1 ? '' : 's'}` : '';
  return [kind, extra].filter(Boolean).join(', ') || null;
}

/**
 * A day's head as a button that opens what the day can be changed to. A day
 * gone by, or a page without the plan's edit action, shows the head alone.
 */
function DayMenu({ d, className, movable = false, children }: {
  d: PlanDay; className: string; movable?: boolean; children: ReactNode;
}) {
  const edit = useContext(DayEditContext);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return undefined;
    const away = (event: MouseEvent) => {
      if (ref.current && !ref.current.contains(event.target as Node)) setOpen(false);
    };
    const esc = (event: globalThis.KeyboardEvent) => { if (event.key === 'Escape') setOpen(false); };
    document.addEventListener('mousedown', away);
    document.addEventListener('keydown', esc);
    return () => { document.removeEventListener('mousedown', away); document.removeEventListener('keydown', esc); };
  }, [open]);
  if (!edit || d.past) return <div className={className}>{children}</div>;
  const name = `${d.weekday} ${d.today ? 'today' : shortDate(d.date)}`;
  return (
    <div className="am-daymenu" ref={ref}>
      <button type="button" className={`${className} am-daymenu-btn`} aria-haspopup="menu" aria-expanded={open}
              aria-label={`Change ${name}`} aria-keyshortcuts={movable ? 'Alt+ArrowLeft Alt+ArrowRight' : undefined} onClick={() => setOpen((v) => !v)}>
        {children}
        <span className="am-daymenu-caret" aria-hidden="true">▾</span>
      </button>
      {open && (
        <ul className="am-daymenu-list" role="menu" aria-label={`Change ${name}`}>
          {dayActions(d).map((a) => (
            <li key={a.action} role="none">
              <button type="button" role="menuitem" disabled={busy}
                      className={a.action === 'reset' ? 'is-reset' : ''}
                      onClick={async () => {
                        setBusy(true);
                        await edit(d.date, a.action);
                        setBusy(false);
                        setOpen(false);
                      }}>
                <span>{a.label}</span>
                <small>{a.hint}</small>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/**
 * Study | Break: the day as a study day or a break day, switched in one tap
 * (POST /api/amc/plan/day/edit, 'study' or 'rest', or 'reset' when that puts
 * it back to what the plan had). Nothing on a day gone by.
 */
function DayKind({ d }: { d: PlanDay }) {
  const edit = useContext(DayEditContext);
  const [busy, setBusy] = useState(false);
  if (!edit || d.past) return null;
  const name = `${d.weekday} ${d.today ? 'today' : shortDate(d.date)}`;
  const pick = async (action: 'study' | 'rest') => {
    if (busy) return;
    setBusy(true);
    // Back to what the plan had: drop the change rather than make another.
    await edit(d.date, d.edit && (action === 'rest') === d.planned_rest ? 'reset' : action);
    setBusy(false);
  };
  return (
    <div className="am-daykind" role="group" aria-label={`${name}: study or break`}>
      <button type="button" className={d.rest ? '' : 'is-on'} aria-pressed={!d.rest} disabled={busy}
              onClick={() => d.rest && void pick('study')}>Study</button>
      <button type="button" className={d.rest ? 'is-on' : ''} aria-pressed={d.rest} disabled={busy}
              onClick={() => !d.rest && void pick('rest')}>Break</button>
    </div>
  );
}

/** One day of a week: its pills and its minutes, or a break day. Its head changes the day. */
function DayRow({ d, active }: { d: PlanDay; active: PracticeSetState | null }) {
  const note = editNote(d);
  return (
    <li className={`am-day${d.today ? ' is-today' : ''}${d.past ? ' is-past' : ''}${d.rest ? ' is-rest' : ''}${d.edit ? ' is-edited' : ''}`}>
      <DayMenu d={d} className="am-day-when">
        <strong>{d.weekday}</strong>
        <span>{d.today ? 'Today' : shortDate(d.date)}</span>
        {note && <span className="am-day-edited">{note}</span>}
      </DayMenu>
      <DayKind d={d} />
      {d.rest ? (
        <span className="am-day-rest">Break</span>
      ) : (
        <ul className="am-day-pills">
          {d.blocks.map((b, i) => <BlockPill key={i} b={b} active={d.today && isActiveSetLink(b.to, active)} />)}
        </ul>
      )}
      <span className="am-day-total">{d.rest ? '' : hours(d.minutes)}</span>
    </li>
  );
}

/**
 * This week, day by day: the top of the plan. Seven columns, Monday first,
 * each with what the day holds; a mock day names the paper, official or an
 * AMC Guide mock, sat here on the clock. A set is dragged to change its order
 * or its day (a long press on a touch screen; Alt and the arrow keys from the
 * keyboard), on any day from today on. A whole day is dragged the same way, by
 * its head or anywhere on it that is not a set, and trades places with the day
 * it is dropped on: a break day goes wherever the student wants it. Each day
 * says whether it is a study day or a break day, and switches in one tap (`DayKind`).
 */
function ThisWeek({ w, total, onMove, onSwap }: {
  w: PlanWeek; total: number; onMove: (block: string, date: string, index: number) => Promise<void>;
  onSwap: (date: string, to: string) => Promise<void>;
}) {
  // Where a set was just dropped, shown until the plan comes back with it there.
  const [dropped, setDropped] = useState<PlanDay[] | null>(null);
  const days = dropped ?? w.days ?? [];
  const grid = useRef<HTMLOListElement>(null);
  // What a move by keyboard keeps the focus on, as a selector in the grid.
  const refocus = useRef<string | null>(null);
  useEffect(() => {
    if (!refocus.current) return;
    grid.current?.querySelector<HTMLElement>(refocus.current)?.focus();
    if (!dropped) refocus.current = null;
  });

  async function move(id: string, date: string, index: number) {
    const next = moveInWeek(days, id, date, index);
    if (dropped || !next) return;
    setDropped(next);
    await onMove(id, date, index);
    setDropped(null);
  }

  async function swap(date: string, to: string) {
    const next = swapInWeek(days, date, to);
    if (dropped || !next) return;
    setDropped(next);
    await onSwap(date, to);
    setDropped(null);
  }
  const { drag, start, justDragged } = useBlockDrag(grid, (id, spot) => {
    const day = dayOf(id);
    void (day ? swap(day, spot.date) : move(id, spot.date, spot.index));
  });

  /** A press on a day, not on one of its sets or its open menu: the day is picked up. */
  function grabDay(event: ReactPointerEvent<HTMLElement>, d: PlanDay) {
    if (dropped || !swappable(d) || (event.target as Element).closest('[data-block], .am-daymenu-list, .am-daykind')) return;
    start(event, dayId(d.date));
  }

  /** Alt and left or right on a day's head: it trades places with the day beside it. */
  function nudgeDay(event: KeyboardEvent<HTMLElement>, d: PlanDay) {
    if (!event.altKey || (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight')) return;
    if (!(event.target as Element).closest('.am-daymenu-btn')) return;
    event.preventDefault();
    const to = days[days.indexOf(d) + (event.key === 'ArrowRight' ? 1 : -1)];
    if (!to || !swappable(d) || !swappable(to)) return;
    refocus.current = `[data-day="${to.date}"] .am-daymenu-btn`;
    void swap(d.date, to.date);
  }

  /** Alt and an arrow: up and down the day, or to the day before or after. */
  function nudge(event: KeyboardEvent<HTMLElement>, d: PlanDay, i: number, id: string) {
    if (!event.altKey || !event.key.startsWith('Arrow')) return;
    event.preventDefault();
    const down = event.key === 'ArrowDown';
    if (down || event.key === 'ArrowUp') {
      const to = i + (down ? 1 : -1);
      if (to >= 0 && to < d.blocks.length) { refocus.current = `[data-block="${id}"] a`; void move(id, d.date, to); }
      return;
    }
    const at = days.indexOf(d) + (event.key === 'ArrowRight' ? 1 : -1);
    const to = days[at];
    if (to && !to.past) { refocus.current = `[data-block="${id}"] a`; void move(id, to.date, to.blocks.length); }
  }
  const active = activePracticeSet();
  const study = days.filter((d) => !d.rest);
  const mocks = days.flatMap((d) => d.blocks.filter((b) => b.kind === 'mock'));
  return (
    <section className="am-card am-wk" aria-label="This week, day by day">
      <div className="am-wk-head">
        <div>
          <p className="am-wk-kicker">This week · Week {w.number} of {total} · {w.phase}</p>
          <h2 className="am-wk-title">{shortDate(w.start)} – {shortDate(w.end)}</h2>
          <p className="am-wk-hint">Make any day a study day or a break day with its Study and Break buttons. Drag a day onto another to swap them, or a set to move just that set. Click a day for more.</p>
        </div>
        <dl className="am-wk-facts">
          <div><dt>Study days</dt><dd>{study.length} · {hours(study.reduce((n, d) => n + d.minutes, 0))}</dd></div>
          <div><dt>Problems</dt><dd>{w.answered ?? 0} of {w.problems}</dd></div>
          {mocks.length > 0 && (
            <div><dt>{mocks.length > 1 ? 'Mocks' : 'Mock'}</dt><dd>{mocks.filter((b) => b.done).length} of {mocks.length} sat</dd></div>
          )}
        </dl>
      </div>
      <ol className={`am-wk-grid${drag ? ' is-dragging' : ''}`} ref={grid}>
        {days.map((d) => (
          <li key={d.date} data-day={d.past ? undefined : d.date} data-fixed={swappable(d) ? undefined : ''}
              onPointerDown={(e) => grabDay(e, d)} onKeyDown={(e) => nudgeDay(e, d)}
              onClickCapture={(e) => { if (justDragged.current) { e.preventDefault(); e.stopPropagation(); } }}
              className={`am-wk-day${swappable(d) ? ' is-movable' : ''}${drag?.id === dayId(d.date) ? ' is-lifted' : ''}${drag?.spot?.date === d.date ? ' is-over' : ''}${d.today ? ' is-today' : ''}${d.past ? ' is-past' : ''}${d.rest ? ' is-rest' : ''}${d.edit ? ' is-edited' : ''}`}>
            <DayMenu d={d} className="am-wk-day-head" movable={swappable(d)}>
              <strong>{d.weekday}</strong>
              <span>{d.today ? 'Today' : shortDate(d.date)}</span>
              {!d.rest && <span className="am-wk-day-min">{hours(d.minutes)}</span>}
              {editNote(d) && <span className="am-wk-day-edited">{editNote(d)}</span>}
            </DayMenu>
            <DayKind d={d} />
            {d.rest && <p className="am-wk-rest">Break day</p>}
            {d.blocks.length > 0 && (
              <ul className="am-wk-blocks">
                {d.blocks.map((b, i) => {
                  const id = b.id && !d.past && !b.done ? b.id : null;
                  return (
                    <WeekBlock key={b.id ?? i} b={b} active={d.today && isActiveSetLink(b.to, active)} id={id}
                               state={id && drag?.id === id ? 'is-lifted' : dropMark(d, i, drag)}
                               onPointerDown={(e) => id && !dropped && start(e, id)}
                               onKeyDown={(e) => id && nudge(e, d, i, id)} />
                  );
                })}
              </ul>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}

/** What is being dragged is a set's id, or for a whole day this and its date. */
const DAY_ID = 'day/';
const dayId = (date: string) => DAY_ID + date;
const dayOf = (id: string) => (id.startsWith(DAY_ID) ? id.slice(DAY_ID.length) : null);

/** Whether a day can trade places: not once it has gone by, or its mock is sat. */
const swappable = (d: PlanDay) => !d.past && !d.blocks.some((b) => b.done);

/** The week's days with two of them traded, or null when they cannot be. */
export function swapInWeek(days: PlanDay[], date: string, to: string): PlanDay[] | null {
  const one = days.find((d) => d.date === date);
  const other = days.find((d) => d.date === to);
  if (!one || !other || one === other || !swappable(one) || !swappable(other)) return null;
  const holding = (d: PlanDay, from: PlanDay): PlanDay => ({ ...d, blocks: from.blocks, rest: from.rest, minutes: from.minutes });
  return days.map((d) => (d === one ? holding(one, other) : d === other ? holding(other, one) : d));
}

/** Where a dragged set would land: a day and its place on it, not counting the set itself. */
interface Spot { date: string; index: number }
interface BlockDrag { id: string; spot: Spot | null }

/** The week's days with a set moved, or null when it is already there. */
export function moveInWeek(days: PlanDay[], id: string, date: string, index: number): PlanDay[] | null {
  const from = days.find((d) => d.blocks.some((b) => b.id === id));
  const block = from?.blocks.find((b) => b.id === id);
  if (!from || !block || (from.date === date && from.blocks[index]?.id === id)) return null;
  return days.map((d) => {
    if (d !== from && d.date !== date) return d;
    const blocks = d.blocks.filter((b) => b.id !== id);
    if (d.date === date) blocks.splice(index, 0, block);
    return { ...d, blocks, rest: !blocks.length, minutes: blocks.reduce((n, b) => n + b.minutes, 0) };
  });
}

/** The line showing where the set would land, drawn on a set beside the gap. */
function dropMark(d: PlanDay, i: number, drag: BlockDrag | null) {
  if (!drag?.spot || drag.spot.date !== d.date || dayOf(drag.id)) return '';
  const others = d.blocks.filter((b) => b.id !== drag.id);
  const at = others.indexOf(d.blocks[i]!);
  if (at === drag.spot.index) return 'is-drop-before';
  return at === others.length - 1 && drag.spot.index >= others.length ? 'is-drop-after' : '';
}

/** The day and place under the pointer, or null off the days that can take what is dragged. */
function spotAt(grid: HTMLElement, id: string, x: number, y: number): Spot | null {
  const day = Array.from(grid.querySelectorAll<HTMLElement>('[data-day]')).find((el) => {
    const r = el.getBoundingClientRect();
    return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
  });
  if (!day) return null;
  const lifted = dayOf(id);
  if (lifted) return day.dataset.day === lifted || day.dataset.fixed !== undefined ? null : { date: day.dataset.day!, index: 0 };
  const boxes = Array.from(day.querySelectorAll<HTMLElement>('[data-block]'))
    .filter((el) => el.dataset.block !== id).map((el) => el.getBoundingClientRect());
  // On a narrow page a day's sets lie side by side: place by across, then down.
  const across = boxes.some((a, i) => i > 0 && Math.abs(a.top - boxes[i - 1]!.top) < 4);
  const before = boxes.findIndex((r) => (across
    ? y < r.top || (y <= r.bottom && x < (r.left + r.right) / 2)
    : y < (r.top + r.bottom) / 2));
  return { date: day.dataset.day!, index: before < 0 ? boxes.length : before };
}

/** How far the pointer moves before a press is a drag, and how long a touch is held. */
const DRAG_PX = 6;
const HOLD_MS = 280;

/** Dragging a set, or a whole day, about the week with a mouse, a pen or a finger. */
function useBlockDrag(grid: RefObject<HTMLElement | null>, onDrop: (id: string, spot: Spot) => void) {
  const [drag, setDrag] = useState<BlockDrag | null>(null);
  const justDragged = useRef(false);
  const stop = useRef<(() => void) | null>(null);
  const drop = useRef(onDrop);
  drop.current = onDrop;
  useEffect(() => () => stop.current?.(), []);

  function start(event: ReactPointerEvent<HTMLElement>, id: string) {
    if (event.button !== 0 || !event.isPrimary || event.ctrlKey || event.metaKey) return;
    stop.current?.();
    const item = event.currentTarget;
    const touch = event.pointerType === 'touch';
    const from = { x: event.clientX, y: event.clientY };
    const box = item.getBoundingClientRect();
    let copy: HTMLElement | null = null;
    let spot: Spot | null = null;
    let hold = 0;

    const lift = () => {
      copy = item.cloneNode(true) as HTMLElement;
      copy.removeAttribute('data-block');
      copy.removeAttribute('data-day');
      copy.setAttribute('aria-hidden', 'true');
      copy.querySelector('.am-daymenu-list')?.remove();
      copy.className = `am-wk-drag amc-page${dayOf(id) ? ` is-day${item.classList.contains('is-rest') ? ' is-rest' : ''}` : ''}`;
      copy.style.width = `${box.width}px`;
      document.body.appendChild(copy);
      follow(from.x, from.y);
    };
    const follow = (x: number, y: number) => {
      copy!.style.left = `${box.left + x - from.x}px`;
      copy!.style.top = `${box.top + y - from.y}px`;
      const next = grid.current ? spotAt(grid.current, id, x, y) : null;
      if (next?.date !== spot?.date || next?.index !== spot?.index || !spot) setDrag({ id, spot: next });
      spot = next;
    };
    const onMovePointer = (e: PointerEvent) => {
      if (!copy) {
        if (Math.hypot(e.clientX - from.x, e.clientY - from.y) < DRAG_PX) return;
        if (touch) { end(); return; }       // moved before the hold: a scroll
        lift();
      }
      e.preventDefault();
      follow(e.clientX, e.clientY);
    };
    const onUp = () => {
      const landed = copy ? spot : null;
      if (copy) {
        justDragged.current = true;
        window.setTimeout(() => { justDragged.current = false; }, 0);
      }
      end();
      if (landed) drop.current(id, landed);
    };
    const onKey = (e: globalThis.KeyboardEvent) => { if (e.key === 'Escape') end(); };
    const still = (e: Event) => { if (copy) e.preventDefault(); };
    const end = () => {
      window.clearTimeout(hold);
      copy?.remove();
      copy = null;
      setDrag(null);
      window.removeEventListener('pointermove', onMovePointer);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', end);
      window.removeEventListener('keydown', onKey);
      window.removeEventListener('touchmove', still);
      window.removeEventListener('contextmenu', still);
      stop.current = null;
    };
    window.addEventListener('pointermove', onMovePointer);
    window.addEventListener('pointerup', onUp);
    window.addEventListener('pointercancel', end);
    window.addEventListener('keydown', onKey);
    window.addEventListener('touchmove', still, { passive: false });
    window.addEventListener('contextmenu', still);
    if (touch) hold = window.setTimeout(lift, HOLD_MS);
    stop.current = end;
  }
  return { drag, start, justDragged };
}

function WeekBlock({ b, active, id, state, onPointerDown, onKeyDown }: {
  b: PlanBlock; active: boolean;
  /** Set when it can be moved. */
  id: string | null; state: string;
  onPointerDown: (e: ReactPointerEvent<HTMLElement>) => void;
  onKeyDown: (e: KeyboardEvent<HTMLElement>) => void;
}) {
  const kind = b.kind === 'practice' ? b.mode ?? 'practice' : b.kind;
  const mock = b.kind === 'mock';
  const meta = [b.count && b.kind !== 'review' ? `${b.count} problems` : null, hours(b.minutes)].filter(Boolean).join(' · ');
  return (
    <li data-block={b.id} className={`${id ? 'is-movable ' : ''}${state}`.trim() || undefined}
        onPointerDown={onPointerDown} onKeyDown={onKeyDown}>
      <Link className={`am-wk-block is-${kind}${b.done ? ' is-done' : ''}${active ? ' is-active' : ''}`} to={b.to} title={b.detail}
            draggable={false} aria-keyshortcuts={id ? 'Alt+ArrowUp Alt+ArrowDown Alt+ArrowLeft Alt+ArrowRight' : undefined}>
        <span className="am-wk-block-kind">
          {b.added ? '+ ' : ''}{mock ? (b.official ? 'Official mock' : 'Mock contest') : PILL_KIND[kind] ?? 'Set'}
          {b.done && <span aria-label="done"> ✓</span>}
          {active && <span className="am-wk-block-now"> · in progress</span>}
        </span>
        <span className="am-wk-block-name">{b.name ?? b.label}</span>
        <span className="am-wk-block-meta">{meta}</span>
      </Link>
    </li>
  );
}

function WeekRow({ w }: { w: PlanWeek }) {
  const tracked = w.answered !== undefined && w.problems > 0;
  const days = w.past ? [] : w.days ?? [];
  // This week's days are at the top of the page; any week's open on request.
  const [open, setOpen] = useState(false);
  const studyDays = days.filter((d) => !d.rest);
  // The set left part way, highlighted where today's plan has it.
  const active = w.current ? activePracticeSet() : null;
  return (
    <div className={`am-week${w.current ? ' is-current' : ''}${w.past ? ' is-past' : ''}`}>
      <div className="am-week-when">
        <strong>Week {w.number}{w.current ? ' · now' : ''}</strong>
        {shortDate(w.start)} – {shortDate(w.end)}
      </div>
      <div>
        <div className="am-week-focus">
          {w.focus.map((f) => (
            <Link key={f.id} className="am-tag" to={`/topics/${f.id}`}>
              <CategoryDot category={f.category} />{f.name}<ModeTag mode={f.mode} label={f.mode_label} />
            </Link>
          ))}
          {w.revisit && !w.past && (
            <Link className="am-tag am-tag-revisit" to={`/topics/${w.revisit.id}`} title={w.revisit.reason}>
              <CategoryDot category={w.revisit.category} />{w.revisit.name}<ModeTag mode="spaced" label="revisit" />
            </Link>
          )}
          {!w.focus.length && <span className="am-muted" style={{ fontSize: 13 }}>{w.note}</span>}
        </div>
      </div>
      <div className="am-week-side">
        {tracked ? (
          <span className="am-week-progress" title={`${w.answered} of ${w.problems} problems answered`}>
            {w.answered}/{w.problems}
            <Meter value={w.answered! / w.problems} tone={w.answered! >= w.problems ? 'good' : 'sage'} />
          </span>
        ) : w.problems > 0 && <span>{w.problems} problems</span>}
        {w.mock && <span className={`am-pill ${w.mock_done ? 'am-pill-solved' : 'am-pill-review'}`}>{mockPill(w)}</span>}
      </div>
      {days.length > 0 && (
        <div className="am-week-days">
          <button type="button" className="am-week-days-toggle" aria-expanded={open} onClick={() => setOpen((v) => !v)}>
            {open ? 'Hide days' : `Day by day · ${studyDays.length} study day${studyDays.length === 1 ? '' : 's'}, ${hours(studyDays.reduce((n, d) => n + d.minutes, 0))}`}
          </button>
          {open && (
            <>
              <p className="am-wk-hint">Make a day a study day or a break day, or click it for more.</p>
              <ol className="am-days">{days.map((d) => <DayRow key={d.date} d={d} active={active} />)}</ol>
            </>
          )}
        </div>
      )}
    </div>
  );
}

/** The next plan's form, from one that is over: the same contest and hours,
 * the next contest date, and what the student said that is not about their
 * level (grade, days a week, resources, notes). Where they start is left
 * blank, to be filled from their record. */
function nextFrom(plan: NonNullable<PlanPayload['plan']>, defaults: PlanPayload['defaults']) {
  const d = plan.details ?? {};
  return {
    ...plan,
    exam_date: defaults.dates[plan.target],
    details: { grade: d.grade, days_per_week: d.days_per_week, study_days: d.study_days, topics_per_week: d.topics_per_week,
               drill_style: d.drill_style, resources: d.resources, notes: d.notes },
  };
}

const FILLED_LABEL: Record<string, string> = {
  last_score: 'Last score', experience: 'Experience', days_per_week: 'Days a week',
  subjects: 'Subjects', strong: 'Strong topics', weak: 'Weak topics',
};

/** Which of the plan's answers were filled in from the record, and from what. */
function FilledNote({ details }: { details?: PlanDetails }) {
  const filled = Object.entries(details?.filled ?? {});
  if (!filled.length) return null;
  return (
    <p className="am-muted am-filled-note">
      Filled in from your record since you joined:{' '}
      {filled.map(([k, how], i) => (
        <span key={k}>{i ? '; ' : ''}<strong>{FILLED_LABEL[k] ?? k}</strong>
          {k === 'last_score' && details?.last_score != null ? ` ${details.last_score}` : ''} ({how})</span>
      ))}. Edit the plan to change any of them.
    </p>
  );
}

/** How many weeks ahead show before "Show all". */
const AHEAD = 4;

/**
 * Week by week, under a heading for each phase. A long plan is fifty rows, so
 * the weeks already done fold into one line and only this week and the next
 * few show until asked for the rest.
 */
function WeekList({ weeks }: { weeks: PlanWeek[] }) {
  const [all, setAll] = useState(false);
  const [showPast, setShowPast] = useState(false);
  const past = weeks.filter((w) => w.past);
  const ahead = weeks.filter((w) => !w.past);
  const shown = [...(showPast ? past : []), ...(all ? ahead : ahead.slice(0, AHEAD))];
  const hidden = ahead.length - Math.min(ahead.length, all ? ahead.length : AHEAD);
  const pastAnswered = past.reduce((n, w) => n + (w.answered ?? 0), 0);
  const pastGoal = past.reduce((n, w) => n + w.problems, 0);
  return (
    <>
      {past.length > 0 && (
        <button type="button" className="am-weeks-fold" onClick={() => setShowPast((v) => !v)} aria-expanded={showPast}>
          {showPast ? 'Hide' : 'Show'} {past.length} week{past.length === 1 ? '' : 's'} done
          <span className="am-muted"> · {pastAnswered} of {pastGoal} problems answered</span>
        </button>
      )}
      <div className="am-weeks">
        {phaseRuns(shown).map((r) => (
          <div key={r.weeks[0]!.number} className="am-weeks-run">
            <div className="am-weeks-head">
              <span className={`am-phase ${phaseClass(r.phase)}`}>{r.phase}</span>
              <span className="am-muted">{PHASE_ABOUT[r.phase]}</span>
            </div>
            {r.weeks.map((w) => <WeekRow key={w.number} w={w} />)}
          </div>
        ))}
      </div>
      {(hidden > 0 || all) && ahead.length > AHEAD && (
        <button type="button" className="am-btn am-btn-ghost am-weeks-more" onClick={() => setAll((v) => !v)}>
          {all ? 'Show fewer weeks' : `Show all ${ahead.length} weeks to the exam`}
        </button>
      )}
    </>
  );
}

/**
 * The level the plan is built from, and how the last two weeks went. Every
 * number here is worked out from the answers each time the page opens, and
 * the plan with it: which topics lead, how each is trained, the difficulty
 * mix and how soon Contest mode starts.
 */
function LevelCard({ level }: { level?: PlanLevel }) {
  if (!level) return null;
  const { recent, before, pace } = level;
  const change = recent.accuracy != null && before.accuracy != null
    ? Math.round((recent.accuracy - before.accuracy) * 100) : null;
  return (
    <section className="am-card">
      <div className="am-card-head"><h2>Your level now</h2></div>
      {level.measured < 5 ? (
        <p className="am-muted am-level-note">
          Answer a few problems and the plan sets itself to your level. Until then it starts a little below the
          goal's.
        </p>
      ) : (
        <>
          <div className="am-level-now">
            <strong>Level {level.level}</strong><span>{level.name}</span>
          </div>
          <p className="am-muted am-level-note">
            {level.means}. Your goal needs level {level.goal_level} ({level.goal_name.toLowerCase()}).
          </p>
        </>
      )}
      <MixBar mix={level.mix} />
      <dl className="am-level-stats">
        <div>
          <dt>Last 14 days</dt>
          <dd>
            {recent.answered ? `${recent.answered} answered · ${Math.round((recent.accuracy ?? 0) * 100)}% right` : 'Nothing answered'}
            {change != null && change !== 0 && (
              <span className={change > 0 ? 'is-up' : 'is-down'}> {change > 0 ? '▲' : '▼'} {Math.abs(change)} pts</span>
            )}
          </dd>
        </div>
        {pace && (
          <div>
            <dt>Pace</dt>
            <dd>{pace.per_week} a week of {pace.planned} planned</dd>
          </div>
        )}
      </dl>
      <p className="am-muted am-card-note">
        Each week carries on from where the last one left off. This week and the weeks ahead re-plan from your
        answers every time you open it: the focus topics, how each is trained, the difficulty mix and when
        Contest mode starts.
      </p>
    </section>
  );
}

/** Which topics have been touched at all, and the weakest of those that have. */
function CoverageCard({ coverage, target }: { coverage: NonNullable<PlanPayload['coverage']>; target: Level }) {
  const tried = coverage.filter((t) => (t.attempted ?? 0) > 0);
  const untried = coverage.filter((t) => !(t.attempted ?? 0)).sort((a, b) => b.weight - a.weight);
  const weakest = [...tried].sort((a, b) => a.mastery - b.mastery).slice(0, 6);
  return (
    <section className="am-card">
      <div className="am-card-head"><h2>Topic coverage</h2></div>
      <div className="am-coverage-sum">
        <strong>{tried.length}</strong><span className="am-muted"> of {coverage.length} {target} topics practised</span>
      </div>
      <Meter value={coverage.length ? tried.length / coverage.length : 0} />
      {weakest.length > 0 && (
        <>
          <h3 className="am-form-sub">Weakest so far</h3>
          <div className="am-bars">
            {weakest.map((t) => (
              <div key={t.id} className="am-bar-row">
                <Link className="am-bar-label" to={`/topics/${t.id}`}><CategoryDot category={t.category} />{t.name}</Link>
                <span className="am-muted" style={{ fontSize: 12 }}>{Math.round(t.mastery * 100)}%</span>
                <Meter value={t.mastery} />
              </div>
            ))}
          </div>
        </>
      )}
      {untried.length > 0 && (
        <p className="am-muted am-card-note">
          Not started: {untried.slice(0, 4).map((t, i) => (
            <span key={t.id}>{i ? ', ' : ''}<Link className="am-link" to={`/topics/${t.id}`}>{t.name}</Link></span>
          ))}{untried.length > 4 ? ` and ${untried.length - 4} more` : ''}.
        </p>
      )}
    </section>
  );
}

export default function StudyPlan() {
  useDocumentTitle('Study Plan');
  const { data, error, loading, reload } = useApi(() => amc.plan(), []);
  const { notify, confirm } = useNotice();
  const [payload, setPayload] = useState<PlanPayload | null>(null);
  const [editing, setEditing] = useState(false);
  // Making the next plan after one is over, rather than editing this one.
  const [next, setNext] = useState(false);
  const [coaching, setCoaching] = useState(false);
  const [coachError, setCoachError] = useState('');
  useEffect(() => {
    if (data) setPayload(data);
  }, [data]);

  /** Ask the AI coach to write (or refine) the plan. Up to a minute. */
  async function runCoach(answers: Record<string, string>) {
    setCoaching(true);
    setCoachError('');
    try {
      const reply = await amc.coach(answers);
      if (reply.success) {
        setPayload(reply);
        announceAmcChanged();
      } else {
        setCoachError(reply.message);
      }
    } catch (cause) {
      setCoachError(cause instanceof Error ? cause.message : 'The coach could not be reached.');
    } finally {
      setCoaching(false);
    }
  }

  if (loading && !payload) return <Loading label="Loading your plan" />;
  if (error || !payload) return <ErrorState message={error ?? 'Could not load the plan.'} onRetry={reload} />;

  const { plan } = payload;
  if (!plan || editing) {
    const fresh = !plan || next;
    return (
      <div className="amc-page">
        <PageHeader title="Study Plan">
          <p>A week-by-week plan to contest day, weakest topics first.</p>
          {fresh && (
            <p className="am-muted" style={{ fontSize: 14 }}>
              {next ? 'Your last plan is over, so this one starts today. ' : ''}
              Anything about where you start that you leave blank (your last score, how you feel about each subject,
              your strong and weak topics, how many days a week you study) is filled in from your answers and scores
              since you joined.
            </p>
          )}
        </PageHeader>
        <div style={{ maxWidth: 980 }}>
          <PlanForm
            initial={plan && next ? nextFrom(plan, payload.defaults) : plan}
            defaults={payload.defaults}
            weekdays={plan ? studyWeekdays(payload) : []}
            onSaved={(p) => {
              setPayload(p);
              setEditing(false);
              setNext(false);
              // A new plan, or one without the coach's yet, gets written
              // straight away; an edited one is rewritten on request.
              if (p.ai.available && !p.plan?.coach) void runCoach({});
            }}
            onCancel={plan ? () => { setEditing(false); setNext(false); } : undefined}
          />
        </div>
      </div>
    );
  }

  const weeks = payload.weeks ?? [];
  const current = weeks.find((w) => w.current);
  // Today's first set, practice or challenge, for the plan's "Start today's set".
  const practice = (payload.today ?? []).find((i) => /^(practice|challenge)\b/.test(i.key));

  /** Change a day of the plan (`DayMenu`), and redraw the plan from the reply. */
  async function editDay(date: string, action: DayAction) {
    try {
      const reply = await amc.editDay(date, action);
      if (reply.success) {
        setPayload(reply);
        announceAmcChanged();
      } else {
        notify('Could not change the day', { body: reply.message, tone: 'bad' });
      }
    } catch (cause) {
      notify('Could not change the day', { body: cause instanceof Error ? cause.message : 'Try again.', tone: 'bad' });
    }
  }

  /** Move a set of this week (`ThisWeek`), and redraw the plan from the reply. */
  async function moveBlock(block: string, date: string, index: number) {
    try {
      const reply = await amc.moveBlock(block, date, index);
      if (reply.success) {
        setPayload(reply);
        announceAmcChanged();
      } else {
        notify('Could not move the set', { body: reply.message, tone: 'bad' });
      }
    } catch (cause) {
      notify('Could not move the set', { body: cause instanceof Error ? cause.message : 'Try again.', tone: 'bad' });
    }
  }

  /** Trade two days of this week (`ThisWeek`), and redraw the plan from the reply. */
  async function swapDays(date: string, to: string) {
    try {
      const reply = await amc.swapDays(date, to);
      if (reply.success) {
        setPayload(reply);
        announceAmcChanged();
      } else {
        notify('Could not swap the days', { body: reply.message, tone: 'bad' });
      }
    } catch (cause) {
      notify('Could not swap the days', { body: cause instanceof Error ? cause.message : 'Try again.', tone: 'bad' });
    }
  }

  async function toggle(key: string, done: boolean) {
    const reply = await amc.check(key, done);
    if (reply.success) {
      setPayload(reply);
      announceAmcChanged();
    }
  }

  async function markDay(done: boolean) {
    const reply = await amc.markDay(done);
    if (reply.success) {
      setPayload(reply);
      announceAmcChanged();
    } else {
      notify('Could not mark the day', { body: reply.message, tone: 'bad' });
    }
  }

  async function clear() {
    const yes = await confirm({
      title: 'Delete your study plan?',
      body: 'Your answers and review log are kept.',
      confirmLabel: 'Delete plan',
      danger: true,
    });
    if (!yes) return;
    const reply = await amc.clearPlan();
    if (!reply.success) {
      notify('Could not delete the plan', { body: reply.message, tone: 'bad' });
      return;
    }
    announceAmcChanged();
    notify('Study plan deleted', { tone: 'info' });
    reload();
  }

  return (
    <DayEditContext.Provider value={editDay}>
    <div className="amc-page">
      <PageHeader
        kicker={`${plan.target} · ${shortDate(plan.exam_date)}`}
        title="Study Plan"
        actions={
          <>
            <button type="button" className="am-btn am-btn-ghost" onClick={() => void clear()}>Delete plan</button>
            <button type="button" className="am-btn" onClick={() => setEditing(true)}>Edit plan</button>
          </>
        }
      >
        <p>
          Goal {plan.goal_score} on the {plan.target}, with {plan.hours} hour{plan.hours === 1 ? '' : 's'} a week.
        </p>
      </PageHeader>

      {plan.days_left < 0 && (
        <section className="am-card am-plan-over" style={{ marginBottom: 16 }}>
          <div>
            <h2>Your plan for the {plan.target} on {shortDate(plan.exam_date)} is over</h2>
            <p className="am-muted">
              Make the next one. Whatever you leave blank about where you start is filled in from your answers and
              scores since you joined.
            </p>
          </div>
          <button type="button" className="am-btn am-btn-primary" onClick={() => { setNext(true); setEditing(true); }}>
            Make your next plan
          </button>
        </section>
      )}

      <Strategy level={plan.target} goal={plan.goal_score} />

      {current?.days?.length ? <div style={{ marginBottom: 16 }}><ThisWeek w={current} total={weeks.length} onMove={moveBlock} onSwap={swapDays} /></div> : null}

      <FilledNote details={plan.details} />

      <div style={{ marginBottom: 16 }}><NowCard payload={payload} weeks={weeks} practice={practice} /></div>

      <div style={{ marginBottom: 16 }}>
        <CoachCard payload={payload} busy={coaching} error={coachError} onRun={(a) => void runCoach(a)} />
      </div>

      <div className="am-grid am-grid-main">
        <section>
          <div style={{ marginBottom: 16 }}><WeaknessKinds weakest={payload.weakest} /></div>
          <h2 className="am-h2" style={{ marginBottom: 12 }}>Week by week</h2>
          <WeekList weeks={weeks} />
        </section>

        <aside className="am-stack">
          <LevelCard level={payload.level} />
          <section className="am-card">
            <div className="am-card-head"><h2>Today</h2></div>
            <TodayList items={payload.today ?? []} onToggle={(item) => void toggle(item.key, !item.done)} rest={isRestDay(current)}
                       day={payload.day} onDay={markDay} />
            {payload.consistency && <ConsistencyStrip c={payload.consistency} />}
            {current && <p className="am-muted" style={{ fontSize: 13, lineHeight: 1.5, margin: '12px 0 0' }}>{current.note}</p>}
          </section>
          <PrioritiesCard priorities={payload.priorities} limit={5} title="This plan's priorities" />
          <CoverageCard coverage={payload.coverage ?? []} target={plan.target} />
        </aside>
      </div>
    </div>
    </DayEditContext.Provider>
  );
}
