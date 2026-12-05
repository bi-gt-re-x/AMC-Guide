/**
 * Step-by-step help after a miss (backend/amc/tutor.py).
 *
 * Offered, never opened: one quiet line under the miss, with "Not now" (for
 * this miss) and "Don't offer this" (Settings → Solving problems turns it back
 * on). Not offered after a miss put down to a slip, a misreading or the clock,
 * which have their own drills, nor when the setting is off.
 *
 * Opened, it is the problem's own write-up taken in stages, each shown only
 * when asked for:
 *
 *   idea    what the wrong answer says (a usual slip, or what an earlier step
 *           works out), the technique's idea, and on request the problem's
 *   steps   one step at a time. A step that works out a number asks for it
 *           first, with the number boxed out; the rest are read and marked
 *           "I had this" or "I missed this". The trap comes after the last.
 *   twin    one problem to do alone with the same idea. Missed, one more;
 *           missed twice, a learn set on the topic.
 *
 * Every mark is saved on the account, so a run is picked up where it was
 * left, and the twin's result is read from the answer given on its page.
 */
import { useContext, useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { MathText } from '@/components/Amc/MathText';
import { ratingText } from '@/components/Amc/bits';
import { SettingsContext } from '@/context/contexts';
import { DEFAULTS as PREF_DEFAULTS } from '@/services/settings';
import { amc, type TutorLesson, type TutorMark, type TutorRun, type TutorStage } from '@/services/amc';
import type { ApiResult } from '@/types/api';

/** Miss reasons that mean the idea was there (backend/amc/tutor.py SKIP_REASONS). */
export const TUTOR_SKIPS = ['careless', 'misread', 'time'];

/** An answer typed into a step's box: "84", "-3", "0.5", "2/3", as [numerator, denominator]. */
export function parseValue(text: string): [number, number] | null {
  const t = text.trim().replace(/\s+/g, '').replace(/^\+/, '');
  let m = /^(-?\d+)\/(-?\d+)$/.exec(t);
  if (m) {
    const den = Number(m[2]);
    return den ? [Number(m[1]), den] : null;
  }
  m = /^(-?)(\d*)\.?(\d*)$/.exec(t);
  const whole = m?.[2] ?? '';
  const frac = m?.[3] ?? '';
  if (!m || (!whole && !frac)) return null;
  return [Number(`${whole || '0'}${frac}`) * (m[1] ? -1 : 1), 10 ** frac.length];
}

/** Whether `typed` is the step's number (written "84" or "2/3" by the server). */
export function sameValue(typed: string, value: string): boolean {
  const a = parseValue(typed);
  const b = parseValue(value);
  return Boolean(a && b && a[0] * b[1] === b[0] * a[1]);
}

const skipKey = (problemId: string, missKey: string) => `am-tutor-skip:${problemId}:${missKey}`;

function readSkip(key: string) {
  try {
    return sessionStorage.getItem(key) === '1';
  } catch {
    return false;
  }
}

const MARK_TEXT: Record<Exclude<TutorMark, ''>, string> = {
  right: 'Worked out',
  wrong: 'Shown',
  had: 'Had it',
  missed: 'Missed it',
};

export function Tutor({ problemId, missKey, reason, topic, onOpenChange }: {
  problemId: string;
  /** Which miss this is (the attempt's id, or "reveal"): "Not now" lasts for it only. */
  missKey: string;
  /** The reason given for the miss, if any ('reveal' for a reveal). */
  reason: string | null;
  /** The problem's topic, for a learn set after two missed twins. */
  topic: string;
  /** The panel opened or closed: the page folds the full solution away while it is open. */
  onOpenChange?: (open: boolean) => void;
}) {
  const settings = useContext(SettingsContext);
  const prefs = settings?.prefs ?? PREF_DEFAULTS;
  const [teachable, setTeachable] = useState(false);
  const [run, setRun] = useState<TutorRun | null>(null);
  const [lesson, setLesson] = useState<TutorLesson | null>(null);
  const [skipped, setSkipped] = useState(() => readSkip(skipKey(problemId, missKey)));
  const [stopped, setStopped] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  // A twin was asked for and none is left within reach.
  const [noneLeft, setNoneLeft] = useState(false);

  useEffect(() => {
    let live = true;
    void amc.tutor(problemId).then((reply) => {
      if (!live || !reply.success) return;
      setTeachable(reply.teachable);
      setRun(reply.run);
      setLesson(reply.lesson);
    }).catch(() => undefined);
    return () => { live = false; };
  }, [problemId, missKey]);

  const open = Boolean(run && lesson && run.outcome !== 'closed');
  const working = open && run!.stage !== 'done' && run!.outcome === '';
  useEffect(() => {
    onOpenChange?.(working);
  }, [working, onOpenChange]);

  async function call(go: () => Promise<ApiResult<{ run: TutorRun; lesson?: TutorLesson; none_left?: boolean }>>) {
    if (busy) return;
    setBusy(true);
    setError('');
    try {
      const reply = await go();
      if (reply.success) {
        setRun(reply.run);
        if (reply.lesson) setLesson(reply.lesson);
        if (reply.none_left) setNoneLeft(true);
      } else {
        setError(reply.message);
      }
    } catch {
      setError('Could not save that. Try again.');
    } finally {
      setBusy(false);
    }
  }

  const start = () => call(() => amc.startTutor(problemId));
  const save = (body: { stage?: TutorStage; steps?: TutorMark[]; twin?: boolean; close?: boolean }) =>
    run ? call(() => amc.saveTutor(run.id, body)) : Promise.resolve();

  function notNow() {
    try {
      sessionStorage.setItem(skipKey(problemId, missKey), '1');
    } catch { /* private mode: hidden for this visit only */ }
    setSkipped(true);
  }

  async function stopOffering() {
    if (!settings) return;
    const failed = await settings.update({ tutor_offer: false });
    if (!failed) setStopped(true);
    else setError(failed);
  }

  if (stopped) {
    return (
      <p className="am-tutor-note" role="status">
        Step-by-step help is off. Turn it back on in <Link className="am-link" to="/settings/solving">Settings → Solving problems</Link>.
      </p>
    );
  }

  if (!open) {
    // A run put away can always be picked up; a new offer only when wanted.
    const resumable = run != null && run.outcome === 'closed' && run.stage !== 'done';
    const offer = resumable || (prefs.tutor_offer && teachable && !skipped && !TUTOR_SKIPS.includes(reason ?? ''));
    if (!offer) return null;
    return (
      <div className="am-tutor-offer">
        <button type="button" className="am-btn am-btn-sm" disabled={busy} onClick={() => void start()}>
          {resumable ? 'Pick up the step-by-step' : 'Work through it step by step'}
        </button>
        {!resumable && (
          <>
            <button type="button" className="am-tutor-quiet" onClick={notNow}>Not now</button>
            <button type="button" className="am-tutor-quiet" onClick={() => void stopOffering()}>Don't offer this</button>
          </>
        )}
        {error && <p className="am-error" role="alert">{error}</p>}
      </div>
    );
  }

  const r = run!;
  const l = lesson!;
  // Finished ("Done" or "Finish here"): put away for good, not shown on later visits.
  if (r.stage === 'done') return null;
  const n = l.steps.length;
  const marked = r.steps.filter(Boolean).length;
  const current = r.steps.findIndex((m) => !m);

  return (
    <section className="am-tutor" aria-label="Step by step">
      <div className="am-miss-head">
        <span className="am-kicker">
          Step by step{l.technique ? ` · ${l.technique.name}` : ''}
          {r.stage === 'steps' && n > 0 ? ` · ${Math.min(marked + 1, n)} of ${n}` : ''}
        </span>
        <button type="button" className="am-miss-change" disabled={busy} onClick={() => void save({ close: true })}>Close</button>
      </div>

      {r.stage === 'idea' && (
        <IdeaStage lesson={l} busy={busy}
                   onSteps={() => void save({ stage: 'steps' })}
                   onTwin={() => void save({ stage: 'twin', twin: true })} />
      )}

      {r.stage === 'steps' && (
        <>
          <ol className="am-steps-solution am-tutor-steps">
            {l.steps.map((s, i) => r.steps[i] ? (
              <li key={i} className={`is-${r.steps[i]}`}>
                <span className="am-step-num">Step {i + 1}<em className="am-tutor-mark">{MARK_TEXT[r.steps[i] as Exclude<TutorMark, ''>]}</em></span>
                <MathText text={s.text} as="div" />
              </li>
            ) : null)}
          </ol>
          {current >= 0 ? (
            <StepCard key={current} index={current} step={l.steps[current]!} busy={busy}
                      onMark={(mark) => {
                        const steps = [...r.steps];
                        steps[current] = mark;
                        void save({ steps });
                      }} />
          ) : (
            <div className="am-tutor-end">
              {r.broken != null && (
                <p className="am-miss-body">
                  {r.broken === 0 ? 'It went off from the first step.' : `You had it up to step ${r.broken}; step ${r.broken + 1} is where it went off.`}
                </p>
              )}
              {l.trap && l.diagnosis?.kind !== 'slip' && (
                <div className="am-callout am-callout-trap">
                  <span>The trap</span>
                  <MathText text={l.trap} as="p" />
                </div>
              )}
              <div className="am-miss-actions">
                <button type="button" className="am-btn am-btn-primary am-btn-sm" disabled={busy}
                        onClick={() => void save({ stage: 'twin', twin: true })}>
                  Try one on your own
                </button>
                <button type="button" className="am-tutor-quiet" disabled={busy} onClick={() => void save({ stage: 'done' })}>
                  Finish here
                </button>
              </div>
            </div>
          )}
        </>
      )}

      {r.stage === 'twin' && (
        <TwinStage run={r} problemId={problemId} topic={topic} busy={busy} noneLeft={noneLeft}
                   onAnother={() => void save({ twin: true })}
                   onDone={() => void save({ stage: 'done' })} />
      )}

      {error && <p className="am-error" role="alert">{error}</p>}
    </section>
  );
}

function IdeaStage({ lesson, busy, onSteps, onTwin }: {
  lesson: TutorLesson; busy: boolean; onSteps: () => void; onTwin: () => void;
}) {
  const [insight, setInsight] = useState(false);
  const d = lesson.diagnosis;
  return (
    <>
      {d?.kind === 'step' && (
        <p className="am-miss-body">
          Your answer, <strong>{d.value}</strong>, is what step {d.step + 1} works out to. The work was on track up to
          there; the steps after it are where to look.
        </p>
      )}
      {d?.kind === 'slip' && (
        <>
          <p className="am-miss-body">Your answer is one of the usual slips on this problem.</p>
          {lesson.trap && (
            <div className="am-callout am-callout-trap">
              <span>The usual slip</span>
              <MathText text={lesson.trap} as="p" />
            </div>
          )}
        </>
      )}
      {lesson.technique && (
        <div className="am-callout am-callout-insight">
          <span>The idea · {lesson.technique.name}</span>
          <MathText text={lesson.technique.idea} as="p" />
        </div>
      )}
      {lesson.insight && (insight ? (
        <div className="am-callout am-callout-insight">
          <span>On this problem</span>
          <MathText text={lesson.insight} as="p" />
        </div>
      ) : (
        <button type="button" className="am-tutor-quiet am-tutor-left" onClick={() => setInsight(true)}>
          How it applies here
        </button>
      ))}
      <div className="am-miss-actions">
        {lesson.steps.length > 0 ? (
          <button type="button" className="am-btn am-btn-primary am-btn-sm" disabled={busy} onClick={onSteps}>
            Go through the steps
          </button>
        ) : (
          <>
            {lesson.aops_url && (
              <a className="am-link" href={lesson.aops_url} target="_blank" rel="noreferrer">Solutions on AoPS ↗</a>
            )}
            <button type="button" className="am-btn am-btn-primary am-btn-sm" disabled={busy} onClick={onTwin}>
              Try one on your own
            </button>
          </>
        )}
      </div>
    </>
  );
}

/** The step not yet marked: its number asked for, or the step read and marked. */
function StepCard({ index, step, busy, onMark }: {
  index: number; step: TutorLesson['steps'][number]; busy: boolean; onMark: (mark: TutorMark) => void;
}) {
  const [typed, setTyped] = useState('');
  const [tries, setTries] = useState(0);
  const [wrong, setWrong] = useState(false);
  const [shown, setShown] = useState(false);

  function check(e: FormEvent) {
    e.preventDefault();
    if (!step.check || !typed.trim()) return;
    if (sameValue(typed, step.check.value)) {
      onMark(tries === 0 ? 'right' : 'wrong');
    } else {
      setTries((t) => t + 1);
      setWrong(true);
    }
  }

  if (step.check) {
    return (
      <form className="am-tutor-card" onSubmit={check}>
        <span className="am-step-num">Step {index + 1} · what goes in the box?</span>
        <MathText text={step.check.prompt} as="div" className="am-tutor-text" />
        <div className="am-tutor-row">
          <input className="am-tutor-input" value={typed} inputMode="decimal" autoComplete="off"
                 aria-label={`Step ${index + 1}: the number in the box`} aria-invalid={wrong || undefined}
                 placeholder="e.g. 12 or 3/4"
                 onChange={(e) => { setTyped(e.target.value); setWrong(false); }} />
          <button type="submit" className="am-btn am-btn-primary am-btn-sm" disabled={busy || !typed.trim()}>Check</button>
          <button type="button" className="am-tutor-quiet" disabled={busy} onClick={() => onMark('wrong')}>Show the step</button>
        </div>
        {wrong && <p className="am-tutor-miss" role="status">Not that one. Try again, or show the step.</p>}
      </form>
    );
  }

  return (
    <div className="am-tutor-card">
      <span className="am-step-num">Step {index + 1}</span>
      {shown ? (
        <>
          <MathText text={step.text} as="div" className="am-tutor-text" />
          <div className="am-tutor-row">
            <span className="am-muted am-tutor-ask">Did you have this?</span>
            <button type="button" className="am-btn am-btn-sm" disabled={busy} onClick={() => onMark('had')}>I had this</button>
            <button type="button" className="am-btn am-btn-sm" disabled={busy} onClick={() => onMark('missed')}>I missed this</button>
          </div>
        </>
      ) : (
        <div className="am-tutor-row">
          <span className="am-muted am-tutor-ask">Think about what comes next, then</span>
          <button type="button" className="am-btn am-btn-sm" onClick={() => setShown(true)}>Show step {index + 1}</button>
        </div>
      )}
    </div>
  );
}

function TwinStage({ run, problemId, topic, busy, noneLeft, onAnother, onDone }: {
  run: TutorRun; problemId: string; topic: string; busy: boolean; noneLeft: boolean;
  onAnother: () => void; onDone: () => void;
}) {
  const learn = `/practice/${topic}?mode=learn`;
  const last = run.twins[run.twins.length - 1];
  return (
    <>
      {run.twins.length === 0 ? (
        <p className="am-miss-body">No other problem uses this idea yet.</p>
      ) : (
        <ul className="am-miss-list">
          {run.twins.map((q) => (
            <li key={q.id}>
              <Link className="am-miss-problem" to={`/problems/${q.id}?tutor=${encodeURIComponent(problemId)}`}>
                <span className="am-miss-problem-head">
                  <strong>{q.source}</strong>
                  {q.result ? (
                    <span className={`am-tutor-result is-${q.result}`}>{q.result === 'passed' ? 'Solved' : 'Missed'}</span>
                  ) : q.rating != null && <span className="am-muted">{ratingText(q.rating)}</span>}
                </span>
                {q.why && <span className="am-miss-why">{q.why}</span>}
                <span className="am-miss-preview">{q.preview}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
      {run.outcome === 'passed' ? (
        <p className="am-miss-body">Solved on your own. This one goes back into review as usual.</p>
      ) : run.outcome === 'failed' || (noneLeft && run.twins.length > 0) ? (
        <div className="am-miss-actions">
          <span className="am-miss-body">
            {run.outcome === 'failed' ? 'Two misses in a row' : 'No other problem within reach uses this idea'}: start the topic from its ideas.
          </span>
          <Link className="am-btn am-btn-primary am-btn-sm" to={learn}>Learn set</Link>
        </div>
      ) : last && !last.result ? (
        <div className="am-miss-actions">
          <Link className="am-btn am-btn-primary am-btn-sm" to={`/problems/${last.id}?tutor=${encodeURIComponent(problemId)}`}>
            Open it
          </Link>
          <span className="am-muted am-tutor-ask">Do it alone; come back here after.</span>
        </div>
      ) : run.can_retry ? (
        <div className="am-miss-actions">
          <button type="button" className="am-btn am-btn-primary am-btn-sm" disabled={busy} onClick={onAnother}>Another one</button>
        </div>
      ) : null}
      {(run.outcome !== '' || run.twins.length === 0 || noneLeft) && (
        <div className="am-miss-actions">
          <button type="button" className="am-btn am-btn-sm" disabled={busy} onClick={onDone}>Done</button>
        </div>
      )}
    </>
  );
}
