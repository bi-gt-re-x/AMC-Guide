/**
 * The small pieces every AMC page shares: difficulty pips, status pills, the
 * category dot, a problem row, a page header, and the answer panel.
 */
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { CATEGORY_TONE, RATING_TOP, type CategoryId, type PaperResults, type Pill, type ProblemSummary, type Rating, type Standing, type Status } from '@/services/amc';
import { MathText } from './MathText';

/** A rating as text: 7 → "7/12". */
export function ratingText(rating: number | string) {
  return `${rating}/${RATING_TOP}`;
}

/**
 * Difficulty on AMC Guide's 1-12 scale (backend/amc/scale.py): a twelve-step meter
 * (half a step for .5) and, with `label`, the number. It is the AoPS
 * competition rating times 2: an AMC 10 runs from 2 to 8, an AMC 12 to 9 and
 * an AIME from 5 to 12, the hardest AIME problem.
 */
export function Difficulty({ value, rating, label = true }: { value: number; rating?: number | null; label?: boolean }) {
  const r = rating ?? value;
  const text = `Rated ${r} out of ${RATING_TOP}, where ${RATING_TOP} is the hardest AIME problem`;
  return (
    <span className="am-diff" title={text} aria-label={text}>
      {Array.from({ length: RATING_TOP }, (_, i) => i + 1).map((n) => (
        <i key={n} className={n <= r ? 'on' : n - 0.5 === r ? 'half' : ''} />
      ))}
      {label && <span className="am-diff-num">{ratingText(r)}</span>}
    </span>
  );
}

const STATUS_LABEL: Record<Status, string> = {
  new: 'New',
  solved: 'Solved',
  missed: 'Missed',
  review: 'In review',
};

/** What the rating is made of, in a sentence. */
export function ratingMakeup(r: Rating): string {
  const of = (n: number) => `${n} contest result${n === 1 ? '' : 's'}`;
  if (r.contest_share >= 1) return `From ${of(r.sittings)}. Your sets will count too once you do some.`;
  if (r.contest_share > 0) {
    return `${Math.round(r.contest_share * 100)}% from ${of(r.sittings)} (${r.contests?.toFixed(1)}), `
      + `${Math.round((1 - r.contest_share) * 100)}% from sets (${r.sets?.toFixed(1)}).`;
  }
  return r.answered
    ? 'From your sets so far. Sit a timed mock or log a contest score: each contest answer counts five times a set answer.'
    : 'Answer a few problems, or sit a timed mock, to set it.';
}

/** The rating out of 12, in the one place each set shows it. */
export function RatingChip({ rating }: { rating: Rating | null | undefined }) {
  if (!rating) return null;
  return (
    <span className="am-rating-chip" title={ratingMakeup(rating)} aria-label={`Your rating: ${rating.value.toFixed(1)} out of 12`}>
      Rating <strong>{rating.value.toFixed(1)}</strong><small>/ 12</small>
    </span>
  );
}

export function StatusPill({ status }: { status: Status }) {
  return <span className={`am-pill am-pill-${status}`}>{STATUS_LABEL[status]}</span>;
}

export function CategoryDot({ category }: { category: CategoryId }) {
  return <i className={`am-dot am-tone-${CATEGORY_TONE[category]}`} aria-hidden="true" />;
}

/** A problem's page; from a topic, Previous and Next stay inside that topic. */
export function problemHref(id: string, topic?: string | null) {
  return `/problems/${id}${topic ? `?topic=${encodeURIComponent(topic)}` : ''}`;
}

export function ProblemRow({ problem, extra, to }: { problem: ProblemSummary; extra?: ReactNode; to?: string }) {
  return (
    <Link to={to ?? `/problems/${problem.id}`} className="am-row">
      <div className="am-row-main">
        <div className="am-row-head">
          <CategoryDot category={problem.category} />
          <strong>{problem.source}</strong>
          <span className="am-muted">{problem.topic_name}</span>
        </div>
        <p className="am-row-preview">{problem.preview}</p>
      </div>
      <div className="am-row-side">
        {extra}
        <Difficulty value={problem.difficulty} rating={problem.rating} label={false} />
        <StatusPill status={problem.status} />
      </div>
    </Link>
  );
}

/** The page's heading, standing on the page as the paper look's headers do. */
export function PageHeader({
  title,
  kicker,
  children,
  actions,
}: {
  title: string;
  kicker?: string;
  children?: ReactNode;
  actions?: ReactNode;
}) {
  return (
    <header className="am-hero">
      <div>
        {kicker && <p className="am-kicker">{kicker}</p>}
        <h1 className="am-title">{title}</h1>
        {children && <div className="am-hero-text">{children}</div>}
      </div>
      {actions && <div className="am-hero-actions">{actions}</div>}
    </header>
  );
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="am-empty">
      <strong>{title}</strong>
      {children && <p>{children}</p>}
    </div>
  );
}

/** A bar from 0 to 1. */
export function Meter({ value, tone = 'sage' }: { value: number; tone?: string }) {
  const width = Math.max(0, Math.min(1, value)) * 100;
  return (
    <span className={`am-meter am-meter-${tone}`} role="progressbar" aria-valuenow={Math.round(width)}
          aria-valuemin={0} aria-valuemax={100}>
      <i style={{ width: `${width}%` }} />
    </span>
  );
}

/**
 * Five choice buttons, or an integer box for an AIME problem. Controlled:
 * `value` is the letter or the digits, and `locked` freezes it once graded.
 */
export function AnswerInput({
  choices,
  value,
  onChange,
  locked = false,
  correct,
  alsoCorrect,
  given,
  onSubmit,
  autoFocus = false,
  values,
}: {
  choices: string[] | null;
  /** What each choice stands for, when it is not its letter: an AIME
   *  problem's five choices (engine.int_choices) stand for their integers. */
  values?: string[];
  value: string;
  onChange: (value: string) => void;
  locked?: boolean;
  correct?: string | number;
  /** Other letters the contest accepted too. */
  alsoCorrect?: string[];
  given?: string;
  onSubmit?: () => void;
  autoFocus?: boolean;
}) {
  const box = useRef<HTMLInputElement>(null);
  useEffect(() => {
    if (autoFocus && !choices) box.current?.focus();
  }, [autoFocus, choices]);

  if (!choices) {
    const right = correct != null && given != null ? String(correct) === given : null;
    return (
      <div className="am-int">
        <input
          ref={box}
          inputMode="numeric"
          pattern="[0-9]*"
          maxLength={3}
          placeholder="000"
          aria-label="Your answer, an integer from 000 to 999"
          className={right == null ? '' : right ? 'is-right' : 'is-wrong'}
          value={value}
          disabled={locked}
          onChange={(event) => onChange(event.target.value.replace(/[^0-9]/g, '').slice(0, 3))}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && onSubmit) onSubmit();
          }}
        />
        {correct != null && right === false && (
          <span className="am-int-key">Answer: {String(correct).padStart(3, '0')}</span>
        )}
      </div>
    );
  }
  return (
    <div className="am-choices" role="radiogroup" aria-label="Answer choices">
      {choices.map((choice, i) => {
        const letter = 'ABCDE'.charAt(i);
        const stands = values?.[i] ?? letter;
        const picked = value === stands;
        let state = '';
        if (correct != null) {
          if (stands === String(correct) || alsoCorrect?.includes(stands)) state = ' is-right';
          else if (stands === given) state = ' is-wrong';
        }
        return (
          <button
            key={letter}
            type="button"
            role="radio"
            aria-checked={picked}
            className={`am-choice${picked ? ' is-picked' : ''}${state}`}
            disabled={locked}
            onClick={() => onChange(picked ? '' : stands)}
          >
            <span className="am-choice-letter">{letter}</span>
            <MathText text={choice} className="am-choice-text" />
          </button>
        );
      })}
    </div>
  );
}

/** Seconds since mount, paused while the tab is hidden. */
/** Whether the reader is here: the tab is showing and its window has focus.
 *  Timers stop while either is false, so time spent in another tab, app or
 *  window does not count against a problem or a contest. */
export function windowActive(): boolean {
  return document.visibilityState === 'visible' && document.hasFocus();
}

export function useWindowActive(): boolean {
  const [active, setActive] = useState(windowActive);
  useEffect(() => {
    const update = () => setActive(windowActive());
    window.addEventListener('focus', update);
    window.addEventListener('blur', update);
    document.addEventListener('visibilitychange', update);
    return () => {
      window.removeEventListener('focus', update);
      window.removeEventListener('blur', update);
      document.removeEventListener('visibilitychange', update);
    };
  }, []);
  return active;
}

export function useStopwatch(running: boolean) {
  const [seconds, setSeconds] = useState(0);
  const active = useWindowActive();
  useEffect(() => {
    if (!running || !active) return undefined;
    const id = window.setInterval(() => {
      if (windowActive()) setSeconds((s) => s + 1);
    }, 1000);
    return () => window.clearInterval(id);
  }, [running, active]);
  return [seconds, setSeconds] as const;
}

export function clock(total: number): string {
  const s = Math.max(0, Math.floor(total));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  const mm = String(m).padStart(h ? 2 : 1, '0');
  return h ? `${h}:${mm}:${String(sec).padStart(2, '0')}` : `${mm}:${String(sec).padStart(2, '0')}`;
}

export function Solution({
  solution,
  insight,
  trap,
  stepwise = false,
}: {
  solution?: string | string[] | null;
  insight?: string | null;
  trap?: string | null;
  /**
   * Open on the first step only, with a button for the next (Settings, "How
   * solutions open"), so each step can be tried before it is read. The main
   * idea waits for the last step, since it gives the whole way in away. Key
   * the component by its problem, or a step count carries over to the next.
   */
  stepwise?: boolean;
}) {
  const steps = !solution ? [] : Array.isArray(solution) ? solution : [solution];
  const [shown, setShown] = useState(stepwise ? 1 : steps.length);
  if (!steps.length) return null;
  const upTo = Math.min(Math.max(shown, 1), steps.length);
  const whole = upTo >= steps.length;
  return (
    <div className="am-solution">
      {insight && whole && (
        <div className="am-callout am-callout-insight">
          <span>Main idea</span>
          <MathText text={insight} as="p" />
        </div>
      )}
      <div className="am-solution-body">
        <h3>Solution</h3>
        {steps.length === 1 ? (
          <MathText text={steps[0] ?? ''} as="p" />
        ) : (
          <ol className={`am-steps-solution${whole ? '' : ' is-partial'}`}>
            {steps.slice(0, upTo).map((step, i) => (
              <li key={i}>
                <span className="am-step-num">Step {i + 1}</span>
                <MathText text={step} as="div" />
              </li>
            ))}
          </ol>
        )}
        {!whole && (
          <div className="am-steps-more">
            <button type="button" className="am-btn am-btn-sm am-btn-primary" onClick={() => setShown(upTo + 1)}>
              Next step ({upTo + 1} of {steps.length})
            </button>
            <button type="button" className="am-btn am-btn-sm am-btn-ghost" onClick={() => setShown(steps.length)}>
              Show the rest
            </button>
          </div>
        )}
      </div>
      {trap && whole && (
        <div className="am-callout am-callout-trap">
          <span>Common mistake</span>
          <MathText text={trap} as="p" />
        </div>
      )}
    </div>
  );
}

/**
 * An official problem's figure. A figure redrawn as SVG is shown as an image
 * (an <img>, so nothing in it can run). Asymptote can't be drawn in the
 * browser, so for one of those the page says so plainly and keeps the source a
 * click away for anyone who reads Asymptote.
 */
export function DiagramNote({ diagram, href }: { diagram: string; href?: string | null }) {
  if (diagram.trimStart().startsWith('<svg')) {
    return (
      <figure className="am-figure">
        <img src={`data:image/svg+xml;charset=utf-8,${encodeURIComponent(diagram)}`} alt="The figure for this problem" />
      </figure>
    );
  }
  return (
    <div className="am-callout am-callout-trap am-diagram">
      <span>Figure</span>
      <p>
        This one has a figure we can't draw yet.{' '}
        {href
          ? <a className="am-link" href={href} target="_blank" rel="noreferrer">See it on the AoPS wiki ↗</a>
          : 'Sketch it from the text.'}
      </p>
      {diagram !== 'image' && (
        <details>
          <summary>Asymptote source</summary>
          <pre>{diagram}</pre>
        </details>
      )}
    </div>
  );
}

/**
 * A topic's or a strategy's problems as wrapping rows of pills: the short
 * label, coloured by status, easiest first. Each pill opens the problem.
 */
export function ProblemPills({ pills, empty = 'No problems yet.', topic }: { pills: Pill[]; empty?: string; topic?: string }) {
  if (!pills.length) return <p className="am-muted am-pills-empty">{empty}</p>;
  return (
    <div className="am-pills">
      {pills.map((p) => (
        <Link key={p.id} to={problemHref(p.id, topic)} className={`am-pill-link is-${p.status}`}
              title={`${p.title} — ${STATUS_LABEL[p.status]}, rated ${ratingText(p.rating ?? p.difficulty)}`}>
          <i className={`am-pill-diff d${p.difficulty}`} aria-hidden="true" />
          {p.short}
        </Link>
      ))}
    </div>
  );
}

/** What the pill colours mean. */
export function PillLegend() {
  return (
    <div className="am-pill-legend" aria-label="Pill colours">
      {(['new', 'solved', 'missed', 'review'] as Status[]).map((s) => (
        <span key={s}><i className={`am-pill-swatch is-${s}`} />{STATUS_LABEL[s]}</span>
      ))}
      <span className="am-muted">Bar = difficulty</span>
    </div>
  );
}


const fmtPts = (v: number) => (Number.isInteger(v) ? String(v) : v.toFixed(1));

/**
 * A score read against the real results of the paper it was sat on
 * (backend/amc/results.py): that year's AIME floor and the margin over it,
 * about where it would have placed, any award, and the same result on the
 * latest A and B papers. Nothing for a mock set, which has no published results.
 */
export function StandingNote({ standing }: { standing?: Standing | null }) {
  if (!standing) return null;
  const { floor, vs_floor: vs, top, award, adjusted, score, scored_as: asThen } = standing;
  const parts: ReactNode[] = [];
  if (floor != null && vs != null) {
    parts.push(
      <span key="floor">
        That year's AIME floor {fmtPts(floor)}:{' '}
        <b className={`am-vs ${vs >= 0 ? 'is-up' : 'is-down'}`} style={{ marginLeft: 0 }}>{vs >= 0 ? '+' : ''}{fmtPts(vs)}</b>
      </span>,
    );
  }
  if (top != null) parts.push(<span key="top">about top {top}% of the real field</span>);
  if (award) parts.push(<b key="award">{award}</b>);
  if (adjusted !== score) parts.push(<span key="adj">{fmtPts(adjusted)} on the latest A and B papers</span>);
  if (asThen !== score) parts.push(<span key="then">{fmtPts(asThen)} under that year's scoring (2.5 a blank)</span>);
  if (!parts.length) return null;
  return (
    <p className="am-standing">
      {parts.map((part, i) => <span key={i}>{i > 0 && ' · '}{part}</span>)}
    </p>
  );
}

/** How a paper went for real: its mean, AIME floor and honor rolls, as published. */
export function PaperResultsCard({ results, aime }: { results?: PaperResults | null; aime: boolean }) {
  if (!results) return null;
  const rows: [string, string][] = [];
  const add = (label: string, v: number | undefined | null, suffix = '') => {
    if (v != null) rows.push([label, `${fmtPts(v)}${suffix}`]);
  };
  add('Average', results.mean);
  add('Median', results.median);
  if (!aime) {
    add('AIME floor', results.floor, results.floor_pct != null ? ` (top ${fmtPts(results.floor_pct)}%)` : '');
    add('Top 25%', results.top25);
    add('Top 10%', results.top10);
    add('Honor Roll (top 5%)', results.hr);
    add('Top 2.5%', results.top2_5);
    add('Distinguished (top 1%)', results.dhr);
  } else {
    add('Top 5%', results.top5);
    add('Top 2.5%', results.top2_5);
    add('Top 1%', results.top1);
    const index = (v: PaperResults['usamo']) =>
      v == null ? null : typeof v === 'number' ? fmtPts(v) : Object.entries(v).map(([k, n]) => `${fmtPts(n)} (${k})`).join(', ');
    const mo = index(results.usamo);
    const jmo = index(results.usajmo);
    if (mo) rows.push(['USAMO index', mo]);
    if (jmo) rows.push(['USAJMO index', jmo]);
  }
  if (results.students != null) rows.push(['Students', results.students.toLocaleString()]);
  if (!rows.length) return null;
  return (
    <section className="am-card">
      <div className="am-card-head"><h2>How it went for real</h2></div>
      <dl className="am-mini-stats am-paper-results">
        {rows.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
      </dl>
      {results.blank_points === 2.5 && (
        <p className="am-muted" style={{ margin: '10px 0 0', fontSize: 12 }}>
          Scored then at 2.5 a blank (1.5 since 2007); a sitting here is read under that year's rules.
        </p>
      )}
    </section>
  );
}
