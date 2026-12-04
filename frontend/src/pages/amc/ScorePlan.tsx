/**
 * Score Plan: how to sit the paper, not only what to practice
 * (backend/amc/scoreplan.py), in three levels, one at a time:
 *
 *   1. What should I do?     Your Exam Strategy, read in ten seconds. Always open.
 *   2. Why should I do it?   Score, what keeps going wrong, the paper, the rules.
 *   3. Show me the details   Topics, subjects, each mock, how it is worked out.
 *
 * Levels 2 and 3 fold (`Level`); nothing is left out, only put away.
 *
 * The AMC rewards strategy: 6 for a right answer, 1.5 for a blank, nothing for
 * a wrong one. So the page says, for this student and this goal, what the goal
 * takes, which positions on the paper are their points (bank), which to work,
 * which to answer only if sure, and where a blank beats a guess, with the
 * minutes each stretch gets from their own pace. Every timed sitting is then
 * read against the plan they had that day: what guessing cost, and which
 * banked problems got away. Below the paper: how far the goal is in right
 * answers from where the plan puts them now, the rules for the day with what
 * each has cost in their own sittings, and the sittings' totals before the
 * sittings one by one.
 *
 * With practice alone it shows the positions and no score; a timed sitting
 * draws the plan at the level shown under the clock and adds what following it
 * scores (backend/amc/mockscore.py: practice alone is not a score).
 */
import { useState, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { ErrorState, Loading } from '@/components';
import { CategoryDot, Empty, PageHeader } from '@/components/Amc/bits';
import { ConfidenceCard, ExecutionCard } from '@/components/Amc/Execution';
import { StrategyCard } from '@/components/Amc/ExamStrategy';
import { PlanStrip, span, zoneLabel } from '@/components/Amc/ScorePlan';
import { useApi, useDocumentTitle } from '@/hooks';
import { amc, shortDate, type Level as Contest, type ScorePlan as Plan, type ScorePlanPayload } from '@/services/amc';
import '@/styles/amc.css';

const LEVELS: Contest[] = ['AMC 10', 'AMC 12', 'AIME'];

export default function ScorePlan() {
  useDocumentTitle('Score Plan');
  const [level, setLevel] = useState<Contest | null>(null);
  const [goal, setGoal] = useState<number | null>(null);
  const { data, error, loading, refreshing, reload } = useApi(
    () => amc.scorePlan(level ?? undefined, goal ?? undefined), [level, goal]);

  if (loading && !data) return <Loading label="Drawing your plan" />;
  if (error || !data) return <ErrorState message={error ?? 'Could not load your score plan.'} onRetry={reload} />;

  const plan = data.plan;
  const pick = (next: Contest) => {
    setLevel(next);
    setGoal(null);
  };

  return (
    <div className={`amc-page${refreshing ? ' is-refreshing' : ''}`}>
      <PageHeader kicker={`${plan.level} · goal ${plan.goal}`} title="Score Plan"
                  actions={<Link className="am-btn am-btn-primary" to="/mock-contests">Sit a mock</Link>}>
        <p>
          What to do on contest day, and what to fix first.
        </p>
      </PageHeader>

      <div className="am-sp-controls">
        <div className="am-seg" role="group" aria-label="Contest">
          {LEVELS.map((l) => (
            <button key={l} type="button" className={plan.level === l ? 'is-on' : ''} onClick={() => pick(l)}>{l}</button>
          ))}
        </div>
        <div className="am-sp-goals" role="group" aria-label="Goal">
          <span className="am-muted">Goal</span>
          {goalsFor(plan, data.default_goal).map((g) => (
            <button key={g} type="button" className={`am-chip${plan.goal === g ? ' is-on' : ''}`}
                    aria-pressed={plan.goal === g} onClick={() => setGoal(g)}
                    title={g === plan.qualify ? 'The AIME qualifying score' : g === data.default_goal ? 'Your goal' : undefined}>
              {g}{g === plan.qualify ? ' · AIME' : ''}
            </button>
          ))}
        </div>
      </div>

      {plan.ready ? data.strategy && <StrategyCard strategy={data.strategy} /> : (
        <section className="am-card" style={{ marginBottom: 16 }}>
          <Empty title="Answer a few problems first">
            The plan is drawn from your level, and that takes {plan.needed} answers (you have {plan.answered}).
            {' '}<Link className="am-link" to="/problems">Try some problems</Link> or{' '}
            <Link className="am-link" to="/mock-contests">sit a mock</Link>. What {plan.goal} takes is below already.
          </Empty>
        </section>
      )}

      <Fold title="Why should I do it?" hint="Your score, your mistakes, and your chance on each question"
            open={!plan.ready}>
        {plan.ready && <Projection plan={plan} />}
        {data.execution && <ExecutionCard found={data.execution} onSaved={reload} />}
        {data.confidence && <ConfidenceCard found={data.confidence} />}
        {plan.ready && <Paper plan={plan} />}
        <div className="am-grid am-grid-2 am-sp-pair">
          <Arithmetic plan={plan} />
          <Rules plan={plan} sittings={data.sittings} />
        </div>
      </Fold>

      <Fold title="Show me the details" hint="Topics, subjects, each mock, and how your score is worked out">
        {(plan.topics?.length ?? 0) > 0 && <TopicLadder plan={plan} />}
        {(plan.subjects?.length ?? 0) > 0 && <SubjectGrid plan={plan} />}
        <Sittings data={data} />
        {plan.ready && <Model plan={plan} />}
      </Fold>
    </div>
  );
}

/** A level of the page, put away until it is asked for. */
function Fold({ title, hint, open = false, children }: { title: string; hint: string; open?: boolean; children: ReactNode }) {
  return (
    <details className="am-st-fold" open={open || undefined}>
      <summary>
        <span className="am-st-fold-title">{title}</span>
        <span className="am-muted am-st-fold-hint">{hint}</span>
      </summary>
      <div className="am-st-fold-body">{children}</div>
    </details>
  );
}

/** The goals offered: the contest's list, with the student's own goal in it. */
function goalsFor(plan: Plan, mine: number) {
  const out = [...plan.goals];
  if (!out.includes(mine)) out.push(mine);
  if (!out.includes(plan.goal)) out.push(plan.goal);
  return out.sort((a, b) => a - b);
}

/** What the plan scores, and its chance of the goal. */
function Projection({ plan }: { plan: Plan }) {
  const fromSittings = plan.source === 'sittings';
  return (
    <section className="am-card am-sp-lead">
      <div className="am-card-head"><h2>Your score</h2></div>
      <p className="am-sp-headline">{plan.headline}</p>
      {fromSittings && plan.expected != null && (
        <dl className="am-sp-stats">
          <div><dt>Following the plan</dt><dd>≈ {plan.expected}</dd></div>
          {plan.range && <div><dt>Likely</dt><dd>{plan.range[0]}–{plan.range[1]}</dd></div>}
          <div><dt>Chance of {plan.goal}</dt><dd>{Math.round((plan.chance ?? 0) * 100)}%</dd></div>
          {plan.level !== 'AIME' && plan.answer_all != null && (
            <div><dt>Answering everything</dt><dd>≈ {plan.answer_all}</dd></div>
          )}
        </dl>
      )}
    </section>
  );
}

/** How the score and the level behind the plan are worked out. */
function Model({ plan }: { plan: Plan }) {
  const fromSittings = plan.source === 'sittings';
  return (
    <section className="am-card">
      <div className="am-card-head"><h2>How this is worked out</h2></div>
      <p className="am-muted am-sp-source">
        {fromSittings
          ? `Drawn at the level your ${plan.sittings === 1 ? 'timed sitting' : `${plan.sittings} timed sittings`} showed: ${plan.theta} on the 1–12 scale.`
          : `Drawn at your practice level, ${plan.theta} on the 1–12 scale. A timed mock draws it at the level you show under the clock, and adds what it scores.`}
        {fromSittings && plan.reading && ` ${readingText(plan.reading)}`}
      </p>
      {fromSittings && plan.spread && plan.range && (
        <p className="am-muted am-sp-why">{spreadText(plan, plan.spread)}</p>
      )}
    </section>
  );
}

/** The paper, number by number: the chance on each and the minutes each stretch gets. */
function Paper({ plan }: { plan: Plan }) {
  return (
    <section className="am-card">
      <div className="am-card-head">
        <h2>Your paper</h2>
        <span className="am-muted" style={{ fontSize: 12 }}>Your chance on a typical problem at each number of the paper</span>
      </div>
      <PlanStrip positions={plan.positions ?? []} aime={plan.level === 'AIME'} />
      <ul className="am-sp-stretches">
        {(plan.stretches ?? []).map((s) => (
          <li key={s.from} className={`is-${s.zone}`}>
            <i className={`am-sp-dot is-${s.zone}`} aria-hidden="true" />
            <div>
              <p className="am-sp-stretch-head">
                <strong>{s.label}</strong>
                <span className="am-sp-span">{span(s.from, s.to)}</span>
              </p>
              <p className="am-sp-means">{s.means}</p>
            </div>
            <div className="am-sp-stretch-side">
              <span>{s.low === s.high ? `${s.low}%` : `${s.low}–${s.high}%`}</span>
              {s.zone !== 'skip' && <span className="am-muted">~{s.minutes} min</span>}
            </div>
          </li>
        ))}
      </ul>
      <p className="am-muted am-sp-foot">
        Planned: {plan.minutes} of {plan.limit} minutes,{' '}
        {plan.pace_answers && plan.pace_answers >= 3
          ? `at your own pace (from ${plan.pace_answers} timed answers).`
          : 'at contest pace until you have more timed answers.'}
        {' '}Expect about {plan.expected_right} right.
      </p>
    </section>
  );
}

/** How the level was read from the sittings: scores, and which problems were right. */
function readingText(r: NonNullable<Plan['reading']>) {
  const scores = `Their scores, each put on the latest A and B papers for how hard its own paper was, show ${r.scores}.`;
  if (!r.answers) return scores;
  if (r.shift > 0) {
    return `${scores} Which problems you got right, each at its own difficulty, lifts that by ${r.shift}: harder ones right, and easier ones missed, read as slips.`;
  }
  if (r.shift < 0) {
    return `${scores} Which problems you got right, each at its own difficulty, lowers that by ${Math.abs(r.shift)}.`;
  }
  return `${scores} Read problem by problem at each one’s difficulty, your right answers are the ones a score like yours usually has, so that is where it stays.`;
}

/** Why the likely range is as wide as it is, in a sentence or two. */
function spreadText(plan: Plan, s: NonNullable<Plan['spread']>) {
  const n = plan.level === 'AIME' ? 15 : 25;
  const parts = [
    `the luck of ${n} problems (±${s.luck})`,
    `how sure your level is from ${s.sittings === 1 ? 'one sitting' : `${s.sittings} sittings`} (±${s.level})`,
    `how hard the year’s paper is (±${s.paper})`,
  ];
  if (s.form) parts.push(`your own swing from one sitting to the next (±${s.form})`);
  const last = parts.pop();
  const day = s.form == null
    ? ' After three sittings it also counts how much you swing from one to the next.'
    : s.form === 0 ? ' Your sittings swing no more than the luck of the problems makes them.' : '';
  return `Eight sittings in ten land in that range. It is that wide because of ${parts.join(', ')} and ${last}.${day}`;
}

/** How far up the paper each topic is worth working: the topics in rows, furthest first. */
function TopicLadder({ plan }: { plan: Plan }) {
  const topics = plan.topics ?? [];
  const typical = plan.work_to ?? 0;
  const rows: { to: number; topics: typeof topics }[] = [];
  for (const t of topics) {
    const last = rows[rows.length - 1];
    if (last && last.to === t.work_to) last.topics.push(t);
    else rows.push({ to: t.work_to, topics: [t] });
  }
  return (
    <section className="am-card">
      <div className="am-card-head">
        <h2>How far to take each topic</h2>
        <span className="am-muted" style={{ fontSize: 12 }}>The last number worth working out, at your level in it</span>
      </div>
      <ol className="am-sp-ladder">
        {rows.map((r) => (
          <li key={r.to} className={r.to === typical ? 'is-typical' : r.to > typical ? 'is-further' : 'is-sooner'}>
            <div className="am-sp-ladder-to">
              <strong>{r.to ? `Through #${r.to}` : 'Not yet'}</strong>
              <span className="am-muted">
                {r.to === typical ? 'as a typical problem' : r.to > typical ? `${r.to - typical} further` : `${typical - r.to} sooner`}
              </span>
            </div>
            <div className="am-sp-ladder-topics">
              {r.topics.map((t) => (
                <Link key={t.id} className="am-tag" to={`/topics/${t.id}`}
                      title={`${t.answers} answers; ${t.offset >= 0 ? '+' : ''}${t.offset} against your overall level. Answer if sure through #${t.answer_to}.`}>
                  <CategoryDot category={t.subject} />{t.name}
                </Link>
              ))}
            </div>
          </li>
        ))}
      </ol>
      <p className="am-muted am-sp-foot">
        On the day, a problem’s topic is plain from reading it. Past the number its row says, answer only if you are
        sure, or once you have cut it to three choices. Topics with fewer than 8 answers go as a typical problem does.
      </p>
    </section>
  );
}

/** The paper by subject: each number's zone for a problem in that subject. */
function SubjectGrid({ plan }: { plan: Plan }) {
  const aime = plan.level === 'AIME';
  const subjects = plan.subjects ?? [];
  const numbers = subjects[0]?.cells.map((c) => c.number) ?? [];
  return (
    <section className="am-card">
      <div className="am-card-head">
        <h2>By subject</h2>
        <span className="am-muted" style={{ fontSize: 12 }}>What to do with each number, by what the problem is about</span>
      </div>
      <div className="am-sp-grid" style={{ ['--sp-n' as string]: numbers.length }}>
        <span className="am-sp-grid-corner" />
        {numbers.map((n) => <span key={n} className="am-sp-grid-num">{n}</span>)}
        {subjects.map((s) => <SubjectRow key={s.id} s={s} aime={aime} />)}
      </div>
      <ul className="am-sp-legend">
        {(['bank', 'work', 'sure', 'later', 'skip'] as const).map((z) => (
          <li key={z}><i className={`am-sp-dot is-${z}`} aria-hidden="true" />{zoneLabel(z, aime)}</li>
        ))}
      </ul>
    </section>
  );
}

function SubjectRow({ s, aime }: { s: NonNullable<Plan['subjects']>[number]; aime: boolean }) {
  const lean = !s.told ? `${s.answers} answer${s.answers === 1 ? '' : 's'}, so as a typical problem`
    : s.offset === 0 ? 'at your level' : `${Math.abs(s.offset)} ${s.offset > 0 ? 'above' : 'below'} your level`;
  return (
    <>
      <div className={`am-sp-grid-name${s.told ? '' : ' is-untold'}`}>
        <span className="am-sp-grid-title"><CategoryDot category={s.id} />{s.name}</span>
        <span className="am-sp-grid-sub">
          {s.work_to ? `Work through #${s.work_to}` : 'Nothing to work yet'} ·{' '}
          <span title="Your level in it against your overall level">{lean}</span>
        </span>
      </div>
      {s.cells.map((c) => (
        <span key={c.number} className={`am-sp-grid-cell is-${c.zone}`}
              title={`#${c.number} in ${s.name}: ${zoneLabel(c.zone, aime)}, about ${Math.round(c.chance * 100)}% for you`} />
      ))}
    </>
  );
}

/** Where the student is against what the goal takes, in right answers: the
 *  plan's expected count now, the goal's, and the level each needs. */
function Distance({ plan }: { plan: Plan }) {
  const need = plan.arithmetic[0]?.right;
  const now = plan.expected_right;
  if (need == null || now == null || !plan.ready) return null;
  const more = Math.max(0, Math.ceil(need - now));
  const at = (v: number) => `${Math.min(100, (v / plan.count) * 100)}%`;
  return (
    <div className="am-sp-distance">
      <div className="am-sp-distance-bar" aria-hidden="true">
        <i style={{ width: at(now) }} />
        <b style={{ left: at(need) }} />
      </div>
      <div className="am-sp-distance-labels">
        <span>About {Math.round(now * 10) / 10} right now</span>
        <span>{need} for {plan.goal}</span>
      </div>
      <p className="am-sp-means" style={{ margin: 0 }}>
        {more
          ? <>That is {more} more right answer{more === 1 ? '' : 's'} on a typical paper
              {plan.needs != null && plan.theta != null ? <>, a level of about {plan.needs} against your {plan.theta}</> : null}.
              {' '}<Link className="am-link" to="/analytics">See where the points are</Link>.</>
          : <>Your plan already reaches it on a typical paper. Keep the bank sure.</>}
      </p>
    </div>
  );
}

function Arithmetic({ plan }: { plan: Plan }) {
  const aime = plan.level === 'AIME';
  return (
    <section className="am-card">
      <div className="am-card-head"><h2>What {plan.goal} takes</h2></div>
      <Distance plan={plan} />
      {aime ? (
        <p className="am-sp-means" style={{ marginTop: 0 }}>
          {plan.arithmetic[0]?.right} right answers. No penalty on the AIME: a blank and a wrong answer both score 0,
          so put an answer on every problem.
        </p>
      ) : (
        <>
          <table className="am-table am-sp-table">
            <thead><tr><th className="num">Right</th><th className="num">Wrong</th><th className="num">Blank</th><th className="num">Score</th></tr></thead>
            <tbody>
              {plan.arithmetic.map((r) => (
                <tr key={r.wrong}>
                  <td className="num"><strong>{r.right}</strong></td>
                  <td className="num">{r.wrong}</td>
                  <td className="num">{r.blank}</td>
                  <td className="num am-muted">{r.score}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="am-sp-means">Each wrong answer is 1.5 points below a blank, so every three of them cost you one right answer.</p>
        </>
      )}
      {plan.needs != null ? (
        // Said already, beside the student's own count, when the plan has one.
        !(plan.ready && plan.expected_right != null) && (
          <p className="am-muted" style={{ margin: '8px 0 0', fontSize: 13 }}>
            On a typical paper that’s a level of about {plan.needs} on the 1–12 scale
            {plan.theta != null ? `; your plan is drawn at ${plan.theta}.` : '.'}
          </p>
        )
      ) : (
        <p className="am-muted" style={{ margin: '8px 0 0', fontSize: 13 }}>That needs a perfect paper.</p>
      )}
    </section>
  );
}

/** The numbers that came up most often in a list of sittings' numbers, as "#14, #22". */
function often(lists: number[][], top = 3) {
  const count = new Map<number, number>();
  for (const n of lists.flat()) count.set(n, (count.get(n) ?? 0) + 1);
  return [...count.entries()].sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, top)
    .map(([n]) => `#${n}`).join(', ');
}

/**
 * On the day: the rules, each with what it has cost in this student's own
 * sittings (guesses where a blank paid more, banked problems that got away),
 * and the minutes the plan gives each stretch.
 */
function Rules({ plan, sittings }: { plan: Plan; sittings: ScorePlanPayload['sittings'] }) {
  const aime = plan.level === 'AIME';
  const bank = plan.stretches?.find((s) => s.zone === 'bank');
  const skip = plan.stretches?.find((s) => s.zone === 'skip');
  const mine = sittings.filter((s) => s.review.level === plan.level);
  const n = mine.length;
  const guessed = mine.filter((s) => s.review.lost_guessing > 0);
  const lostGuessing = mine.reduce((t, s) => t + s.review.lost_guessing, 0);
  const slipped = mine.filter((s) => s.review.lost_slips > 0);
  const lostSlips = mine.reduce((t, s) => t + s.review.lost_slips, 0);
  const of = (k: number) => `${k} of your ${n} sitting${n === 1 ? '' : 's'}`;

  const bankHead = bank ? `Check ${span(bank.from, bank.to)} before moving on.` : 'Check the early ones.';
  const bankCost = !n ? null : slipped.length
    ? `Slips there cost you ${lostSlips} points in ${of(slipped.length)}, most often on ${often(slipped.map((s) => s.review.slips.map((x) => x.number)))}.`
    : 'None of them has got away in your sittings yet.';
  const rules: { head: string; body: string; cost: string | null; good?: boolean }[] = aime
    ? [
        { head: 'Answer every problem.', body: 'A wrong answer costs nothing, so a blank is a point you never had a chance at.', cost: null },
        { head: bankHead, body: `They are your score${bank?.minutes ? `: give them about ${bank.minutes} minutes` : ''}.`, cost: bankCost, good: !slipped.length },
        { head: 'Stop chasing at the end.', body: 'Time spent on the last problems pays less than time checking the ones you can do.', cost: null },
      ]
    : [
        { head: bankHead, body: `A slip there costs 6 points, as much as missing the hardest problem${bank?.minutes ? `. Give them about ${bank.minutes} minutes` : ''}.`, cost: bankCost, good: !slipped.length },
        {
          head: 'Never guess blind.',
          body: `A guess among five is worth 1.2 points on average; a blank is a sure 1.5${skip ? `, so leave ${span(skip.from, skip.to)} blank unless you can cut it` : ''}.`,
          cost: !n ? null : guessed.length
            ? `Guessing cost you ${lostGuessing} points in ${of(guessed.length)}, most often on ${often(guessed.map((s) => s.review.guesses))}.`
            : 'You haven’t lost a point to guessing in your sittings.',
          good: !guessed.length,
        },
        { head: 'Cut it to three, then guess.', body: 'One in three is worth 2 points on average, more than the blank. One in four is a tie.', cost: null },
      ];
  return (
    <section className="am-card">
      <div className="am-card-head">
        <h2>On the day</h2>
        <span className="am-muted" style={{ fontSize: 12 }}>{n ? `with what each cost in your ${n} sitting${n === 1 ? '' : 's'}` : 'the rules that move a score'}</span>
      </div>
      <ol className="am-sp-rules">
        {rules.map((r) => (
          <li key={r.head}>
            <strong>{r.head}</strong> {r.body}
            {r.cost && <span className={`am-sp-rule-cost${r.good ? ' is-good' : ''}`}>{r.cost}</span>}
          </li>
        ))}
      </ol>
      {!n && (
        <p className="am-muted am-card-note">
          <Link className="am-link" to="/mock-contests">Sit a mock</Link> and each rule shows what it cost you.
        </p>
      )}
    </section>
  );
}

/** A points loss as it reads: −4.5, or 0 for none (never −0). */
const minus = (v: number) => (v ? `−${v}` : '0');

const avg = (xs: number[]) => Math.round((xs.reduce((a, b) => a + b, 0) / Math.max(1, xs.length)) * 10) / 10;

function Sittings({ data }: { data: ScorePlanPayload }) {
  const aime = data.plan.level === 'AIME';
  const list = data.sittings;
  const max = data.plan.max || 150;
  const lostGuessing = list.reduce((t, s) => t + s.review.lost_guessing, 0);
  const lostSlips = list.reduce((t, s) => t + s.review.lost_slips, 0);
  return (
    <section className="am-card">
      <div className="am-card-head">
        <h2>Your sittings against the plan</h2>
        <span className="am-muted" style={{ fontSize: 12 }}>Each read against the plan you had that day</span>
      </div>
      {list.length > 0 && (
        <>
          <dl className="am-sp-sum">
            <div><dt>Scored, on average</dt><dd>{avg(list.map((s) => s.review.score))}</dd></div>
            <div><dt>Played to the plan</dt><dd>{avg(list.map((s) => s.review.banked_score))}</dd></div>
            {!aime && <div><dt>Lost guessing</dt><dd className={lostGuessing ? 'is-bad' : ''}>{minus(lostGuessing)}</dd></div>}
            <div><dt>Lost on banked</dt><dd className={lostSlips ? 'is-bad' : ''}>{minus(lostSlips)}</dd></div>
          </dl>
          <p className="am-muted am-sp-sum-note">
            {lostGuessing + lostSlips > 0
              ? `Across ${list.length} sitting${list.length === 1 ? '' : 's'}, playing to the plan would have added ${lostGuessing + lostSlips} points, about ${avg(list.map((s) => s.review.banked_score - s.review.score))} a sitting, without solving anything new.`
              : 'Every sitting went to plan: the points from here come from solving more, not from how you sit it.'}
            {' '}On each bar, the solid part is what you scored, the striped part what the plan would have added, and the tick is your goal.
          </p>
        </>
      )}
      {list.length ? (
        <ul className="am-sp-sittings">
          {list.map((s) => {
            const r = s.review;
            const left = Math.max(0, r.banked_score - r.score);
            return (
              <li key={s.id}>
                <div className="am-sp-sitting-head">
                  <Link className="am-link" to={`/mocks/${s.id}`}>{s.name}</Link>
                  <span className="am-muted">{shortDate(s.at)}</span>
                </div>
                <div className="am-sp-sitting-bar" role="img"
                     aria-label={`${r.score} scored of ${max}; ${left} more played to the plan; goal ${r.goal}`}>
                  <i style={{ width: `${(r.score / max) * 100}%` }} />
                  {left > 0 && <b style={{ width: `${(left / max) * 100}%` }} />}
                  <u style={{ left: `${Math.min(100, (r.goal / max) * 100)}%` }} />
                </div>
                <div className="am-sp-sitting-nums">
                  <span><b>{r.score}</b> scored</span>
                  {!aime && <span className={r.lost_guessing ? 'is-bad' : ''}>{minus(r.lost_guessing)} guessing</span>}
                  <span className={r.lost_slips ? 'is-bad' : ''}>{minus(r.lost_slips)} on banked problems</span>
                  <span><b>{r.banked_score}</b> to plan</span>
                </div>
                <p className="am-sp-means">{r.headline}</p>
              </li>
            );
          })}
        </ul>
      ) : (
        <p className="am-muted" style={{ margin: 0, fontSize: 13 }}>
          No timed {data.plan.level} sittings yet. <Link className="am-link" to="/mock-contests">Sit a mock</Link>, and
          its report shows what guessing and slips cost you.
        </p>
      )}
    </section>
  );
}
