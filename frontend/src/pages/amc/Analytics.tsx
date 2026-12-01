/**
 * Analytics, under Prep: one page, read top to bottom.
 *
 *   Mock contest scores  every timed mock and logged score over time, against
 *                        the goal and the AIME cutoff.
 *   Performance          week by week: how often you solve, in which
 *                        categories, how accurately, how hard the problems
 *                        were, and your best test score that week.
 *   Why you miss         the reasons given after each miss (careless, method,
 *                        misread, time, guess), most common first, where on
 *                        the paper, and the training each calls for
 *                        (backend/amc/misses.py).
 *   Your sets            every practice, review and weak-topics set as it went
 *                        (backend/amc/setreport.py), and accuracy by kind of
 *                        set: which training is landing. Each opens its report.
 *   By difficulty        first-try accuracy at each point of the 1-12 rating,
 *                        the ratings the goal needs against what is reliable
 *                        now, and the five difficulty levels with where each
 *                        sits on the paper, accuracy, time against contest
 *                        pace and a link to practise it; beside the topics
 *                        costing you the most, in mocks and then in practice.
 *   Where the points are topics by the points studying them would add, each
 *                        with the set to start, and the kinds of weakness
 *                        found, each with the set that trains it
 *                        (backend/amc/planning.py).
 *   AI coach             the model (Grok when XAI_API_KEY is set) reads all of
 *                        it and says what to do this week.
 *
 * The numbers come from backend/amc/insights.py on each visit; the coach from
 * /api/amc/insights (backend/api/amc_ai.py), loaded on its own so a slow model
 * status never holds up the charts.
 */
import { Link } from 'react-router-dom';
import { ErrorState, Loading } from '@/components';
import { DifficultyChart, PerformanceChart, ScoreChart } from '@/components/Amc/AnalyticsCharts';
import { Coach } from '@/components/Amc/Insights';
import { PrioritiesCard, Takeaways, WeaknessLines } from '@/components/Amc/Study';
import { CategoryDot, Empty, Meter, PageHeader, clock, ratingText } from '@/components/Amc/bits';
import { useApi, useDocumentTitle } from '@/hooks';
import {
  amc, pct, shortDate, type Analytics as AnalyticsData, type CategoryId, type DifficultyLevel, type MissProfile,
  type SetBrief,
} from '@/services/amc';
import '@/styles/amc.css';

function tone(accuracy: number | null): 'good' | 'warn' | 'bad' {
  if (accuracy == null || accuracy < 0.5) return 'bad';
  return accuracy >= 0.75 ? 'good' : 'warn';
}

/** How many topics each list in the Weaknesses card shows. */
const WEAK_ROWS = 5;

function Weaknesses({ data }: { data: AnalyticsData }) {
  const p = data.performance;
  const r = p.recovery;
  const lost = data.mock_mistakes;
  const inMocks = new Set((lost?.topics ?? []).slice(0, WEAK_ROWS).map((t) => t.id));
  // The API sends tried topics weakest first; a topic with no misses is not a
  // weakness, and one already listed under the mocks is not said twice.
  const weak = p.topics.filter((t) => t.accuracy != null && t.accuracy < 1 && !inMocks.has(t.id)).slice(0, WEAK_ROWS);
  return (
    <section className="am-card am-an-weak">
      <div className="am-card-head"><h2>Weaknesses</h2><Link to="/review">Review</Link></div>
      <MockLosses lost={lost} />
      <h3 className="am-an-weak-sub">{inMocks.size ? 'Also weak in practice' : 'In practice'}</h3>
      {weak.length ? (
        <ol className="am-an-weak-list">
          {weak.map((t, i) => {
            const right = Math.round((t.accuracy ?? 0) * t.attempted);
            return (
              <li key={t.id}>
                <span className="am-an-weak-rank">{i + 1}</span>
                <div className="am-an-weak-main">
                  <div className="am-an-weak-head">
                    <Link className="am-link am-an-weak-name" to={`/topics/${t.id}`}>
                      <CategoryDot category={t.category as CategoryId} /> {t.name}
                    </Link>
                    <span className="am-muted">{right}/{t.attempted} · {pct(t.accuracy)}</span>
                  </div>
                  <Meter value={t.accuracy ?? 0} tone={tone(t.accuracy)} />
                </div>
                <Link className="am-link am-an-weak-go" to={`/practice/${t.id}`}>Practice set</Link>
              </li>
            );
          })}
        </ol>
      ) : (
        <p className="am-muted am-an-weak-note">
          {inMocks.size ? 'No other topic is short of first-try right in practice.' : 'Every topic you have tried, you got right first time.'}
        </p>
      )}
      <div className="am-an-weak-misses">
        <dl className="am-mini-stats">
          <div><dt>Missed first try</dt><dd>{r.missed_first}</dd></div>
          <div><dt>Fixed since</dt><dd>{r.recovered}</dd></div>
          <div><dt>Still open</dt><dd>{r.open}</dd></div>
        </dl>
        {r.open > 0 && (
          <Link className="am-btn am-btn-sm" to="/review">Clear the {r.open} open in Review</Link>
        )}
      </div>
    </section>
  );
}

/** The numbers on the paper whose usual rating falls in each difficulty level,
 *  from the contest's position bands (backend/amc/catalog.py). */
function paperSpans(levels: DifficultyLevel[], bands: { last: number; rating: number }[]) {
  const out = new Map<number, [number, number]>();
  let first = 1;
  for (const b of bands) {
    const level = levels.find((l) => b.rating <= l.top) ?? levels[levels.length - 1];
    if (level && b.last >= first) {
      const had = out.get(level.level);
      out.set(level.level, had ? [had[0], b.last] : [first, b.last]);
    }
    first = b.last + 1;
  }
  return out;
}

const ratingList = (from: number, to: number) => Array.from({ length: to - from + 1 }, (_, i) => from + i).join(',');

/**
 * Under the difficulty chart: what the goal needs on the rating scale against
 * what is reliable now, then the five difficulty levels, each with where it
 * sits on the paper, how it goes, how long it takes against contest pace, and
 * a link to practise it.
 */
function DifficultyDetail({ data }: { data: AnalyticsData }) {
  const prep = data.prepare;
  const ceiling = data.performance.ceiling;
  const levels = data.difficulty?.levels ?? [];
  const guide = data.contests?.[data.target];
  const pace = guide ? (guide.minutes * 60) / guide.count : null;
  const level = encodeURIComponent(data.target);
  const aim = prep?.need_rating ?? null;
  const from = (ceiling ?? 0) + 1;
  const to = aim == null ? null : Math.min(12, Math.ceil(aim));
  const gap = to != null && to >= from;
  const spans = paperSpans(levels, guide?.bands ?? []);

  const rows = levels.map((l) => {
    const rated = data.performance.ratings.filter((r) => l.ratings.includes(r.rating));
    const tried = rated.reduce((s, r) => s + r.attempted, 0);
    const right = rated.reduce((s, r) => s + r.first_right, 0);
    const timed = rated.filter((r) => r.avg_seconds != null && r.attempted);
    const seconds = timed.length
      ? timed.reduce((s, r) => s + (r.avg_seconds ?? 0) * r.attempted, 0) / timed.reduce((s, r) => s + r.attempted, 0)
      : null;
    const zone = gap && l.ratings.some((x) => x >= from && x <= (to ?? 0));
    return { l, tried, right, accuracy: tried ? right / tried : null, seconds, zone, span: spans.get(l.level) };
  });

  return (
    <div className="am-an-diff-detail">
      {prep && aim != null && (
        <div className="am-an-reach">
          <dl className="am-an-reach-stats">
            <div><dt>{prep.goal} needs</dt><dd>{prep.right_needed} right</dd></div>
            <div><dt>Up to rating</dt><dd>{aim}</dd></div>
            <div><dt>Reliable to</dt><dd className={gap ? 'is-short' : 'is-there'}>{ceiling ?? '—'}</dd></div>
          </dl>
          <p className="am-an-reach-text">
            {gap
              ? <>The goal’s points run to rating {aim}, and you are reliable to {ceiling ?? 'none yet'}. Ratings {from === to ? from : `${from}–${to}`} are where to practise.</>
              : <>You are reliable past what {prep.goal} needs. Keep those ratings sure under the clock.</>}
          </p>
          {gap && (
            <Link className="am-btn am-btn-primary am-btn-sm" to={`/problems?level=${level}&rating=${ratingList(from, to ?? from)}`}>
              Practise rated {from === to ? from : `${from}–${to}`}
            </Link>
          )}
        </div>
      )}
      {rows.length > 0 && (
        <table className="am-table am-an-bands">
          <thead>
            <tr>
              <th>Level</th>
              <th>On the {data.target}</th>
              <th className="num">Tried</th>
              <th>First try</th>
              <th className="num" title={pace ? `Contest pace is ${clock(pace)} a problem` : undefined}>Time each</th>
              <th aria-label="Practise" />
            </tr>
          </thead>
          <tbody>
            {rows.map(({ l, tried, right, accuracy, seconds, zone, span }) => (
              <tr key={l.level} className={zone ? 'is-zone' : ''}>
                <td>
                  <strong>{l.name}</strong>
                  <span className="am-muted am-an-band-sub">rated {l.ratings[0]}–{l.ratings[l.ratings.length - 1]}</span>
                </td>
                <td className="am-muted">{span ? (span[0] === span[1] ? `#${span[0]}` : `#${span[0]}–${span[1]}`) : '—'}</td>
                <td className="num">{tried || '—'}</td>
                <td>
                  {accuracy == null ? <span className="am-muted">not tried</span> : (
                    <div className="am-an-band-acc">
                      <Meter value={accuracy} tone={tone(accuracy)} />
                      <span>{right}/{tried}</span>
                    </div>
                  )}
                </td>
                <td className={`num${seconds != null && pace != null && seconds > pace ? ' is-slow' : ''}`}>
                  {seconds == null ? '—' : clock(seconds)}
                </td>
                <td className="num">
                  <Link className="am-link" to={`/problems?level=${level}&rating=${l.ratings.join(',')}`}>Practise</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {pace != null && rows.length > 0 && (
        <p className="am-muted am-card-note">
          First try right of tried. Time each is red past contest pace, {clock(pace)} a problem.
          {gap ? ' Highlighted: the levels where your goal’s points are.' : ''}
        </p>
      )}
    </div>
  );
}

/**
 * Points lost in recent timed sittings, by topic: a wrong answer costs 6 on
 * the AMC and a blank 4.5, against a right one. These come first, and the
 * study plan targets them first (backend/amc/planning.py MOCK_RECOVERY).
 */
function MockLosses({ lost }: { lost?: AnalyticsData['mock_mistakes'] }) {
  if (!lost?.sittings) {
    return (
      <p className="am-muted am-an-weak-note">
        Sit a <Link className="am-link" to="/mock-contests">timed mock</Link> to see which topics cost you points under
        exam conditions. Your study plan targets them first.
      </p>
    );
  }
  const top = lost.topics.slice(0, WEAK_ROWS);
  const most = top[0]?.lost ?? 1;
  return (
    <>
      <h3 className="am-an-weak-sub">
        Lost in mocks <span className="am-muted">−{lost.lost} pts over your last {lost.sittings} sitting{lost.sittings === 1 ? '' : 's'}</span>
      </h3>
      {top.length ? (
        <ol className="am-an-weak-list am-an-mock-list">
          {top.map((t, i) => (
            <li key={t.id}>
              <span className="am-an-weak-rank">{i + 1}</span>
              <div className="am-an-weak-main">
                <div className="am-an-weak-head">
                  <Link className="am-link am-an-weak-name" to={`/topics/${t.id}`}>
                    <CategoryDot category={t.category} /> {t.name}
                  </Link>
                  <span className="am-an-lost">−{t.lost} pts</span>
                </div>
                <Meter value={t.lost / most} tone="bad" />
                <span className="am-muted am-an-lost-detail">
                  {t.wrong} wrong{t.blank ? `, ${t.blank} blank` : ''} of {t.asked} asked
                </span>
              </div>
              <Link className="am-link am-an-weak-go" to={`/practice/${t.id}?mode=timed`}>Timed set</Link>
            </li>
          ))}
        </ol>
      ) : (
        <p className="am-muted am-an-weak-note">No points lost in your recent sittings.</p>
      )}
    </>
  );
}

/**
 * Why you miss: the reasons picked after each wrong answer, over the last
 * three months. The most common one leads, with where on the paper it
 * happens; each reason has the training it calls for, in its worst topic.
 */
function WhyYouMiss({ misses }: { misses?: MissProfile }) {
  if (!misses) return null;
  const most = misses.reasons[0]?.count ?? 1;
  return (
    <section className="am-card am-why">
      <div className="am-card-head">
        <h2>Why you miss</h2>
        <span className="am-muted" style={{ fontSize: 12 }}>
          {misses.total ? `${misses.total} tagged in the last ${misses.window_days} days` : 'from the reasons you give'}
        </span>
      </div>
      {misses.total ? (
        <>
          <p className="am-why-headline">
            {misses.headline ?? 'Tag a few more misses and the pattern shows here.'}
          </p>
          <ol className="am-why-list">
            {misses.reasons.map((r) => (
              <li key={r.id}>
                <div className="am-why-row">
                  <span className="am-why-name">{r.label}</span>
                  <span className="am-muted">
                    {r.count} · {pct(r.share)}{r.band ? ` · mostly ${r.band}` : ''}{r.topic ? ` · most in ${r.topic.name}` : ''}
                  </span>
                </div>
                <Meter value={r.count / most} tone={r.id === misses.top ? 'bad' : 'warn'} />
                {r.action && <Link className="am-link am-why-go" to={r.action.to}>{r.action.label}</Link>}
              </li>
            ))}
          </ol>
        </>
      ) : (
        <Empty title="No reasons yet">
          After a wrong answer, pick why you missed it: a careless slip, a method you didn't know, a misreading,
          running out of time, or a guess. Each one sends you to different practice, and after a few the pattern
          shows here.
        </Empty>
      )}
      {misses.untagged > 0 && (
        <p className="am-muted am-why-untagged">
          {misses.untagged} miss{misses.untagged === 1 ? '' : 'es'} from the last 30 days {misses.untagged === 1 ? 'has' : 'have'} no
          reason yet. Open one from <Link className="am-link" to="/review">Review</Link> or a mock report to say why.
        </p>
      )}
    </section>
  );
}

/** Where a stored set's report is. */
function reportHref(s: SetBrief): string {
  return s.kind === 'practice'
    ? `/practice/${s.topic}?mode=${s.mode}&done=1&run=${s.id}`
    : `/review?done=1&run=${s.id}`;
}

function SetsSection() {
  const { data, error, loading, reload } = useApi(() => amc.sets(8), []);
  if (loading && !data) return <section className="am-card"><Loading label="Reading your sets" /></section>;
  if (error || !data) return <ErrorState message={error ?? 'Could not load your sets.'} onRetry={reload} />;
  return (
    <section className="am-card">
      <div className="am-card-head">
        <h2>Your sets</h2>
        <span className="am-muted" style={{ fontSize: 12 }}>right of answered, by kind of set</span>
      </div>
      {data.sets.length ? (
        <div className="am-grid am-an-split">
          <ul className="am-list" aria-label="Accuracy by kind of set">
            {data.by_mode.map((m) => (
              <li key={m.id} style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) 120px auto', alignItems: 'center' }}>
                <span>{m.title} <span className="am-muted">· {m.sets} set{m.sets === 1 ? '' : 's'}</span></span>
                <Meter value={m.accuracy ?? 0} tone={tone(m.accuracy)} />
                <span className="am-muted" style={{ fontVariantNumeric: 'tabular-nums' }}>
                  {m.right}/{m.answered} · {m.accuracy == null ? '—' : pct(m.accuracy)}
                </span>
              </li>
            ))}
          </ul>
          <ul className="am-list" aria-label="Recent sets">
            {data.sets.map((s) => (
              <li key={s.id}>
                <Link className="am-link" to={reportHref(s)}>
                  {s.title}{s.topic_name ? ` · ${s.topic_name}` : ''}
                </Link>
                <span className="am-muted" style={{ fontVariantNumeric: 'tabular-nums' }}>
                  {shortDate(s.started_at)} · {s.right} of {s.total} right
                  {s.wrong + s.revealed ? `, ${s.wrong + s.revealed} missed` : ''}
                  {s.skipped ? `, ${s.skipped} skipped` : ''}
                  {s.finished ? '' : ' · in progress'}
                </span>
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <Empty title="No sets yet">
          Start one from a <Link className="am-link" to="/topics">topic</Link>, your{' '}
          <Link className="am-link" to="/study-plan">study plan</Link> or <Link className="am-link" to="/review">Review</Link>.
        </Empty>
      )}
    </section>
  );
}

function CoachSection() {
  const { data, error, loading, reload } = useApi(() => amc.insights(), []);
  if (loading && !data) return <section className="am-card"><Loading label="Waking the coach" /></section>;
  if (error || !data) return <ErrorState message={error ?? 'Could not load the coach.'} onRetry={reload} />;
  return (
    <Coach initial={data.diagnosis} available={data.ai.available} setup={data.ai.setup} />
  );
}

export default function Analytics() {
  useDocumentTitle('Analytics');
  const { data, error, loading, reload } = useApi(() => amc.analytics(), []);

  return (
    <div className="amc-page">
      <PageHeader title="Analytics">
        <p>Your test scores, how you practice, where it goes wrong, and what to do next.</p>
      </PageHeader>
      {loading && !data ? (
        <Loading label="Reading your answers" />
      ) : error || !data ? (
        <ErrorState message={error ?? 'Could not load analytics.'} onRetry={reload} />
      ) : (
        <div className="am-stack">
          <Takeaways items={data.takeaways} />
          <section className="am-card">
            <div className="am-card-head">
              <h2>Mock contest scores</h2>
              <Link to="/mock-contests">Take a mock</Link>
            </div>
            {data.performance.mocks.length ? (
              <ScoreChart points={data.performance.mocks} target={data.target} goal={data.goal} />
            ) : (
              <Empty title="No scores yet">
                Take a <Link className="am-link" to="/mock-contests">timed mock</Link> or log a past contest score to start the chart.
              </Empty>
            )}
          </section>

          <section className="am-card">
            <div className="am-card-head">
              <h2>Performance</h2>
              <span className="am-muted" style={{ fontSize: 12 }}>last {data.performance.weeks.length} weeks</span>
            </div>
            {data.performance.attempted ? (
              <PerformanceChart weeks={data.performance.weeks} categories={data.performance.categories} />
            ) : (
              <Empty title="No answers yet">
                Solve a few <Link className="am-link" to="/problems">problems</Link> to see how you practice.
              </Empty>
            )}
          </section>

          <WhyYouMiss misses={data.misses} />

          <SetsSection />

          <div className="am-grid am-an-split">
            <section className="am-card">
              <div className="am-card-head">
                <h2>By difficulty</h2>
                <span className="am-muted" style={{ fontSize: 12 }}>
                  {data.performance.ceiling != null ? `reliable up to ${ratingText(data.performance.ceiling)}` : 'first-try accuracy'}
                </span>
              </div>
              {data.performance.attempted ? (
                <>
                  <DifficultyChart rows={data.performance.ratings} ceiling={data.performance.ceiling}
                                   aim={data.prepare?.need_rating ?? null} />
                  <DifficultyDetail data={data} />
                </>
              ) : (
                <p className="am-muted" style={{ margin: 0 }}>No rated problems answered yet.</p>
              )}
            </section>
            <Weaknesses data={data} />
          </div>

          <div className="am-grid am-an-split">
            <PrioritiesCard priorities={data.priorities} limit={5} />
            <WeaknessLines kinds={data.kinds} />
          </div>

          <CoachSection />
        </div>
      )}
    </div>
  );
}
