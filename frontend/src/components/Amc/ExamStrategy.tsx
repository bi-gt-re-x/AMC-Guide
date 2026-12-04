/**
 * Your Exam Strategy (backend/amc/execution.py `strategy`): the one thing to
 * read before a contest. Four rows saying what to do with each part of the
 * paper, where the student stands, the biggest opportunity and the next action.
 * Shared by the Score Plan page and the Study Plan page (`more` links the first
 * from the second).
 */
import { Link } from 'react-router-dom';
import type { ExamStrategy, PlanZone } from '@/services/amc';

const ZONE: Record<ExamStrategy['rows'][number]['id'], PlanZone> = {
  secure: 'bank', solve: 'work', selective: 'sure', skip: 'skip',
};

export function StrategyCard({ strategy, more = false }: { strategy: ExamStrategy; more?: boolean }) {
  const { rows, position, opportunity, action } = strategy;
  const num = (v: number | null) => (v == null ? '—' : v);
  return (
    <section className="am-card am-st" aria-labelledby="exam-strategy">
      <div className="am-card-head">
        <h2 id="exam-strategy">Your Exam Strategy</h2>
        {more && <Link className="am-link" to="/score-plan">See why</Link>}
      </div>

      <table className="am-table am-st-table">
        <thead>
          <tr><th scope="col">Priority</th><th scope="col">Questions</th><th scope="col">Strategy</th></tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <th scope="row" className="am-st-name">
                <span><i className={`am-sp-dot is-${ZONE[r.id]}`} aria-hidden="true" />{r.name}</span>
              </th>
              <td className="am-st-questions">{r.questions}</td>
              <td>{r.strategy}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="am-st-facts">
        <div>
          <h3>Your current position</h3>
          <dl className="am-st-nums">
            <div><dt>Average score</dt><dd>{num(position.average)}</dd></div>
            <div><dt>Following this strategy</dt><dd>{num(position.estimate)}</dd></div>
            <div><dt>Target</dt><dd>{position.target}</dd></div>
          </dl>
        </div>
        <div>
          <h3>Your biggest opportunity</h3>
          <p>{opportunity.text}</p>
        </div>
        <div>
          <h3>Your next action</h3>
          <p>{action.text}</p>
          <div className="am-st-links">
            {action.links.map((l) => (
              <Link key={l.to} className="am-btn am-btn-sm" to={l.to} title={l.title}>{l.label}</Link>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
