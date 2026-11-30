"""A new study plan's blanks, filled in from the account's own record.

The plan form asks where the student starts: their last score, how they feel
about each subject, their strong and weak topics, whether they have sat the
contest before, how many days a week they study. A student making their next
plan after one is over has a year of answers that say most of it already, and
should not have to guess at it again, or carry over what they said a year ago.

So for a new plan, whatever they leave blank is filled from every answer and
score since the account was made (`fill`), and the plan keeps which ones were
(`details['filled']`, {field: where it came from}) so the page can say so.
What they do fill in is theirs and is never overwritten. A field there is not
enough evidence for stays blank.
"""
from datetime import date, timedelta

from backend.amc import catalog, mockscore, reach, results, scoreplan, smart

#: How many of the newest scores at the contest make the last score.
LAST_SCORES = 3
#: A subject's level this far from the overall one is a strength or a weakness.
SUBJECT_LEAN = 0.5
#: A topic's this far, with TOPIC_MIN answers, is named a strong or weak topic.
TOPIC_LEAN = 0.4
TOPIC_MIN = scoreplan.TOPIC_MIN
TOPICS_NAMED = 4
#: Active weeks read for how many days a week the student studies.
ACTIVE_WEEKS = 8


def _last_score(target, every_score):
    rows = [m for m in sorted(every_score, key=lambda m: m['at'], reverse=True)
            if m['kind'] in ('mock', 'logged') and mockscore.contest_level(m['contest_id']) == target][:LAST_SCORES]
    if not rows:
        return None, ''
    score = round(sum(results.on_latest(m) for m in rows) / len(rows) * 2) / 2
    how = 'your newest {} score{}'.format(target, '') if len(rows) == 1 else \
        'the average of your {} newest {} scores'.format(len(rows), target)
    return score, how + ', each read for how hard its paper was'


def _experience(every_score):
    logged = [m for m in every_score if m['kind'] == 'logged' and m['contest_id'] in catalog.PAST_BY_ID]
    if not logged:
        return None, ''
    for m in logged:
        f = results.floor(m['contest_id'])
        if f is not None and m['score'] >= f and catalog.PAST_BY_ID[m['contest_id']]['level'] != 'AIME':
            return 'qualified', 'your logged {} score of {:g}'.format(catalog.PAST_BY_ID[m['contest_id']]['name'], m['score'])
    return 'taken', 'the real contest scores you logged'


def _days_per_week(attempts, today):
    by_week = {}
    for a in attempts:
        try:
            day = date.fromisoformat(a['at'][:10])
        except ValueError:
            continue
        monday = day - timedelta(days=day.weekday())
        if monday < today - timedelta(days=today.weekday()):          # whole weeks only
            by_week.setdefault(monday, set()).add(day)
    weeks = sorted(by_week)[-ACTIVE_WEEKS:]
    if len(weeks) < 2:
        return None, ''
    mean = sum(len(by_week[w]) for w in weeks) / len(weeks)
    return max(1, min(7, round(mean))), 'the days you answered problems in your last {} active weeks'.format(len(weeks))


def _subjects(hist, today):
    _, levels = scoreplan.subject_levels(hist, today)
    out = {}
    for s, found in levels.items():
        if found['answers'] < scoreplan.SUBJECT_MIN:
            continue
        off = found['offset']
        out[s] = 'weak' if off <= -SUBJECT_LEAN else 'strong' if off >= SUBJECT_LEAN else 'ok'
    return out, 'your level in each subject from your answers' if out else ''


def _topics(target, hist, today):
    practice, by_topic = reach.levels(hist, today)
    counts = {}
    for _, _, _, p in smart.ability_points(hist, today):
        for tid in [p['topic']] + list(p.get('also') or []):
            counts[tid] = counts.get(tid, 0) + 1
    rows = sorted((own - practice, tid) for tid, own in by_topic.items()
                  if counts.get(tid, 0) >= TOPIC_MIN and target in catalog.TOPIC_BY_ID.get(tid, {}).get('levels', ()))
    weak = [tid for off, tid in rows if off <= -TOPIC_LEAN][:TOPICS_NAMED]
    strong = [tid for off, tid in reversed(rows) if off >= TOPIC_LEAN][:TOPICS_NAMED]
    return strong, weak


def fill(details, target, attempts, hist, every_score, today, previous=None):
    """`details` with its blanks filled from the record, and {field: where it
    came from} for each filled. `previous` is the plan before, whose
    days a week carry over if it had them."""
    out, filled = dict(details), {}

    def put(key, value, how):
        if value not in (None, '', {}, []) and out.get(key) in (None, '', {}, []):
            out[key] = value
            filled[key] = how

    put(*(('last_score',) + _last_score(target, every_score)))
    put(*(('experience',) + _experience(every_score)))
    if (previous or {}).get('details', {}).get('days_per_week'):
        put('days_per_week', previous['details']['days_per_week'], 'your last plan')
    put(*(('days_per_week',) + _days_per_week(attempts, today)))
    put(*(('subjects',) + _subjects(hist, today)))
    strong, weak = _topics(target, hist, today)
    put('strong', strong, 'the topics you do best in, from your answers')
    put('weak', weak, 'the topics you miss most, from your answers')
    if filled:
        out['filled'] = filled
    return out, filled
