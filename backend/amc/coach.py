"""The study plan's AI coach.

The week-by-week plan (engine.plan_weeks) is arithmetic: phases by date, topics
by weight and how much is in hand. That is a good skeleton and a poor coach —
it cannot hear "I have AoPS Intro to Counting", "I'm free only on weekends" or
"I scored 84 last year and blank everything past #18". This module hands all of
that, plus the account's actual results, to the configured model and asks for a
plan in a fixed shape.

The model call is backend/tracking/planner.py's `from_provider`: Groq when
GROQ_API_KEY is set, xAI's Grok when XAI_API_KEY is set and
MILESTONE_PROVIDER=grok, or the others it supports. Whatever answers, the
reply is checked on the way out — topic ids against the catalogue, counts
bounded — and its topic order feeds back into the week-by-week plan.

The model may also ask up to three follow-up questions. The page shows them
with answer boxes, and "Refine" runs this again with the answers in the brief.
"""
import json
import os
from datetime import date

from backend.amc import catalog
from backend.tracking import planner

SYSTEM = """\
You are an experienced AMC 10, AMC 12 and AIME coach writing a personal study
plan for one student. You are given their contest, exam date, goal score,
weekly time, what they told you about themselves, and their real results on
this site (accuracy by topic, projected score, mock contests, review log).

Write a plan that is specific to them, realistic for the time they have, and
built around the topics that will gain them the most points. Contest facts to
respect: the AMC 10/12 is 25 multiple-choice problems in 75 minutes, scored 6
per correct, 1.5 per blank, 0 per wrong; the AIME is 15 integer answers
(000-999) in 3 hours. Problems 1-10 are mostly algebra and arithmetic; geometry,
number theory and counting dominate from about #15. From the 2026-27 contests
the AIME qualifying score is fixed at 100 on the AMC 10 and 85 on the AMC 12.

Rules:
- Use only topic ids from the list provided, exactly as written.
- Put what they are weak at and what appears most often first; leave topics
  they are already strong at for later, unless their results contradict them.
- Refer to the student as "you".
- Weekly minutes in the schedule must add up to roughly their stated hours.
- Ask follow-up questions only if the answer would change the plan; ask none
  if you have what you need.
- Be concrete: name problem ranges, timings and habits, not platitudes.
- Start from where they lose points: the topics that cost them points in
  timed mocks come first, with the numbers.
- Do not repeat their numbers back as a report. Use a number only where it
  says what to do ("you lost 9 points on probability in two mocks, so...").
- Work comes in sets on this site: practice sets of 8 problems in one topic,
  and review sets of 10 missed problems a day. Never tell them to clear the
  whole review log or to review every missed problem; one review set a day is
  the routine, whatever the backlog.
- Each phase says what changes from the one before, with weekly numbers
  (sets, mocks), not a description of studying in general.
- Habits must answer a mistake their data shows, not general advice.
- Write plainly, like a good teacher talking to a student. Short sentences,
  everyday words. No em dashes, no hype, no filler like "unlock", "master",
  "journey", "level up", "bridge the gap", "solid base" or "dive into".
"""

SCHEMA = {
    'type': 'object',
    'properties': {
        'summary': {'type': 'string', 'description': ('One or two short sentences: the main thing costing this '
                                                      'student points and what the plan does about it.')},
        'starting_point': {'type': 'string', 'description': 'One sentence: where they are now, from the data.'},
        'this_week': {
            'type': 'array',
            'description': ('Three to five tasks for this week, in order. Each names a topic and a set: e.g. '
                            '"Two timed sets of 8 on Probability (3 min each)" or "One review set of 10 a day".'),
            'items': {'type': 'string'},
        },
        'phases': {
            'type': 'array',
            'description': 'Two to five phases from now to the exam, in order.',
            'items': {
                'type': 'object',
                'properties': {
                    'name': {'type': 'string'},
                    'weeks': {'type': 'string', 'description': 'Which weeks, e.g. "1-6".'},
                    'goal': {'type': 'string'},
                    'focus_topics': {'type': 'array', 'items': {'type': 'string'}},
                    'routine': {'type': 'string', 'description': 'What a typical week in this phase looks like.'},
                },
                'required': ['name', 'weeks', 'goal', 'focus_topics', 'routine'],
                'additionalProperties': False,
            },
        },
        'weekly_schedule': {
            'type': 'array',
            'description': 'A typical week, one entry per study day.',
            'items': {
                'type': 'object',
                'properties': {
                    'day': {'type': 'string'},
                    'task': {'type': 'string'},
                    'minutes': {'type': 'integer'},
                },
                'required': ['day', 'task', 'minutes'],
                'additionalProperties': False,
            },
        },
        'milestones': {
            'type': 'array',
            'description': 'Checkpoints with a week number and a measurable target.',
            'items': {
                'type': 'object',
                'properties': {
                    'week': {'type': 'integer'},
                    'target': {'type': 'string'},
                },
                'required': ['week', 'target'],
                'additionalProperties': False,
            },
        },
        'focus_order': {
            'type': 'array', 'items': {'type': 'string'},
            'description': ('Topic ids in the order to study them: weak, high-weight topics first; '
                            'topics they are already strong at last or not at all.'),
        },
        'tips': {'type': 'array', 'items': {'type': 'string'},
                 'description': 'Up to three habits, each fixing a mistake their results show.'},
        'questions': {
            'type': 'array', 'items': {'type': 'string'},
            'description': 'Up to three follow-up questions whose answers would change this plan. Empty if none.',
        },
    },
    'required': ['summary', 'starting_point', 'this_week', 'phases', 'weekly_schedule', 'milestones',
                 'focus_order', 'tips', 'questions'],
    'additionalProperties': False,
}

EXPERIENCE = {
    'first': 'This is their first AMC.',
    'taken': 'They have taken the AMC before.',
    'qualified': 'They have qualified for the AIME before.',
}


def available():
    """Whether a model that answers in a fixed shape is configured."""
    return bool(planner._gemini_token()) or planner.able()


def provider_label():
    """What will write the plan, for the page: e.g. "Gemini · gemini-3.8-flash".
    Gemini, when its key is set, as for every other AI feature (backend/amc/ai.py)."""
    if planner._gemini_token():
        return 'Gemini · ' + (planner.GEMINI_ANSWERED['model'] or os.environ.get('GEMINI_MODEL') or planner.GEMINI_MODEL)
    using = planner.provider()
    if using == 'groq':
        return 'Groq · ' + (os.environ.get('GROQ_MODEL') or planner.GROQ_MODEL)
    if using == 'grok':
        return 'Grok · ' + (os.environ.get('GROK_MODEL') or planner.GROK_MODEL)
    if using == 'anthropic':
        return 'Claude · ' + planner.model()
    if using == 'huggingface':
        return 'Hugging Face · ' + planner.HF_MODEL
    return ''


def _read(st):
    """A sitting's standing in a few words, for the brief."""
    if not st:
        return ''
    bits = ['adjusted {}'.format(st['adjusted'])]
    if st.get('top') is not None:
        bits.append('about top {}%'.format(st['top']))
    if st.get('vs_floor') is not None:
        bits.append('{:+g} vs that year\'s AIME floor'.format(st['vs_floor']))
    if st.get('award'):
        bits.append(st['award'])
    return ' [' + ', '.join(bits) + ']'


def brief(plan, details, tstats, projected, mocks, review_counts, answers, today, study=None):
    """Everything the model is told, as plain text."""
    target = plan['target']
    exam = date.fromisoformat(plan['exam_date'])
    weeks = max(1, (exam - today).days // 7)
    relevant = [t for t in catalog.TOPICS if target in t['levels']]
    lines = [
        'Contest: {}. Exam date: {} ({} days, about {} weeks away). Today: {}.'.format(
            target, plan['exam_date'], (exam - today).days, weeks, today.isoformat()),
        'Goal score: {} out of {}.'.format(plan['goal_score'], catalog.FORMATS[target]['max']),
        'Study time: about {} hours a week over {} days a week.'.format(
            plan['hours'], details.get('days_per_week') or 'unspecified'),
    ]
    if details.get('topics_per_week'):
        lines.append('They want {} focus topic{} a week.'.format(
            details['topics_per_week'], '' if details['topics_per_week'] == 1 else 's'))
    if details.get('drill_style') == 'mixed':
        lines.append("They want mixed drills: each set shuffles the week's topics together, names hidden.")
    elif details.get('drill_style') == 'focused':
        lines.append('They want focused drills: each set on one topic.')
    if details.get('grade'):
        lines.append('School grade: {}.'.format(details['grade']))
    if details.get('experience') in EXPERIENCE:
        lines.append(EXPERIENCE[details['experience']])
    if details.get('last_score') not in (None, ''):
        lines.append('Their most recent real score on this contest: {}.'.format(details['last_score']))
    if details.get('strong'):
        lines.append('They say they are strong at: {}.'.format(', '.join(
            catalog.TOPIC_BY_ID[t]['name'] for t in details['strong'] if t in catalog.TOPIC_BY_ID)))
    if details.get('weak'):
        lines.append('They say they are weak at: {}.'.format(', '.join(
            catalog.TOPIC_BY_ID[t]['name'] for t in details['weak'] if t in catalog.TOPIC_BY_ID)))
    names = {c['id']: c['name'] for c in catalog.CATEGORIES}
    for word in ('weak', 'ok', 'strong'):
        rated = [names[k] for k, v in (details.get('subjects') or {}).items() if v == word and k in names]
        if rated:
            lines.append('They rate themselves {} in: {}.'.format({'ok': 'okay'}.get(word, word), ', '.join(rated)))
    for k, note in (details.get('subject_notes') or {}).items():
        if k in names:
            lines.append('On {}: {}'.format(names[k], note))
    if details.get('resources'):
        lines.append('Resources they have: {}'.format(details['resources']))
    if details.get('notes'):
        lines.append('Anything else they said: {}'.format(details['notes']))

    lines.append('')
    lines.append('Their results on this site:')
    lines.append('- Projected {} score (95% their recent timed sittings and logged scores, 5% practice): {}.'.format(
        target, projected if projected is not None else 'none yet: no timed sitting at this level'))
    lines.append('- Review log: {} due, {} in the log, {} mastered.'.format(
        review_counts['due'], review_counts['active'], review_counts['mastered']))
    if mocks:
        lines.append('- Recent contests (official papers differ in difficulty: "adjusted" is the score on a '
                     'latest A and B papers; since 2026, 100 on the AMC 10 / 85 on the AMC 12 qualifies): ' + '; '.join(
            '{} {} ({}){}'.format(m['name'], m['score'], m['at'][:10], _read(m.get('standing'))) for m in mocks[:5]) + '.')
    else:
        lines.append('- No timed contests yet.')
    attempted = [(t, tstats[t['id']]) for t in relevant if tstats[t['id']]['attempted']]
    if attempted:
        lines.append('- Topic accuracy (first try): ' + '; '.join(
            '{} {}/{}'.format(t['name'], s['first_right'], s['attempted']) for t, s in attempted) + '.')
    else:
        lines.append('- No practice answers yet.')

    if answers:
        lines.append('')
        lines.append('Their answers to your earlier follow-up questions:')
        for question, answer in answers.items():
            if str(answer).strip():
                lines.append('- Q: {}\n  A: {}'.format(question, str(answer).strip()))

    start = (study or {}).get('start')
    if start and start.get('current') is not None:
        lines.append('')
        lines.append('Where they start: about {} now (from {}), goal {}, so {:+g} to go over {} weeks. {}'.format(
            start['current'], start['from'], start['goal'], start['gap'], start['weeks'], start['summary']))
        lines.append('Build the plan from that gap: its size sets how much is skills work and how much timed papers.')
    week = (study or {}).get('week')
    if week:
        lines.append('')
        lines.append('The plan is in week {} of {} ({}). Number phases and milestones with these same week '
                     'numbers, so the current phase includes week {}.'.format(week['number'], week['of'], week['phase'],
                                                                             week['number']))
        if week['focus']:
            lines.append("This week's focus in the app: {}. Build this_week around it.".format(', '.join(week['focus'])))
    lines.append('- Reviews are done in sets of 10 a day, weakest topics first.')
    if study:
        from backend.amc import planning
        lines.append('')
        lines.append(planning.brief(study))
        lines.append('Order focus_order by these priorities unless what the student told you says otherwise, '
                     'and give each phase the training its topics\' kinds of weakness want.')
    lines.append('')
    lines.append('Topic ids you may use (id: name, how often it appears 1-3):')
    for t in relevant:
        lines.append('- {}: {} ({})'.format(t['id'], t['name'], t['weight']))
    return '\n'.join(lines)


def _strings(value, limit, length=400):
    out = []
    for item in value if isinstance(value, list) else []:
        text = str(item).strip()
        if text:
            out.append(text[:length])
    return out[:limit]


def _topics(value, target):
    allowed = {t['id'] for t in catalog.TOPICS if target in t['levels']}
    out = []
    for item in value if isinstance(value, list) else []:
        tid = str(item).strip().lower()
        if tid in allowed and tid not in out:
            out.append(tid)
    return out


def clean(found, target):
    """The model's answer, bounded and checked against the catalogue."""
    if not isinstance(found, dict):
        raise planner.PlannerUnavailable('The model did not return a plan. Try again.')
    phases = []
    for p in (found.get('phases') or [])[:5]:
        if not isinstance(p, dict):
            continue
        phases.append({
            'name': str(p.get('name') or '').strip()[:60] or 'Phase',
            'weeks': str(p.get('weeks') or '').strip()[:20],
            'goal': str(p.get('goal') or '').strip()[:400],
            'focus_topics': _topics(p.get('focus_topics'), target)[:6],
            'routine': str(p.get('routine') or '').strip()[:600],
        })
    schedule = []
    for d in (found.get('weekly_schedule') or [])[:7]:
        if not isinstance(d, dict):
            continue
        try:
            minutes = max(0, min(600, int(d.get('minutes') or 0)))
        except (TypeError, ValueError):
            minutes = 0
        schedule.append({'day': str(d.get('day') or '').strip()[:20],
                         'task': str(d.get('task') or '').strip()[:300], 'minutes': minutes})
    milestones = []
    for m in (found.get('milestones') or [])[:10]:
        if not isinstance(m, dict):
            continue
        try:
            week = max(1, min(104, int(m.get('week') or 1)))
        except (TypeError, ValueError):
            week = 1
        milestones.append({'week': week, 'target': str(m.get('target') or '').strip()[:300]})
    summary = str(found.get('summary') or '').strip()[:1200]
    if not summary or not phases:
        raise planner.PlannerUnavailable('The model returned an incomplete plan. Try again.')
    return _plain({
        'summary': summary,
        'starting_point': str(found.get('starting_point') or '').strip()[:800],
        'this_week': _strings(found.get('this_week'), 5, 200),
        'phases': phases,
        'weekly_schedule': schedule,
        'milestones': sorted(milestones, key=lambda m: m['week']),
        'focus_order': _topics(found.get('focus_order'), target),
        'tips': _strings(found.get('tips'), 3),
        'questions': _strings(found.get('questions'), 3, 300),
    })


def _plain(value):
    """Models lean on em dashes; the site's copy doesn't. Swap them for commas
    throughout the plan."""
    if isinstance(value, str):
        return value.replace(' — ', ', ').replace(' – ', ', ').replace('—', ', ')
    if isinstance(value, list):
        return [_plain(v) for v in value]
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    return value


def write_plan(plan, details, tstats, projected, mocks, review_counts, answers, today, study=None):
    """Ask the configured model for a plan. Raises PlannerUnavailable with a
    message meant for the page when it cannot."""
    if planner._gemini_token():
        text = planner._from_gemini(
            brief(plan, details, tstats, projected, mocks, review_counts, answers, today, study),
            SYSTEM, 'Write this student’s study plan.', SCHEMA)
        try:
            found = json.loads(planner._json_span(text))
        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            raise planner.PlannerUnavailable('The model’s answer could not be read. Try again.') from exc
        return clean(found, plan['target'])
    if not planner.provider():
        raise planner.PlannerUnavailable(
            'The coach needs GROQ_API_KEY in .env (or XAI_API_KEY with MILESTONE_PROVIDER=grok). '
            'Restart the server after adding it.')
    if not available():
        raise planner.PlannerUnavailable(
            'The configured model cannot answer in the fixed shape a plan needs. '
            'Use GROQ_API_KEY, XAI_API_KEY or ANTHROPIC_API_KEY.')
    text = planner.from_provider(
        brief(plan, details, tstats, projected, mocks, review_counts, answers, today, study),
        system=SYSTEM, schema=SCHEMA,
        instruction='Write this student’s study plan.')
    try:
        found = json.loads(planner._json_span(text))
    except (json.JSONDecodeError, ValueError, TypeError) as exc:
        raise planner.PlannerUnavailable('The model’s answer could not be read. Try again.') from exc
    return clean(found, plan['target'])
