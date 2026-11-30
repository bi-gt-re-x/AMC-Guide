/**
 * Score Plan: how to sit the paper, not only what to practice
 * (backend/amc/scoreplan.py).
 *
 * The AMC rewards strategy: 6 for a right answer, 1.5 for a blank, nothing for
 * a wrong one. So the page says, for this student and this goal, what the goal
 * takes, which positions on the paper are their points (bank), which to work,
 * which to answer only if sure, and where a blank beats a guess, with the
 * minutes each stretch gets from their own pace. Every timed sitting is then
 * read against the plan they had that day: what guessing cost, and which
 * banked problems got away.
 *
 * With practice alone it shows the positions and no score; a timed sitting
 * draws the plan at the level shown under the clock and adds what following it
 * scores (backend/amc/mockscore.py: practice alone is not a score).
 */
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ErrorState, Loading } from '@/components';
import { CategoryDot, Empty, PageHeader } from '@/components/Amc/bits';
import { PlanStrip, span, zoneLabel } from '@/components/Amc/ScorePlan';
import { useApi, useDocumentTitle } from '@/hooks';
import { amc, shortDate, type Level, type ScorePlan as Plan, type ScorePlanPayload } from '@/services/amc';
import '@/styles/amc.css';

const LEVELS: Level[] = ['AMC 10', 'AMC 12', 'AIME'];

export default function ScorePlan() {
  useDocumentTitle('Score Plan');
  const [level, setLevel] = useState<Level | null>(null);
  const [goal, setGoal] = useState<number | null>(null);
  const { data, error, loading, refreshing, reload } = useApi(
    () => amc.scorePlan(level ?? undefined, goal ?? undefined), [level, goal]);

  if (loading && !data) return <Loading label="Drawing your plan" />;
  if (error || !data) return <ErrorState message={error ?? 'Could not load your score plan.'} onRetry={reload} />;

  const plan = data.plan;
  const pick = (next: Level) => {
    setLevel(next);
    setGoal(null);
  };

  return (
    <div className={`amc-page${refreshing ? ' is-refreshing' : ''}`}>
      <PageHeader kicker={`${plan.level} · goal ${plan.goal}`} title="Score Plan"
                  actions={<Link className="am-btn am-btn-primary" to="/mock-contests">Sit a mock</Link>}>
        <p>
          How to sit the paper: which problems are your points, which to work, and where a blank beats a guess.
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

      {plan.ready ? <Ready plan={plan} /> : (
        <section className="am-card" style={{ marginBottom: 16 }}>
          <Empty title="Answer a few problems first">
            The plan is drawn from your level, and that takes {plan.needed} answers (you have {plan.answered}).
            {' '}<Link className="am-link" to="/problems">Try some problems</Link> or{' '}
            <Link className="am-link" to="/mock-contests">sit a mock</Link>. What {plan.goal} takes is below already.
          </Empty>
        </section>
      )}

      <div className="am-grid am-grid-2" style={{ marginBottom: 16 }}>
        <Arithmetic plan={plan} />
        <Rules plan={plan} />
      </div>

      <Sittings data={data} />
    </div>
  );
}

/** The goals offered: the contest's list, with the student's own goal in it. */
function goalsFor(plan: Plan, mine: number) {
  const out = [...plan.goals];
  if (!out.includes(mine)) out.push(mine);
  if (!out.includes(plan.goal)) out.push(plan.goal);
  return out.sort((a, b) => a - b);
}

function Ready({ plan }: { plan: Plan }) {
  const aime = plan.level === 'AIME';
  const positions = plan.positions ?? [];
  const stretches = plan.stretches ?? [];
  const fromSittings = plan.source === 'sittings';
  return (
    <>
      <section className="am-card am-sp-lead" style={{ marginBottom: 16 }}>
        <p className="am-sp-headline">{plan.headline}</p>
        <p className="am-muted am-sp-source">
          {fromSittings
            ? `Drawn at the level your ${plan.sittings === 1 ? 'timed sitting' : `${plan.sittings} timed sittings`} showed: ${plan.theta} on the 1–12 scale.`
            : `Drawn at your practice level, ${plan.theta} on the 1–12 scale. A timed mock draws it at the level you show under the clock, and adds what it scores.`}
        </p>
        {fromSittings && plan.expected != null && (
          <dl className="am-sp-stats">
            <div><dt>Following the plan</dt><dd>≈ {plan.expected}</dd></div>
            {plan.range && <div><dt>Likely</dt><dd>{plan.range[0]}–{plan.range[1]}</dd></div>}
            <div><dt>Chance of {plan.goal}</dt><dd>{Math.round((plan.chance ?? 0) * 100)}%</dd></div>
            {!aime && plan.answer_all != null && (
              <div><dt>Answering everything</dt><dd>≈ {plan.answer_all}</dd></div>
            )}
          </dl>
        )}
        {fromSittings && plan.spread && plan.range && (
          <p className="am-muted am-sp-why">{spreadText(plan, plan.spread)}</p>
        )}
      </section>

      {(plan.topics?.length ?? 0) > 0 && <TopicLadder plan={plan} />}
      {(plan.subjects?.length ?? 0) > 0 && <SubjectGrid plan={plan} />}

      <section className="am-card" style={{ marginBottom: 16 }}>
        <div className="am-card-head">
          <h2>Your paper</h2>
          <span className="am-muted" style={{ fontSize: 12 }}>Your chance on a typical problem at each number of the paper</span>
        </div>
        <PlanStrip positions={positions} aime={aime} />
        <ul className="am-sp-stretches">
          {stretches.map((s) => (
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
    </>
  );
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
    <section className="am-card" style={{ marginBottom: 16 }}>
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
    <section className="am-card" style={{ marginBottom: 16 }}>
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

function Arithmetic({ plan }: { plan: Plan }) {
  const aime = plan.level === 'AIME';
  return (
    <section className="am-card">
      <div className="am-card-head"><h2>What {plan.goal} takes</h2></div>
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
        <p className="am-muted" style={{ margin: '8px 0 0', fontSize: 13 }}>
          On a typical paper that’s a level of about {plan.needs} on the 1–12 scale
          {plan.theta != null ? `; your plan is drawn at ${plan.theta}.` : '.'}
        </p>
      ) : (
        <p className="am-muted" style={{ margin: '8px 0 0', fontSize: 13 }}>That needs a perfect paper.</p>
      )}
    </section>
  );
}

function Rules({ plan }: { plan: Plan }) {
  const aime = plan.level === 'AIME';
  const bank = plan.stretches?.find((s) => s.zone === 'bank');
  const rules = aime
    ? [
        ['Answer every problem.', 'A wrong answer costs nothing, so a blank is a point you never had a chance at.'],
        ['The first ones are your score.', bank ? `${span(bank.from, bank.to)} are yours: check each one before moving on.` : 'Check each early answer before moving on.'],
        ['Stop chasing at the end.', 'Time spent on the last problems pays less than time checking the ones you can do.'],
      ]
    : [
        ['Never guess blind.', 'A guess among five is right one time in five, worth 1.2 points on average. A blank is a sure 1.5.'],
        ['Cut it to three, then guess.', 'One in three is worth 2 points on average, more than the blank. One in four is a tie.'],
        ['Your bank is your score.', bank ? `A slip on ${span(bank.from, bank.to)} costs 6 points, as much as missing the hardest problem: check them.` : 'A slip on an easy problem costs as much as missing the hardest one: check them.'],
      ];
  return (
    <section className="am-card">
      <div className="am-card-head"><h2>On the day</h2></div>
      <ol className="am-sp-rules">
        {rules.map(([head, body]) => (
          <li key={head}><strong>{head}</strong> {body}</li>
        ))}
      </ol>
    </section>
  );
}

function Sittings({ data }: { data: ScorePlanPayload }) {
  const aime = data.plan.level === 'AIME';
  return (
    <section className="am-card">
      <div className="am-card-head">
        <h2>Your sittings against the plan</h2>
        <span className="am-muted" style={{ fontSize: 12 }}>Each read against the plan you had that day</span>
      </div>
      {data.sittings.length ? (
        <ul className="am-sp-sittings">
          {data.sittings.map((s) => {
            const r = s.review;
            return (
              <li key={s.id}>
                <div className="am-sp-sitting-head">
                  <Link className="am-link" to={`/mocks/${s.id}`}>{s.name}</Link>
                  <span className="am-muted">{shortDate(s.at)}</span>
                </div>
                <div className="am-sp-sitting-nums">
                  <span><b>{r.score}</b> scored</span>
                  {!aime && <span className={r.lost_guessing ? 'is-bad' : ''}>−{r.lost_guessing} guessing</span>}
                  <span className={r.lost_slips ? 'is-bad' : ''}>−{r.lost_slips} on banked problems</span>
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
