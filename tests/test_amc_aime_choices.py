"""An AIME problem has no choices; outside a timed AIME sitting it can be done
with five (backend/amc/engine.py `int_choices`, Settings `aime_choices`), and
Settings says in which sets the technique is shown at the top (`technique_in`)."""
from backend.amc import engine
from backend.amc import problems as pb


def _integer_problems():
    return [p for p in pb.all_problems() if not p.get('choices') and p.get('answer') is not None]


def test_every_integer_problem_gets_five_sorted_choices_with_its_answer():
    rows = _integer_problems()
    assert rows
    places = set()
    for p in rows:
        got = engine.int_choices(p)
        assert got is not None, p['id']
        nums = [int(v) for v in got]
        assert len(set(nums)) == 5 and nums == sorted(nums), (p['id'], got)
        assert all(0 <= n <= 999 for n in nums), (p['id'], got)
        assert str(int(p['answer'])) in got, (p['id'], got)
        places.add(got.index(str(int(p['answer']))))
        assert engine.int_choices(p) == got                 # the same every time
    assert places == {0, 1, 2, 3, 4}                        # the answer is not always in one place


def test_extreme_answers_still_get_five():
    for a in (0, 1, 5, 99, 500, 998, 999):
        got = engine.int_choices({'id': 'x-{}'.format(a), 'answer': a})
        assert len(got) == 5 and str(a) in got


def test_a_problem_with_choices_gets_none_and_public_carries_them():
    amc = next(p for p in pb.all_problems() if p.get('choices'))
    assert engine.int_choices(amc) is None
    aime = _integer_problems()[0]
    assert engine.public(aime)['int_choices'] == engine.int_choices(aime)


def test_aime_choices_and_technique_places_are_settings(client):
    s = client.get('/api/settings').json()['settings']
    assert s['aime_choices'] is True and s['technique_in'] == ['learn']
    reply = client.post('/api/settings', json={'values': {'aime_choices': False,
                                                          'technique_in': ['review', 'timed', 'learn']}}).json()
    assert reply['success'], reply
    s = client.get('/api/settings').json()['settings']
    assert s['aime_choices'] is False and sorted(s['technique_in']) == ['learn', 'review', 'timed']
    # Off everywhere is a choice too; a place that is not a set is not.
    assert client.post('/api/settings', json={'values': {'technique_in': []}}).json()['success']
    bad = client.post('/api/settings', json={'values': {'technique_in': ['nowhere']}}).json()
    assert not bad['success'] or client.get('/api/settings').json()['settings']['technique_in'] == []
