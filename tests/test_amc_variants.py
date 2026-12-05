"""New versions of bank problems (backend/amc/variants.py): every draw of every
template is checked, and a student who has met a topic's problems gets new
versions of them in its practice sets.
"""
from datetime import date, timedelta
from fractions import Fraction as F

import pytest

from backend.amc import bank, engine, planning, practice, variants
from backend.amc import problems as pb
from tests.test_amc_sets import same, value

SEEDS = range(1, 301)


@pytest.mark.parametrize('source', sorted(variants.TEMPLATES))
def test_every_draw_has_one_right_answer_worked_two_ways(source):
    t, base = variants.TEMPLATES[source], bank.BY_ID[source]
    statements = set()
    for seed in SEEDS:
        p = variants.make(source, seed)
        # make() serves a draw only when the formula and brute force agree.
        assert p is not None, (source, seed)
        vals = [value(c) for c in p['choices']]
        assert len(set(map(str, vals))) == 5 and vals == sorted(vals), (source, seed, p['choices'])
        import random
        q = t.draw(random.Random('{}|{}'.format(source, seed)))
        assert same(vals['ABCDE'.index(p['answer'])], float(F(t.brute(q)))), (source, seed)
        assert p['statement'].count('$') % 2 == 0 and p['solution'][-1].startswith('The answer is')
        assert (p['topic'], p['technique'], p['rating']) == (base['topic'], base['technique'], base['rating'])
        statements.add(p['statement'])
    # New numbers, not the same problem over and over.
    assert len(statements) >= 10, source


def test_a_variant_is_drawn_again_from_its_id_and_looked_up_like_any_problem():
    pid = variants.variant_id('mock10-1-13', 7)
    assert variants.split_id(pid) == ('mock10-1-13', 7)
    assert pb.get(pid) == variants.make('mock10-1-13', 7) and pb.get(pid)['variant_of'] == 'mock10-1-13'
    shown = engine.public(pb.get(pid))['variant_of']
    assert shown['id'] == 'mock10-1-13' and shown['number'] == 13 and 'Set 1' in shown['name']
    for bad in ('var-nope-3', 'var-mock10-1-13-x', 'mock10-1-13'):
        assert variants.get(bad) is None


def _seen_long_ago(topic):
    day = (date(2026, 11, 20) - timedelta(days=30)).isoformat() + 'T10:00:00'
    return [{'problem_id': p['id'], 'answer': str(p['answer']), 'correct': True, 'seconds': 90,
             'source': 'practice', 'at': day} for p in pb.all_problems()
            if p['level'] == 'AMC 10' and topic in [p['topic']] + p['also']]


def test_once_a_topic_s_own_problems_are_met_its_sets_deal_new_versions_of_them():
    today, mix = date(2026, 11, 20), planning.difficulty_mix(4.2, 2)
    # A topic with a set's worth of its own problems not met: no new versions yet.
    fresh = practice.build('probability', 'practice', 'AMC 10', 4.5, 4.2, mix, {}, {}, 'u', today)
    assert not [pid for pid in fresh['problems'] if pid.startswith(variants.PREFIX)]
    # A topic with fewer than a set holds: new versions of its problems join them,
    # so the set is its own problems and new versions of them, not problems only
    # tagged with it.
    small = practice.build('quadratics', 'practice', 'AMC 10', 4.5, 4.2, mix, {}, {}, 'u', today)
    own = [p for p in pb.all_problems() if p['level'] == 'AMC 10' and p['topic'] == 'quadratics'
           and not p['id'].startswith(variants.PREFIX)]
    assert len(own) < 8
    assert any(pid.startswith(variants.PREFIX) for pid in small['problems'])
    assert sum(pb.get(pid)['topic'] == 'quadratics' for pid in small['problems']) >= len(small['problems']) - 1
    hist = engine.history(_seen_long_ago('quadratics'))
    later = practice.build('quadratics', 'practice', 'AMC 10', 4.5, 4.2, mix, hist, {}, 'u', today)
    new = [pid for pid in later['problems'] if pid.startswith(variants.PREFIX)]
    assert new and all(pb.get(pid)['topic'] == 'quadratics' for pid in new)
    # One met already is not dealt again: the next seed comes instead.
    hist = engine.history(_seen_long_ago('quadratics') + [
        {'problem_id': pid, 'answer': 'A', 'correct': False, 'seconds': 90, 'source': 'practice',
         'at': '2026-10-01T10:00:00'} for pid in new])
    again = practice.build('quadratics', 'practice', 'AMC 10', 4.5, 4.2, mix, hist, {}, 'u', today)
    assert not set(new) & set(again['problems'])


def test_a_variant_can_be_answered_and_shown_like_any_problem(client):
    pid = variants.variant_id('mock10-6-15', 3)
    page = client.get('/api/amc/problems/' + pid).json()
    assert page['success'], page
    right = pb.get(pid)['answer']
    reply = client.post('/api/amc/problems/{}/attempt'.format(pid), json={'answer': right, 'seconds': 60}).json()
    assert reply['success'] and reply['correct'], reply
