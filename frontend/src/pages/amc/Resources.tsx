/**
 * Resources (/resources; it was /techniques, which still lands here), in two views:
 *
 * * **Formulas & techniques** (the default): every formula, identity and trick
 *   worth knowing for the AMC 10, AMC 12 and AIME, as one page to read through.
 *   Seven subjects, each running from the basics to the advanced tools
 *   (backend/amc/techniques.py), numbered in that order. Each is one row, the
 *   name and the gist, that opens its own page (Technique.tsx) with the
 *   formulas, an example and problems to try. The filter box narrows every
 *   subject at once to the entries whose name, formulas or tip mention the
 *   words typed; the level buttons keep one tier.
 * * **Contests, forums & books** (?view=links): the outside links in
 *   resourceLinks.ts, the official contests, past papers and solutions, mock
 *   contests and forums, practice sites and books, each with what it is for.
 */
import { useEffect, useMemo, useState } from 'react';
import { Link, useLocation, useSearchParams } from 'react-router-dom';
import { ErrorState, Loading } from '@/components';
import { MathText } from '@/components/Amc/MathText';
import { PageHeader } from '@/components/Amc/bits';
import { useApi, useDocumentTitle } from '@/hooks';
import { amc, type TechniqueEntry, type TechniqueSection, type TechniqueTier } from '@/services/amc';
import { RESOURCE_GROUPS, type ResourceLink } from './resourceLinks';
import '@/styles/amc.css';

/** Every word typed appears somewhere in the entry (its TeX included, so "binom" finds the binomial ones). */
function matches(query: string, e: TechniqueEntry): boolean {
  const words = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return true;
  const hay = [e.name, e.tip, ...e.formulas, e.technique?.name ?? '', e.example?.problem ?? ''].join(' ').toLowerCase();
  return words.every((w) => hay.includes(w));
}

function jump(id: string) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/** One technique as a row of the list: its number in the subject, name, the gist, and its problems. Opens its page. */
function Row({ entry }: { entry: TechniqueEntry }) {
  const t = entry.technique;
  return (
    <li>
      <Link className="am-tech-row" to={`/resources/${entry.id}`}>
        <span className="am-tech-num" aria-hidden="true">{entry.number}</span>
        <span className="am-tech-row-text">
          <strong>{entry.name}</strong>
          <MathText text={entry.tip} className="am-tech-row-tip" />
        </span>
        {t && t.problems > 0 && (
          <span className="am-tech-row-count" title={`${t.solved} of ${t.problems} solved`}>
            {t.problems} problem{t.problems === 1 ? '' : 's'}
          </span>
        )}
        <span className="am-tech-row-go" aria-hidden="true">›</span>
      </Link>
    </li>
  );
}

function Section({ section, tiers, tier, query }: {
  section: TechniqueSection; tiers: TechniqueTier[]; tier: number | null; query: string;
}) {
  // Numbered over the whole subject (entry.number), so the order easiest to hardest shows through a filter.
  const shown = section.entries.filter((entry) => (tier == null || entry.tier === tier) && matches(query, entry));
  if (!shown.length) return null;
  return (
    <section id={`tech-sec-${section.id}`} className="am-cat am-anchor am-tech-section">
      <div className="am-cat-head">
        <h2><i className={`am-dot am-tone-${section.color}`} aria-hidden="true" /> {section.name}</h2>
        <span className="am-muted am-tech-count">{section.entries.length} techniques</span>
        <p>{section.blurb}</p>
      </div>
      {tiers.map((t) => {
        const rows = shown.filter((entry) => entry.tier === t.tier);
        if (!rows.length) return null;
        return (
          <div key={t.tier} className="am-tech-tier">
            <h3 className="am-tech-tier-head">
              {t.name} <span>{t.blurb}</span>
            </h3>
            <ol className="am-tech-list">
              {rows.map((entry) => <Row key={entry.id} entry={entry} />)}
            </ol>
          </div>
        );
      })}
    </section>
  );
}

/** One outside link (or a page of AMC Guide): its name, who runs it, what it is for. */
function LinkCard({ link }: { link: ResourceLink }) {
  const title = link.url
    ? <a className="am-link" href={link.url} target="_blank" rel="noopener noreferrer">{link.name} <span aria-hidden="true">↗</span></a>
    : link.to ? <Link className="am-link" to={link.to}>{link.name}</Link> : <span>{link.name}</span>;
  return (
    <li className="am-res-link">
      <h3 className="am-res-link-name">{title}</h3>
      <p className="am-res-link-by am-muted">{link.by}</p>
      <p className="am-res-link-text">{link.description}</p>
      {link.note && <p className="am-res-link-note am-muted">{link.note}</p>}
    </li>
  );
}

function Links() {
  return (
    <>
      <nav className="am-tech-jump" aria-label="Kinds of link">
        {RESOURCE_GROUPS.map((g) => (
          <button key={g.id} type="button" className="am-chip" onClick={() => jump(`res-${g.id}`)}>{g.name}</button>
        ))}
      </nav>
      {RESOURCE_GROUPS.map((g) => (
        <section key={g.id} id={`res-${g.id}`} className="am-cat am-anchor am-tech-section">
          <div className="am-cat-head">
            <h2>{g.name}</h2>
            <p>{g.blurb}</p>
          </div>
          <ul className="am-res-links">
            {g.links.map((link) => <LinkCard key={link.name} link={link} />)}
          </ul>
        </section>
      ))}
    </>
  );
}

const VIEWS = [{ id: '', name: 'Formulas & techniques' }, { id: 'links', name: 'Contests, forums & books' }];

export default function Resources() {
  useDocumentTitle('Resources');
  const { data, error, loading, reload } = useApi(() => amc.techniques(), []);
  const [params, setParams] = useSearchParams();
  const [query, setQuery] = useState(params.get('q') ?? '');
  const tierParam = Number(params.get('level'));
  const tier = [1, 2, 3].includes(tierParam) ? tierParam : null;
  const view = params.get('view') === 'links' ? 'links' : '';

  const setParam = (key: string, value: string) => {
    const p = new URLSearchParams(params);
    if (value) p.set(key, value);
    else p.delete(key);
    setParams(p, { replace: true });
  };

  // From a technique's breadcrumb (/resources#tech-sec-algebra): its subject, once drawn.
  const { hash } = useLocation();
  const ready = Boolean(data);
  useEffect(() => {
    if (ready && hash) document.getElementById(decodeURIComponent(hash.slice(1)))?.scrollIntoView({ block: 'start' });
  }, [ready, hash]);

  const total = useMemo(() => data?.sections.reduce((n, s) => n + s.entries.length, 0) ?? 0, [data]);
  const visible = useMemo(
    () => (data?.sections ?? []).filter((s) => s.entries.some((e) => (tier == null || e.tier === tier) && matches(query, e))),
    [data, tier, query],
  );

  return (
    <div className="amc-page">
      <PageHeader title="Resources" kicker="Prep">
        <p>
          Every formula, identity and trick for the AMC 10, AMC 12 and AIME, by subject, from the basics you
          will use on every paper to the rarer tools of the late AMC 12 and the AIME. And the places beyond
          this site worth knowing: the official contests, past papers and their solutions, mock contests and
          forums, and the books.
        </p>
      </PageHeader>

      <div className="am-seg am-res-views" role="group" aria-label="Show">
        {VIEWS.map((v) => (
          <button key={v.id} type="button" className={view === v.id ? 'is-on' : ''} aria-pressed={view === v.id}
                  onClick={() => setParam('view', v.id)}>
            {v.name}
          </button>
        ))}
      </div>

      {view === 'links' && <Links />}
      {!view && loading && !data && <Loading label="Loading techniques" />}
      {!view && (error || (!loading && !data)) && <ErrorState message={error ?? 'Could not load the techniques.'} onRetry={reload} />}
      {!view && data && (
        <>
          <div className="am-topics-bar">
            <div className="am-seg" role="group" aria-label="Level">
              {[{ tier: 0, name: 'All' }, ...data.tiers].map((t) => {
                const on = (tier ?? 0) === t.tier;
                return (
                  <button key={t.tier} type="button" className={on ? 'is-on' : ''} aria-pressed={on}
                          onClick={() => setParam('level', t.tier ? String(t.tier) : '')}>
                    {t.name}
                  </button>
                );
              })}
            </div>
            <input className="am-input" type="search" value={query} aria-label="Filter techniques"
                   placeholder={`Filter ${total} formulas and tricks…`}
                   onChange={(e) => {
                     setQuery(e.target.value);
                     setParam('q', e.target.value.trim() ? e.target.value : '');
                   }} />
          </div>

          <nav className="am-tech-jump" aria-label="Subjects">
            {visible.map((s) => (
              <button key={s.id} type="button" className="am-chip" onClick={() => jump(`tech-sec-${s.id}`)}>
                <i className={`am-dot am-tone-${s.color}`} aria-hidden="true" /> {s.name}
              </button>
            ))}
          </nav>

          {!visible.length && <p className="am-muted">Nothing matches "{query}".</p>}
          {data.sections.map((s) => <Section key={s.id} section={s} tiers={data.tiers} tier={tier} query={query} />)}
        </>
      )}
    </div>
  );
}
