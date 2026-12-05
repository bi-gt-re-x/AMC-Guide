/**
 * Review, in two parts.
 *
 * **Weak topics**: twelve problems from the topics the account has missed most
 * (backend/amc/weak.py), more of them from the worst, from the official papers
 * and the AMC Guide and Step mocks (untick the box for official papers only). "Start the 12" walks them on the problem
 * page (`?weak=1`); the set holds still for the day, "New set" draws another.
 *
 * **Wrong problems**: the error log. Every miss — practice, mock, or "show
 * solution" — comes back here after 3 days; a right answer on the day moves it
 * to 10, then 21, then out as mastered, and a wrong one starts it over. What is
 * due comes weakest topic first (the server orders it). It is worked in sets
 * of the account's review set size (pages/amc/reviewSet.ts): "Start a review set" takes the next
 * twelve in that order, so a long backlog is never one sitting. `?start=1` (the
 * Today list's link) starts a set straight away; `?done=1` is a finished set,
 * and `&run=<id>` the stored set whose report it shows (what was right, what
 * was missed: components/Amc/SetReport.tsx), for a review set or the weak
 * topics set alike. Both are recorded on the account as they are dealt.
 */
import { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { ErrorState, Loading } from '@/components';
import { Empty, PageHeader, ProblemRow } from '@/components/Amc/bits';
import { SetReport } from '@/components/Amc/SetReport';
import { useApi, useDocumentTitle } from '@/hooks';
import { amc, holdReturn, shortDate, type ReviewItem, type WeakBank } from '@/services/amc';
import { ReviewStage } from './Problem';
import { writeWeakSet } from './weakSet';
import { useReviewSetSize, writeReviewSet } from './reviewSet';
import '@/styles/amc.css';

/** Whether the weak-topics set takes mock problems too: on unless this reader
 * turned it off ('0'). An older '1' (ticked when it was off by default) reads as on. */
const WEAK_MOCKS_KEY = 'amc-weak-mocks';

function readMocksChoice(): boolean {
  try {
    return localStorage.getItem(WEAK_MOCKS_KEY) !== '0';
  } catch {
    return true;
  }
}

function writeMocksChoice(on: boolean) {
  try {
    if (on) localStorage.removeItem(WEAK_MOCKS_KEY);
    else localStorage.setItem(WEAK_MOCKS_KEY, '0');
  } catch {
    /* storage blocked: the choice lasts until the page is left */
  }
}

function accuracyLabel(t: WeakBank['topics'][number]): string {
  if (!t.attempted) return 'not tried yet';
  return t.missed ? `missed ${t.missed} of ${t.attempted}` : `${t.attempted} right, none missed`;
}

function WeakTopics() {
  const navigate = useNavigate();
  const [mocks, setMocks] = useState(readMocksChoice);
  const [draw, setDraw] = useState(0);
  const { data, error, loading, reload } = useApi(() => amc.weakBank(mocks, draw), [mocks, draw]);
  const ids = data?.problems.map((p) => p.id) ?? [];
  // The set is written for the walk only when it is started: written on every
  // visit, a fresh pick (answered problems are left out of it) replaced a set
  // half done, and the walk went on to problems that were never in it.
  const startWeak = () => {
    writeWeakSet(ids);
    navigate(`/problems/${ids[0]}?weak=1`);
  };

  const toggleMocks = (on: boolean) => {
    writeMocksChoice(on);
    setMocks(on);
    setDraw(0);
  };

  return (
    <section className="am-card am-weak" aria-labelledby="weak-head">
      <div className="am-card-head">
        <h2 id="weak-head">Weak topics</h2>
        <div className="am-weak-actions">
          <label className="am-weak-toggle">
            <input type="checkbox" checked={mocks} onChange={(e) => toggleMocks(e.target.checked)} />
            Include AMC Guide &amp; Step mocks
          </label>
          <button type="button" className="am-btn am-btn-sm" disabled={loading} onClick={() => setDraw((d) => d + 1)}>
            New set
          </button>
          <button type="button" className="am-btn am-btn-sm am-btn-primary" disabled={!ids.length}
                  onClick={startWeak}>
            Start the {ids.length || data?.size || 12}
          </button>
        </div>
      </div>
      {loading && !data ? (
        <p className="am-muted" style={{ margin: 0, fontSize: 13 }}>Picking problems…</p>
      ) : error || !data ? (
        <p className="am-muted" style={{ margin: 0, fontSize: 13 }}>
          Could not load the set. <button type="button" className="am-link am-link-btn" onClick={reload}>Try again</button>
        </p>
      ) : !data.problems.length ? (
        <Empty title="Nothing left to pick">
          {mocks
            ? 'Every problem in these topics is solved or already in your review log.'
            : 'No official problems are left in these topics. Tick “Include AMC Guide & Step mocks” for more.'}
        </Empty>
      ) : (
        <>
          <ul className="am-weak-topics" aria-label="Topics in this set">
            {data.topics.map((t) => (
              <li key={t.id}>
                <Link to={`/topics/${t.id}`} className="am-tag">{t.name}</Link>
                <span className="am-muted">{accuracyLabel(t)} · {t.picked} here</span>
              </li>
            ))}
          </ul>
          {/* Opening one starts the set from it: the walk needs the set written first. */}
          <div className="am-rows" onClickCapture={() => writeWeakSet(ids)}>
            {data.problems.map((p) => (
              <ProblemRow
                key={p.id}
                problem={p}
                to={`/problems/${p.id}?weak=1`}
                extra={
                  <span className="am-muted" style={{ fontSize: 12, textAlign: 'right' }}>
                    {p.weak_topic_name}
                  </span>
                }
              />
            ))}
          </div>
          <p className="am-card-note">
            For the {data.target}, from {data.pool.official} official problem{data.pool.official === 1 ? '' : 's'}
            {data.mocks ? ` and ${data.pool.mock} mock problem${data.pool.mock === 1 ? '' : 's'}` : ''} you haven't
            solved and that aren't in your review log, pitched where you get about two in three right. The set stays
            the same today; “New set” draws another.
          </p>
        </>
      )}
    </section>
  );
}

type Tab = 'due' | 'upcoming' | 'parked' | 'mastered';

const TAB_LABEL: Record<Tab, string> = { due: 'Due now', upcoming: 'Upcoming', parked: 'On hold', mastered: 'Mastered' };

/** Where a review stands: when it is due, mastered, or on hold until the level nears it. */
function whenLine(item: ReviewItem): string {
  if (item.review_status === 'mastered') return 'mastered';
  if (item.review_status === 'parked') {
    if (!item.reach) return 'on hold';
    return item.reach.returns_at != null
      ? `on hold · back at level ${item.reach.returns_at} (now ${item.reach.level})`
      : `on hold · back ${holdReturn(item.reach)}`;
  }
  return item.overdue ? `overdue · ${shortDate(item.due)}` : `due ${shortDate(item.due)}`;
}

/** Why a review sits where it does: how much of its topic has been missed. */
function topicLine(item: ReviewItem): string {
  const times = item.misses > 1 ? ` · missed ${item.misses}×` : '';
  return item.topic_tried ? `topic: missed ${item.topic_missed} of ${item.topic_tried}${times}` : times.slice(3);
}

function Rows({ items, empty }: { items: ReviewItem[]; empty: { title: string; body: string } }) {
  if (!items.length) return <Empty title={empty.title}>{empty.body}</Empty>;
  return (
    <div className="am-rows">
      {items.map((item) => (
        <div key={item.id} className="am-row-wrap">
          <ProblemRow
            problem={{ ...item }}
            extra={
              <span className="am-muted am-review-when">
                <ReviewStage stage={item.stage} />
                {whenLine(item)}
                {item.review_status === 'active' && topicLine(item) && <span>{topicLine(item)}</span>}
              </span>
            }
          />
          {item.note && <p className="am-row-note">“{item.note}”</p>}
        </div>
      ))}
    </div>
  );
}

export default function Review() {
  useDocumentTitle('Review');
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const { data, error, loading, reload } = useApi(() => amc.review(), []);
  const setSize = useReviewSetSize();
  const [tab, setTab] = useState<Tab>('due');
  const autostart = params.get('start') === '1';
  const finished = params.get('done') === '1';
  const runId = finished ? params.get('run') : null;
  const stored = useApi(() => amc.setReport(runId ?? ''), [runId], { enabled: Boolean(runId) });
  const report = runId && stored.data?.report.id === runId ? stored.data.report : null;

  async function startSet(due: ReviewItem[]) {
    const ids = due.slice(0, setSize).map((item) => item.id);
    if (!ids.length) return;
    // Recorded as dealt; if that fails, the problem page records it at the first answer.
    const run = await amc.recordSet({ kind: 'review', problems: ids });
    writeReviewSet(ids, run);
    navigate(`/problems/${ids[0]}?review=1`, { replace: autostart });
  }
  useEffect(() => {
    if (autostart && data?.due.length) void startSet(data.due);
    // Once, when the queue arrives.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autostart, data]);
  if (loading && !data) return <Loading label="Loading your review log" />;
  if (error || !data) return <ErrorState message={error ?? 'Could not load the review log.'} onRetry={reload} />;

  const max = Math.max(1, ...data.forecast.map((f) => f.count));
  const lists: Record<Tab, ReviewItem[]> = {
    due: data.due, upcoming: data.upcoming, parked: data.parked ?? [], mastered: data.mastered,
  };
  // The On hold tab only when something is on hold.
  const tabs: Tab[] = lists.parked.length ? ['due', 'upcoming', 'parked', 'mastered'] : ['due', 'upcoming', 'mastered'];

  return (
    <div className="amc-page">
      <PageHeader
        title="Review"
        actions={data.due.length ? (
          <button type="button" className="am-btn am-btn-primary" onClick={() => void startSet(data.due)}>
            Start a review set ({Math.min(setSize, data.due.length)})
          </button>
        ) : undefined}
      >
        <p>
          Every problem you get wrong comes back after {data.intervals.join(', ')} days, until you get it right three
          times. Work through them {setSize} at a time, weakest topics first. One set a day is enough.
        </p>
        {finished && (
          <p className="am-review-done" role="status">
            Set done.{data.due.length ? ` ${data.due.length} still due; the next set can wait until tomorrow.` : ' Nothing else is due.'}
          </p>
        )}
      </PageHeader>

      {report ? <SetReport report={report} /> : runId && stored.loading ? <Loading label="Marking the set" /> : null}

      <WeakTopics />

      <h2 className="am-h2 am-section-head" id="wrong-head">Wrong problems</h2>

      <dl className="am-stats" aria-labelledby="wrong-head">
        {/* Today's set, not the backlog: reviews come a set at a time. */}
        <div className="am-stat">
          <dt>Today's set</dt>
          <dd className="am-stat-value">{Math.min(setSize, data.due.length)}</dd>
          {data.due.length > setSize && <dd className="am-stat-hint">The rest wait for later sets</dd>}
        </div>
        <div className="am-stat"><dt>Coming up</dt><dd className="am-stat-value">{data.upcoming.length}</dd></div>
        <div className="am-stat"><dt>Mastered</dt><dd className="am-stat-value">{data.mastered.length}</dd></div>
        <div className="am-stat">
          <dt>Most missed</dt>
          <dd className="am-stat-value" style={{ fontSize: 20, lineHeight: 1.2 }}>{data.by_topic[0]?.name ?? '—'}</dd>
        </div>
      </dl>

      <div className="am-grid am-grid-main">
        <div>
          <div className="am-tabs" role="tablist">
            {tabs.map((t) => (
              <button key={t} type="button" role="tab" aria-selected={tab === t}
                      className={`am-tab${tab === t ? ' is-on' : ''}`} onClick={() => setTab(t)}>
                {TAB_LABEL[t]}
                <small>{lists[t].length}</small>
              </button>
            ))}
          </div>
          <Rows
            items={lists[tab]}
            empty={
              tab === 'due'
                ? { title: 'All caught up', body: 'Nothing due today.' }
                : tab === 'upcoming'
                  ? { title: 'Nothing scheduled', body: 'Missed problems show up here.' }
                  : tab === 'parked'
                  ? { title: 'Nothing on hold', body: 'Problems you mark “Too challenging?” wait here until your level is near them.' }
                  : { title: 'Nothing mastered yet', body: 'Problems you get right on all three reviews end up here.' }
            }
          />
        </div>
        <aside className="am-stack">
          <section className="am-card">
            <div className="am-card-head"><h2>Next two weeks</h2></div>
            <div className="am-forecast" aria-label="Reviews due per day for the next 14 days">
              {data.forecast.map((f, i) => (
                <div key={f.date} className={`am-forecast-col${i === 0 ? ' is-today' : ''}`} title={`${shortDate(f.date)}: ${f.count}`}>
                  <i className={f.count ? '' : 'is-empty'} style={{ height: `${Math.max(4, (f.count / max) * 70)}px` }} />
                  <span>{new Date(`${f.date}T12:00:00`).toLocaleDateString(undefined, { weekday: 'narrow' })}</span>
                </div>
              ))}
            </div>
          </section>
          <section className="am-card">
            <div className="am-card-head">
              <h2>By topic</h2>
              <Link to="/problems?status=missed">All misses</Link>
            </div>
            {data.by_topic.length ? (
              <ul className="am-list">
                {data.by_topic.map((t) => <li key={t.name}><span>{t.name}</span><span className="am-muted">{t.count}</span></li>)}
              </ul>
            ) : (
              <p className="am-muted" style={{ margin: 0, fontSize: 13 }}>Nothing yet.</p>
            )}
          </section>
        </aside>
      </div>
    </div>
  );
}
