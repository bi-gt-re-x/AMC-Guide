/**
 * The score plan's pieces (backend/amc/scoreplan.py), shared by the Score Plan
 * page, a mock's report and a contest's cover page.
 *
 * - `PlanStrip`: the paper as a row of cells, one per problem, coloured by
 *   what the plan says to do with it.
 * - `ZoneTag`: one problem's zone, on a report row.
 * - `CoverPlan`: the plan in a line before a sitting starts.
 */
import { Link } from 'react-router-dom';
import type { PlanStretch, PlanZone, ScorePlan } from '@/services/amc';

export const ZONE_LABEL: Record<PlanZone, string> = {
  bank: 'Bank it',
  work: 'Work it',
  sure: 'Only if sure',
  later: 'If there’s time',
  skip: 'Leave blank',
};

export function zoneLabel(zone: PlanZone, aime: boolean) {
  return zone === 'skip' && aime ? 'Last, then guess' : ZONE_LABEL[zone];
}

export function span(from: number, to: number) {
  return from === to ? `#${from}` : `#${from}–${to}`;
}

export function PlanStrip({ positions, aime }: { positions: NonNullable<ScorePlan['positions']>; aime: boolean }) {
  return (
    <ol className="am-sp-strip" aria-label="The paper, problem by problem">
      {positions.map((p) => (
        <li key={p.number} className={`am-sp-cell is-${p.zone}`}
            title={`#${p.number}: ${zoneLabel(p.zone, aime)}, about ${Math.round(p.chance * 100)}% for you`}>
          <span className="am-sp-num">{p.number}</span>
          <span className="am-sp-pct">{Math.round(p.chance * 100)}%</span>
        </li>
      ))}
    </ol>
  );
}

export function ZoneTag({ zone, aime }: { zone: PlanZone; aime: boolean }) {
  return <span className={`am-sp-tag is-${zone}`} title="What your score plan said for this problem">{zoneLabel(zone, aime)}</span>;
}

/** The stretches in a line each: "Bank it #1–12 · about 22 min". */
export function CoverPlan({ stretches, goal }: { stretches: Pick<PlanStretch, 'zone' | 'label' | 'from' | 'to' | 'minutes'>[]; goal: number }) {
  return (
    <div className="am-sp-cover">
      <p className="am-sp-cover-head">
        Your plan for {goal}
        <Link className="am-link" to="/score-plan">Score Plan</Link>
      </p>
      <ul>
        {stretches.map((s) => (
          <li key={s.from}>
            <i className={`am-sp-dot is-${s.zone}`} aria-hidden="true" />
            <span className="am-sp-cover-span">{span(s.from, s.to)}</span>
            <span>{s.label}</span>
            {s.minutes > 0 && s.zone !== 'skip' && <span className="am-muted">~{s.minutes} min</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}
