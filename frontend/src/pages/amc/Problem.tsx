/**
 * One problem: the statement, an answer sheet, a stopwatch, and — once
 * answered or revealed — the solution, the key insight and the trap.
 *
 * `?review=1` is a review session's problem (pages/amc/Review.tsx): the answer
 * is sent as a review, which is what moves it along the 3/10/21-day schedule.
 * `?weak=1` is one of the Review page's twelve weak-topic problems: always a
 * fresh try, with a button on to the next of the twelve. `?set=1` is one of a
 * topic's eight handpicked practice problems (pages/amc/PracticeSet.tsx): a
 * fresh try too, with the set's clock, and the topic hidden on a mixed set.
 *
 * Each of the three is a set stored on the account (POST /api/amc/sets) once
 * it is started: every answer in it carries the set's id, and finishing it
 * (its last problem, or a practice set's clock) closes the set and opens its
 * report, which says what was right and what was missed in that set.
 */
import { useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { useNotice, ErrorState, Loading } from '@/components';
import { AIHelp } from '@/components/Amc/AIHelp';
import { MathText } from '@/components/Amc/MathText';
import { ConfidencePick } from '@/components/Amc/ConfidencePick';
import { MissReason } from '@/components/Amc/MissReason';
import { Tutor } from '@/components/Amc/Tutor';
import { WrittenSolution } from '@/components/Amc/WrittenSolution';
import {
  AnswerInput,
  clock,
  DiagramNote,
  Difficulty,
  ProblemRow,
  problemHref,
  RatingChip,
  ratingText,
  Solution,
  StatusPill,
  useStopwatch,
} from '@/components/Amc/bits';
import { useApi, useDocumentTitle, usePageSwap } from '@/hooks';
import { useAmcSummary } from '@/hooks/useAmcSummary';
import { SettingsContext } from '@/context/contexts';
import { DEFAULTS as PREF_DEFAULTS, type TechniquePlace } from '@/services/settings';
import {
  amc, announceAmcChanged, holdReturn, shortDate, type AttemptReply, type ConfidenceId, type MissState, type Problem as ProblemData,
} from '@/services/amc';
import { activePracticeSet, practiceSetHome, readPracticeSet, updatePracticeSet } from './practiceSetStore';
import { readWeakRun, readWeakSet, setWeakRun } from './weakSet';
import { readReviewRun, readReviewSet, setReviewRun } from './reviewSet';
import { clearDrafts, readDraft, setKey, writeDraft } from './setDrafts';
import '@/styles/amc.css';

const STAGES = 3;
/** How long a problem is open before its missing solution is asked for. */
const PREPARE_AFTER_MS = 8000;

export function ReviewStage({ stage }: { stage: number }) {
  return (
    <span className="am-stage" title={`Stage ${Math.min(stage, STAGES)} of ${STAGES}`}>
      {Array.from({ length: STAGES }, (_, i) => <i key={i} className={i < stage ? 'on' : ''} />)}
    </span>
  );
}

/** A practice set's mode as Settings' "Show the technique at the top" names it. */
const SET_PLACE: Record<string, TechniquePlace> = {
  learn: 'learn', practice: 'practice', accuracy: 'practice', spaced: 'practice', timed: 'timed',
  challenge: 'challenge', mixed: 'mixed',
};

/** The query parameters that pick a mode rather than a list to walk. */
const WALK_IGNORES = new Set(['review', 'weak', 'set', 'tutor']);

/**
 * Previous and Skip inside a set, never out of it. Skip is there until the
 * problem is answered, on every problem of every set, the last one included:
 * it counts the problem as skipped in the set and goes on as Next would
 * (after the last, the set is finished and its report shown).
 */
function SetSteps({ prev, flag, onGo, onSkip, last, busy }: {
  prev?: string; flag: string; onGo: (to: string) => void;
  onSkip?: () => void; last: boolean; busy: boolean;
}) {
  if (!prev && !onSkip) return null;
  return (
    <div className="am-nav-row">
      {prev ? (
        <button type="button" className="am-btn" onClick={() => onGo(`/problems/${prev}?${flag}`)}>← Previous</button>
      ) : <span />}
      {onSkip && (
        <button type="button" className="am-btn" disabled={busy} onClick={onSkip}>
          {last ? 'Skip and finish' : 'Skip →'}
        </button>
      )}
    </div>
  );
}

export default function Problem() {
  const { problemId = '' } = useParams();
  const [params] = useSearchParams();
  const reviewing = params.get('review') === '1';
  const weak = !reviewing && params.get('weak') === '1';
  const weakSet = weak ? readWeakSet() : [];
  const weakAt = weakSet.indexOf(problemId);
  const weakNext = weakAt >= 0 ? weakSet[weakAt + 1] : undefined;
  const reviewSet = reviewing ? readReviewSet() : [];
  const reviewAt = reviewSet.indexOf(problemId);
  const reviewNext = reviewAt >= 0 ? reviewSet[reviewAt + 1] : undefined;
  const inSet = !reviewing && !weak && params.get('set') === '1';
  // A problem dealt by the step-by-step help after a miss of `tutorFrom`.
  const tutorFrom = params.get('tutor') ?? '';
  const practiceSet = inSet ? readPracticeSet() : null;
  const setIds = practiceSet?.ids ?? [];
  const setAt = setIds.indexOf(problemId);
  const setNext = setAt >= 0 ? setIds[setAt + 1] : undefined;
  const setHome = practiceSet ? practiceSetHome(practiceSet) : '/topics';
  // The set this problem is being walked in, if any: its stored id (what its
  // answers are saved under on the account) and the key its unchecked picks
  // are kept under in this tab (pages/amc/setDrafts.ts). Read on every render,
  // since a set's stored id can arrive with its first answer.
  const walking = inSet && setAt >= 0 ? { kind: 'practice', run: practiceSet?.runId ?? null, ids: setIds }
    : reviewing && reviewAt >= 0 ? { kind: 'review', run: readReviewRun(), ids: reviewSet }
      : weak && weakAt >= 0 ? { kind: 'weak', run: readWeakRun(), ids: weakSet } : null;
  const draftKey = walking ? setKey(walking.kind, walking.run, walking.ids) : null;
  /** The set is over: what was picked in it goes too. */
  const endDrafts = () => {
    if (walking) clearDrafts(setKey(walking.kind, walking.run, walking.ids), setKey(walking.kind, null, walking.ids));
  };
  // Previous and Next walk the list the problem was opened from, and only
  // that list: a topic (`?topic=`), the Problems page's filters (`?list=1&…`),
  // or, opened from neither, the problem's own paper. The walk's parameters
  // ride along on every step so the next problem walks the same list.
  const walk: Record<string, string> = {};
  params.forEach((value, key) => {
    if (!WALK_IGNORES.has(key)) walk[key] = value;
  });
  const walkQuery = new URLSearchParams(walk).toString();
  const walkHref = (id: string) => `/problems/${id}${walkQuery ? `?${walkQuery}` : ''}`;
  // Inside a practice set or the weak-topics set, Previous and Next step
  // through that set's problems instead.
  const setPrev = setAt > 0 ? setIds[setAt - 1] : undefined;
  const weakPrev = weakAt > 0 ? weakSet[weakAt - 1] : undefined;
  const navigate = useNavigate();
  // The rating out of 12, shown in the same spot on every set (refreshed after
  // each answer), unless Settings says to practise without it.
  const rating = useAmcSummary()?.rating;
  // The account's preferences for this page (Settings, "Solving problems"),
  // at their defaults where there is no provider (a page tested on its own).
  const prefs = useContext(SettingsContext)?.prefs ?? PREF_DEFAULTS;
  const showRating = prefs.show_set_rating;
  // Inside any set, the server is told so (and which stored set run): it then
  // sends nothing of an earlier try, not the key, the solution, the answers
  // given or the review note, only what was answered in this run.
  const setRunId = walking?.run ?? '';
  const { data, error, loading, refreshing, reload } = useApi(
    () => amc.problem(problemId, walking ? { ...walk, fresh: '1', run: setRunId } : walk),
    [problemId, walkQuery, walking ? 1 : 0, setRunId]);
  // One problem to the next: the last one dims, then this one arrives (hooks/usePageSwap).
  const swap = usePageSwap(problemId, loading || refreshing);
  const { notify, confirm } = useNotice();
  useDocumentTitle(data ? data.problem.sources[0] ? `${data.problem.sources[0].name} #${data.problem.sources[0].number}` : 'Problem' : 'Problem');

  const [answer, setAnswer] = useState('');
  // How sure they say they are, before it is checked (optional).
  const [sure, setSure] = useState<ConfidenceId | ''>('');
  const [result, setResult] = useState<AttemptReply | null>(null);
  const [revealed, setRevealed] = useState<ProblemData | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [retry, setRetry] = useState(false);
  const [note, setNote] = useState('');
  const [noteSaved, setNoteSaved] = useState(false);
  // The miss reason as just picked (before the page's record catches up), and
  // whether the step-by-step help is open, which folds the full solution away.
  const [liveReason, setLiveReason] = useState<{ attempt: string; reason: string } | null>(null);
  const [tutoring, setTutoring] = useState(false);
  const [solutionAnyway, setSolutionAnyway] = useState(false);
  const onTutorOpen = useCallback((open: boolean) => setTutoring(open), []);

  // A fresh slate per problem: blank, or inside a set, the answer picked on
  // it and not yet checked (kept through a refresh).
  useEffect(() => {
    setAnswer(draftKey ? readDraft(draftKey, problemId) : '');
    setSure('');
    setResult(null);
    setRevealed(null);
    setMessage('');
    setRetry(false);
    setTutoring(false);
    setSolutionAnyway(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- per problem
  }, [problemId]);
  // Inside a set, a problem already answered in it shows that answer again,
  // as it was when checked: after a refresh, or on going back to it. The
  // answer is the account's own record (the attempt stored with the set's
  // id), not this tab's. A new set, or the problem opened on its own, starts fresh.
  const fresh = data && data.problem.id === problemId ? data : null;
  const inRun = walking?.run && fresh
    ? [...fresh.attempts].reverse().find((a) => a.set_id === walking.run)
    : undefined;
  useEffect(() => {
    if (!fresh || !inRun || result || revealed) return;
    if (inRun.source === 'reveal') {
      setRevealed(fresh.problem);
      return;
    }
    const review = fresh.review
      ? { stage: fresh.review.stage, due: fresh.review.due, status: fresh.review.review_status }
      : null;
    setResult({
      correct: inRun.correct, given: inRun.answer, problem: fresh.problem, review,
      moved: inRun.source === 'review' && review != null, set_id: inRun.set_id, seconds: inRun.seconds,
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps -- when the problem's record arrives
  }, [fresh, inRun?.at]);
  useEffect(() => {
    setNote(data?.review?.note ?? '');
  }, [data?.review?.note]);

  const answered = Boolean(result || revealed);
  // A problem answered before shows its solution, unless the reader asks to
  // try it again (or it is a review, which is always a fresh try).
  const seenBefore = Boolean(data?.attempts.length) && !reviewing && !weak && !inSet && !retry && !answered;
  const locked = answered || seenBefore;
  // A review (or a weak-topic set, or "Try it again") is a fresh try: until it
  // is answered, the attempts list says only whether each try was right, never
  // which answer was given, so neither the old wrong answer nor the key shows.
  const freshTry = !answered && (reviewing || weak || retry || inSet);
  // A mixed set is practice in recognising the topic: its name waits until
  // answered. Blind practice (Settings) does the same on every problem, and
  // hides the rating too, until it is answered or was answered before.
  const blind = prefs.blind_practice && !locked;
  const hideTopic = (Boolean(practiceSet?.hideTopic) && !answered) || blind;
  // The technique named at the top, where Settings says ("Show the technique
  // at the top"): a problem on its own, or the kind of set it is in. It is in
  // the details below either way. A mixed set and blind practice keep it back
  // until answered, as they do the topic: the technique would give the topic away.
  const place: TechniquePlace = reviewing ? 'review' : weak ? 'weak' : !inSet ? 'single'
    : SET_PLACE[practiceSet?.mode ?? 'practice'] ?? 'practice';
  const showTechnique = prefs.technique_in.includes(place) && !hideTopic;
  const [seconds, setSeconds] = useStopwatch(!locked && !loading);
  useEffect(() => setSeconds(0), [problemId, retry, setSeconds]);
  // An official problem without a write-up has its solution written while it
  // is being worked on, so it is there when asked for. Not for one only
  // passed through: after a few seconds on it, or once it is answered.
  const needsSolution = Boolean(fresh?.problem.official && !fresh.problem.has_solution);
  useEffect(() => {
    if (!needsSolution) return undefined;
    const id = window.setTimeout(() => {
      void Promise.resolve(amc.prepareSolution(problemId)).catch(() => undefined);
    }, answered ? 0 : PREPARE_AFTER_MS);
    return () => window.clearTimeout(id);
  }, [needsSolution, problemId, answered]);
  // A timed or challenge set runs on one clock for the whole set: when it is
  // out, the set is over, answered or not, and its page says so.
  const setLeft = useCountdown(inSet ? practiceSet?.deadline ?? null : null);
  const timeUp = setLeft === 0;
  useEffect(() => {
    if (!timeUp) return;
    void finishPracticeSet(true).then((run) => {
      navigate(`${setHome}&done=1&timeup=1${run ? `&run=${run}` : ''}`, { replace: true });
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, when the clock runs out
  }, [timeUp]);
  // The set remembers which problem it is on, so it can be picked up again.
  useEffect(() => {
    if (inSet && setAt >= 0) updatePracticeSet({ current: problemId });
  }, [inSet, setAt, problemId]);
  useLeaveSetGuard(inSet && setAt >= 0, confirm, navigate);
  // The keyboard (see `onKeys.current` below): one listener for the page's
  // life, calling whatever the latest render says the keys do.
  const onKeys = useRef<((event: KeyboardEvent) => void) | null>(null);
  useEffect(() => {
    const listen = (event: KeyboardEvent) => onKeys.current?.(event);
    window.addEventListener('keydown', listen);
    return () => window.removeEventListener('keydown', listen);
  }, []);
  // Nothing on screen to act on until this problem is.
  onKeys.current = null;

  /**
   * The stored set this problem is answered in: the practice set, review set
   * or weak-topics set being walked, recorded on the account the first time
   * it is needed (a set started before sets were stored, or whose start could
   * not be saved). '' outside a set, or when it cannot be recorded: the answer
   * still counts, just not in a set.
   */
  async function setRun(): Promise<string> {
    if (inSet && setAt >= 0 && practiceSet) {
      const known = readPracticeSet()?.runId;
      if (known) return known;
      const id = await amc.recordSet({
        kind: 'practice', topic: practiceSet.topic, mode: practiceSet.mode, title: practiceSet.title,
        problems: setIds,
        seconds: practiceSet.deadline != null && practiceSet.seconds ? practiceSet.seconds * setIds.length : null,
      });
      if (id) updatePracticeSet({ runId: id });
      return id ?? '';
    }
    if (reviewing && reviewAt >= 0) {
      const known = readReviewRun();
      if (known) return known;
      const id = await amc.recordSet({ kind: 'review', problems: reviewSet });
      if (id) setReviewRun(id);
      return id ?? '';
    }
    if (weak && weakAt >= 0) {
      const known = readWeakRun();
      if (known) return known;
      const id = await amc.recordSet({ kind: 'weak', problems: weakSet });
      if (id) setWeakRun(id);
      return id ?? '';
    }
    return '';
  }

  /** Close the practice set on the account (its last problem, or its clock) and say which it was. */
  async function finishPracticeSet(timeIsUp: boolean): Promise<string> {
    const run = await setRun();
    if (run) await amc.closeSet(run, timeIsUp);
    updatePracticeSet({ finished: true });
    endDrafts();
    announceAmcChanged();
    return run;
  }

  if (loading && !data) return <Loading label="Loading problem" />;
  if (error || !data) return <ErrorState message={error ?? 'Could not load this problem.'} onRetry={reload} />;

  const p = result?.problem ?? revealed ?? data.problem;
  const source = p.sources[0];

  async function submit() {
    if (!answer || busy) return;
    setBusy(true);
    setMessage('');
    try {
      const run = await setRun();
      const reply = await amc.attempt(problemId, answer, seconds, reviewing ? 'review' : 'practice', run, sure);
      if (reply.success) {
        if (draftKey) writeDraft(draftKey, problemId, '');
        setResult({ ...reply, seconds });
        markAnswered();
        announceAmcChanged();
        reload();
      } else {
        setMessage(reply.message);
      }
    } finally {
      setBusy(false);
    }
  }

  /** This problem, counted as done in the set being walked. */
  function markAnswered() {
    if (!inSet || setAt < 0) return;
    const answeredSoFar = readPracticeSet()?.answered ?? [];
    if (!answeredSoFar.includes(problemId)) updatePracticeSet({ answered: [...answeredSoFar, problemId] });
  }

  async function reveal() {
    if (busy) return;
    // It counts as a miss, so it asks first unless Settings says not to.
    if (prefs.confirm_reveal) {
      const answerOnly = p.official && !p.has_solution;
      const yes = await confirm({
        title: answerOnly ? 'Show the answer?' : 'Show the solution?',
        body: 'It counts as a miss: the problem goes into your review log and comes back in 3 days.',
        confirmLabel: answerOnly ? 'Show the answer' : 'Show the solution',
        cancelLabel: 'Keep trying',
      });
      if (!yes) return;
    }
    setBusy(true);
    try {
      const run = await setRun();
      const reply = await amc.reveal(problemId, run);
      if (reply.success) {
        if (draftKey) writeDraft(draftKey, problemId, '');
        setRevealed(reply.problem);
        markAnswered();
        announceAmcChanged();
        reload();
      }
    } finally {
      setBusy(false);
    }
  }

  /** The next problem in this review set, or the set's report once it is done.
   *  Outside a set (storage blocked, an old link), the next problem due. */
  async function nextDue() {
    if (reviewAt >= 0) {
      if (reviewNext) {
        navigate(`/problems/${reviewNext}?review=1`);
        return;
      }
      const run = readReviewRun();
      if (run) await amc.closeSet(run);
      endDrafts();
      setReviewRun(null);
      announceAmcChanged();
      navigate(`/review?done=1${run ? `&run=${run}` : ''}`);
      return;
    }
    const queue = await amc.review();
    const next = queue.success ? queue.due.find((item) => item.id !== problemId) : undefined;
    navigate(next ? `/problems/${next.id}?review=1` : '/review');
  }

  async function toggleReview() {
    const removing = data?.review?.review_status === 'active';
    const reply = removing ? await amc.removeReview(problemId) : await amc.addReview(problemId);
    if (!reply.success) {
      notify('Could not update Review', { body: reply.message, tone: 'bad' });
      return;
    }
    announceAmcChanged();
    notify(removing ? 'Removed from Review' : 'Added to Review',
           removing ? { tone: 'info' } : { body: 'It comes back on the review schedule.' });
    reload();
  }

  /** "Too challenging?": on hold in the review log until the level nears it
   *  (backend/amc/reach.py). Asked first, since it takes it off the schedule. */
  async function parkReview() {
    const at = data?.reach;
    if (!at || (at.returns_at == null && at.returns_in_days == null)) return;
    // Where confirming goes on to (skipAhead): said in the question, so the move is no surprise.
    const onward = (inSet && setAt >= 0 && !setNext) || (weak && weakAt >= 0 && !weakNext)
      ? ' This was the last one, so the set finishes.'
      : (inSet && setAt >= 0) || (weak && weakAt >= 0) || reviewing || data?.next
        ? " You'll go straight on to the next problem."
        : '';
    const yes = await confirm({
      title: 'Put this problem on hold?',
      body: (at.returns_at != null
        ? `It's rated ${ratingText(at.rating ?? 0)}, above your level here of about ${at.level}. It stays in your `
          + `review log but won't come due until your level reaches about ${at.returns_at}. Then it comes back on its own.`
        : `It's rated ${ratingText(at.rating ?? 0)} and your level here is about ${at.level}, so it's within your reach: `
          + `the rating isn't what stopped you. It stays in your review log and comes back ${holdReturn(at)} for a fresh look.`)
        + onward,
      confirmLabel: 'Put on hold',
      cancelLabel: 'Keep it',
    });
    if (!yes) return;
    const reply = await amc.parkReview(problemId);
    if (!reply.success) {
      notify('Could not put it on hold', { body: reply.message, tone: 'bad' });
      reload();
      return;
    }
    announceAmcChanged();
    notify('On hold', { body: `It comes back ${holdReturn(at)}.`, tone: 'info' });
    await skipAhead();
  }

  /** The practice set's next problem, or, after its last, the set finished and its report. */
  async function nextInPracticeSet() {
    if (setNext) {
      navigate(`/problems/${setNext}?set=1`);
      return;
    }
    setBusy(true);
    const run = await finishPracticeSet(false);
    setBusy(false);
    navigate(`${setHome}&done=1${run ? `&run=${run}` : ''}`);
  }

  /** The weak-topics set's next problem, or, after its last, the set closed and its report. */
  async function nextInWeakSet() {
    if (weakNext) {
      navigate(`/problems/${weakNext}?weak=1`);
      return;
    }
    const run = weakAt >= 0 ? readWeakRun() : null;
    setBusy(true);
    if (run) await amc.closeSet(run);
    endDrafts();
    setWeakRun(null);
    setBusy(false);
    announceAmcChanged();
    navigate(`/review?done=1${run ? `&run=${run}` : ''}`);
  }

  /**
   * On past a problem put on hold: wherever "Next" goes from here. The next in
   * the set being walked (or, after its last, the set's report, as finishing
   * it would), the next due review, or the next problem in the list it was
   * opened from. With nowhere to go (a problem opened on its own), it stays,
   * showing that it is on hold.
   */
  async function skipAhead() {
    if (inSet && setAt >= 0) return nextInPracticeSet();
    if (weak && weakAt >= 0) return nextInWeakSet();
    if (reviewing) return nextDue();
    if (data?.next) {
      navigate(walkHref(data.next));
      return undefined;
    }
    reload();
    return undefined;
  }

  /** Pass over this problem: counted as skipped in the set, then on as Next would go. */
  async function skipProblem() {
    if (busy) return;
    setBusy(true);
    try {
      const run = await setRun();
      if (run) await amc.skipInSet(run, problemId);
    } finally {
      setBusy(false);
    }
    await skipAhead();
  }

  async function saveNote() {
    const reply = await amc.noteReview(problemId, note);
    if (reply.success) {
      setNoteSaved(true);
      window.setTimeout(() => setNoteSaved(false), 1600);
    } else {
      notify('Could not save the note', { body: reply.message, tone: 'bad' });
    }
  }

  const last = data.attempts[data.attempts.length - 1];
  const given = result?.given ?? (seenBefore ? last?.answer : undefined);
  const showKey = result != null || revealed != null || seenBefore;
  // The miss on show, asked why: the answer just checked, or (reopened, or a
  // set picked up again) the last answer as the account has it. Never while a
  // fresh try is under way, and not once a right answer has replaced it.
  const missNow: MissState | null = (() => {
    if (revealed || (result && result.correct)) return null;
    if (result && result.attempt_id) {
      const stored = data.miss && data.miss.attempt_id === result.attempt_id ? data.miss : null;
      return stored ?? { attempt_id: result.attempt_id, reason: null, choices: result.reasons ?? [], step: null };
    }
    if (result) return data.miss ?? null;
    return seenBefore && last && !last.correct ? data.miss ?? null : null;
  })();
  // The miss the step-by-step help is offered after: a wrong answer (its
  // attempt), a reveal, or a miss from before reopened. Its reason as given.
  const tutorMiss = revealed ? 'reveal'
    : result && !result.correct ? result.attempt_id ?? 'miss'
      : seenBefore && last && !last.correct ? missNow?.attempt_id ?? 'before' : '';
  const tutorReason = revealed || (seenBefore && last?.source === 'reveal') ? 'reveal'
    : liveReason && liveReason.attempt === missNow?.attempt_id ? liveReason.reason
      : missNow?.reason ?? null;

  /** A choice picked (or cleared), by click or key. Inside a set it is kept
   *  for this tab until it is checked. */
  function pick(value: string) {
    setAnswer(value);
    if (draftKey && !locked) writeDraft(draftKey, problemId, value);
  }

  // Previous and Next by key go exactly where the page's own buttons do, and
  // only when those buttons are on screen: inside a set, on only once the
  // problem is answered (Skip stays a click, never a stray key).
  const plainWalk = !reviewing && !inSet && !weak;
  const inWalk = (inSet && setAt >= 0) || (weak && weakAt >= 0) || (reviewing && reviewAt >= 0);
  const listNext = plainWalk ? data.next : undefined;
  const goNext = inSet && answered ? () => void nextInPracticeSet()
    : weak && answered ? () => void nextInWeakSet()
      : reviewing && answered ? () => void nextDue()
        : listNext ? () => navigate(walkHref(listNext))
          : null;
  const prevId = inWalk ? (inSet ? setPrev : weak ? weakPrev : undefined) : plainWalk ? data.prev : undefined;
  const goPrev = prevId
    ? () => navigate(inWalk ? `/problems/${prevId}?${inSet ? 'set=1' : 'weak=1'}` : walkHref(prevId))
    : null;
  // An AIME problem outside a timed AIME sitting can be done from five
  // choices (backend/amc/engine.py int_choices; Settings, "Answer choices on
  // AIME problems"): each choice stands for its integer, which is what is sent.
  const intChoices = !p.choices && prefs.aime_choices && p.int_choices?.length ? p.int_choices : null;
  const letters = !locked && (p.choices || intChoices) ? 'ABCDE'.slice(0, (p.choices ?? intChoices)!.length) : '';

  /**
   * The answer sheet by keyboard, as on a mock's exam screen (TakeMock.tsx):
   * A-E picks a choice (again clears it), Enter checks, → or N goes on and
   * ← or P goes back. Left alone while typing in a box (the AIME answer box
   * has its own Enter), with a modifier held (⌘K and the browser's own keys),
   * on a focused button or link for Enter (it presses that), while a dialog
   * is open, and while the next problem is still on its way.
   */
  onKeys.current = (event) => {
    if (!prefs.keyboard_shortcuts) return;
    if (event.defaultPrevented || event.metaKey || event.ctrlKey || event.altKey || busy) return;
    if (refreshing || data.problem.id !== problemId) return;
    const target = event.target instanceof HTMLElement ? event.target : null;
    if (target?.closest('input, textarea, select, [contenteditable]:not([contenteditable="false"])')) return;
    if (document.querySelector('[role="dialog"], [role="alertdialog"], dialog[open]')) return;
    const key = event.key;
    if (key === 'Enter') {
      if (target?.closest('button, a') || locked || !answer) return;
      event.preventDefault();
      void submit();
    } else if (key === 'ArrowRight' || key === 'n' || key === 'N') {
      if (!goNext) return;
      event.preventDefault();
      goNext();
    } else if (key === 'ArrowLeft' || key === 'p' || key === 'P') {
      if (!goPrev) return;
      event.preventDefault();
      goPrev();
    } else if (key.length === 1 && letters.includes(key.toUpperCase())) {
      event.preventDefault();
      const letter = key.toUpperCase();
      const stands = intChoices ? intChoices['ABCDE'.indexOf(letter)]! : letter;
      pick(answer === stands ? '' : stands);
    }
  };

  // The keys that do something right now, said under the answer sheet
  // (unless Settings turned the keys, or the line, off).
  const keyHints: ReactNode[] = [];
  if (prefs.keyboard_shortcuts && prefs.key_hints) {
    if (letters) keyHints.push(<><kbd>A</kbd>–<kbd>{letters.slice(-1)}</kbd> pick</>);
    if (!locked) keyHints.push(<><kbd>Enter</kbd> check</>);
    if (goPrev) keyHints.push(<><kbd>←</kbd> previous</>);
    if (goNext) keyHints.push(<><kbd>→</kbd> next</>);
  }

  return (
    <div className={`amc-page ${swap}`.trim()}>
      <nav className="am-muted" style={{ fontSize: 13, marginBottom: 12, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        {inSet ? (
          <Link to={setHome} className="am-link">← {practiceSet?.title ?? 'Practice set'}</Link>
        ) : (
          <Link to={reviewing || weak ? '/review' : '/problems'} className="am-link">
            {reviewing || weak ? '← Review' : '← Problems'}
          </Link>
        )}
        {!hideTopic && (
          <>
            <span>/</span>
            <Link to={`/topics/${p.topic}`} className="am-link">{p.topic_name}</Link>
          </>
        )}
        {inSet && setAt >= 0 && <span>· {setAt + 1} of {setIds.length}</span>}
        {setLeft !== null && (
          <span className={`am-set-clock${setLeft <= 60 ? ' is-low' : ''}`} role="timer" aria-label="Time left for the set">
            {clock(setLeft)} left
          </span>
        )}
        {reviewing && reviewAt >= 0 && <span>· Review set, {reviewAt + 1} of {reviewSet.length}</span>}
        {weak && weakAt >= 0 && <span>· Weak topics, {weakAt + 1} of {weakSet.length}</span>}
        {walking && showRating && <span style={{ marginLeft: 'auto' }}><RatingChip rating={rating} /></span>}
      </nav>

      <div className="am-grid am-grid-main pg-stagger">
        <div className="am-stack">
          <article className="am-card am-problem-card">
            <div className="am-problem-meta">
              <span className="am-tag">{source ? `${source.name} #${source.number}` : p.ai || p.variant_of ? p.level : `${p.level} drill`}</span>
              {p.variant_of && (
                <Link className="am-tag" to={`/problems/${p.variant_of.id}`}
                      title="The same problem with new numbers, at the same difficulty. The answer was worked out twice to be sure.">
                  New version of {p.variant_of.name ? `${p.variant_of.name} #${p.variant_of.number}` : 'a bank problem'}
                </Link>
              )}
              {!hideTopic && <Link className="am-tag" to={`/topics/${p.topic}`}>{p.topic_name}</Link>}
              {!hideTopic && p.also.map((t) => <Link key={t.id} className="am-tag" to={`/topics/${t.id}`}>{t.name}</Link>)}
              {showTechnique && p.technique_name && p.technique !== 'official' && (
                <span className="am-tag am-tag-technique" title="The technique this problem needs">Technique · {p.technique_name}</span>
              )}
              {!blind && <span className="am-tag"><Difficulty value={p.difficulty} rating={p.rating} /></span>}
              {p.official && <span className="am-tag">Official</span>}
              {p.ai && <span className="am-tag" title="Written by the AI; kept because an independent second solve agreed">AI practice</span>}
              {/* In a set, whether it was solved before is not shown until it is answered. */}
              {(!walking || answered) && <StatusPill status={data.status} />}
            </div>

            <MathText text={p.statement} as="p" className="am-statement" />
            {p.diagram && <DiagramNote diagram={p.diagram} href={p.aops_url} />}

            <AnswerInput
              choices={p.choices ?? (intChoices ? intChoices.map((v) => `$${v}$`) : null)}
              values={intChoices ?? undefined}
              value={showKey && !answer ? given ?? '' : answer}
              onChange={pick}
              locked={locked}
              correct={showKey ? p.answer : undefined}
              alsoCorrect={p.also_accepted}
              given={showKey ? given : undefined}
              onSubmit={() => void submit()}
              autoFocus
            />

            {!locked && answer && prefs.ask_confidence && <ConfidencePick value={sure} onChange={setSure} nudge={data.confidence_nudge} />}

            {!locked && (
              <div className="am-answer-bar">
                {setLeft !== null ? (
                  <span className="am-timer" aria-label="Time left for the set, and time on this problem">
                    <strong className={`am-set-clock${setLeft <= 60 ? ' is-low' : ''}`}>{clock(setLeft)}</strong> left for the set
                    <span className={`am-pace${seconds > (practiceSet?.seconds ?? Infinity) ? ' is-over' : ''}`}> · {clock(seconds)} on this one</span>
                  </span>
                ) : practiceSet?.seconds ? (
                  <span className={`am-timer${seconds > practiceSet.seconds ? ' is-over' : ''}`}
                        aria-label="Time on this problem, against the set's pace">
                    {clock(seconds)} / {clock(practiceSet.seconds)}
                  </span>
                ) : (
                  prefs.show_stopwatch
                    ? <span className="am-timer" aria-label="Time on this problem">{clock(seconds)}</span>
                    : <span />
                )}
                <div style={{ display: 'flex', gap: 8 }}>
                  <button type="button" className="am-btn am-btn-ghost" disabled={busy} onClick={() => void reveal()}>
                    {p.official && !p.has_solution ? 'Show answer' : 'Show solution'}
                  </button>
                  <button type="button" className="am-btn am-btn-primary" disabled={!answer || busy}
                          onClick={() => void submit()}>
                    Check answer
                  </button>
                </div>
              </div>
            )}
            {message && <p className="am-error">{message}</p>}

            {result && (
              <div className={`am-verdict ${result.correct ? 'is-right' : 'is-wrong'}`} role="status">
                {result.correct ? 'Correct.' : 'Not quite.'}
                <span>
                  {result.correct
                    ? result.moved && result.review
                      ? result.review.status === 'mastered'
                        ? 'Mastered. It leaves your review log.'
                        : `Next review ${shortDate(result.review.due)}.`
                      : `Solved in ${clock(result.seconds ?? seconds)}.`
                    : `The answer is ${p.format === 'choice' ? [p.answer, ...(p.also_accepted ?? [])].map((a) => `(${a})`).join(' or ') : p.answer}. ${result.review?.status === 'parked'
                      ? "It stays on hold until you're closer to its level."
                      : `You'll see it again ${result.review ? shortDate(result.review.due) : 'later'}.`}`}
                </span>
              </div>
            )}
            {revealed && (
              <div className="am-verdict is-wrong" role="status">
                Revealed. <span>Counts as a miss. Back in 3 days.</span>
              </div>
            )}
            {seenBefore && last && (
              <div className={`am-verdict ${last.correct ? 'is-right' : 'is-wrong'}`}>
                {last.correct ? 'You solved this.' : 'You missed this last time.'}
                <span>
                  <button type="button" className="am-btn am-btn-sm" onClick={() => { setSure(''); setRetry(true); }}>
                    Try it again
                  </button>
                </span>
              </div>
            )}

            {/* A miss: why it happened, and the next step that reason calls for. */}
            {missNow && prefs.ask_miss_reason && (
              <MissReason key={missNow.attempt_id} choices={missNow.choices} reason={missNow.reason}
                          step={missNow.step} save={async (reason) => {
                            const reply = await amc.missReason(missNow.attempt_id, reason);
                            if (reply.success) setLiveReason({ attempt: missNow.attempt_id, reason });
                            return reply;
                          }} />
            )}

            {/* Step-by-step help after a miss: offered, never opened (Settings can turn it off).
                Not inside a timed practice set, nor on a problem it dealt itself. */}
            {tutorMiss && !inSet && !tutorFrom && (
              <Tutor key={`${problemId}:${tutorMiss}`} problemId={problemId} missKey={tutorMiss}
                     reason={tutorReason} topic={p.topic} onOpenChange={onTutorOpen} />
            )}
            {tutorFrom && tutorFrom !== problemId && (
              <p className="am-tutor-note">
                {answered || seenBefore ? 'Done? ' : 'One to do on your own. '}
                <Link className="am-link" to={`/problems/${encodeURIComponent(tutorFrom)}`}>Back to the step-by-step →</Link>
              </p>
            )}

            {/* Keyed to the problem: its hints and explanation belong to this one only. */}
            <AIHelp key={`ai:${problemId}`} problemId={problemId} answered={Boolean(result || revealed || seenBefore)}
                    wrong={Boolean((result && !result.correct) || (seenBefore && last && !last.correct))} />

            {(result || revealed || seenBefore) && tutoring && !solutionAnyway ? (
              <p className="am-tutor-note">
                The full solution is folded away while you work through it.{' '}
                <button type="button" className="am-tutor-quiet" onClick={() => setSolutionAnyway(true)}>Show it anyway</button>
              </p>
            ) : (result || revealed || seenBefore) && (
              p.official && !p.solution?.length ? (
                <WrittenSolution key={`solution:${problemId}`} problemId={problemId} aopsUrl={p.aops_url}
                                 stepwise={prefs.solution_steps === 'one'} />
              ) : (
                <Solution key={`solution:${problemId}`} solution={p.solution} insight={p.insight} trap={p.trap}
                          stepwise={prefs.solution_steps === 'one'} />
              )
            )}

            {inSet && answered && (
              <div className="am-nav-row">
                <span className="am-muted" style={{ fontSize: 13 }}>
                  {practiceSet?.title ?? 'Practice set'}{setAt >= 0 ? ` · ${setAt + 1} of ${setIds.length}` : ''}
                </span>
                <button type="button" className="am-btn am-btn-primary" disabled={busy}
                        onClick={() => void nextInPracticeSet()}>
                  {setNext ? 'Next problem →' : 'Finish the set'}
                </button>
              </div>
            )}

            {weak && answered && (
              <div className="am-nav-row">
                <span className="am-muted" style={{ fontSize: 13 }}>
                  {weakAt >= 0 ? `Weak topics · ${weakAt + 1} of ${weakSet.length}` : 'Weak topics'}
                </span>
                <button type="button" className="am-btn am-btn-primary" disabled={busy}
                        onClick={() => void nextInWeakSet()}>
                  {weakNext ? 'Next weak-topic problem →' : 'Finish the set'}
                </button>
              </div>
            )}

            {reviewing && answered && (
              <div className="am-nav-row">
                <span className="am-muted" style={{ fontSize: 13 }}>
                  {reviewAt >= 0 ? `Review set · ${reviewAt + 1} of ${reviewSet.length}` : ''}
                </span>
                <button type="button" className="am-btn am-btn-primary" onClick={() => void nextDue()}>
                  {reviewAt < 0 ? 'Next due review →' : reviewNext ? 'Next in the set →' : 'Finish the set'}
                </button>
              </div>
            )}

            {(inSet && setAt >= 0) || (weak && weakAt >= 0) || (reviewing && reviewAt >= 0) ? (
              <SetSteps
                prev={inSet ? setPrev : weak ? weakPrev : undefined}
                flag={inSet ? 'set=1' : weak ? 'weak=1' : 'review=1'}
                onGo={navigate}
                onSkip={answered ? undefined : () => void skipProblem()}
                last={!(inSet ? setNext : weak ? weakNext : reviewNext)}
                busy={busy}
              />
            ) : !reviewing && !inSet && !weak && (
              <div className="am-nav-row">
                {data.prev ? (
                  <button type="button" className="am-btn" onClick={() => navigate(walkHref(data.prev!))}>← Previous</button>
                ) : <span />}
                {data.position && (
                  <span className="am-muted" style={{ fontSize: 13 }}>{data.position.at} of {data.position.of} in this list</span>
                )}
                {data.next && (
                  <button type="button" className="am-btn" onClick={() => navigate(walkHref(data.next!))}>Next →</button>
                )}
              </div>
            )}

            {keyHints.length > 0 && (
              <p className="am-key-hints">
                {keyHints.map((hint, i) => <span key={i}>{hint}{' '}</span>)}
              </p>
            )}
          </article>
        </div>

        <aside className="am-stack">
          <section className="am-card">
            <div className="am-card-head">
              <h2>Details</h2>
              {/* Offered on any problem not already on hold or mastered: the student says when it is too hard. */}
              {data.reach && !blind && data.review?.review_status !== 'parked' && data.review?.review_status !== 'mastered' && (
                <button type="button" className="am-btn am-btn-alarm am-btn-sm" onClick={() => void parkReview()}
                        title={`Rated ${data.reach.rating} against your level of about ${data.reach.level}`}>
                  Too challenging?
                </button>
              )}
            </div>
            <dl className="am-kv">
              <dt>Contest</dt><dd>{p.level}</dd>
              {/* A mixed set is practice in recognising what a problem needs: its
                  category and technique wait, with its topic, until it is answered. */}
              {hideTopic ? (
                <><dt>Topic</dt><dd className="am-muted">Hidden until you answer</dd></>
              ) : (
                <>
                  <dt>Category</dt><dd>{p.category_name}</dd>
                  <dt>Technique</dt><dd><Link className="am-link" to={`/problems?technique=${p.technique}`}>{p.technique_name}</Link></dd>
                </>
              )}
              <dt>Rating</dt>
              {blind ? (
                <dd className="am-muted">Hidden until you answer</dd>
              ) : (
                <dd title="The AoPS rating times 2: an AMC 10 #1 is a 2 and the hardest AIME problem a 12">
                  {p.rating != null ? ratingText(p.rating) : '—'}
                  {p.aops != null && <span className="am-muted"> · AoPS {p.aops}</span>}
                </dd>
              )}
              {p.aops_url && (
                <><dt>Solutions</dt><dd><a className="am-link" href={p.aops_url} target="_blank" rel="noreferrer">AoPS wiki ↗</a></dd></>
              )}
              {p.sources.map((s) => (
                <span key={s.contest} style={{ display: 'contents' }}>
                  <dt>Appears in</dt>
                  <dd><Link className="am-link" to={`/contests/${s.contest}`}>{s.name} #{s.number}</Link></dd>
                </span>
              ))}
            </dl>
          </section>

          <section className="am-card">
            <div className="am-card-head">
              <h2>Review log</h2>
              {data.review && <ReviewStage stage={data.review.stage} />}
            </div>
            {walking && !answered ? (
              <p className="am-muted" style={{ margin: 0, fontSize: 13, lineHeight: 1.5 }}>
                In a set, your history with this problem stays out of sight until you answer it.
              </p>
            ) : data.review ? (
              <>
                <p className="am-muted" style={{ margin: '0 0 12px', fontSize: 13, lineHeight: 1.5 }}>
                  {data.review.review_status === 'mastered'
                    ? 'Mastered.'
                    : data.review.review_status === 'parked'
                      ? `On hold. It comes back ${holdReturn(data.reach)}${data.reach.returns_at != null ? ` (now ${data.reach.level})` : ''}.`
                      : `Stage ${data.review.stage} of 3 · next ${shortDate(data.review.due)} · missed ${data.review.misses}×`}
                </p>
                <div className="am-note-box">
                  <textarea className="am-input" placeholder="Why did you miss it?"
                            value={note} onChange={(e) => setNote(e.target.value)} aria-label="Review note" />
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                    <button type="button" className="am-btn am-btn-ghost am-btn-sm" onClick={() => void toggleReview()}>
                      {data.review.review_status === 'active' ? 'Remove from log' : data.review.review_status === 'parked' ? 'Bring it back now' : 'Review again'}
                    </button>
                    <button type="button" className="am-btn am-btn-sm" onClick={() => void saveNote()}>
                      {noteSaved ? 'Saved' : 'Save note'}
                    </button>
                  </div>
                </div>
              </>
            ) : (
              <>
                <p className="am-muted" style={{ margin: '0 0 12px', fontSize: 13, lineHeight: 1.5 }}>
                  Misses are added on their own.
                </p>
                <button type="button" className="am-btn am-btn-sm" onClick={() => void toggleReview()}>
                  Add to review
                </button>
              </>
            )}
          </section>

          {data.attempts.length > 0 && (
            <section className="am-card">
              <div className="am-card-head"><h2>Your attempts</h2></div>
              <ul className="am-list">
                {data.attempts.slice(-6).reverse().map((a, i) => (
                  <li key={i}>
                    <span>{shortDate(a.at)} · {a.source}</span>
                    <span className={a.correct ? '' : 'am-muted'} style={{ color: a.correct ? 'var(--am-good)' : undefined }}>
                      {a.source === 'reveal'
                        ? 'revealed'
                        : freshTry
                          ? (a.correct ? 'right' : 'missed')
                          : `${a.answer || '—'} ${a.correct ? '✓' : '✗'}`}
                    </span>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {data.related.length > 0 && !hideTopic && (
            <section>
              <h2 className="am-h2" style={{ marginBottom: 10 }}>Same topic</h2>
              <div className="am-rows">
                {data.related.map((r) => <ProblemRow key={r.id} problem={r} to={problemHref(r.id, data.problem.topic)} />)}
              </div>
            </section>
          )}
        </aside>
      </div>
    </div>
  );
}


/** Whole seconds until `deadline` (ms since the epoch), ticking each second; null without one. */
function useCountdown(deadline: number | null): number | null {
  const left = () => (deadline == null ? null : Math.max(0, Math.ceil((deadline - Date.now()) / 1000)));
  const [value, setValue] = useState(left);
  useEffect(() => {
    setValue(left());
    if (deadline == null) return undefined;
    const id = window.setInterval(() => setValue(left()), 1000);
    return () => window.clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [deadline]);
  return value;
}

/**
 * Leaving a set part way asks first. Any link out of it (its own page, the
 * sidebar, search) is caught before it is followed: staying is the default,
 * and leaving keeps the set where it was, to be continued from its page.
 * Moving on to the set's next problem (`?set=1`) is not leaving. Closing the
 * tab on a timed set gets the browser's own warning, since its clock keeps
 * running.
 */
function useLeaveSetGuard(
  on: boolean,
  confirm: (options: { title: string; body?: string; confirmLabel?: string; cancelLabel?: string }) => Promise<boolean>,
  navigate: (to: string) => void,
) {
  useEffect(() => {
    if (!on) return undefined;
    const onClick = (event: MouseEvent) => {
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const link = (event.target as Element | null)?.closest?.('a[href]') as HTMLAnchorElement | null;
      if (!link || link.target === '_blank') return;
      const url = new URL(link.href, window.location.href);
      if (url.origin !== window.location.origin) return;
      if (url.pathname.startsWith('/problems/') && url.searchParams.get('set') === '1') return;
      const set = activePracticeSet();
      if (!set) return;
      event.preventDefault();
      event.stopPropagation();
      const done = set.answered?.length ?? 0;
      const left = set.deadline != null ? Math.max(0, Math.ceil((set.deadline - Date.now()) / 1000)) : null;
      void confirm({
        title: 'Leave this set?',
        body: `${done} of ${set.ids.length} answered.${left != null ? ` ${clock(left)} left, and the clock keeps running.` : ''} You can continue it from the set's page.`,
        confirmLabel: 'Leave set',
        cancelLabel: 'Keep going',
      }).then((leave) => {
        if (leave) navigate(url.pathname + url.search + url.hash);
      });
    };
    const onUnload = (event: BeforeUnloadEvent) => {
      if (activePracticeSet()?.deadline != null) event.preventDefault();
    };
    document.addEventListener('click', onClick, true);
    window.addEventListener('beforeunload', onUnload);
    return () => {
      document.removeEventListener('click', onClick, true);
      window.removeEventListener('beforeunload', onUnload);
    };
  }, [on, confirm, navigate]);
}
