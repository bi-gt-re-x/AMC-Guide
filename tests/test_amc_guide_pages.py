"""Each Guide entry's own page (backend/amc/guide.py, GET /api/amc/guide/<id>,
pages/amc/GuideEntry.tsx): its explanation, its four practice sets and the
bank's problems on it."""
import re

import pytest

from backend.amc import catalog, guide, techniques

ENTRIES = [(e, s) for s in guide.SUBJECTS for e in s['entries']]
FRACTIONS = '1-fractions-and-order-of-operations'


def _p(pid, topic, rating, statement=None, technique=None, also=()):
    """A problem of a made-up bank."""
    return {'id': pid, 'topic': topic, 'rating': rating, 'statement': statement or 'Problem {}.'.format(pid),
            'technique': technique, 'also': list(also)}


# -- The explanations ------------------------------------------------------------

@pytest.mark.parametrize('entry,subject', ENTRIES, ids=[e['id'] for e, _ in ENTRIES])
def test_every_entry_is_explained(entry, subject):
    x = guide.explanation(entry, subject)
    assert set(x) == {'idea', 'when', 'trap'}
    assert len(x['idea'].split()) >= 35, 'a short paragraph at least'
    assert len(x['when']) == 2 and all(x['when']) and x['trap']
    for text in [x['idea'], x['trap'], *x['when']]:
        assert text.count('$') % 2 == 0, text
        outside = re.sub(r'\$[^$]*\$', '', text)
        assert '\\' not in outside and '’' not in outside, text


def test_the_explanations_are_for_the_entries_there_are():
    for s in guide.SUBJECTS:
        assert set(guide.EXPLAIN[s['id']]) == {e['name'] for e in s['entries']}, s['id']


# -- Which of the bank's problems an entry takes ----------------------------------

def test_an_entrys_problems_are_on_its_subtopic_or_use_its_technique():
    entry, _ = guide.BY_ID['4-logarithm-rules']
    sheet = techniques.BY_ID[entry['sheet']][0]
    on = _p('a', 'logarithms', 5)
    second = _p('b', 'exponents', 5, also=['logarithms'])
    other = _p('c', 'probability', 5)
    assert guide.relation(entry, on, sheet) == 1
    assert guide.relation(entry, second, sheet) == 1
    assert guide.relation(entry, other, sheet) is None
    if sheet['technique']:
        used = _p('d', 'probability', 5, technique=sheet['technique'])
        assert guide.relation(entry, used, sheet) == 2


def test_inside_the_level_first_then_the_nearest_while_there_are_too_few():
    entry, _ = guide.BY_ID[FRACTIONS]            # level 1: ratings 1 to 2
    bank = [_p('in1', 'arithmetic', 1.5), _p('in2', 'arithmetic', 2), _p('near', 'arithmetic', 3),
            _p('far', 'arithmetic', 9), _p('off', 'geometry', 1.5)]
    assert [p['id'] for p in guide.problems_for(entry, bank)] == ['in1', 'in2']
    assert [p['id'] for p in guide.problems_for(entry, bank, want=5)] == ['in1', 'in2', 'near']
    # Nothing near at all: the nearest there is.
    lonely = [_p('far', 'arithmetic', 9), _p('farther', 'arithmetic', 11)]
    assert [p['id'] for p in guide.problems_for(entry, lonely, want=1)] == ['far']


def test_a_problem_on_two_papers_is_taken_once():
    entry, _ = guide.BY_ID[FRACTIONS]
    words = 'The larger of two consecutive odd integers is three times the smaller. What is their sum?'
    bank = [_p('2007-amc-10a-4', 'arithmetic', 1.5, words), _p('2007-amc-12a-3', 'arithmetic', 1.5, ' ' + words),
            _p('other', 'arithmetic', 1.5)]
    assert [p['id'] for p in guide.problems_for(entry, bank)] == ['2007-amc-10a-4', 'other']


def test_a_set_takes_problems_not_met_first_and_runs_easiest_first():
    entry, _ = guide.BY_ID[FRACTIONS]
    bank = [_p('p{}'.format(i), 'arithmetic', 1 + i / 10) for i in range(10)]
    solved = {'p0', 'p1', 'p2'}
    dealt = guide.deal(entry, 'practice', bank, lambda pid: 'solved' if pid in solved else 'new')
    # Seven not met and one solved make eight, then dealt easiest first.
    assert [p['id'] for p in dealt] == ['p0'] + ['p{}'.format(i) for i in range(3, 10)]
    assert len(guide.deal(entry, 'learn', bank, lambda pid: 'new')) == 5


def test_the_warm_up_and_stretch_step_a_level_or_hold_at_the_ends():
    first, _ = guide.BY_ID[FRACTIONS]
    last = next(e for e, _ in ENTRIES if e['level'] == 8)
    warm, stretch = guide.SET_BY_MODE['learn'], guide.SET_BY_MODE['challenge']
    assert guide.set_level(first, warm) == (1, True) and guide.set_level(first, stretch) == (2, False)
    assert guide.set_level(last, stretch) == (8, True)
    assert guide.about(first, warm).startswith('The easiest') and guide.about(last, stretch).startswith('The hardest')
    # At the top the stretch is the hardest of the level.
    bank = [_p('p{}'.format(i), last['topic'], 9.5 + i / 4) for i in range(10)]
    dealt = guide.deal(last, 'challenge', bank, lambda pid: 'new')
    assert [p['id'] for p in dealt] == ['p{}'.format(i) for i in range(5, 10)]


def test_a_sets_id_names_its_entry():
    entry, subject = guide.BY_ID[FRACTIONS]
    assert guide.set_id(entry) == 'guide~' + FRACTIONS
    assert guide.set_entry(guide.set_id(entry)) == (entry, subject)
    assert guide.set_entry('guide~nothing') is None and guide.set_entry('arithmetic') is None


# -- The page and its sets ---------------------------------------------------------

def test_the_entry_page(client):
    body = client.get('/api/amc/guide/' + FRACTIONS).json()
    assert body['success'], body
    entry = body['entry']
    assert entry['name'] == 'Fractions and order of operations' and entry['explain']['idea']
    assert entry['topic']['id'] == 'arithmetic' and entry['topic']['summary']
    assert body['subject']['id'] == 'algebra' and body['level']['level'] == 1 and body['level']['goal']
    assert body['set_id'] == 'guide~' + FRACTIONS
    assert [s['mode'] for s in body['sets']] == ['learn', 'practice', 'timed', 'challenge']
    assert all(s['count'] for s in body['sets'])
    timed = next(s for s in body['sets'] if s['mode'] == 'timed')
    assert timed['minutes'] == 3 * timed['count']
    assert body['prev'] is None and body['next']['id'] == guide.ALGEBRA[1]['id']
    assert FRACTIONS in [e['id'] for e in body['ladder']]
    listed = body['problems']['level'] + body['problems']['below'] + body['problems']['above']
    assert body['problems']['level'] and len({p['id'] for p in listed}) == len(listed)
    assert all({'status', 'source', 'preview', 'level_of'} <= set(p) for p in listed)
    assert body['progress']['solved'] == 0 and body['progress']['total'] >= len(body['problems']['level']) > 0
    assert not client.get('/api/amc/guide/no-such-entry').json()['success']


def test_an_entrys_set_and_its_record(client):
    body = client.get('/api/amc/topics/guide~{}/set?mode=timed'.format(FRACTIONS)).json()
    assert body['success'], body
    assert body['title'] == 'Timed set' and body['mode'] == 'timed' and body['seconds'] == 180
    assert body['guide'] == {'entry': FRACTIONS, 'name': 'Fractions and order of operations', 'subject': 'algebra',
                             'subject_name': 'Algebra', 'level': 1}
    assert [m['id'] for m in body['modes']] == ['learn', 'practice', 'timed', 'challenge']
    assert body['suggested'] == 'learn' and len(body['problems']) == 8
    assert body['total_seconds'] == 180 * len(body['problems'])
    ratings = [p['rating'] for p in body['problems']]
    assert ratings == sorted(ratings)
    started = client.post('/api/amc/sets', json={
        'kind': 'practice', 'topic': body['topic']['id'], 'mode': 'timed', 'title': 'Timed set',
        'problems': [p['id'] for p in body['problems']], 'seconds': body['total_seconds']}).json()
    assert started['success'], started
    run = next(r for r in client.get('/api/amc/sets').json()['sets'] if r['id'] == started['id'])
    assert run['topic_name'] == 'Fractions and order of operations' and run['title'] == 'Timed set'


def test_the_entry_pages_are_signed_in_pages(client, app):
    from fastapi.testclient import TestClient
    assert client.get('/guide/algebra').status_code == 200
    assert client.get('/guide/algebra/' + FRACTIONS).status_code == 200
    stranger = TestClient(app)
    assert stranger.get('/guide/algebra/' + FRACTIONS, follow_redirects=False).status_code in (302, 303, 307, 401)
    assert stranger.get('/api/amc/guide/' + FRACTIONS).status_code == 401


def test_every_subject_id_is_a_category():
    assert {s['id'] for s in guide.SUBJECTS} == {c['id'] for c in catalog.CATEGORIES}
