/**
 * Guide (/guide), under Practice: what to learn and in what order, from the
 * first problems of an AMC 10 to the last ones of an AIME (backend/amc/guide.py).
 * One subject at a time, each at its own address (/guide/:subject), algebra
 * first and at /guide itself. The old `?subject=` addresses still land.
 *
 * The same entries three ways (?by=): by difficulty, the eight levels in order;
 * by subtopic, each running from its easiest entry to its hardest; and by
 * technique, under the name each has on the formula sheet. Every entry opens
 * its own page (/guide/:subject/:entry, pages/amc/GuideEntry.tsx): the idea
 * explained, the worked example, practice sets and problems.
 *
 * Each group is a card that folds under its own heading, open to begin with. A
 * subtopic has one colour wherever it shows in its subject (topicTones).
 */
import { useMemo } from 'react';
import { Link, Navigate, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import {
  BookOpen, Calculator, ChartNoAxesColumn, ChevronDown, ChevronRight, Scale, Sigma, Triangle, type LucideIcon,
} from 'lucide-react';
import { ErrorState, Loading } from '@/components';
import { MathText } from '@/components/Amc/MathText';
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

/** One entry: a row that opens its own page, with the first thing it teaches under its name. */
function Entry({ entry, by, tone, subject }: { entry: GuideEntry; by: By; tone: string; subject: string }) {
  return (
    <li>
      <Link to={`/guide/${subject}/${entry.id}`} className="am-guide-entry" id={`guide-${entry.id}`}>
        <span className="am-guide-entry-text">
          <MathText text={entry.name} className="am-guide-name" />
          {entry.learn[0] && <MathText text={entry.learn[0]} className="am-guide-gist" />}
        </span>
        <span className="am-guide-tags">
          {by !== 'topic' && <span className={`am-guide-tag am-tone-${tone}`}>{entry.topic.name}</span>}
          {by !== 'level' && <span className="am-guide-tag">Level {entry.level}</span>}
        </span>
        <ChevronRight className="am-guide-arrow" size={20} aria-hidden="true" />
      </Link>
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
  const { subjectId } = useParams();
  const { data, error, loading, reload } = useApi(() => amc.guide(), []);
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const by = VIEWS.find((v) => v.id === params.get('by'))?.id ?? 'level';
  const subject = data?.subjects.find((s) => s.id === subjectId) ?? data?.subjects[0];
  useDocumentTitle(subjectId && subject ? `Guide: ${subject.name}` : 'Guide');
  const tones = useMemo(() => topicTones(subject?.entries ?? []), [subject]);
  const groups = useMemo(() => (data && subject ? grouped(subject, data.levels, by) : []), [data, subject, by]);

  // The old address of a subject, ?subject=, lands on its own.
  const old = params.get('subject');
  if (old && !subjectId) {
    const rest = new URLSearchParams(params);
    rest.delete('subject');
    const query = rest.toString();
    return <Navigate to={`/guide/${old}${query ? `?${query}` : ''}`} replace />;
  }
  // A subject the Guide does not have goes back to the first.
  if (data && subjectId && !data.subjects.some((s) => s.id === subjectId)) return <Navigate to="/guide" replace />;

  /** Each subject is its own page, and keeps the way it is sorted. */
  const openSubject = (id: string) => navigate({ pathname: `/guide/${id}`, search: params.toString() });
  /** The first way of sorting is the plain address. */
  const sortBy = (next: By) => {
    const p = new URLSearchParams(params);
    if (next === 'level') p.delete('by');
    else p.set('by', next);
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
            Pick a subject, then open an entry for its own page: the idea explained, a worked example, practice
            sets and problems.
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
                        aria-pressed={s.id === subject.id} onClick={() => openSubject(s.id)}>
                  <Glyph size={20} aria-hidden="true" /> {s.name}
                </button>
              );
            })}
          </div>
          <div className="am-guide-head">
            <h2><i className={`am-dot am-tone-${subject.color}`} aria-hidden="true" /> {subject.name}</h2>
            <p>{subject.blurb}</p>
          </div>
          <div className="am-guide-views" role="group" aria-label="Sort by">
            {VIEWS.map((v) => (
              <button key={v.id} type="button" className={`am-guide-pill${by === v.id ? ' is-on' : ''}`}
                      aria-pressed={by === v.id} onClick={() => sortBy(v.id)}>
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
                  {g.entries.map((e) => (
                    <Entry key={e.id} entry={e} by={by} tone={tones.get(e.topic.id) ?? 'slate'} subject={subject.id} />
                  ))}
                </ol>
              </details>
            </section>
          ))}
        </>
      )}
    </div>
  );
}
