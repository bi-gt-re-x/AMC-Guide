/**
 * What keeps going wrong (backend/amc/execution.py `analysis`), and how sure
 * against how often right (backend/amc/confidence.py).
 *
 * - `ExecutionCard`: the biggest weakness, what to change, the points lost to
 *   each kind of error, and every recent miss with its topic, error type and
 *   cost. A miss with no error type yet can be given one here.
 * - `ConfidenceCard`: the three marks, the topics where they mislead, and the
 *   answers to look at again.
 */
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Meter } from '@/components/Amc/bits';
import { amc, type ConfidenceAnalysis, type ExecutionAnalysis, type ExecutionMistake, type MissReasonId } from '@/services/amc';

/** Misses shown before "Show all". */
const SHOWN = 8;
const CHANGE = { up: 'Improving', down: 'Slipping', same: 'No change' } as const;

function ErrorType({ m, onSaved }: { m: ExecutionMistake; onSaved: () => void }) {
  const [value, setValue] = useState<MissReasonId | ''>(m.type ?? '');
  const [error, setError] = useState('');
  async function save(next: MissReasonId | '') {
    const before = value;
    setValue(next);
    setError('');
    try {
      const reply = await amc.mockMissReason(m.mock_id, m.number, next);
      if (reply.success) {
        onSaved();
        return;
      }
      setError(reply.message);
    } catch {
      setError('Could not save that. Try again.');
    }
    setValue(before);
  }
  return (
    <>
      <select className={`am-input am-ex-select${value ? '' : ' is-empty'}`} value={value}
              aria-label={`Error type for #${m.number}, ${m.mock}`}
              onChange={(e) => void save(e.target.value as MissReasonId | '')}>
        <option value="">Choose error type</option>
        {m.choices.map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}
      </select>
      {error && <span className="am-error" role="alert">{error}</span>}
    </>
  );
}

export function ExecutionCard({ found, onSaved }: { found: ExecutionAnalysis; onSaved: () => void }) {
  const [all, setAll] = useState(false);
  const list = all ? found.mistakes : found.mistakes.slice(0, SHOWN);
  const top = Math.max(1, ...found.types.map((t) => t.lost));
  return (
    <section className="am-card" aria-labelledby="execution">
      <div className="am-card-head">
        <h2 id="execution">Execution Analysis</h2>
        {found.sittings > 0 && (
          <span className="am-muted am-ex-sub">From your last {found.sittings === 1 ? 'mock' : `${found.sittings} mocks`}</span>
        )}
      </div>
      {!found.sittings ? (
        <p className="am-muted am-ex-none">
          <Link className="am-link" to="/mock-contests">Sit a mock</Link>, and this shows where your points went.
        </p>
      ) : (
        <>
          <p className="am-ex-title">{found.title}</p>
          <p className="am-ex-body">{found.body}</p>
          {found.summary && <p className="am-ex-body">{found.summary}</p>}

          {found.advice.length > 0 && (
            <>
              <h3 className="am-ex-h">Recommended adjustments</h3>
              <ol className="am-ex-advice">
                {found.advice.map((a) => (
                  <li key={a.text}>{a.text}{a.to && <> <Link className="am-link" to={a.to}>{a.label}</Link></>}</li>
                ))}
              </ol>
            </>
          )}

          {found.types.length > 0 && (
            <>
              <h3 className="am-ex-h">Points lost by error type</h3>
              <div className="am-bars">
                {found.types.map((t) => (
                  <div key={t.id} className="am-bar-row">
                    <span>{t.label}</span>
                    <span className="am-muted">{t.count} · −{t.lost}</span>
                    <Meter value={t.lost / top} tone="bad" />
                  </div>
                ))}
              </div>
            </>
          )}

          {found.trends.length > 0 && (
            <>
              <h3 className="am-ex-h">Right answers by subject</h3>
              <ul className="am-ex-trends">
                {found.trends.map((t) => (
                  <li key={t.id}>
                    <strong>{t.name}</strong>
                    <span>{t.before}% → {t.now}%</span>
                    <span className={`am-ex-change is-${t.change}`}>{CHANGE[t.change]}</span>
                  </li>
                ))}
              </ul>
              <p className="am-muted am-ex-foot">Your earlier mocks, then your newer ones.</p>
            </>
          )}

          {found.mistakes.length > 0 && (
            <>
              <h3 className="am-ex-h">Your mistakes</h3>
              {found.unmarked.count > 0 && (
                <p className="am-ex-foot">
                  {found.unmarked.count} {found.unmarked.count === 1 ? 'mistake has' : 'mistakes have'} no error type yet.
                  Choose one for each to sharpen this advice.
                </p>
              )}
              <div className="am-table-wrap">
                <table className="am-table am-ex-table">
                  <thead>
                    <tr><th scope="col">Problem</th><th scope="col">Topic</th><th scope="col">Error type</th><th scope="col" className="num">Lost points</th></tr>
                  </thead>
                  <tbody>
                    {list.map((m) => (
                      <tr key={`${m.mock_id}-${m.number}`}>
                        <td>
                          <Link className="am-link" to={`/problems/${m.problem_id}`}>#{m.number}</Link>
                          <span className="am-ex-mock">{m.mock}{m.result === 'blank' ? ' · blank' : ''}</span>
                        </td>
                        <td>{m.topic_name}</td>
                        <td><ErrorType m={m} onSaved={onSaved} /></td>
                        <td className="num">{m.lost}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {found.mistakes.length > SHOWN && (
                <button type="button" className="am-btn am-btn-sm am-ex-all" onClick={() => setAll(!all)}>
                  {all ? 'Show fewer' : `Show all ${found.mistakes.length}`}
                </button>
              )}
            </>
          )}
        </>
      )}
    </section>
  );
}

export function ConfidenceCard({ found }: { found: ConfidenceAnalysis }) {
  return (
    <section className="am-card" aria-labelledby="confidence">
      <div className="am-card-head"><h2 id="confidence">Confidence</h2></div>
      {found.ready ? (
        <>
          <p className="am-ex-title">{found.headline}</p>
          <p className="am-ex-body">{found.advice}</p>
        </>
      ) : (
        <p className="am-ex-body">
          When you answer a problem, mark how sure you are. After {found.needed} marked answers, this shows whether
          your confidence matches your results. You have {found.tagged}.
        </p>
      )}
      {found.tagged > 0 && (
        <ul className="am-ex-trends">
          {found.levels.map((l) => (
            <li key={l.id}>
              <strong>{l.label}</strong>
              <span>{l.count ? `${l.right} of ${l.count} right` : 'None yet'}</span>
              <span className="am-muted">{l.accuracy == null ? '' : `${l.accuracy}%`}</span>
            </li>
          ))}
        </ul>
      )}
      {found.topics.length > 0 && (
        <>
          <h3 className="am-ex-h">Topics where your confidence is off</h3>
          <ul className="am-ex-trends">
            {found.topics.map((t) => (
              <li key={t.id}>
                <strong><Link className="am-link" to={`/topics/${t.id}`}>{t.name}</Link></strong>
                <span>{t.right}% right</span>
                <span className={`am-ex-change is-${t.kind === 'over' ? 'down' : 'up'}`}>
                  {t.kind === 'over' ? 'Too confident' : 'Better than you think'}
                </span>
              </li>
            ))}
          </ul>
        </>
      )}
      {found.recheck.length > 0 && (
        <>
          <h3 className="am-ex-h">Reconsider these</h3>
          <p className="am-ex-foot">You were certain, but the answer was wrong.</p>
          <div className="am-st-links">
            {found.recheck.map((p) => (
              <Link key={p.id} className="am-btn am-btn-sm" to={`/problems/${p.id}`}>{p.short} · {p.topic_name}</Link>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
