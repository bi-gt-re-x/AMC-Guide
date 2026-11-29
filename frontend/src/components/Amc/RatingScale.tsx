/**
 * What a rating comes to on each contest: one chart per contest of the score a
 * student at each rating is expected to get on a typical recent paper
 * (GET /api/amc/rating/scale), with that paper's cutoffs across it and the
 * account's rating marked on the curve.
 *
 * Colour runs red to green with the score: the curve is red under the
 * average and green past the top 2.5%, and each cutoff line takes the colour
 * of where it sits. Every line also carries its name and score as text, so no
 * reading depends on telling red from green.
 */
import { useState } from 'react';
import { useWidth } from './AnalyticsCharts';
import { type RatingCutoff, type RatingScale, type RatingScaleContest } from '@/services/amc';

const fmt = (v: number) => (Number.isInteger(v) ? String(v) : (Math.round(v * 10) / 10).toFixed(1).replace(/\.0$/, ''));

/** Red, through amber, to green: `t` from 0 (the lowest cutoff) to 1 (the highest). */
export function scaleTone(t: number): string {
  const f = Math.max(0, Math.min(1, t));
  return f <= 0.5
    ? `color-mix(in oklab, var(--am-warn) ${Math.round(f * 200)}%, var(--am-bad))`
    : `color-mix(in oklab, var(--am-good) ${Math.round((f - 0.5) * 200)}%, var(--am-warn))`;
}

/** A cutoff in a sentence: "the top 10%", "the AIME cutoff". */
const named = (c: RatingCutoff) => `the ${c.key === 'aime' ? c.label : c.label.toLowerCase()}`;

/** Where a score sits among the cutoffs, in words. */
export function landing(score: number, cutoffs: RatingCutoff[]): string {
  const passed = cutoffs.filter((c) => score >= c.score);
  const next = cutoffs.find((c) => score < c.score);
  const top = passed[passed.length - 1];
  if (!top) return next ? `below ${named(next)} (${fmt(next.score)})` : '';
  if (!next) return `past ${named(top)} (${fmt(top.score)})`;
  return `past ${named(top)} (${fmt(top.score)}), ${fmt(Math.round((next.score - score) * 10) / 10)} short of ${named(next)} (${fmt(next.score)})`;
}

/** Labels at least this far apart; a label pushed off its line gets a leader. */
const LABEL_GAP = 15;

function placeLabels(ys: number[], top: number, bottom: number): number[] {
  const order = ys.map((y, i) => ({ y, i })).sort((a, b) => b.y - a.y);   // lowest on screen first
  const placed = new Array<number>(ys.length);
  let last = Infinity;
  for (const { y, i } of order) {
    const at = Math.min(y, last - LABEL_GAP, bottom);
    placed[i] = at;
    last = at;
  }
  // Pushed past the top: shift the stack back down as a whole.
  const highest = Math.min(...placed);
  if (highest < top) return placed.map((y) => y + (top - highest));
  return placed;
}

export function RatingScaleChart({ contest, rating }: { contest: RatingScaleContest; rating: number }) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [on, setOn] = useState<number | null>(null);
  const { level, max, curve, cutoffs, you } = contest;
  const H = 300;
  const pad = { l: 44, r: 150, t: 16, b: 38 };
  const iw = Math.max(10, width - pad.l - pad.r);
  const ih = H - pad.t - pad.b;
  const x = (r: number) => pad.l + (r / 12) * iw;
  const y = (s: number) => pad.t + ih - (s / max) * ih;
  const path = curve.map(([r, s], i) => `${i ? 'L' : 'M'}${x(r).toFixed(1)},${y(s).toFixed(1)}`).join(' ');
  const ticks = level === 'AIME' ? [0, 3, 6, 9, 12, 15] : [0, 30, 60, 90, 120, 150];
  const n = cutoffs.length;
  const tones = cutoffs.map((_, i) => scaleTone(n > 1 ? i / (n - 1) : 1));
  const labelY = placeLabels(cutoffs.map((c) => y(c.score)), pad.t + 6, pad.t + ih);
  const gid = `am-rs-${level.replace(/\s/g, '')}`;
  // The curve's colour by height: each cutoff's colour from its score up.
  const stops = cutoffs.map((c, i) => ({ offset: 1 - c.score / max, color: tones[i] ?? 'var(--am-good)' }));
  const active = on == null ? null : curve[on] ?? null;

  function nearest(clientX: number, el: SVGSVGElement) {
    const box = el.getBoundingClientRect();
    const px = ((clientX - box.left) / box.width) * width;
    const r = Math.max(0, Math.min(12, ((px - pad.l) / iw) * 12));
    setOn(Math.round(r / 0.25));
  }

  return (
    <figure className="am-an-chart am-rs-chart" ref={ref} onMouseLeave={() => setOn(null)}>
      <svg width={width} height={H} role="img"
           aria-label={`${level}: expected score on a typical paper at each rating from 0 to 12. `
             + `Your rating ${rating.toFixed(1)} is expected to score ${fmt(you)}, ${landing(you, cutoffs)}.`}
           onMouseMove={(e) => nearest(e.clientX, e.currentTarget)}>
        <defs>
          <linearGradient id={gid} gradientUnits="userSpaceOnUse" x1="0" y1={pad.t} x2="0" y2={pad.t + ih}>
            <stop offset="0" stopColor="var(--am-good)" />
            {[...stops].reverse().map((s, i) => <stop key={i} offset={Math.max(0, Math.min(1, s.offset))} stopColor={s.color} />)}
            <stop offset="1" stopColor="var(--am-bad)" />
          </linearGradient>
        </defs>
        {ticks.map((t) => (
          <g key={t}>
            <line className="am-an-grid" x1={pad.l} x2={pad.l + iw} y1={y(t)} y2={y(t)} />
            <text className="am-an-axis" x={pad.l - 10} y={y(t)} textAnchor="end" dominantBaseline="middle">{t}</text>
          </g>
        ))}
        {[0, 2, 4, 6, 8, 10, 12].map((r) => (
          <text key={r} className="am-an-axis" x={x(r)} y={H - 18} textAnchor="middle">{r}</text>
        ))}
        <text className="am-an-axis" x={pad.l + iw / 2} y={H - 2} textAnchor="middle">Rating (out of 12)</text>

        {cutoffs.map((c, i) => {
          const ly = y(c.score);
          const at = labelY[i] ?? ly;
          return (
            <g key={c.key}>
              <line className="am-rs-cut" x1={pad.l} x2={pad.l + iw} y1={ly} y2={ly} style={{ stroke: tones[i] }} />
              {Math.abs(at - ly) > 1 && (
                <line className="am-rs-leader" x1={pad.l + iw} x2={pad.l + iw + 8} y1={ly} y2={at} />
              )}
              <line className="am-rs-key" x1={pad.l + iw + 10} x2={pad.l + iw + 22} y1={at} y2={at} style={{ stroke: tones[i] }} />
              <text className="am-rs-cut-label" x={pad.l + iw + 26} y={at} dominantBaseline="middle">
                {c.label}{c.estimated ? ' (est.)' : ''} · {fmt(c.score)}
              </text>
            </g>
          );
        })}

        <path className="am-rs-curve" d={path} style={{ stroke: `url(#${gid})` }} />

        {active && (
          <g>
            <line className="am-an-guide" x1={x(active[0])} x2={x(active[0])} y1={pad.t} y2={pad.t + ih} />
            <circle className="am-rs-hover" cx={x(active[0])} cy={y(active[1])} r={4} />
          </g>
        )}
        <line className="am-rs-you-line" x1={x(rating)} x2={x(rating)} y1={y(you)} y2={pad.t + ih} />
        <circle className="am-rs-you" cx={x(rating)} cy={y(you)} r={6} />
        <text className="am-an-dot-label am-rs-you-label" x={x(rating)} y={y(you) - 14} textAnchor={rating > 10 ? 'end' : 'middle'}>
          You · {fmt(you)}
        </text>
        <rect className="am-an-hit" x={pad.l} y={pad.t} width={iw} height={ih} fill="transparent" />
      </svg>
      <figcaption className="am-an-readout" aria-live="polite">
        {active
          ? `Rating ${active[0].toFixed(2).replace(/0$/, '')} → about ${fmt(active[1])} on a typical ${level} paper, ${landing(active[1], cutoffs)}.`
          : `At your rating, ${rating.toFixed(1)}: about ${fmt(you)} on a typical ${level} paper, ${landing(you, cutoffs)}. Point along the curve for any other rating.`}
      </figcaption>
    </figure>
  );
}

/** The rating each cutoff takes, contest by contest: the charts as a table. */
export function RatingCutoffTable({ scale }: { scale: RatingScale }) {
  const rows: { key: string; label: string }[] = [];
  for (const c of scale.contests) {
    for (const cut of c.cutoffs) {
      const key = cut.key === 'hr' || cut.key === 'top5' ? 'top5' : cut.key;
      if (!rows.some((r) => r.key === key)) rows.push({ key, label: cut.label });
    }
  }
  const order = ['mean', 'top25', 'top10', 'aime', 'top5', 'top2_5'];
  rows.sort((a, b) => order.indexOf(a.key) - order.indexOf(b.key));
  const find = (c: RatingScaleContest, key: string) =>
    c.cutoffs.find((cut) => cut.key === key || (key === 'top5' && (cut.key === 'hr' || cut.key === 'top5')));
  const mine = scale.rating.value;
  return (
    <table className="am-rs-table">
      <caption>The rating each takes, on a typical recent paper</caption>
      <thead>
        <tr>
          <th scope="col">Cutoff</th>
          {scale.contests.map((c) => <th key={c.level} scope="col">{c.level}</th>)}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.key}>
            <th scope="row">{row.label}</th>
            {scale.contests.map((c) => {
              const cut = find(c, row.key);
              if (!cut) return <td key={c.level} className="am-muted">—</td>;
              const reached = mine >= cut.rating;
              return (
                <td key={c.level}>
                  <strong>{cut.rating.toFixed(1)}</strong>
                  <span className="am-muted"> · {fmt(cut.score)}{cut.estimated ? ' est.' : ''}</span>
                  {reached && <span className="am-rs-reached"> ✓ reached</span>}
                </td>
              );
            })}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
