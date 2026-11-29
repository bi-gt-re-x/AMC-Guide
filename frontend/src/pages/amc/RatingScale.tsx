/**
 * "What does my rating correspond to scorewise?", opened from the rating on
 * the dashboard. For the AMC 10, the AMC 12 and the AIME: the score a student
 * at each rating is expected to get, the latest A and B papers'
 * cutoffs (the average, the top 25%, 10%, 5% and 2.5%, and the AIME cutoff),
 * where the account's rating lands, and the rating each cutoff takes
 * (GET /api/amc/rating/scale, components/Amc/RatingScale.tsx).
 */
import { Link } from 'react-router-dom';
import { ErrorState, Loading } from '@/components';
import { PageHeader, ratingMakeup } from '@/components/Amc/bits';
import { landing, RatingCutoffTable, RatingScaleChart } from '@/components/Amc/RatingScale';
import { useApi, useDocumentTitle } from '@/hooks';
import { amc } from '@/services/amc';
import '@/styles/amc.css';

export const RATING_SCALE_TITLE = 'What does my rating correspond to scorewise?';

export default function RatingScale() {
  useDocumentTitle('Your rating, scorewise');
  const { data, error, loading, refreshing, reload } = useApi(() => amc.ratingScale(), []);

  if (loading && !data) return <Loading label="Lining up the cutoffs" />;
  if (error || !data) return <ErrorState message={error ?? 'Could not load the rating scale.'} onRetry={reload} />;

  const { rating } = data;
  // The contest the student is aiming at first, then the other two.
  const contests = [...data.contests].sort((a, b) => Number(b.level === data.target) - Number(a.level === data.target));

  return (
    <div className={`amc-page${refreshing ? ' is-refreshing' : ''}`}>
      <nav className="am-muted" style={{ fontSize: 13, marginBottom: 12 }}>
        <Link to="/dashboard" className="am-link">← Dashboard</Link>
      </nav>
      <PageHeader kicker={`Your rating · ${rating.value.toFixed(1)} / 12`} title={RATING_SCALE_TITLE}>
        <p>
          Each gauge runs from a blank paper on the left to a perfect one on the right. The knob is the score a student
          at your rating is expected to get, answering wherever the chance beats leaving it blank. The marks are the
          cutoffs on the latest A and B papers the MAA has published results for, averaged, each with the rating it
          takes. Every score you have logged or sat is first put on those papers for how hard its own paper was: an
          official paper from the MAA's published figures, an AMC Guide mock from its problems' ratings.
        </p>
        <p className="am-muted">{ratingMakeup(rating)}</p>
      </PageHeader>

      <div className="am-rs-grid">
        {contests.map((c) => (
          <section key={c.level} className="am-card am-rs-card" aria-label={c.level}>
            <div className="am-card-head">
              <h2>{c.level}</h2>
              <span className="am-muted">out of {c.max}</span>
            </div>
            <p className="am-muted am-rs-from">Cutoffs from the {c.papers.join(' and ')}</p>
            <p className="am-rs-land">
              You land at about <strong>{c.you}</strong>: {landing(c.you, c.cutoffs)}.
            </p>
            <RatingScaleChart contest={c} rating={rating.value} />
          </section>
        ))}
      </div>

      <section className="am-card">
        <RatingCutoffTable scale={data} />
        <p className="am-muted am-rs-notes">
          Each cell is the rating, then the score: the average of the latest A and B papers. The AIME cutoff is fixed
          at 100 on the AMC 10 and 85 on the AMC 12 since 2026. The AIME publishes no top 25% or top 10%, so those
          two are estimated between its average and its top 5%. The next paper will run a few points either way, and
          a sitting goes a little better or worse than any rating says.
        </p>
      </section>
    </div>
  );
}
