"""Step-by-step help after a miss (backend/amc/tutor.py).

These pin that the tutor uses only the problem's own write-up: every number it
asks for is one a step works out, and a wrong answer is read only against the
template's usual slips and the steps. They also pin how a run moves (idea,
steps, twin), that a twin's result comes from the student's own next answer,
that nothing is offered without a miss, and that a GET never writes.
"""
from datetime import date
from fractions import Fraction as F

import pytest

from backend.amc import catalog, tutor, variants
from backend.amc import problems as pb
from backend.amc.bank import BY_ID
from backend.database import connection as db

STEPPED = 'step-10-12'     # area 45 is what step 3 works out; the answer is D (40)
TEMPLATED = 'mock10-2-15'  # Vieta, with new-number versions


@pytest.fixture
def today(monkeypatch):
    monkeypatch.setattr('backend.api.amc._today', lambda: date(2026, 11, 12))


def _answer(client, pid, answer):
    reply = client.post('/api/amc/problems/{}/attempt'.format(pid), json={'answer': answer, 'seconds': 60}).json()
    assert reply['success'], reply
    return reply


def _wrong(pid):
    p = pb.get(pid)
    return 'A' if str(p['answer']) != 'A' else 'B'


# ---------------------------------------------------------------------------
# Reading the write-up
# ---------------------------------------------------------------------------
@pytest.mark.parametrize('text, value', [
    ('84', F(84)), ('-3', F(-3)), ('0.5', F(1, 2)), (r'\frac{2}{3}', F(2, 3)),
    (r'-\tfrac{11}{3}', F(-11, 3)), (r'\dfrac46', F(2, 3)), ('$12$', F(12)),
    ('x', None), (r'\frac{1}{0}', None), ('', None),
])
def test_value_of_reads_the_numbers_a_write_up_writes(text, value):
    assert tutor.value_of(text) == value


def test_a_step_that_works_out_a_number_hides_it_and_asks_for_it():
    found = tutor.checkpoint(r'The ratio of areas is $\left(\tfrac{4}{12}\right)^2$, so $[ABC] = 9 \cdot 5 = 45$.')
    assert found == {'prompt': r'The ratio of areas is $\left(\tfrac{4}{12}\right)^2$, so $[ABC] = 9 \cdot 5 = \boxed{\,?\,}$.',
                     'value': '45'}
    assert tutor.checkpoint(r'So $x = \frac{3}{4}$.')['value'] == '3/4'
    assert tutor.checkpoint(r'The angle is $2 \cdot 45 = 90^\circ$.')['value'] == '90'
    assert tutor.checkpoint(r'So the share is $= 25\%$.')['value'] == '25'


def test_a_step_that_would_still_show_its_number_is_read_instead():
    assert tutor.checkpoint(r'Since $a = 7$, we get $b + 0 = 7$.') is None
    assert tutor.checkpoint('Draw the altitude from $A$.') is None
    assert tutor.checkpoint(r'So $x < 5$.') is None


def test_the_number_after_the_answer_is_is_never_asked_for():
    assert tutor.checkpoint(r'The answer is $x = 6$.') is None
    found = tutor.checkpoint(r'So $n = 4$. The answer is $\textbf{(B) } 6$.')
    assert found == {'prompt': r'So $n = \boxed{\,?\,}$.', 'value': '4'}


def test_every_checked_number_is_one_its_step_writes():
    for p in pb.all_problems()[:1500]:
        for s in tutor._steps(p):
            c = tutor.checkpoint(s)
            if c:
                assert c['prompt'].count(r'\boxed{\,?\,}') == 1 and c['prompt'] != s
                assert F(c['value']) is not None


def test_a_wrong_answer_that_an_earlier_step_works_out_says_so():
    p = BY_ID[STEPPED]
    les = tutor.lesson(p, 'E')
    assert les['diagnosis'] == {'kind': 'step', 'step': 2, 'value': '45'}
    assert les['steps'][2]['check']['value'] == '45'


def test_a_wrong_answer_that_is_a_usual_slip_on_a_new_version_says_so():
    vid = variants.variant_id(TEMPLATED, 2)
    p = variants.get(vid)
    slips = set(variants.slips(vid))
    picked = next(L for i, L in enumerate('ABCDE') if L != p['answer'] and tutor.value_of(p['choices'][i]) in slips)
    assert tutor.lesson(p, picked)['diagnosis'] == {'kind': 'slip'}


def test_the_right_answer_and_a_reveal_say_nothing():
    p = BY_ID[STEPPED]
    assert tutor.lesson(p, p['answer'])['diagnosis'] is None
    assert tutor.lesson(p, '')['diagnosis'] is None


def test_every_problem_has_something_to_work_through():
    assert all(tutor.teachable(p) for p in pb.all_problems())


def test_a_slip_or_misreading_or_the_clock_is_not_offered_the_tutor():
    p = BY_ID[STEPPED]
    assert tutor.offered(p, '') and tutor.offered(p, 'reveal') and tutor.offered(p, 'method')
    assert not any(tutor.offered(p, r) for r in tutor.SKIP_REASONS)


def test_the_twin_is_a_new_version_first_then_the_same_technique():
    twin = tutor.twin(BY_ID[TEMPLATED], {}, {}, date(2026, 11, 12))
    assert twin['id'].startswith('var-{}-'.format(TEMPLATED)) and twin['why'] == 'The same problem with new numbers'
    twin = tutor.twin(BY_ID[STEPPED], {}, {}, date(2026, 11, 12))
    assert twin['id'] != STEPPED and pb.get(twin['id'])['technique'] == BY_ID[STEPPED]['technique']
    again = tutor.twin(BY_ID[STEPPED], {}, {}, date(2026, 11, 12), exclude=[twin['id']])
    assert again is None or again['id'] != twin['id']


# ---------------------------------------------------------------------------
# A run, through the API
# ---------------------------------------------------------------------------
def test_nothing_is_offered_before_a_miss(client, today):
    state = client.get('/api/amc/problems/{}/tutor'.format(STEPPED)).json()
    assert state['success'] and state['teachable'] is False and state['run'] is None
    refused = client.post('/api/amc/problems/{}/tutor'.format(STEPPED)).json()
    assert not refused['success']
    _answer(client, STEPPED, BY_ID[STEPPED]['answer'])
    assert not client.post('/api/amc/problems/{}/tutor'.format(STEPPED)).json()['success']


def test_a_run_goes_idea_steps_twin_and_keeps_its_marks(client, today):
    _answer(client, STEPPED, 'E')
    state = client.get('/api/amc/problems/{}/tutor'.format(STEPPED)).json()
    assert state['teachable'] is True and state['run'] is None and state['lesson'] is None

    started = client.post('/api/amc/problems/{}/tutor'.format(STEPPED)).json()
    run, lesson = started['run'], started['lesson']
    n = len(lesson['steps'])
    assert run['stage'] == 'idea' and run['steps'] == [''] * n and run['broken'] is None
    assert lesson['diagnosis']['kind'] == 'step'
    assert lesson['technique']['id'] == 'similarity-ratios' and lesson['technique']['idea']

    url = '/api/amc/tutor/{}'.format(run['id'])
    assert not client.post(url, json={'stage': 'nowhere'}).json()['success']
    assert not client.post(url, json={'steps': ['right']}).json()['success']
    assert not client.post(url, json={'steps': ['maybe'] * n}).json()['success']

    marks = ['right', 'had'] + ['missed'] * (n - 2)
    saved = client.post(url, json={'stage': 'steps', 'steps': marks}).json()['run']
    assert saved['stage'] == 'steps' and saved['steps'] == marks and saved['broken'] == 2

    again = client.get('/api/amc/problems/{}/tutor'.format(STEPPED)).json()
    assert again['run']['steps'] == marks and again['lesson']['steps'] == lesson['steps']


def _miss_templated(client):
    """A miss on TEMPLATED, whose new-number versions are always there to deal."""
    _answer(client, TEMPLATED, _wrong(TEMPLATED))
    return client.post('/api/amc/problems/{}/tutor'.format(TEMPLATED)).json()['run']


def test_a_twin_passes_or_fails_on_the_students_own_answer(client, today):
    run = _miss_templated(client)
    url = '/api/amc/tutor/{}'.format(run['id'])
    run = client.post(url, json={'stage': 'twin', 'twin': True}).json()['run']
    first = run['twins'][0]
    assert first['id'].startswith('var-{}-'.format(TEMPLATED)) and first['result'] == '' and first['why']
    # Asking again before the first is done deals nothing new.
    assert len(client.post(url, json={'twin': True}).json()['run']['twins']) == 1

    _answer(client, first['id'], _wrong(first['id']))
    run = client.get('/api/amc/problems/{}/tutor'.format(TEMPLATED)).json()['run']
    assert run['twins'][0]['result'] == 'failed' and run['can_retry'] and run['outcome'] == ''

    run = client.post(url, json={'twin': True}).json()['run']
    second = run['twins'][1]
    assert second['id'] not in (TEMPLATED, first['id']) and not run['can_retry']
    _answer(client, second['id'], str(pb.get(second['id'])['answer']))
    run = client.get('/api/amc/problems/{}/tutor'.format(TEMPLATED)).json()['run']
    assert run['twins'][1]['result'] == 'passed' and run['outcome'] == 'passed'


def test_two_missed_twins_end_the_run(client, today):
    run = _miss_templated(client)
    url = '/api/amc/tutor/{}'.format(run['id'])
    for _ in range(tutor.MAX_TWINS):
        run = client.post(url, json={'stage': 'twin', 'twin': True}).json()['run']
        twin = run['twins'][-1]['id']
        _answer(client, twin, _wrong(twin))
    run = client.get('/api/amc/problems/{}/tutor'.format(TEMPLATED)).json()['run']
    assert run['outcome'] == 'failed' and not run['can_retry']
    assert len(client.post(url, json={'twin': True}).json()['run']['twins']) == tutor.MAX_TWINS


def test_with_no_twin_left_within_reach_the_page_is_told(client, today):
    # Every other problem a twin could be (same technique, or same family in the
    # topic) already solved: after the first twin is missed, none is left.
    _answer(client, STEPPED, 'E')
    run = client.post('/api/amc/problems/{}/tutor'.format(STEPPED)).json()['run']
    url = '/api/amc/tutor/{}'.format(run['id'])
    reply = client.post(url, json={'stage': 'twin', 'twin': True}).json()
    assert reply['none_left'] is False and len(reply['run']['twins']) == 1
    twin = reply['run']['twins'][0]['id']
    p = pb.get(STEPPED)
    family = catalog.TECHNIQUE_FAMILY[p['technique']]
    for q in pb.all_problems():
        if q['id'] in (STEPPED, twin):
            continue
        in_topic = q['topic'] == p['topic'] or p['topic'] in q['also']
        if q['technique'] == p['technique'] or (in_topic and catalog.TECHNIQUE_FAMILY.get(q['technique']) == family):
            _answer(client, q['id'], str(q['answer']))
    _answer(client, twin, _wrong(twin))
    reply = client.post(url, json={'twin': True}).json()
    assert len(reply['run']['twins']) == 1 and reply['none_left'] is True
    assert reply['run']['outcome'] == ''


def test_a_run_put_away_is_picked_up_and_a_new_miss_starts_afresh(client, today):
    _answer(client, STEPPED, 'E')
    run = client.post('/api/amc/problems/{}/tutor'.format(STEPPED)).json()['run']
    closed = client.post('/api/amc/tutor/{}'.format(run['id']), json={'close': True}).json()['run']
    assert closed['outcome'] == 'closed'
    state = client.get('/api/amc/problems/{}/tutor'.format(STEPPED)).json()
    assert state['run']['outcome'] == 'closed' and state['lesson'] is None
    picked = client.post('/api/amc/problems/{}/tutor'.format(STEPPED)).json()['run']
    assert picked['id'] == run['id'] and picked['outcome'] == ''

    _answer(client, STEPPED, 'A')
    state = client.get('/api/amc/problems/{}/tutor'.format(STEPPED)).json()
    assert state['run'] is None and state['teachable'] is True
    fresh = client.post('/api/amc/problems/{}/tutor'.format(STEPPED)).json()['run']
    assert fresh['id'] != run['id']


def test_a_reveal_is_a_miss_the_tutor_follows(client, today):
    assert client.post('/api/amc/problems/{}/reveal'.format(STEPPED), json={}).json()['success']
    started = client.post('/api/amc/problems/{}/tutor'.format(STEPPED)).json()
    assert started['success'] and started['lesson']['diagnosis'] is None


def test_another_account_cannot_touch_a_run(client, stranger, today):
    _answer(client, STEPPED, 'E')
    run = client.post('/api/amc/problems/{}/tutor'.format(STEPPED)).json()['run']
    assert not stranger.post('/api/amc/tutor/{}'.format(run['id']), json={'close': True}).json()['success']


def test_reading_a_run_never_writes(client, today, monkeypatch):
    _answer(client, STEPPED, 'E')
    run = client.post('/api/amc/problems/{}/tutor'.format(STEPPED)).json()['run']
    run = client.post('/api/amc/tutor/{}'.format(run['id']), json={'stage': 'twin', 'twin': True}).json()['run']
    _answer(client, run['twins'][0]['id'], _wrong(run['twins'][0]['id']))   # a result to settle
    written = []
    real = db._note_write
    monkeypatch.setattr(db, '_note_write', lambda s: (written.append(s) if db.WRITE.match(s) else None, real(s)))
    state = client.get('/api/amc/problems/{}/tutor'.format(STEPPED)).json()
    assert state['run']['twins'][0]['result'] == 'failed'
    assert written == []


def test_the_offer_can_be_turned_off_in_settings(client):
    assert client.get('/api/settings').json()['settings']['tutor_offer'] is True
    assert client.post('/api/settings', json={'values': {'tutor_offer': False}}).json()['success']
    assert client.get('/api/settings').json()['settings']['tutor_offer'] is False
