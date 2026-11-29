/**
 * What a rating comes to on each contest: one gauge per contest, a tube from
 * a blank paper to a perfect one (GET /api/amc/rating/scale), with the latest
 * A and B papers' cutoffs marked along it and a knob at the score the
 * account's rating is expected to get.
 *
 * Colour runs red to green with the score: the tube is red under the average
 * and green past the top 2.5%, and each cutoff's dot takes the colour of where
 * it sits. Every mark also carries its name, score and rating as text, so no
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

/** The rating that scores `score` on a real paper, read off the curve. */
export function ratingAt(score: number, curve: [number, number][]): number {
  const first = curve[0];
  const last = curve[curve.length - 1];
  if (!first || !last) return 0;
  if (score <= first[1]) return first[0];
  if (score >= last[1]) return last[0];
  for (let i = 1; i < curve.length; i += 1) {
    const [r0, s0] = curve[i - 1]!;
    const [r1, s1] = curve[i]!;
    if (score <= s1) return s1 === s0 ? r1 : r0 + ((score - s0) / (s1 - s0)) * (r1 - r0);
  }
  return last[0];
}

/** Each label's row above the gauge: the lowest row where it clears its neighbours. */
function rowsFor(spans: { from: number; to: number }[]): number[] {
  const rows: { from: number; to: number }[][] = [];
  return spans.map((span) => {
    let row = rows.findIndex((taken) => taken.every((t) => span.from > t.to + 8 || span.to < t.from - 8));
    if (row < 0) row = rows.push([]) - 1;
    rows[row]!.push(span);
    return row;
  });
}

const BULB = 18;        // the circle at each end
const TUBE = 16;        // the tube's thickness
const TICK = 11;        // a major tick; a minor one is half
const ROW = 32;         // one row of cutoff labels
const textWidth = (t: string) => t.length * 6.3 + 6;

/**
 * One contest as a gauge: a tube from a blank paper to a perfect one, red at
 * the bottom through amber to green at the top, a circle at either end, ticks
 * above and below, a mark at each cutoff and a knob where the rating lands.
 */
export function RatingScaleChart({ contest, rating }: { contest: RatingScaleContest; rating: number }) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [on, setOn] = useState<number | null>(null);
  const { level, max, curve, cutoffs, you } = contest;
  const left = 4 + BULB;
  const right = width - 4 - BULB;
  const x0 = left + BULB + 8;
  const x1 = right - BULB - 8;
  const x = (s: number) => x0 + (Math.max(0, Math.min(max, s)) / max) * (x1 - x0);
  const n = cutoffs.length;
  const tones = cutoffs.map((_, i) => scaleTone(n > 1 ? i / (n - 1) : 1));

  const labels = cutoffs.map((c) => {
    const head = `${c.label}${c.estimated ? ' (est.)' : ''} · ${fmt(c.score)}`;
    const sub = `rating ${c.rating.toFixed(1)}`;
    const w = Math.max(textWidth(head), textWidth(sub));
    const mid = Math.max(w / 2, Math.min(width - w / 2, x(c.score)));
    return { head, sub, mid, from: mid - w / 2, to: mid + w / 2 };
  });
  const rows = rowsFor(labels);
  const rowCount = Math.max(1, ...rows.map((r) => r + 1));
  const mid = rowCount * ROW + 30;                       // the tube's centre line
  const above = mid - TUBE / 2 - 3;
  const below = mid + TUBE / 2 + 3;
  const H = mid + 82;

  const step = level === 'AIME' ? 1 : 10;
  const majors = Array.from({ length: Math.round(max / step) + 1 }, (_, i) => i * step);
  const minors = majors.slice(1).flatMap((m) => [1, 2, 3, 4].map((k) => m - step + (k * step) / 5));
  const every = (x1 - x0) / majors.length >= 32 ? 1 : 3;
  const youX = x(you);
  const numbered = majors.filter((m, i) => i % every === 0 && Math.abs(x(m) - youX) > 16);

  const gid = `am-rs-${level.replace(/\s/g, '')}`;
  const stops = cutoffs.map((c, i) => ({ offset: (x(c.score) - left) / (right - left), color: tones[i] ?? 'var(--am-good)' }));
  const hovered = on == null ? null : { score: on, rating: ratingAt(on, curve) };

  function point(clientX: number, el: SVGSVGElement) {
    const box = el.getBoundingClientRect();
    const px = ((clientX - box.left) / box.width) * width;
    const s = ((px - x0) / (x1 - x0)) * max;
    setOn(Math.round(Math.max(0, Math.min(max, s)) / (level === 'AIME' ? 0.5 : 1.5)) * (level === 'AIME' ? 0.5 : 1.5));
  }

  return (
    <figure className="am-an-chart am-rs-chart" ref={ref} onMouseLeave={() => setOn(null)}>
      <svg width={width} height={H} role="img"
           aria-label={`${level}: a gauge from 0 to ${max} with the latest papers' cutoffs marked. `
             + `Your rating ${rating.toFixed(1)} is expected to score ${fmt(you)}, ${landing(you, cutoffs)}.`}
           onMouseMove={(e) => point(e.clientX, e.currentTarget)}>
        <defs>
          <linearGradient id={gid} gradientUnits="objectBoundingBox" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0" stopColor="var(--am-bad)" />
            {stops.map((s, i) => <stop key={i} offset={Math.max(0, Math.min(1, s.offset))} stopColor={s.color} />)}
            <stop offset="1" stopColor="var(--am-good)" />
          </linearGradient>
        </defs>

        {/* The tube, with a circle at either end. */}
        <rect className="am-rs-tube-edge" x={left - 2} y={mid - TUBE / 2 - 2} width={right - left + 4} height={TUBE + 4} rx={TUBE / 2 + 2} />
        <circle className="am-rs-tube-edge" cx={left} cy={mid} r={BULB + 2} />
        <circle className="am-rs-tube-edge" cx={right} cy={mid} r={BULB + 2} />
        <rect x={left} y={mid - TUBE / 2} width={right - left} height={TUBE} rx={TUBE / 2} style={{ fill: `url(#${gid})` }} />
        <circle className="am-rs-bulb" cx={left} cy={mid} r={BULB} style={{ fill: 'var(--am-bad)' }} />
        <circle className="am-rs-bulb" cx={right} cy={mid} r={BULB} style={{ fill: 'var(--am-good)' }} />

        {/* Ticks above and below: one per point (or ten on the AMC), four between. */}
        {[...majors.map((m) => ({ m, len: TICK, major: true })), ...minors.map((m) => ({ m, len: TICK / 2, major: false }))].map(({ m, len, major }) => (
          <g key={`${major ? 'M' : 'm'}${m}`} className={major ? 'am-rs-tick is-major' : 'am-rs-tick'}>
            <line x1={x(m)} x2={x(m)} y1={above} y2={above - len} />
            <line x1={x(m)} x2={x(m)} y1={below} y2={below + len} />
          </g>
        ))}
        {numbered.map((m) => (
          <text key={m} className="am-an-axis" x={x(m)} y={below + TICK + 13} textAnchor="middle">{m}</text>
        ))}

        {/* A mark at each cutoff, a leader up to its name, score and rating. */}
        {cutoffs.map((c, i) => {
          const cx = x(c.score);
          const l = labels[i]!;
          const ty = 14 + (rowCount - 1 - (rows[i] ?? 0)) * ROW;
          return (
            <g key={c.key} className="am-rs-cut">
              <line className="am-rs-leader" x1={l.mid} x2={cx} y1={ty + 20} y2={above - TICK - 6} />
              <line className="am-rs-mark" x1={cx} x2={cx} y1={above - TICK - 4} y2={below + 2} />
              <circle className="am-rs-mark-dot" cx={cx} cy={above - TICK - 6} r={4} style={{ fill: tones[i] }} />
            </g>
          );
        })}
        {/* The labels over every leader, so no line runs through one. */}
        {cutoffs.map((c, i) => {
          const l = labels[i]!;
          const ty = 14 + (rowCount - 1 - (rows[i] ?? 0)) * ROW;
          return (
            <g key={c.key} className="am-rs-cut-text">
              <text className="am-rs-cut-label" x={l.mid} y={ty} textAnchor="middle">{l.head}</text>
              <text className="am-rs-cut-sub" x={l.mid} y={ty + 13} textAnchor="middle">{l.sub}</text>
            </g>
          );
        })}

        {hovered && (
          <g>
            <line className="am-an-guide" x1={x(hovered.score)} x2={x(hovered.score)} y1={above - TICK} y2={below + TICK} />
            <circle className="am-rs-hover" cx={x(hovered.score)} cy={mid} r={5} />
          </g>
        )}

        {/* Where the rating lands. */}
        <line className="am-rs-you-line" x1={youX} x2={youX} y1={mid + 9} y2={H - 26} />
        <circle className="am-rs-you" cx={youX} cy={mid} r={8} />
        <text className="am-an-dot-label am-rs-you-label" x={Math.max(40, Math.min(width - 40, youX))} y={H - 10} textAnchor="middle">
          You · {fmt(you)} · rating {rating.toFixed(1)}
        </text>
        <rect className="am-an-hit" x={x0 - 6} y={0} width={x1 - x0 + 12} height={H} fill="transparent" />
      </svg>
      <figcaption className="am-an-readout" aria-live="polite">
        {hovered
          ? `${fmt(hovered.score)} on the latest ${level} papers takes a rating of about ${hovered.rating.toFixed(1)}: ${landing(hovered.score, cutoffs)}.`
          : `At your rating, ${rating.toFixed(1)}: about ${fmt(you)} on the latest ${level} papers, ${landing(you, cutoffs)}. Point along the gauge for the rating any score takes.`}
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
      <caption>The rating each takes, on the latest A and B papers</caption>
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
