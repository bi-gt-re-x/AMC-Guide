/**
 * One Guide entry's own page (/guide/:subject/:entry), opened from the Guide
 * (pages/amc/Guide.tsx; GET /api/amc/guide/:id, backend/amc/guide.py).
 *
 * The idea explained (backend/amc/guide_explain.py), what to be able to do,
 * when to reach for it and the mistake to watch for; its formulas from the
 * formula sheet; the worked example with its solution folded away; four
 * practice sets of its own (a warm-up from the level below, a practice set and
 * a timed set at its level, a stretch from the level above, each run on the
 * practice set page as /practice/guide~<id>), its subtopic's sets; and the
 * bank's problems on it, at its level and a level either side. Beside them,
 * how much of its level is solved, where it sits in its subtopic, and the
 * entries before and after it in the subject.
 */
import { Link, Navigate, useParams } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Clock, Dumbbell, Flame, Sprout } from 'lucide-react';
import { ErrorState, Loading } from '@/components';
import { MathText, plainMath } from '@/components/Amc/MathText';
import { Empty, Meter, ProblemRow } from '@/components/Amc/bits';
import { useApi, useDocumentTitle, usePageSwap } from '@/hooks';
import { amc, type GuideEntryBrief, type GuideEntryPage, type GuideSet } from '@/services/amc';
import '@/styles/amc.css';

/** The kinds of set on a topic's own page (pages/amc/Topic.tsx), for the entry's subtopic. */
const TOPIC_SETS = [
  { mode: 'learn', label: 'Learn the ideas' }, { mode: 'accuracy', label: 'Accuracy drill' },
  { mode: 'timed', label: 'Timed set' }, { mode: 'mixed', label: 'Mixed set' }, { mode: 'spaced', label: 'Spaced review' },
];

const SET_ICONS = { learn: Sprout, practice: Dumbbell, timed: Clock, challenge: Flame } as const;

function SetCard({ set, href }: { set: GuideSet; href: string }) {
  const Icon = SET_ICONS[set.mode as keyof typeof SET_ICONS] ?? Dumbbell;
  const facts = `${set.count} problem${set.count === 1 ? '' : 's'} · Level ${set.level}${set.minutes ? ` · ${set.minutes} min` : ''}`;
  if (!set.count) {
    return (
      <div className="am-gset is-empty" aria-disabled="true">
        <span className="am-gset-icon" aria-hidden="true"><Icon size={20} /></span>
        <strong>{set.title}</strong>
        <span className="am-gset-about">No problems for this set yet.</span>
      </div>
    );
  }
  return (
    <Link to={href} className={`am-gset is-${set.mode}`}>
      <span className="am-gset-icon" aria-hidden="true"><Icon size={20} /></span>
      <strong>{set.title}</strong>
      <span className="am-gset-about">{set.about}</span>
      <span className="am-gset-facts">{facts}</span>
    </Link>
  );
}

function Problems({ title, rows, topic }: { title: string; rows: GuideEntryPage['problems']['level']; topic: string }) {
  if (!rows.length) return null;
  const solved = rows.filter((p) => p.status === 'solved').length;
  return (
    <div className="am-gprobs">
      <h3>{title} <span className="am-muted">{solved} of {rows.length} solved</span></h3>
      <div className="am-rows">
        {rows.map((p) => <ProblemRow key={p.id} problem={p} to={`/problems/${p.id}?topic=${encodeURIComponent(topic)}`} />)}
      </div>
    </div>
  );
}

function Step({ entry, subject, dir }: { entry: GuideEntryBrief; subject: string; dir: 'prev' | 'next' }) {
  return (
    <Link to={`/guide/${subject}/${entry.id}`} className={`am-gstep is-${dir}`}>
      <span className="am-gstep-dir">
        {dir === 'prev' ? <><ArrowLeft size={14} aria-hidden="true" /> Before this</> : <>Next <ArrowRight size={14} aria-hidden="true" /></>}
      </span>
      <MathText text={entry.name} className="am-gstep-name" />
      <span className="am-muted">Level {entry.level} · {entry.topic.name}</span>
    </Link>
  );
}

export default function GuideEntry() {
  const { subjectId = '', entryId = '' } = useParams();
  const { data, error, loading, refreshing, reload } = useApi(() => amc.guideEntry(entryId), [entryId]);
  const swap = usePageSwap(entryId, loading || refreshing);
  useDocumentTitle(data ? plainMath(data.entry.name) : 'Guide');
  if (loading && !data) return <Loading label="Loading the entry" />;
  if (error || !data) return <ErrorState message={error ?? 'Could not load this entry.'} onRetry={reload} />;
  // The entry's subject is part of its address: a wrong one is put right.
  if (data.subject.id !== subjectId) return <Navigate to={`/guide/${data.subject.id}/${data.entry.id}`} replace />;

  const { entry, subject, level, sets, problems, progress } = data;
  const setHref = (mode: string) => `/practice/${data.set_id}?mode=${mode}`;
  const start = sets.find((s) => s.mode === (progress.solved ? 'practice' : 'learn') && s.count) ?? sets.find((s) => s.count);
  const listed = problems.level.length + problems.below.length + problems.above.length;

  return (
    <div className={`amc-page am-guide am-gentry ${swap}`.trim()}>
      <nav className="am-muted am-gentry-nav">
        <Link to={`/guide/${subject.id}`} className="am-link">← Guide: {subject.name}</Link>
      </nav>
      <header className="am-hero am-gentry-hero">
        <div>
          <p className="am-kicker">{subject.name} · Level {level.level}: {level.name}</p>
          <h1 className="am-title"><MathText text={entry.name} /></h1>
          <div className="am-gentry-tags">
            <span className={`am-guide-tag am-tone-${subject.color}`}>{entry.topic.name}</span>
            <span className="am-guide-tag">{level.where}</span>
          </div>
        </div>
        <div className="am-hero-actions">
          {entry.sheet && <Link className="am-btn am-btn-ghost" to={`/resources/${entry.sheet.id}`}>Formulas</Link>}
          {start && <Link className="am-btn am-btn-primary" to={setHref(start.mode)}>Start the {start.title.toLowerCase()}</Link>}
        </div>
      </header>

      <div className="am-grid am-grid-main">
        <div className="am-stack">
          <section className="am-card am-gentry-idea" aria-labelledby="gentry-idea">
            <div className="am-card-head"><h2 id="gentry-idea">The idea</h2></div>
            <MathText text={entry.explain.idea} as="p" className="am-gentry-lead" />
            <div className="am-gentry-cols">
              <div>
                <p className="am-kicker">Be able to</p>
                <ul className="am-guide-learn">
                  {entry.learn.map((line) => <li key={line}><MathText text={line} /></li>)}
                </ul>
              </div>
              <div>
                <p className="am-kicker">Reach for it when</p>
                <ul className="am-guide-learn">
                  {entry.explain.when.map((line) => <li key={line}><MathText text={line} /></li>)}
                </ul>
              </div>
            </div>
            <div className="am-callout am-callout-trap">
              <span>Watch out</span>
              <MathText text={entry.explain.trap} as="p" />
            </div>
          </section>

          {entry.sheet && (
            <section className="am-card" aria-labelledby="gentry-formulas">
              <div className="am-card-head">
                <h2 id="gentry-formulas">Formulas</h2>
                <Link to={`/resources/${entry.sheet.id}`}>{entry.sheet.name} on the formula sheet</Link>
              </div>
              <ul className="am-gentry-formulas">
                {entry.sheet.formulas.map((f) => <li key={f}><MathText text={f} /></li>)}
              </ul>
              <div className="am-callout am-callout-insight">
                <span>Tip</span>
                <MathText text={entry.sheet.tip} as="p" />
              </div>
            </section>
          )}

          <section className="am-card" aria-labelledby="gentry-example">
            <div className="am-card-head"><h2 id="gentry-example">Worked example</h2></div>
            <div className="am-tech-example">
              <p className="am-kicker">Try it first</p>
              <MathText text={entry.sample.problem} as="p" className="am-tech-example-problem" />
              <details className="am-tech-solution">
                <summary>Show the solution</summary>
                <ol className="am-tech-steps">
                  {entry.sample.steps.map((step) => <li key={step}><MathText text={step} /></li>)}
                </ol>
                <p className="am-tech-answer">Answer: <MathText text={entry.sample.answer} /></p>
              </details>
            </div>
          </section>

          <section className="am-card" aria-labelledby="gentry-sets">
            <div className="am-card-head"><h2 id="gentry-sets">Practice sets</h2></div>
            <p className="am-muted am-gentry-note">
              Problems picked for this entry, the ones you have not met first. Each set walks one problem at a time and
              marks itself at the end.
            </p>
            <div className="am-gsets">
              {sets.map((s) => <SetCard key={s.mode} set={s} href={setHref(s.mode)} />)}
            </div>
            <p className="am-kicker am-gentry-more">More on {entry.topic.name}</p>
            <div className="am-chips" aria-label={`${entry.topic.name} practice sets`}>
              {TOPIC_SETS.map((s) => (
                <Link key={s.mode} className="am-chip" to={`/practice/${entry.topic.id}?mode=${s.mode}`}>{s.label}</Link>
              ))}
            </div>
          </section>

          <section className="am-card" aria-labelledby="gentry-problems">
            <div className="am-card-head">
              <h2 id="gentry-problems">Practice problems</h2>
              <Link to={`/problems?topic=${entry.topic.id}`}>All {entry.topic.name} problems</Link>
            </div>
            {listed ? (
              <>
                <Problems title="At this level" rows={problems.level} topic={entry.topic.id} />
                <Problems title="A step easier" rows={problems.below} topic={entry.topic.id} />
                <Problems title="A step harder" rows={problems.above} topic={entry.topic.id} />
              </>
            ) : <Empty title="No problems on this yet">The worked example above is the place to start.</Empty>}
          </section>
        </div>

        <aside className="am-stack">
          <section className="am-card" aria-labelledby="gentry-progress">
            <div className="am-card-head"><h2 id="gentry-progress">Your progress</h2></div>
            <p className="am-gentry-count">
              <strong>{progress.solved}</strong> of {progress.total} solved at this level
            </p>
            <Meter value={progress.total ? progress.solved / progress.total : 0} />
          </section>
          <section className="am-card" aria-labelledby="gentry-level">
            <div className="am-card-head"><h2 id="gentry-level">Level {level.level}: {level.name}</h2></div>
            <p className="am-guide-where">{level.where}</p>
            <p className="am-gentry-goal">{level.goal}</p>
          </section>
          <section className="am-card" aria-labelledby="gentry-ladder">
            <div className="am-card-head"><h2 id="gentry-ladder">{entry.topic.name}</h2></div>
            <p className="am-muted am-gentry-note">{entry.topic.summary}</p>
            <ol className="am-gladder">
              {data.ladder.map((e) => (
                <li key={e.id} className={e.id === entry.id ? 'is-here' : ''}>
                  <span className="am-gladder-level">L{e.level}</span>
                  {e.id === entry.id
                    ? <MathText text={e.name} className="am-gladder-name" />
                    : <Link to={`/guide/${subject.id}/${e.id}`} className="am-gladder-name"><MathText text={e.name} /></Link>}
                </li>
              ))}
            </ol>
            <Link className="am-link am-gentry-topic" to={`/topics/${entry.topic.id}`}>The {entry.topic.name} page</Link>
          </section>
          {(data.prev || data.next) && (
            <nav className="am-gsteps" aria-label="Other entries">
              {data.prev && <Step entry={data.prev} subject={subject.id} dir="prev" />}
              {data.next && <Step entry={data.next} subject={subject.id} dir="next" />}
            </nav>
          )}
        </aside>
      </div>
    </div>
  );
}
