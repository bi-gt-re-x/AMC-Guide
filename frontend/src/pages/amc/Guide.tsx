/**
 * Guide (/guide), under Practice: what to learn and in what order, from the
 * first problems of an AMC 10 to the last ones of an AIME (backend/amc/guide.py).
 * One subject at a time (?subject=), algebra first.
 *
 * The same entries three ways (?by=): by difficulty, the eight levels in order;
 * by subtopic, each running from its easiest entry to its hardest; and by
 * technique, under the name each has on the formula sheet. Every entry opens in
 * place: what to be able to do, a sample problem with its solution folded away,
 * and a couple of the bank's problems at that level. Only algebra has the
 * problems so far; the other subjects are outlines, and say so.
 *
 * Each group is a card that folds under its own heading, open to begin with. A
 * subtopic has one colour wherever it shows in its subject (topicTones).
 */
import { useMemo } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  BookOpen, Calculator, ChartNoAxesColumn, ChevronDown, ChevronRight, Scale, Sigma, Triangle, type LucideIcon,
} from 'lucide-react';
import { ErrorState, Loading } from '@/components';
import { MathText } from '@/components/Amc/MathText';
import { Difficulty } from '@/components/Amc/bits';
import { useApi, useDocumentTitle } from '@/hooks';
import { amc, type GuideEntry, type GuideLevel, type GuideSubject } from '@/services/amc';
import '@/styles/amc.css';

type By = 'level' | 'topic' | 'technique';
const VIEWS: { id: By; name: string }[] = [
  { id: 'level', name: 'Difficulty' }, { id: 'topic', name: 'Subtopic' }, { id: 'technique', name: 'Technique' },
];

/** By the catalog's category ids (backend/amc/catalog.py). */
const SUBJECT_ICONS: Record<string, LucideIcon> = {
  algebra: Calculator, 'number-theory': Sigma, counting: ChartNoAxesColumn, geometry: Triangle, misc: Scale,
};

const TONES = ['blue', 'green', 'rose', 'amber', 'slate'];

/** A colour for each subtopic, dealt out in the order the outline reaches them, so the first few all differ. */
export function topicTones(entries: GuideEntry[]): Map<string, string> {
  const ids = [...new Set(entries.map((e) => e.topic.id))];
  return new Map(ids.map((id, i) => [id, TONES[i % TONES.length] ?? 'slate']));
}

interface Group { id: string; name: string; where?: string; blurb?: string; entries: GuideEntry[] }

/** The entries in groups, in the order the outline has them, so each group runs easiest to hardest. */
export function grouped({ entries, goals }: GuideSubject, levels: GuideLevel[], by: By): Group[] {
  if (by === 'level') {
    return levels.map((l) => ({
      id: String(l.level), name: `Level ${l.level}: ${l.name}`, where: l.where, blurb: goals[l.level - 1],
      entries: entries.filter((e) => e.level === l.level),
    })).filter((g) => g.entries.length);
  }
  const groups = new Map<string, Group>();
  entries.forEach((e) => {
    const key = by === 'topic' ? e.topic : e.sheet ?? { id: e.id, name: e.name };
    const group = groups.get(key.id) ?? { id: key.id, name: key.name, entries: [] };
    group.entries.push(e);
    groups.set(key.id, group);
  });
  return [...groups.values()];
}

function Entry({ entry, by, tone }: { entry: GuideEntry; by: By; tone: string }) {
  return (
    <li>
      <details className="am-guide-entry" id={`guide-${entry.id}`}>
        <summary>
          <MathText text={entry.name} className="am-guide-name" />
          <span className="am-guide-tags">
            {by !== 'topic' && <span className={`am-guide-tag am-tone-${tone}`}>{entry.topic.name}</span>}
            {by !== 'level' && <span className="am-guide-tag">Level {entry.level}</span>}
          </span>
          <ChevronRight className="am-guide-arrow" size={20} aria-hidden="true" />
        </summary>
        <div className="am-guide-body">
          <ul className="am-guide-learn">
            {entry.learn.map((line) => <li key={line}><MathText text={line} /></li>)}
          </ul>
          {entry.sample && (
            <div className="am-tech-example">
              <p className="am-kicker">Sample problem</p>
              <MathText text={entry.sample.problem} as="p" className="am-tech-example-problem" />
              <details className="am-tech-solution">
                <summary>Show the solution</summary>
                <ol className="am-tech-steps">
                  {entry.sample.steps.map((step) => <li key={step}><MathText text={step} /></li>)}
                </ol>
                <p className="am-tech-answer">Answer: <MathText text={entry.sample.answer} /></p>
              </details>
            </div>
          )}
          {entry.tries.length > 0 && (
            <div className="am-guide-tries">
              <p className="am-kicker">Then try</p>
              {entry.tries.map((p) => (
                <Link key={p.id} to={`/problems/${p.id}`} className="am-guide-try">
                  <strong>{p.short}</strong>
                  {p.rating != null && <Difficulty value={p.rating} rating={p.rating} />}
                  {p.solved && <span className="am-tech-solved">Solved</span>}
                </Link>
              ))}
            </div>
          )}
          <p className="am-guide-links">
            {entry.sheet && <Link className="am-link" to={`/resources/${entry.sheet.id}`}>Formulas: {entry.sheet.name}</Link>}
            <Link className="am-link" to={`/topics/${entry.topic.id}`}>All {entry.topic.name} problems</Link>
          </p>
        </div>
      </details>
    </li>
  );
}

/** Three peaks fading into the page, in the accent colour. */
function Range() {
  const fade = (id: string, from: number) => (
    <linearGradient id={id} x1="0" x2="0" y1="0" y2="1">
      <stop offset="0" stopColor="currentColor" stopOpacity={from} />
      <stop offset="1" stopColor="currentColor" stopOpacity="0" />
    </linearGradient>
  );
  return (
    <svg className="am-guide-range" viewBox="0 0 320 170" aria-hidden="true" focusable="false">
      <defs>{fade('guide-range-far', 0.2)}{fade('guide-range-near', 0.38)}</defs>
      <path fill="url(#guide-range-far)" d="M0 160 109 46q15-15 30 0l109 114z" />
      <path fill="url(#guide-range-far)" d="M160 160 265 46q15-15 30 0l25 26v88z" />
      <path fill="url(#guide-range-near)" d="M64 164 203 17q17-17 34 0l83 88v59z" />
    </svg>
  );
}

export default function Guide() {
  useDocumentTitle('Guide');
  const { data, error, loading, reload } = useApi(() => amc.guide(), []);
  const [params, setParams] = useSearchParams();
  const by = VIEWS.find((v) => v.id === params.get('by'))?.id ?? 'level';
  const subject = data?.subjects.find((s) => s.id === params.get('subject')) ?? data?.subjects[0];
  const tones = useMemo(() => topicTones(subject?.entries ?? []), [subject]);
  const groups = useMemo(() => (data && subject ? grouped(subject, data.levels, by) : []), [data, subject, by]);

  /** The first choice of each is the plain address. */
  const choose = (key: 'subject' | 'by', next: string, first?: string) => {
    const p = new URLSearchParams(params);
    if (next === first) p.delete(key);
    else p.set(key, next);
    setParams(p, { replace: true });
  };

  return (
    <div className="amc-page am-guide">
      <header className="am-guide-hero">
        <span className="am-guide-mark" aria-hidden="true"><BookOpen size={44} strokeWidth={1.9} /></span>
        <div>
          <h1>Guide</h1>
          <p>
            What to learn and in what order, from the first problems on the AMC 10 to the last ones on the AIME.
            Pick a subject, then open an entry for what it covers.
          </p>
        </div>
        <Range />
      </header>

      {loading && !data && <Loading label="Loading the guide" />}
      {(error || (!loading && !subject)) && <ErrorState message={error ?? 'Could not load the guide.'} onRetry={reload} />}
      {data && subject && (
        <>
          <div className="am-guide-subjects" role="group" aria-label="Subject">
            {data.subjects.map((s) => {
              const Glyph = SUBJECT_ICONS[s.id] ?? BookOpen;
              return (
                <button key={s.id} type="button" className={`am-guide-pill${s.id === subject.id ? ' is-on' : ''}`}
                        aria-pressed={s.id === subject.id} onClick={() => choose('subject', s.id, data.subjects[0]?.id)}>
                  <Glyph size={20} aria-hidden="true" /> {s.name}
                </button>
              );
            })}
          </div>
          <div className="am-guide-head">
            <h2><i className={`am-dot am-tone-${subject.color}`} aria-hidden="true" /> {subject.name}</h2>
            <p>{subject.blurb}</p>
            {!subject.entries.some((e) => e.sample) && (
              <p>This is the outline for now. Sample problems come later.</p>
            )}
          </div>
          <div className="am-guide-views" role="group" aria-label="Sort by">
            {VIEWS.map((v) => (
              <button key={v.id} type="button" className={`am-guide-pill${by === v.id ? ' is-on' : ''}`}
                      aria-pressed={by === v.id} onClick={() => choose('by', v.id, 'level')}>
                {v.name}
              </button>
            ))}
          </div>
          {groups.map((g) => (
            <section key={`${subject.id}-${by}-${g.id}`} className="am-guide-group" aria-labelledby={`guide-group-${g.id}`}>
              <details open>
                <summary className="am-guide-group-head">
                  <div>
                    <h3 id={`guide-group-${g.id}`}>{g.name}</h3>
                    {g.where && <p className="am-guide-where">{g.where}</p>}
                    {g.blurb && <p>{g.blurb}</p>}
                  </div>
                  <ChevronDown className="am-guide-arrow" size={24} aria-hidden="true" />
                </summary>
                <ol className="am-guide-list">
                  {g.entries.map((e) => <Entry key={e.id} entry={e} by={by} tone={tones.get(e.topic.id) ?? 'slate'} />)}
                </ol>
              </details>
            </section>
          ))}
        </>
      )}
    </div>
  );
}
