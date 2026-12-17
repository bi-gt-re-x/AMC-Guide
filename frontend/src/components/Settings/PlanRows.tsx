/**
 * Settings → Study plan: every part of the plan as a row of its own, the way
 * every other setting is, so each one is findable by the settings search and
 * changes with one tap (or, for a typed value, when the field is left).
 *
 * The rows are the plan's form (pages/amc/StudyPlan.tsx PlanForm) taken apart:
 * the contest, exam date, goal, hours, the weekdays studied, how many topics
 * a week and whether sets are focused or mixed, and the answers
 * about the student the plan and the coach read. Each change is saved through
 * PUT /api/amc/plan with the rest of the plan as it is, so the weeks are
 * rebuilt from today, and the days already ticked and the sets already moved
 * stay. Without a plan the section says so and links to make one.
 *
 * Also here, because it decides the score the plan works toward: how far back
 * sittings and logged scores count (`score_window`, a preference).
 */
import { useCallback, useEffect, useState, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { Segmented } from '@/components/Settings/Segmented';
import {
  amc, announceAmcChanged, type CategoryId, type Level, type PlanDetails, type PlanPayload, type SubjectStrength,
} from '@/services/amc';
import type { Prefs, ScoreWindow } from '@/services/settings';

export interface PlanRow {
  id: string;
  label: string;
  hint: string;
  control: ReactNode;
  wide?: boolean;
}

const LEVELS: Level[] = ['AMC 10', 'AMC 12', 'AIME'];
const MAX: Record<Level, number> = { 'AMC 10': 150, 'AMC 12': 150, AIME: 15 };
const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const GRADES = ['6', '7', '8', '9', '10', '11', '12', 'Other'];
const EXPERIENCE: { value: NonNullable<PlanDetails['experience']>; label: string }[] = [
  { value: 'first', label: 'First time' },
  { value: 'taken', label: "I've taken it" },
  { value: 'qualified', label: "I've made the AIME" },
];
const SUBJECTS: { id: CategoryId; name: string }[] = [
  { id: 'algebra', name: 'Algebra' }, { id: 'number-theory', name: 'Number Theory' },
  { id: 'counting', name: 'Counting & Probability' }, { id: 'geometry', name: 'Geometry' },
  { id: 'misc', name: 'Logic & Misc' },
];
const STRENGTHS: { value: SubjectStrength | ''; label: string }[] = [
  { value: '', label: 'Not said' }, { value: 'weak', label: 'Weak' }, { value: 'ok', label: 'OK' },
  { value: 'strong', label: 'Strong' },
];
export const SCORE_WINDOWS: { value: ScoreWindow; label: string }[] = [
  { value: '6m', label: '6 months' }, { value: '1y', label: '1 year' }, { value: '2y', label: '2 years' },
  { value: '3y', label: '3 years' }, { value: '4y', label: '4 years' }, { value: '5y', label: '5 years' },
  { value: 'all', label: 'All' },
];

/** A typed field that saves when it is left (or on Enter), not on every key. */
function Typed({ value, onCommit, label, kind = 'text', min, max, step, wide = false, busy }: {
  value: string; onCommit: (value: string) => void; label: string; kind?: 'text' | 'number' | 'date' | 'area';
  min?: number; max?: number; step?: number; wide?: boolean; busy: boolean;
}) {
  const [draft, setDraft] = useState(value);
  useEffect(() => setDraft(value), [value]);
  const commit = () => {
    if (draft !== value) onCommit(draft);
  };
  if (kind === 'area') {
    return (
      <textarea className="st-input st-plan-area" aria-label={label} value={draft} maxLength={1000} disabled={busy}
                onChange={(e) => setDraft(e.target.value)} onBlur={commit} />
    );
  }
  return (
    <input className={`st-input${kind === 'number' ? ' is-num' : ''}${wide ? ' st-plan-wide' : ''}`} aria-label={label}
           type={kind} value={draft} min={min} max={max} step={step} disabled={busy}
           maxLength={kind === 'text' ? 300 : undefined}
           onChange={(e) => {
             setDraft(e.target.value);
             // A date picked from the calendar is a choice made, not typing.
             if (kind === 'date' && e.target.value && e.target.value !== value) onCommit(e.target.value);
           }}
           onBlur={kind === 'date' ? undefined : commit}
           onKeyDown={(e) => { if (e.key === 'Enter') (e.target as HTMLInputElement).blur(); }} />
  );
}

/** Topics to mark strong or weak, as chips (the plan form's picker, in Settings' style). */
function TopicChips({ topics, value, exclude, onChange, busy, label }: {
  topics: { id: string; name: string }[]; value: string[]; exclude: string[];
  onChange: (next: string[]) => void; busy: boolean; label: string;
}) {
  return (
    <div className="st-plan-chips" role="group" aria-label={label}>
      {topics.filter((t) => !exclude.includes(t.id)).map((t) => {
        const on = value.includes(t.id);
        return (
          <button key={t.id} type="button" className={`st-pick${on ? ' is-on' : ''}`} aria-pressed={on} disabled={busy}
                  onClick={() => onChange(on ? value.filter((x) => x !== t.id) : [...value, t.id])}>
            {t.name}
          </button>
        );
      })}
    </div>
  );
}

/** The weekdays the plan studies now: as chosen, or as the plan placed them this week. */
export function studyWeekdays(payload: PlanPayload | null): number[] {
  const chosen = payload?.plan?.details?.study_days;
  if (chosen?.length) return chosen;
  const week = payload?.weeks?.find((w) => w.current) ?? payload?.weeks?.[0];
  return (week?.days ?? [])
    .filter((d) => !(d.planned_rest ?? d.rest))
    .map((d) => WEEKDAYS.indexOf(d.weekday))
    .filter((i) => i >= 0)
    .sort((a, b) => a - b);
}

/**
 * The Study plan section's rows. `flash` and `fail` are the page's own
 * "saved" line and error line; `savePref` saves a preference as every other
 * row does.
 */
export function usePlanRows({ prefs, busy, flash, fail, savePref }: {
  prefs: Prefs;
  busy: boolean;
  flash: (message: string) => void;
  fail: (message: string) => void;
  savePref: (values: Partial<Prefs>, label: string) => Promise<void>;
}): PlanRow[] {
  const [payload, setPayload] = useState<PlanPayload | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [saving, setSaving] = useState(false);
  const [topics, setTopics] = useState<{ id: string; name: string; levels: Level[] }[]>([]);

  useEffect(() => {
    let live = true;
    void amc.plan().then((reply) => {
      if (live && reply.success) setPayload(reply);
    }).catch(() => undefined).finally(() => { if (live) setLoaded(true); });
    void amc.topics().then((reply) => {
      if (live && reply.success) setTopics(reply.categories.flatMap((c) => c.topics));
    }).catch(() => undefined);
    return () => { live = false; };
  }, []);

  const plan = payload?.plan ?? null;

  const save = useCallback(async (label: string, change: {
    target?: Level; exam_date?: string; goal_score?: number; hours?: number; details?: Partial<PlanDetails>;
  }) => {
    if (!plan || saving) return;
    setSaving(true);
    try {
      const { filled: _filled, ...details } = plan.details ?? {};
      const reply = await amc.savePlan({
        target: change.target ?? plan.target,
        exam_date: change.exam_date ?? plan.exam_date,
        goal_score: change.goal_score ?? plan.goal_score,
        hours: change.hours ?? plan.hours,
        details: { ...details, ...change.details },
      });
      if (reply.success) {
        setPayload(reply);
        announceAmcChanged();
        flash(`${label} saved`);
      } else {
        fail(reply.message);
      }
    } catch {
      fail("Couldn't reach the server.");
    } finally {
      setSaving(false);
    }
  }, [plan, saving, flash, fail]);

  const scoreRow: PlanRow = {
    id: 'score-window',
    label: 'Count scores from the last',
    hint: 'How far back timed mocks and real contest scores you logged count toward your projected score '
      + 'and score plan. The newest five count most. Longer lets an older real score count when there is '
      + 'nothing newer.',
    wide: true,
    control: (
      <Segmented<ScoreWindow> value={prefs.score_window} options={SCORE_WINDOWS} busy={busy} label="Count scores from the last"
                              onPick={(value) => void savePref({ score_window: value }, 'Score window')} />
    ),
  };

  if (!loaded) return [scoreRow];
  if (!plan) {
    return [
      {
        id: 'plan-none',
        label: 'No study plan yet',
        hint: 'Make one and every part of it can be changed here: the contest, date, goal, time and days.',
        control: <Link className="st-btn" to="/study-plan">Make a plan</Link>,
      },
      scoreRow,
    ];
  }

  const busyAll = busy || saving;
  const details = plan.details ?? {};
  const days = studyWeekdays(payload);
  const forLevel = topics.filter((t) => t.levels.includes(plan.target));
  const setDetail = (label: string, patch: Partial<PlanDetails>) => void save(label, { details: patch });
  const subjects = details.subjects ?? {};

  return [
    {
      id: 'plan-contest',
      label: 'Contest',
      hint: 'The contest the plan prepares for. Changing it moves the date and goal to that contest\'s.',
      control: (
        <Segmented<Level> value={plan.target} options={LEVELS.map((l) => ({ value: l, label: l }))} busy={busyAll}
                          label="Contest"
                          onPick={(target) => void save('Contest', {
                            target, exam_date: payload!.defaults.dates[target], goal_score: payload!.defaults.goals[target],
                          })} />
      ),
    },
    {
      id: 'plan-date',
      label: 'Exam date',
      hint: 'The weeks count down to it, and the last one tapers.',
      control: <Typed kind="date" value={plan.exam_date} label="Exam date" busy={busyAll}
                      onCommit={(v) => void save('Exam date', { exam_date: v })} />,
    },
    {
      id: 'plan-goal',
      label: 'Goal score',
      hint: `Out of ${MAX[plan.target]}. You qualify for the AIME with ${payload!.defaults.goals['AMC 10']} on the `
        + `AMC 10 or ${payload!.defaults.goals['AMC 12']} on the AMC 12.`,
      control: <Typed kind="number" value={String(plan.goal_score)} label="Goal score" min={1} max={MAX[plan.target]}
                      step={plan.target === 'AIME' ? 1 : 1.5} busy={busyAll}
                      onCommit={(v) => { if (v) void save('Goal', { goal_score: Number(v) }); }} />,
    },
    {
      id: 'plan-hours',
      label: 'Hours a week',
      hint: 'Spread over your study days; it sets how many problems each day deals.',
      control: <Typed kind="number" value={String(plan.hours)} label="Hours a week" min={1} max={40} busy={busyAll}
                      onCommit={(v) => { if (v) void save('Hours', { hours: Number(v) }); }} />,
    },
    {
      id: 'plan-days',
      label: 'Study days',
      hint: `The days you study${days.length ? ` (${days.length} a week)` : ''}. The others are break days; a single `
        + 'day can still be switched on the Study Plan page.',
      wide: true,
      control: (
        <div className="st-plan-chips" role="group" aria-label="Study days">
          {WEEKDAYS.map((name, i) => {
            const on = days.includes(i);
            return (
              <button key={name} type="button" className={`st-pick${on ? ' is-on' : ''}`} aria-pressed={on}
                      disabled={busyAll || (on && days.length === 1)}
                      onClick={() => setDetail('Study days', {
                        study_days: on ? days.filter((d) => d !== i) : [...days, i].sort((a, b) => a - b),
                      })}>
                {name}
              </button>
            );
          })}
        </div>
      ),
    },
    {
      id: 'plan-topics',
      label: 'Topics per week',
      hint: 'How many focus topics each week of the plan takes on.',
      wide: true,
      control: (
        <Segmented value={String(details.topics_per_week ?? 2)} busy={busyAll} label="Topics per week"
                   options={['1', '2', '3', '4'].map((n) => ({ value: n, label: n }))}
                   onPick={(v) => setDetail('Topics per week', { topics_per_week: Number(v) })} />
      ),
    },
    {
      id: 'plan-drills',
      label: 'Drills',
      hint: "Focused: each set is one topic. Mixed: each set shuffles the week's topics together, names hidden.",
      wide: true,
      control: (
        <Segmented value={details.drill_style ?? 'focused'} busy={busyAll} label="Drills"
                   options={[{ value: 'focused', label: 'Focused' }, { value: 'mixed', label: 'Mixed' }]}
                   onPick={(v) => setDetail('Drills', { drill_style: v as 'focused' | 'mixed' })} />
      ),
    },
    {
      id: 'plan-experience',
      label: 'Contest experience',
      hint: 'Whether you have sat it before. The coach and the starting point read it.',
      wide: true,
      control: (
        <Segmented value={details.experience ?? ''} busy={busyAll} label="Contest experience"
                   options={[{ value: '', label: 'Not said' }, ...EXPERIENCE]}
                   onPick={(v) => setDetail('Experience', { experience: v || undefined })} />
      ),
    },
    {
      id: 'plan-grade',
      label: 'Grade',
      hint: 'Your school grade.',
      wide: true,
      control: (
        <Segmented value={details.grade ?? ''} busy={busyAll} label="Grade"
                   options={[{ value: '', label: '—' }, ...GRADES.map((g) => ({ value: g, label: g }))]}
                   onPick={(v) => setDetail('Grade', { grade: v || undefined })} />
      ),
    },
    {
      id: 'plan-last-score',
      label: 'Last real score',
      hint: 'Your last score on the real contest, if you have one. Blank for none.',
      control: <Typed kind="number" value={details.last_score != null ? String(details.last_score) : ''}
                      label="Last real score" min={0} max={MAX[plan.target]} busy={busyAll}
                      onCommit={(v) => setDetail('Last score', { last_score: v === '' ? undefined : Number(v) })} />,
    },
    ...SUBJECTS.map((sub): PlanRow => ({
      id: `plan-subject-${sub.id}`,
      label: `How strong in ${sub.name}`,
      hint: 'How you feel about it. The plan studies a weak subject sooner.',
      wide: true,
      control: (
        <Segmented<SubjectStrength | ''> value={subjects[sub.id] ?? ''} options={STRENGTHS} busy={busyAll} label={sub.name}
                                         onPick={(v) => {
                                           const next = { ...subjects };
                                           if (v) next[sub.id] = v;
                                           else delete next[sub.id];
                                           setDetail(sub.name, { subjects: next });
                                         }} />
      ),
    })),
    {
      id: 'plan-strong',
      label: 'Topics you are strong at',
      hint: 'Studied later and less.',
      wide: true,
      control: <TopicChips topics={forLevel} value={details.strong ?? []} exclude={details.weak ?? []} busy={busyAll}
                           label="Topics you are strong at" onChange={(v) => setDetail('Strong topics', { strong: v })} />,
    },
    {
      id: 'plan-weak',
      label: 'Topics you are weak at',
      hint: 'Studied first.',
      wide: true,
      control: <TopicChips topics={forLevel} value={details.weak ?? []} exclude={details.strong ?? []} busy={busyAll}
                           label="Topics you are weak at" onChange={(v) => setDetail('Weak topics', { weak: v })} />,
    },
    {
      id: 'plan-resources',
      label: 'Books, courses, sites',
      hint: 'What else you study from. The coach reads it.',
      wide: true,
      control: <Typed value={details.resources ?? ''} label="Books, courses, sites" wide busy={busyAll}
                      onCommit={(v) => setDetail('Resources', { resources: v })} />,
    },
    {
      id: 'plan-notes',
      label: 'Anything else',
      hint: 'Schedule limits, what goes wrong on contest day, other contests. The coach reads it.',
      wide: true,
      control: <Typed kind="area" value={details.notes ?? ''} label="Anything else" busy={busyAll}
                      onCommit={(v) => setDetail('Notes', { notes: v })} />,
    },
    scoreRow,
    {
      id: 'plan-open',
      label: 'The plan itself',
      hint: 'Your weeks, today\'s checklist, and single days to move or rest.',
      control: <Link className="st-btn" to="/study-plan">Open Study Plan</Link>,
    },
  ];
}
