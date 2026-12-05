/**
 * One technique's page (/techniques/:id), opened from the list on Techniques.tsx:
 * its formulas, when to use it, a worked example with the solution folded away
 * until asked for, and, for one of the bank's
 * techniques, a few of its problems to try and the way to all of them. The
 * techniques before and after it in its subject are a click away at the foot.
 */
import { Link, useParams } from 'react-router-dom';
import { ErrorState, Loading } from '@/components';
import { MathText } from '@/components/Amc/MathText';
import { Difficulty, PageHeader } from '@/components/Amc/bits';
import { useApi, useDocumentTitle } from '@/hooks';
import { amc } from '@/services/amc';
import '@/styles/amc.css';

export default function Technique() {
  const { techniqueId = '' } = useParams();
  const { data, error, loading, reload } = useApi(() => amc.technique(techniqueId), [techniqueId]);
  useDocumentTitle(data?.entry.name ?? 'Technique');
  if (loading && !data) return <Loading label="Loading technique" />;
  if (error || !data) {
    return (
      <div className="amc-page">
        <nav className="am-tech-crumbs"><Link to="/techniques" className="am-link">← Techniques</Link></nav>
        <ErrorState message={error ?? 'Could not load this technique.'} onRetry={reload} />
      </div>
    );
  }

  const { entry, section, tier, tries, previous, next } = data;
  const t = entry.technique;
  return (
    <div className="amc-page">
      <nav className="am-tech-crumbs" aria-label="Breadcrumb">
        <Link to="/techniques" className="am-link">Techniques</Link>
        <span aria-hidden="true">/</span>
        <Link to={`/techniques#tech-sec-${section.id}`} className="am-link">{section.name}</Link>
      </nav>
      <PageHeader
        kicker={`${section.name} · ${entry.number} of ${section.count}`}
        title={entry.name}
        actions={t && t.problems > 0 ? (
          <Link className="am-btn am-btn-primary" to={`/problems?technique=${encodeURIComponent(t.id)}`}>
            All {t.problems} problems
          </Link>
        ) : undefined}
      >
        <p className="am-tech-level">
          <span className="am-tech-tier-chip">
            <i className={`am-dot am-tone-${section.color}`} aria-hidden="true" /> {tier.name}
          </span>{' '}
          {tier.blurb}
          {t && t.problems > 0 && <> You have solved {t.solved} of its {t.problems} problems.</>}
        </p>
      </PageHeader>

      <section className="am-tech-block" aria-labelledby="tech-formulas">
        <h2 id="tech-formulas">The formulas</h2>
        <div className="am-tech-formulas">
          {entry.formulas.map((f) => <MathText key={f} text={f} as="div" className="am-tech-formula" />)}
        </div>
      </section>

      <section className="am-tech-block" aria-labelledby="tech-when">
        <h2 id="tech-when">When to use it</h2>
        <MathText text={entry.tip} as="p" className="am-tech-tip" />
      </section>

      {entry.example && (
        <section className="am-tech-block" aria-labelledby="tech-example">
          <h2 id="tech-example">Example</h2>
          <div className="am-tech-example">
            <MathText text={entry.example.problem} as="p" className="am-tech-example-problem" />
            <details className="am-tech-solution">
              <summary>Show the solution</summary>
              <ol className="am-tech-steps">
                {entry.example.steps.map((step) => <li key={step}><MathText text={step} /></li>)}
              </ol>
              <p className="am-tech-answer">Answer: <MathText text={entry.example.answer} /></p>
            </details>
          </div>
        </section>
      )}

      {tries.length > 0 && (
        <section className="am-tech-block" aria-labelledby="tech-try">
          <h2 id="tech-try">Try it on these</h2>
          <ol className="am-tech-tries">
            {tries.map((p) => (
              <li key={p.id}>
                <Link to={`/problems/${p.id}`} className="am-tech-try">
                  <span className="am-tech-try-meta">
                    <strong>{p.short}</strong>
                    <span className="am-muted">{p.source}</span>
                    {p.rating != null && <Difficulty value={p.rating} rating={p.rating} />}
                    {p.solved && <span className="am-tech-solved">Solved</span>}
                  </span>
                  <span className="am-tech-try-preview">{p.preview}</span>
                </Link>
              </li>
            ))}
          </ol>
        </section>
      )}

      <nav className="am-tech-pager" aria-label="More in this subject">
        {previous ? (
          <Link to={`/techniques/${previous.id}`} className="am-tech-pager-link">
            <small>← Easier</small><span>{previous.name}</span>
          </Link>
        ) : <span />}
        {next ? (
          <Link to={`/techniques/${next.id}`} className="am-tech-pager-link is-next">
            <small>Harder →</small><span>{next.name}</span>
          </Link>
        ) : <span />}
      </nav>
    </div>
  );
}
