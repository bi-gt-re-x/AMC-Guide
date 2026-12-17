/**
 * The dashboard: where signing in lands. Today's plan, a projected score
 * against the goal, how each category is going, the weakest topics, and how
 * this week compares with last. The next problem is the header's button.
 */
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ErrorState, Loading, useNotice } from '@/components';
import { CategoryDot, Empty, Meter, PageHeader, ratingMakeup } from '@/components/Amc/bits';
import { RecentPerformanceCard } from '@/components/Amc/Performance';
import { useApi, useDocumentTitle } from '@/hooks';
import { useNametag } from '@/hooks/useNametag';
import { useSecretScripts } from '@/hooks/useSecretScripts';
import {
  amc,
  announceAmcChanged,
  CATEGORY_TONE,
  pct,
  shortDate,
  type Consistency,
  type Dashboard as DashboardData,
  type Level,
  type PlanDay,
  type PlanWeek,
  type TodayItem,
} from '@/services/amc';
import { activePracticeSet, isActiveSetLink } from './practiceSetStore';
import { useReviewSetSize } from './reviewSet';
import '@/styles/amc.css';

const LEVELS: Level[] = ['AMC 10', 'AMC 12', 'AIME'];
const MAX: Record<Level, number> = { 'AMC 10': 150, 'AMC 12': 150, AIME: 15 };

function greeting(): string {
  const h = new Date().getHours();
  if (h < 12) return 'Good morning';
  if (h < 18) return 'Good afternoon';
  return 'Good evening';
}

export function Check({ on, onToggle, label }: { on: boolean; onToggle: () => void; label: string }) {
  return (
    <button type="button" className={`am-check${on ? ' is-on' : ''}`} aria-pressed={on} aria-label={label}
            onClick={onToggle}>
      {on && (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={3} strokeLinecap="round"
             strokeLinejoin="round">
          <path d="m5 12 5 5L20 7" />
        </svg>
      )}
    </button>
  );
}

/** Whether today is a rest day in this week of the plan. */
export function isRestDay(week: PlanWeek | null | undefined): boolean {
  return Boolean(week?.days?.find((d) => d.today)?.rest);
}

/**
 * Under today's list: how far through it you are, then, once every item is
 * ticked, "Mark the day complete" (asked to confirm), and once it is, the day
 * marked complete with a way to reopen it. Unticking any item reopens it too
 * (POST /api/amc/plan/check). Completed days are what the plan's consistency
 * is read from (backend/amc/consistency.py).
 */
function DayDone({ items, day, onDay }: { items: TodayItem[]; day: PlanDay; onDay: (done: boolean) => Promise<void> }) {
  const { confirm } = useNotice();
  const [busy, setBusy] = useState(false);
  const ticked = items.filter((i) => i.done).length;
  async function run(done: boolean) {
    if (done) {
      const yes = await confirm({
        title: 'Mark today complete?',
        body: `All ${items.length} items are ticked. If you untick one later, the day reopens.`,
        confirmLabel: 'Mark complete',
        cancelLabel: 'Not yet',
      });
      if (!yes) return;
    }
    setBusy(true);
    try {
      await onDay(done);
    } finally {
      setBusy(false);
    }
  }
  if (day.complete) {
    return (
      <div className="am-day-done is-complete" role="status">
        <span><strong>Day complete.</strong> Nice work. Tomorrow's list is on the plan.</span>
        <button type="button" className="am-btn am-btn-ghost am-btn-sm" disabled={busy} onClick={() => void run(false)}>
          Reopen the day
        </button>
      </div>
    );
  }
  if (day.ready) {
    return (
      <div className="am-day-done is-ready">
        <span>Everything on today's list is ticked.</span>
        <button type="button" className="am-btn am-btn-primary am-btn-sm" disabled={busy} onClick={() => void run(true)}>
          Mark the day complete
        </button>
      </div>
    );
  }
  return (
    <p className="am-day-done am-muted">
      {ticked} of {items.length} ticked. Tick each one as you finish it, then mark the day complete.
    </p>
  );
}

/** The last two weeks of the plan kept, a square a day, and what that changes. */
export function ConsistencyStrip({ c }: { c: Consistency }) {
  const label = { complete: 'completed', partial: 'some done', missed: 'missed', rest: 'break day', extra: 'extra day' };
  return (
    <div className="am-kept">
      {c.days.length > 0 && (
        <ol className="am-kept-days" aria-label={`The last ${c.days.length} days`}>
          {c.days.map((d) => (
            <li key={d.date} className={`is-${d.status}`}
                title={`${shortDate(d.date)}: ${label[d.status]}${d.minutes ? `, ${d.minutes} min` : ''}`}>
              <span className="am-sr">{shortDate(d.date)}: {label[d.status]}</span>
            </li>
          ))}
        </ol>
      )}
      <p className={`am-kept-text is-${c.status}`}>{c.text}</p>
    </div>
  );
}

export function TodayList({ items, onToggle, rest = false, day, onDay }: {
  items: TodayItem[]; onToggle: (item: TodayItem) => void; rest?: boolean;
  /** Today's completion, and how to mark or reopen it; without them, the list alone. */
  day?: PlanDay; onDay?: (done: boolean) => Promise<void>;
}) {
  if (!items.length) {
    return rest
      ? <Empty title="Break day">Nothing on the plan today.</Empty>
      : <Empty title="Done for today">Nothing else on the plan today.</Empty>;
  }
  // The practice set left part way, marked where today's list has it.
  const active = activePracticeSet();
  return (
    <>
    <ul className={`am-today${day?.complete ? ' is-complete' : ''}`}>
      {items.map((item) => (
        <li key={item.key} className={`${item.done ? 'is-done' : ''}${!item.done && isActiveSetLink(item.to, active) ? ' is-active' : ''}`}>
          <Check on={item.done} onToggle={() => onToggle(item)} label={`Mark "${item.label}" ${item.done ? 'not done' : 'done'}`} />
          <div className="am-today-text">
            <Link className="am-today-label" to={item.to}>{item.label}</Link>
            {item.detail && <span className="am-today-detail">{item.detail}</span>}
          </div>
          <span className="am-today-side">
            {item.goal != null && item.goal > 0 && <span className="am-today-progress">{item.progress}/{item.goal}</span>}
            {item.minutes != null && !item.done && <span className="am-today-time">{item.minutes} min</span>}
          </span>
        </li>
      ))}
    </ul>
    {day && onDay && <DayDone items={items} day={day} onDay={onDay} />}
    </>
  );
}

function Projection({ data }: { data: DashboardData }) {
  const [level, setLevel] = useState<Level>(data.target);
  const score = data.projected[level];
  const max = MAX[level];
  const goal = level === data.target ? data.goal : null;
  return (
    <section className="am-card am-proj">
      <div className="am-card-head">
        <h2>Projected score</h2>
        <div className="am-seg" role="group" aria-label="Contest">
          {LEVELS.map((l) => (
            <button key={l} type="button" className={l === level ? 'is-on' : ''} onClick={() => setLevel(l)}>
              {l.replace('AMC ', '')}
            </button>
          ))}
        </div>
      </div>
      <div className="am-proj-score">
        <strong>{score ?? '—'}</strong>
        <span>/ {max} on the {level}</span>
      </div>
      <div className="am-proj-track" aria-hidden="true">
        <i style={{ width: `${((score ?? 0) / max) * 100}%` }} />
        {goal != null && <b style={{ left: `${(goal / max) * 100}%` }} title={`Goal ${goal}`} />}
      </div>
      <div className="am-proj-legend">
        <span>0</span>
        {goal != null && <span>Goal {goal}</span>}
        <span>{max}</span>
      </div>
      <p className="am-muted" style={{ margin: 0, fontSize: 13, lineHeight: 1.5 }}>
        {score == null
          ? <>Sit a <Link className="am-link" to="/mock-contests">timed mock</Link> or log a {level} score to see this. Practice alone is not a score.</>
          : 'From your recent timed mocks and logged scores (95%, newest counting most, adjusted for each paper’s difficulty), and your practice (5%).'}
      </p>
    </section>
  );
}

export default function Dashboard() {
  useDocumentTitle('Dashboard');
  const tag = useNametag();
  const { data, error, loading, reload, mutate } = useApi(() => amc.dashboard(), []);
  const setSize = useReviewSetSize();
  // The hidden chain's first door: the title, clicked ten times in a row
  // (frontend/secret/door-egg.js). Loaded once the page and its title are on screen.
  useSecretScripts(data ? ['egg.css', 'door-egg.js'] : []);

  if (loading && !data) return <Loading label="Loading your dashboard" />;
  if (error || !data) return <ErrorState message={error ?? 'Could not load the dashboard.'} onRetry={reload} />;

  const { stats, plan } = data;

  /** Today's list, completion and consistency, from a plan reply. */
  const take = (reply: Awaited<ReturnType<typeof amc.check>>) => {
    if (reply.success && reply.today && reply.day && reply.consistency) {
      const { today, day, consistency } = reply;
      mutate((d) => (d.plan ? { ...d, plan: { ...d.plan, today, day, consistency } } : d));
      announceAmcChanged();
    }
  };
  const toggle = async (item: TodayItem) => take(await amc.check(item.key, !item.done));
  const markDay = async (done: boolean) => take(await amc.markDay(done));

  return (
    <div className="amc-page" data-egg="door">
      <PageHeader
        kicker={`${greeting()}, ${tag.name || 'there'}`}
        title={plan ? `${plan.days_left} days to the ${plan.target}` : 'Train for the AMC. Qualify for the AIME.'}
        actions={
          <>
            {stats.due > 0 && (
              <Link className="am-btn" to="/review?start=1">Start a review set</Link>
            )}
            {data.next_problem && (
              <Link className="am-btn am-btn-primary" to={`/problems/${data.next_problem.id}`}>
                Next problem
              </Link>
            )}
          </>
        }
      >
        {plan ? (
          <p>
            Week {plan.week?.number ?? 1} · {plan.week?.phase ?? 'Plan'} · exam on {shortDate(plan.exam_date)}, goal{' '}
            {plan.goal_score}.
          </p>
        ) : (
          <p>Pick a problem to start, or make a study plan.</p>
        )}
      </PageHeader>

      {/* For an account that skipped the placement check at sign-up: one line,
          gone once it is taken, declined, or there is enough history anyway. */}
      {data.placement?.offer && (
        <section className="am-card am-place-offer" aria-label="Placement check">
          <div>
            <strong>Find your level</strong>
            <span className="am-muted">
              {data.placement.size} short problems, no timer. Your plan and practice sets then start from your answers.
            </span>
          </div>
          <Link className="am-btn am-btn-primary am-btn-sm" to="/placement">Start</Link>
        </section>
      )}

      <dl className="am-stats">
        {/* The rating out of 12: contest results and sets (backend/amc/smart.py current_rating). */}
        <div className="am-stat am-stat-rating" title={ratingMakeup(data.rating)}>
          <dt>Your rating</dt>
          <dd className="am-stat-value">{data.rating.value.toFixed(1)}<small> / 12</small></dd>
          <dd className="am-stat-hint">
            {data.rating.contest_share > 0 && data.rating.contest_share < 1
              ? `${Math.round(data.rating.contest_share * 100)}% contests, ${100 - Math.round(data.rating.contest_share * 100)}% sets`
              : data.rating.contest_share >= 1 ? 'from contests' : 'from sets so far'}
          </dd>
          <dd className="am-stat-hint">
            <Link className="am-link" to="/rating">What does my rating correspond to scorewise?</Link>
          </dd>
        </div>
        <div className="am-stat">
          <dt>Solved</dt>
          <dd className="am-stat-value">{stats.solved}</dd>
          <dd className="am-stat-hint">of {stats.total} problems</dd>
        </div>
        <div className="am-stat">
          <dt>First-try accuracy</dt>
          <dd className="am-stat-value">{pct(stats.accuracy)}</dd>
          <dd className="am-stat-hint">{stats.attempted} attempted</dd>
        </div>
        <div className="am-stat">
          <dt>Streak</dt>
          <dd className="am-stat-value">{stats.streak}</dd>
          <dd className="am-stat-hint">{stats.streak === 1 ? 'day' : 'days'} in a row</dd>
        </div>
        <div className="am-stat">
          <dt>Today's review set</dt>
          <dd className="am-stat-value">{Math.min(setSize, stats.due)}</dd>
          <dd className="am-stat-hint">{stats.due > setSize ? 'One set a day is enough' : `${stats.in_review} in Review`}</dd>
        </div>
        <div className="am-stat">
          <dt>Mock contests</dt>
          <dd className="am-stat-value">{stats.mocks}</dd>
          <dd className="am-stat-hint">{stats.minutes} min practiced</dd>
        </div>
      </dl>

      <div className="am-grid am-grid-main">
        <div className="am-stack">
          <section className="am-card">
            <div className="am-card-head">
              <h2>Today</h2>
              <Link to="/study-plan">{plan ? 'Full plan' : 'Make a plan'}</Link>
            </div>
            {plan ? (
              <>
                <TodayList items={plan.today} onToggle={(item) => void toggle(item)} rest={isRestDay(plan.week)}
                           day={plan.day} onDay={markDay} />
                {plan.consistency && <ConsistencyStrip c={plan.consistency} />}
              </>
            ) : (
              <Empty title="No study plan yet">
                Pick your contest and date to get a weekly plan.
                <br />
                <Link className="am-btn am-btn-primary" to="/study-plan" style={{ marginTop: 12 }}>
                  Make a plan
                </Link>
              </Empty>
            )}
          </section>

          <RecentPerformanceCard data={data.performance} />
        </div>

        <div className="am-stack">
          <Projection data={data} />

          <section className="am-card">
            <div className="am-card-head">
              <h2>By category</h2>
              <Link to="/topics">Topics</Link>
            </div>
            <div className="am-bars">
              {data.categories.map((c) => (
                <div key={c.id} className="am-bar-row" style={{ ['--tone' as string]: `var(--am-${CATEGORY_TONE[c.id]})` }}>
                  <Link className="am-bar-label" to={`/problems?category=${c.id}`}>
                    <CategoryDot category={c.id} /> {c.name}
                  </Link>
                  <span className="am-muted" style={{ fontSize: 12 }}>
                    {c.solved}/{c.problems} · {pct(c.accuracy)}
                  </span>
                  <Meter value={c.problems ? c.solved / c.problems : 0} />
                </div>
              ))}
            </div>
          </section>

          <section className="am-card">
            <div className="am-card-head">
              <h2>Weakest topics</h2>
              <Link to="/review">Review</Link>
            </div>
            {data.weakest.length ? (
              <ul className="am-list am-topic-list">
                {data.weakest.map((t) => (
                  <li key={t.id}>
                    <Link to={`/problems?topic=${t.id}`} className="am-link" style={{ fontWeight: 500, color: 'var(--am-ink)' }}>
                      <CategoryDot category={t.category} /> {t.name}
                    </Link>
                    <span className="am-muted">
                      {t.attempted ? `${t.first_right}/${t.attempted} · ${pct(t.accuracy)}` : 'Not tried'}
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="am-muted" style={{ margin: 0, fontSize: 13 }}>No misses yet in any topic.</p>
            )}
          </section>

        </div>
      </div>
    </div>
  );
}
