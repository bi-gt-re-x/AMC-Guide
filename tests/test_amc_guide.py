"""The Guide page's outlines (backend/amc/guide.py) and their endpoint. Every algebra
sample problem's answer is worked out again here, by brute force or numerically;
the other subjects' are in tests/test_amc_guide_samples.py."""
import cmath
import itertools
import math
import re
from fractions import Fraction as F

import pytest

from backend.amc import catalog, guide, techniques
from tests.test_amc_sets import value


def _close(x, n):
    assert abs(x - n) < 1e-6, (x, n)
    return n


def _average_speed():
    return F(24) / (F(12, 12) + F(12, 6))


def _infinite_geometric():
    r = 1 - F(12, 18)
    return 12 * r


def _cubic_roots(b, c, d):
    """Roots of t^3 + bt^2 + ct + d, by Durand-Kerner."""
    z = [complex(0.4, 0.9) ** k for k in range(3)]
    for _ in range(500):
        for i in range(3):
            others = math.prod(z[i] - z[j] for j in range(3) if j != i)
            z[i] -= (z[i] ** 3 + b * z[i] ** 2 + c * z[i] + d) / others
    return z


def _w_graph(k):
    return len({x for s in (6 + k, 6 - k) if s >= 0 for x in (s, -s)}) if k >= 0 else 0


def _minimum(f, lo, hi):
    return min(f(lo + (hi - lo) * i / 200000) for i in range(200001))


def _lagrange(points, x):
    return sum(y * math.prod(F(x - b, a - b) for b, _ in points if b != a) for a, y in points)


def _fermat():
    """x, y, z from the 3-4-5 triangle's Fermat point, by Newton's method on the three equations."""
    x, y, z = 1.0, 2.0, 3.0
    for _ in range(200):
        f = [x*x + x*y + y*y - 9, y*y + y*z + z*z - 16, z*z + z*x + x*x - 25]
        m = [[2*x + y, x + 2*y, 0], [0, 2*y + z, y + 2*z], [2*x + z, 0, 2*z + x]]
        det = lambda a: (a[0][0]*(a[1][1]*a[2][2] - a[1][2]*a[2][1]) - a[0][1]*(a[1][0]*a[2][2] - a[1][2]*a[2][0])
                         + a[0][2]*(a[1][0]*a[2][1] - a[1][1]*a[2][0]))
        d = det(m)
        step = [det([[f[r] if c == i else m[r][c] for c in range(3)] for r in range(3)]) / d for i in range(3)]
        x, y, z = x - step[0], y - step[1], z - step[2]
    assert min(x, y, z) > 0
    return x*y + y*z + z*x


W7 = [cmath.exp(2j * math.pi * k / 7) for k in range(7)]

ANSWERS = {
    'fractions-and-order-of-operations': lambda: (F(1, 2) + F(1, 3)) / (F(1, 2) - F(1, 3)),
    'turning-words-into-equations': lambda: next(3 * x for x in range(1, 99) if 3 * x - 14 == x + 14),
    'percents-as-multipliers': lambda: F(60) / (F(5, 4) * F(4, 5)),
    'laws-of-exponents': lambda: (8 ** 4 * 4 ** 3).bit_length() - 1,
    'adding-an-evenly-spaced-list': lambda: sum(range(7, 84, 4)),
    'rates-and-average-speed': _average_speed,
    'systems-you-can-add-up': lambda: next(x * y * z for x, y, z in itertools.product(range(-20, 21), repeat=3)
                                           if (x + y, y + z, z + x) == (11, 16, 13)),
    'difference-of-squares': lambda: 2026 ** 2 - 2024 ** 2,
    'factoring-a-quadratic': lambda: (lambda r: max(r) - min(r))([x for x in range(-50, 51) if x * x - 9 * x - 36 == 0]),
    'absolute-value-equations': lambda: sum({F(n, 6) for n in range(-600, 601) if abs(2 * F(n, 6) - 7) == F(n, 6) + 1}),
    'vietas-formulas-for-a-quadratic': lambda: _close(sum(((7 + s * math.sqrt(29)) / 2) ** 2 for s in (1, -1)), 39),
    'the-discriminant': lambda: sum(1 for k in range(-50, 51) if k * k - 36 < 0),
    'infinite-geometric-series': _infinite_geometric,
    'reading-a-function-rule': lambda: next(x * x + 3 * x for x in range(99) if 2 * x + 1 == 7),
    'powers-of-x-plus-1-over-x': lambda: _close((2 + math.sqrt(3)) ** 3 + (2 + math.sqrt(3)) ** -3, 52),
    'logarithm-rules': lambda: _close(math.log(3, 2) * math.log(5, 3) * math.log(64, 5), 6),
    'simons-favorite-factoring-trick': lambda: sum(1 for x in range(1, 200) for y in range(1, 200)
                                                   if x * y - 3 * x - 2 * y == 12),
    'completing-the-square-for-a-minimum': lambda: min(x * x + y * y - 6 * x + 4 * y + 20
                                                       for x in range(-20, 21) for y in range(-20, 21)),
    'telescoping-sums': lambda: _close(sum(1 / (math.sqrt(k) + math.sqrt(k + 1)) for k in range(1, 25)), 4),
    'counting-solutions-on-a-graph': lambda: sum(1 for k in range(-5, 50) if _w_graph(k) == 4),
    'floor-equations': lambda: (lambda x: x.numerator + x.denominator)(
        next(F(29, a) for a in range(1, 30) if math.floor(F(29, a)) == a)),
    'am-gm-with-a-split-term': lambda: _close(_minimum(lambda x: x * x + 16 / x, 0.5, 4.5), 12),
    'a-polynomial-as-a-product-of-its-roots': lambda: _close(abs(math.prod(1 + r for r in _cubic_roots(-4, 2, 3)) - 4) + 4, 4),
    'logarithms-as-one-unknown': lambda: next(x + y for x in range(2, 16) for y in [256 / x] if y > x
                                              and abs(math.log(y, x) + math.log(x, y) - 10 / 3) < 1e-9),
    'functional-equations': lambda: next(a for a in range(-50, 51) if 2 * (F(3, 2) - 2 * a) + a == 6),
    'systems-in-the-sum-and-product': lambda: next(x * x + y * y for x in range(1, 25) for y in range(1, 25)
                                                   if x + y + x * y == 23 and x * y * (x + y) == 120),
    'remainders-of-polynomials': lambda: _lagrange([(1, 5), (3, 11)], 100),
    'coefficients-with-the-binomial-theorem': lambda: sum(2 ** 4 for c in itertools.combinations(range(7), 4)),
    'taking-the-log-of-both-sides': lambda: _close(math.prod(
        10.0 ** u for u in range(-50, 51) if u * u == 3 + 2 * u), 100),
    'arithmetic-meets-geometric': lambda: next((10 - d) * 10 * (10 + d) for d in range(1, 10)
                                               if 12 ** 2 == (11 - d) * (15 + d)),
    'newtons-sums': lambda: next(a ** 4 + b ** 4 + c ** 4 for a, b, c in itertools.product(range(-5, 6), repeat=3)
                                 if (a + b + c, a * a + b * b + c * c, a ** 3 + b ** 3 + c ** 3) == (2, 6, 8)),
    'polar-form-of-a-complex-number': lambda: next(round(w.real) for n in range(1, 50)
                                                   for w in [complex(math.sqrt(3), 1) ** n]
                                                   if w.real > 0 and abs(w.imag) < 1e-6 * abs(w)),
    'telescoping-products': lambda: (lambda x: x.numerator + x.denominator)(
        math.prod(F(k ** 3 - 1, k ** 3 + 1) for k in range(2, 11))),
    'cauchy-schwarz': lambda: _close(_minimum(
        # For each x the best y and z are equal.
        lambda x: x * x + 2 * ((18 - x) / 4) ** 2, -10, 10), 36),
    'sums-of-floors': lambda: sum(math.isqrt(k) for k in range(1, 101)),
    'roots-of-unity-as-a-polynomial': lambda: (lambda x: x.numerator + x.denominator)(
        F(sum(1 / (2 - w) for w in W7[1:]).real).limit_denominator(1000)),
    'the-roots-of-unity-filter': lambda: sum(math.comb(12, k) for k in range(0, 13, 3)),
    'building-a-polynomial-from-its-values': lambda: _lagrange([(k, F(1, k)) for k in range(1, 6)], 6),
    'recursions-hidden-in-a-system': lambda: (lambda a, b, x, y: next(
        a * x ** 5 + b * y ** 5 for _ in [0]
        if [a * x ** n + b * y ** n for n in (1, 2, 3, 4)] == [3, 9, 15, 33]))(2, 1, 2, -1),
    'a-system-that-is-really-a-picture': _fermat,
}


def _entries():
    return [e for s in guide.SUBJECTS for e in s['entries']]


def test_there_is_a_subject_for_each_category_of_the_catalog():
    assert [(s['id'], s['name'], s['color']) for s in guide.SUBJECTS] == [
        (c['id'], c['name'], c['color']) for c in catalog.CATEGORIES]
    ranges = [x['ratings'] for x in guide.LEVELS]
    assert all(a[1] < b[0] for a, b in zip(ranges, ranges[1:])) and ranges[0][0] == 1 and ranges[-1][1] == 12
    ids = [e['id'] for e in _entries()]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize('subject', guide.SUBJECTS, ids=lambda s: s['id'])
def test_each_subject_climbs_every_level_in_order(subject):
    levels = [e['level'] for e in subject['entries']]
    assert levels == sorted(levels) and set(levels) == {x['level'] for x in guide.LEVELS}
    assert len(subject['goals']) == len(set(subject['goals'])) == len(guide.LEVELS)
    # Every topic the catalog has in this subject is somewhere in its outline, and no other.
    assert {e['topic'] for e in subject['entries']} == {
        t['id'] for t in catalog.TOPICS if t['category'] == subject['id']}


def test_every_entry_has_a_sample_problem():
    assert all(e['sample'] for e in _entries())
    # No two entries share a sample problem.
    problems = [e['sample']['problem'] for e in _entries()]
    assert len(problems) == len(set(problems))


@pytest.mark.parametrize('entry', _entries(), ids=lambda e: e['id'])
def test_each_entry_is_whole(entry):
    assert entry['sheet'] is None or entry['sheet'] in techniques.BY_ID
    sample = entry['sample']
    assert entry['learn']
    for text in [entry['name']] + entry['learn'] + ([sample['problem'], sample['answer']] + sample['steps'] if sample else []):
        assert len(re.findall(r'(?<!\\)\$', text)) % 2 == 0, text
        assert not any(c in text for c in '\b\f\t\r\v\n'), text
        # A backslash belongs inside math; outside it would be shown as typed.
        assert '\\' not in re.sub(r'(?<!\\)\$.*?(?<!\\)\$', '', text).replace('\\$', ''), text


@pytest.mark.parametrize('entry', guide.ALGEBRA, ids=lambda e: e['id'])
def test_each_sample_answer_is_right(entry):
    sample = entry['sample']
    assert len(sample['steps']) >= 2
    found = ANSWERS[entry['id'].split('-', 1)[1]]()
    assert abs(float(found) - float(value(sample['answer']))) < 1e-6, (found, sample['answer'])


def test_the_page_sends_the_outline_with_problems_at_each_level(client):
    body = client.get('/api/amc/guide').json()
    assert body['success'] and [x['level'] for x in body['levels']] == list(range(1, 9))
    entries = body['subjects'][0]['entries']
    assert len(entries) == len(guide.ALGEBRA)
    assert any(e['tries'] for e in entries)
    for e in entries:
        low, high = guide.LEVELS[e['level'] - 1]['ratings']
        assert len(e['tries']) <= 2 and all(low <= p['rating'] <= high for p in e['tries'])
    logs = next(e for e in entries if e['name'] == 'Logarithm rules')
    assert logs['topic'] == {'id': 'logarithms', 'name': 'Logarithms'}
    assert logs['sheet'] == {'id': 'logarithm-rules', 'name': 'Logarithm rules'}
    # Every subject has its sample problems, and problems to try at each level.
    assert len(body['subjects']) == len(catalog.CATEGORIES)
    for s in body['subjects'][1:]:
        assert len(s['goals']) == 8 and s['entries']
        assert all(e['sample']['steps'] and e['topic']['name'] for e in s['entries'])
        # Not every entry: the bank has no problem on some subtopics at some levels.
        assert any(e['tries'] for e in s['entries']), s['id']
        for e in s['entries']:
            low, high = guide.LEVELS[e['level'] - 1]['ratings']
            assert all(low <= p['rating'] <= high for p in e['tries'])


def test_the_guide_is_a_signed_in_page(client, app):
    from fastapi.testclient import TestClient
    assert client.get('/guide').status_code == 200
    stranger = TestClient(app)
    assert stranger.get('/guide', follow_redirects=False).status_code in (302, 303, 307, 401)
    assert stranger.get('/api/amc/guide').status_code == 401
