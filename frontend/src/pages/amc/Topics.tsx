/**
 * Topics, two ways: by topic (what a problem is about) and by strategy (what
 * cracks it). Each is a card: its name, how many problems it has, what it
 * covers, and how far through it you are. The problems themselves are one
 * click further, on the topic's own page or the filtered Problems list:
 * every problem as a pill on this page was hundreds of pills a card, and the
 * page was a wall of them.
 *
 * The view and the filter live in the URL (`?view=strategy&q=...`), and a
 * sticky dropdown jumps to any section.
 *
 * Above both: the four position drills (backend/amc/drills.py), twenty
 * problems from one stretch of real papers (#1-10, 11-15, 16-20, 21-25) on
 * one clock timed at the student's own pace for them, run through the
 * practice set page (`/practice/positions-11-15`).
 */
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation, useSearchParams } from 'react-router-dom';
import { ErrorState, Loading } from '@/components';
import { Timer } from 'lucide-react';
import { CategoryDot, Meter, PageHeader } from '@/components/Amc/bits';
import { useApi, useDocumentTitle } from '@/hooks';
import { accuracyBand, amc, pct } from '@/services/amc';
import '@/styles/amc.css';

type View = 'topic' | 'strategy';

function matches(query: string, ...texts: string[]): boolean {
  const q = query.trim().toLowerCase();
  return !q || texts.some((t) => t.toLowerCase().includes(q));
}

function jump(id: string) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/**
 * Scroll to `#topic-...` / `#tech-...` once the section it names is drawn.
 * Retried a few times: the page's arrival can reset the scroll just after the
 * first render, and a jump made before that is undone.
 */
function useHashJump(ready: boolean) {
  const { hash } = useLocation();
  useEffect(() => {
    if (!ready || !hash) return undefined;
    const id = decodeURIComponent(hash.slice(1));
    const timers = [80, 350, 800].map((ms) =>
      window.setTimeout(() => {
        const el = document.getElementById(id);
        if (!el) return;
        const top = el.getBoundingClientRect().top;
        if (top < 0 || top > window.innerHeight * 0.4) el.scrollIntoView({ block: 'start' });
      }, ms),
    );
    return () => timers.forEach((t) => window.clearTimeout(t));
  }, [ready, hash]);
}

/** What the cards' colours mean: first-try accuracy, blanks left out (services/amc.ts accuracyBand). */
function AccuracyKey() {
  const bands: [string, string][] = [['blue', '80–100%'], ['green', '65–80%'], ['orange', '40–65%'], ['red', 'Below 40%']];
  return (
    <p className="am-acc-key" aria-label="Card colours: how often you solve its problems first try">
      Right first try:
      {bands.map(([band, label]) => (
        <span key={band} data-acc={band}>
          <i aria-hidden="true" />{label}
        </span>
      ))}
    </p>
  );
}

/** The chip on a card: its first-try accuracy, or that nothing is answered yet. */
function AccuracyChip({ share, answered }: { share: number | null | undefined; answered: number | undefined }) {
  return (
    <span className="am-acc-chip" title={answered ? `Right first try on ${pct(share)} of the ${answered} answered (blanks left out)` : 'Nothing answered yet'}>
      {share == null ? 'Not tried' : `${pct(share)} first try`}
    </span>
  );
}

interface JumpGroup {
  id: string;
  name: string;
  dot: React.ReactNode;
  count: string;
  items: { id: string; name: string }[];
}

/**
 * The section chooser: one sticky button that opens into every group and its
 * topics, and closes again once one is picked.
 */
function JumpMenu({ label, groups, groupPrefix, itemPrefix }: {
  label: string; groups: JumpGroup[]; groupPrefix: string; itemPrefix: string;
}) {
  const ref = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    const close = (e: MouseEvent) => {
      if (ref.current?.open && !ref.current.contains(e.target as Node)) ref.current.open = false;
    };
    document.addEventListener('click', close);
    return () => document.removeEventListener('click', close);
  }, []);
  const go = (id: string) => {
    if (ref.current) ref.current.open = false;
    jump(id);
  };
  if (!groups.length) return null;
  return (
    <details ref={ref} className="am-jump-menu">
      <summary>
        <span>{label}</span>
        <span className="am-jump-menu-groups" aria-hidden="true">
          {groups.map((g) => <span key={g.id}>{g.dot}</span>)}
        </span>
      </summary>
      <div className="am-jump-menu-panel">
        {groups.map((g) => (
          <div key={g.id} className="am-jump-menu-group">
            <button type="button" className="am-jump-menu-head" onClick={() => go(`${groupPrefix}${g.id}`)}>
              {g.dot} {g.name} <small>{g.count}</small>
            </button>
            {g.items.map((t) => (
              <button key={t.id} type="button" className="am-jump-menu-item" onClick={() => go(`${itemPrefix}${t.id}`)}>
                {t.name}
              </button>
            ))}
          </div>
        ))}
      </div>
    </details>
  );
}

function TopicView({ query }: { query: string }) {
  const { data, error, loading, reload } = useApi(() => amc.topics(), []);
  useHashJump(Boolean(data));
  if (loading && !data) return <Loading label="Loading topics" />;
  if (error || !data) return <ErrorState message={error ?? 'Could not load topics.'} onRetry={reload} />;

  const cats = data.categories
    .map((c) => ({ ...c, topics: c.topics.filter((t) => matches(query, t.name, t.summary, c.name)) }))
    .filter((c) => c.topics.length);

  return (
    <>
      <JumpMenu label="Jump to a topic" groupPrefix="cat-" itemPrefix="topic-"
                groups={cats.map((c) => ({ id: c.id, name: c.name, dot: <CategoryDot category={c.id} />,
                                           count: `${c.solved}/${c.problems}`, items: c.topics }))} />
      <AccuracyKey />
      {!cats.length && <p className="am-muted">Nothing matches "{query}".</p>}
      {cats.map((cat) => (
        <section key={cat.id} id={`cat-${cat.id}`} className="am-cat am-anchor">
          <div className="am-cat-head">
            <h2>{cat.name}</h2>
            <p>{cat.blurb}</p>
          </div>
          <div className="am-topic-grid">
            {cat.topics.map((t) => (
              <Link key={t.id} id={`topic-${t.id}`} to={`/topics/${t.id}`} className="am-topic-block am-topic-card am-anchor"
                    data-acc={accuracyBand(t.first_try)}>
                <div className="am-topic-card-head">
                  <span className="am-topic-block-name">{t.name}</span>
                  <span className="am-topic-card-count" title={`${t.problems} problems`}>{t.problems}</span>
                </div>
                <p className="am-topic-block-summary">{t.summary}</p>
                <Meter value={t.problems ? t.solved / t.problems : 0} />
                <div className="am-topic-block-foot">
                  <span className="am-muted">{t.solved}/{t.problems} solved</span>
                  <AccuracyChip share={t.first_try} answered={t.answered} />
                  <span className="am-topic-levels">
                    {t.levels.map((l) => <span key={l}>{l.replace('AMC ', '')}</span>)}
                  </span>
                </div>
              </Link>
            ))}
          </div>
        </section>
      ))}
    </>
  );
}

function StrategyView({ query }: { query: string }) {
  const { data, error, loading, reload } = useApi(() => amc.strategies(), []);
  useHashJump(Boolean(data));
  if (loading && !data) return <Loading label="Loading strategies" />;
  if (error || !data) return <ErrorState message={error ?? 'Could not load strategies.'} onRetry={reload} />;

  const families = data.families
    .map((f) => ({ ...f, techniques: f.techniques.filter((t) => matches(query, t.name, t.idea, f.name)) }))
    .filter((f) => f.techniques.length);

  return (
    <>
      <JumpMenu label="Jump to a strategy" groupPrefix="fam-" itemPrefix="tech-"
                groups={families.map((f) => ({ id: f.id, name: f.name,
                                               dot: <i className={`am-dot am-tone-${f.color}`} aria-hidden="true" />,
                                               count: `${f.solved}/${f.problems}`, items: f.techniques }))} />
      <AccuracyKey />
      {!families.length && <p className="am-muted">Nothing matches "{query}".</p>}
      {families.map((f) => (
        <section key={f.id} id={`fam-${f.id}`} className="am-cat am-anchor">
          <div className="am-cat-head">
            <h2>{f.name}</h2>
            <p>{f.blurb}</p>
          </div>
          <div className="am-topic-grid">
            {f.techniques.map((t) => (
              <article key={t.id} id={`tech-${t.id}`} className="am-topic-block am-anchor"
                       data-acc={accuracyBand(t.first_try)}>
                <div className="am-topic-card-head">
                  <Link to={`/problems?technique=${t.id}`} className="am-topic-block-name">{t.name}</Link>
                  <span className="am-topic-card-count" title={`${t.pills.length} problems`}>{t.pills.length}</span>
                </div>
                <p className="am-topic-block-summary">{t.idea}</p>
                <Meter value={t.pills.length ? t.solved / t.pills.length : 0} />
                <span className="am-muted am-topic-card-stat" style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                  {t.pills.length ? `${t.solved}/${t.pills.length} solved` : 'No problems use this yet.'}
                  {t.pills.length > 0 && <AccuracyChip share={t.first_try} answered={t.answered} />}
                </span>
                {t.topics.length > 0 && (
                  <div className="am-topic-block-foot">
                    <span className="am-muted am-used-in">
                      Used in{' '}
                      {t.topics.map((tp, i) => (
                        <span key={tp.id}>
                          {i > 0 && ', '}
                          <Link className="am-link" to={`/topics/${tp.id}`}>{tp.name}</Link>
                        </span>
                      ))}
                    </span>
                  </div>
                )}
              </article>
            ))}
          </div>
        </section>
      ))}
      {data.untagged > 0 && (
        <p className="am-muted" style={{ fontSize: 13 }}>
          {data.untagged} imported problem{data.untagged === 1 ? ' has' : 's have'} no strategy tag yet. Find
          {data.untagged === 1 ? ' it' : ' them'} under By topic.
        </p>
      )}
    </>
  );
}

/** The four position drills, each with its clock at the student's pace and what to expect. */
function Drills() {
  const { data, error, loading, reload } = useApi(() => amc.drills(), []);
  if (loading && !data) return <section className="am-card am-drills-loading"><Loading label="Timing your drills" /></section>;
  if (error || !data) return <ErrorState message={error ?? 'Could not load the drills.'} onRetry={reload} />;
  return (
    <section className="am-drills" aria-labelledby="drills-title">
      <div className="am-drills-head">
        <h2 id="drills-title">Drills by position</h2>
        <p className="am-muted">
          Twenty problems from one stretch of real {data.level} papers, on one clock: the time your own pace gives
          each of them at your level.
        </p>
      </div>
      <div className="am-drills-grid">
        {data.drills.map((d) => (
          <article key={d.id} className="am-card am-drill">
            <span className="am-kicker">#{d.from}–{d.to}</span>
            <h3 className="am-drill-name">{d.name}</h3>
            <p className="am-drill-about">{d.about}</p>
            <dl className="am-drill-facts">
              <div><dt>Problems</dt><dd>{d.count}</dd></div>
              <div><dt>Your clock</dt><dd><Timer size={14} aria-hidden="true" /> {d.minutes} min</dd></div>
              <div><dt>Expect</dt><dd>~{Math.round(d.expected)} right</dd></div>
            </dl>
            <p className="am-drill-note">
              Contest pace {d.contest_minutes} min{d.rating ? ` · rated ${d.rating[0]}–${d.rating[1]}` : ''}
            </p>
            <Link className="am-btn am-btn-primary am-btn-sm am-drill-go" to={`/practice/${d.id}?mode=timed`}
                  aria-label={`Start the ${d.name} drill`}>
              Start drill
            </Link>
          </article>
        ))}
      </div>
    </section>
  );
}

export default function Topics() {
  useDocumentTitle('Topics');
  const [params, setParams] = useSearchParams();
  const view: View = params.get('view') === 'strategy' ? 'strategy' : 'topic';
  const [query, setQuery] = useState(params.get('q') ?? '');

  const setView = (next: View) => {
    const p = new URLSearchParams(params);
    if (next === 'strategy') p.set('view', 'strategy');
    else p.delete('view');
    setParams(p, { replace: true });
  };
  const intro = useMemo(
    () =>
      view === 'topic'
        ? '32 topics in five areas.'
        : 'The same problems, grouped by the method that solves them.',
    [view],
  );

  return (
    <div className="amc-page">
      <PageHeader title="Topics">
        <p>{intro} Open one for its ideas and problems.</p>
      </PageHeader>

      <Drills />

      <div className="am-topics-bar">
        <div className="am-seg" role="tablist" aria-label="Organise by">
          <button type="button" role="tab" aria-selected={view === 'topic'} className={view === 'topic' ? 'is-on' : ''}
                  onClick={() => setView('topic')}>By topic</button>
          <button type="button" role="tab" aria-selected={view === 'strategy'} className={view === 'strategy' ? 'is-on' : ''}
                  onClick={() => setView('strategy')}>By strategy</button>
        </div>
        <input className="am-input" type="search" value={query} aria-label="Filter topics and strategies"
               placeholder={view === 'topic' ? 'Filter topics…' : 'Filter strategies…'}
               onChange={(e) => {
                 setQuery(e.target.value);
                 const p = new URLSearchParams(params);
                 if (e.target.value.trim()) p.set('q', e.target.value);
                 else p.delete('q');
                 setParams(p, { replace: true });
               }} />
      </div>

      {view === 'topic' ? <TopicView query={query} /> : <StrategyView query={query} />}
    </div>
  );
}
