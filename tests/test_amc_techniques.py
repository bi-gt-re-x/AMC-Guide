"""The Techniques page's sheet (backend/amc/techniques.py), its worked examples
(backend/amc/technique_examples.py) and its endpoints."""
import cmath
import functools
import itertools
import math
import re
import statistics
from fractions import Fraction as F

import pytest

from backend.amc import catalog, techniques
from backend.amc import problems as pb
from tests.test_amc_sets import value


def _entries():
    return [e for s in techniques.SECTIONS for e in s['entries']]


def test_every_technique_in_the_bank_is_on_the_sheet():
    on_sheet = {e['technique'] for e in _entries() if e['technique']}
    assert set(catalog.TECHNIQUE_FAMILY) <= on_sheet
    assert on_sheet <= set(catalog.TECHNIQUE_FAMILY)


def test_each_subject_runs_from_the_basics_to_the_advanced():
    tiers = {t['tier'] for t in techniques.TIERS}
    for s in techniques.SECTIONS:
        order = [e['tier'] for e in s['entries']]
        assert order == sorted(order), s['id']
        assert set(order) <= tiers and 1 in order, s['id']
    assert len({s['id'] for s in techniques.SECTIONS}) == len(techniques.SECTIONS)
    names = [e['name'] for e in _entries()]
    assert len(names) == len(set(names))


def test_every_formula_s_math_is_closed():
    # An odd number of unescaped $ would leave the rest of the line as TeX.
    for e in _entries():
        for text in e['formulas'] + [e['tip']]:
            assert len(re.findall(r'(?<!\\)\$', text)) % 2 == 0, (e['name'], text)
        assert e['formulas'] and e['tip'], e['name']


def test_the_page_counts_each_technique_s_problems_and_the_ones_solved(client):
    body = client.get('/api/amc/techniques').json()
    assert body['success'] and [t['name'] for t in body['tiers']] == ['Basics', 'Core', 'Advanced']
    vieta = next(e for s in body['sections'] for e in s['entries'] if e['name'] == "Vieta's formulas")
    used = [p for p in pb.all_problems() if p['technique'] == 'vieta']
    assert vieta['technique'] == {'id': 'vieta', 'name': "Vieta's formulas", 'problems': len(used), 'solved': 0}
    # An entry that is no bank technique counts the served problems tagged with it in sheet_tags.json.
    special = next(e for s in body['sections'] for e in s['entries'] if e['name'] == 'Special right triangles')
    tagged = techniques.SHEET_PROBLEMS['special-right-triangles'] & {p['id'] for p in pb.all_problems()}
    assert tagged
    assert special['technique'] == {'id': 'special-right-triangles', 'name': 'Special right triangles',
                                    'problems': len(tagged), 'solved': 0}
    plain = next(e for s in body['sections'] for e in s['entries'] if e['name'] == 'Variance and standard deviation')
    assert plain['technique'] is None

    right = used[0]
    reply = client.post('/api/amc/problems/{}/attempt'.format(right['id']),
                        json={'answer': str(right['answer']), 'seconds': 60}).json()
    assert reply['success'] and reply['correct'], reply
    body = client.get('/api/amc/techniques').json()
    vieta = next(e for s in body['sections'] for e in s['entries'] if e['name'] == "Vieta's formulas")
    assert vieta['technique']['solved'] == 1


def test_the_page_is_a_signed_in_page(client, app):
    from fastapi.testclient import TestClient
    # Resources is the page's name now; /techniques, its old address, still serves (and redirects in the app).
    for path in ('/resources', '/techniques'):
        assert client.get(path).status_code == 200
        stranger = TestClient(app).get(path, follow_redirects=False)
        assert stranger.status_code in (302, 303, 307, 401)


def test_each_technique_has_its_own_address_in_order():
    ids = [e['id'] for e in _entries()]
    assert len(ids) == len(set(ids)) and all(i and i == i.lower() and ' ' not in i for i in ids)
    assert techniques.BY_ID['vietas-formulas'][0]['name'] == "Vieta's formulas"
    for s in techniques.SECTIONS:
        assert [e['number'] for e in s['entries']] == list(range(1, len(s['entries']) + 1))


def test_a_technique_s_page_has_its_neighbours_and_problems_to_try(client):
    body = client.get('/api/amc/techniques/vietas-formulas').json()
    assert body['success'] and body['entry']['name'] == "Vieta's formulas"
    assert body['section']['id'] == 'algebra' and body['tier']['name'] == 'Core'
    algebra = techniques.SECTIONS[0]['entries']
    i = body['entry']['number'] - 1
    assert body['previous']['id'] == algebra[i - 1]['id'] and body['next']['id'] == algebra[i + 1]['id']
    tries = body['tries']
    assert 0 < len(tries) <= 3 and all(pb.get(p['id'])['technique'] == 'vieta' for p in tries)
    assert [p['rating'] for p in tries] == sorted(p['rating'] for p in tries)
    # Solved ones go to the back.
    first = pb.get(tries[0]['id'])
    client.post('/api/amc/problems/{}/attempt'.format(first['id']), json={'answer': str(first['answer']), 'seconds': 60})
    again = client.get('/api/amc/techniques/vietas-formulas').json()
    assert first['id'] not in [p['id'] for p in again['tries']] and again['entry']['technique']['solved'] == 1
    # The first of a subject has nothing before it; a formula with no technique, nothing to try.
    first_page = client.get('/api/amc/techniques/setting-up-equations').json()
    assert first_page['previous'] is None and first_page['next']['id'] == algebra[1]['id']
    plain = client.get('/api/amc/techniques/variance-and-standard-deviation').json()
    assert plain['tries'] == [] and plain['entry']['technique'] is None
    assert client.get('/api/amc/techniques/no-such-thing').status_code == 404


def test_the_sheet_tags_name_real_problems_and_untagged_entries_only():
    """sheet_tags.json tags bank and official problems with the entries that are no bank technique."""
    import json
    from backend.amc import bank, official
    with open(techniques.SHEET_TAGS_PATH) as f:
        raw = json.load(f)
    # Nothing in the file is dropped on load: every id is a problem, every tag an untagged entry.
    assert techniques.SHEET_TAGS == {pid: ids for pid, ids in raw.items()}
    untagged = {e['id'] for e in _entries() if not e['technique']}
    for pid, ids in raw.items():
        # A bank problem, or a problem of an official paper the catalog lists
        # (the papers themselves are imported per install, not in the tests).
        assert pid in bank.BY_ID or official.split_id(pid), pid
        assert ids and len(ids) == len(set(ids)) and set(ids) <= untagged, (pid, ids)
    assert sum(1 for pid in raw if official.split_id(pid)) > 2000
    # Most of the untagged entries have problems now.
    assert len(techniques.SHEET_PROBLEMS) >= 40


def test_an_untagged_entry_s_page_offers_its_tagged_problems(client):
    body = client.get('/api/amc/techniques/percents-and-percent-change').json()
    tagged = techniques.SHEET_PROBLEMS['percents-and-percent-change'] & {p['id'] for p in pb.all_problems()}
    assert body['entry']['technique'] == {'id': 'percents-and-percent-change', 'name': 'Percents and percent change',
                                          'problems': len(tagged), 'solved': 0}
    assert 0 < len(body['tries']) <= 3 and all(p['id'] in tagged for p in body['tries'])
    # Its "All problems" link filters the Problems list to them.
    listed = client.get('/api/amc/problems', params={'technique': 'percents-and-percent-change'}).json()
    assert {p['id'] for p in listed['problems']} == tagged
    assert {'id': 'percents-and-percent-change', 'name': 'Percents and percent change'} in listed['techniques']


def test_an_imported_paper_s_tagged_problems_count_once_it_is_served(client):
    """Official problems are tagged by id; they count on the sheet only once their paper is imported."""
    from backend.amc import official
    eid = 'percents-and-percent-change'
    paper = [pid for pid in techniques.SHEET_PROBLEMS[eid] if pid.startswith('2015-amc-10a-')]
    assert paper

    def count():
        body = client.get('/api/amc/techniques').json()
        return next(e for s in body['sections'] for e in s['entries'] if e['id'] == eid)['technique']['problems']

    before = count()
    problems = [{'number': n, 'statement': 'Problem {} asks for something.'.format(n),
                 'choices': ['$1$', '$2$', '$3$', '$4$', '$5$'], 'diagram': ''} for n in range(1, 26)]
    official.save_contest('2015-amc-10a', problems, ['A'] * 25, 'temu')
    official.forget()
    assert count() == before + len(paper)
    listed = client.get('/api/amc/problems', params={'technique': eid}).json()
    assert set(paper) <= {p['id'] for p in listed['problems']}


def test_a_technique_s_page_is_a_signed_in_page(client, app):
    from fastapi.testclient import TestClient
    for path in ('/resources/vietas-formulas', '/techniques/vietas-formulas'):
        assert client.get(path).status_code == 200
        stranger = TestClient(app).get(path, follow_redirects=False)
        assert stranger.status_code in (302, 303, 307, 401)


# ---------------------------------------------------------------------------
# The worked examples (backend/amc/technique_examples.py): every answer recomputed
# ---------------------------------------------------------------------------
def _roots(coeffs):
    """All complex roots of a monic polynomial (Durand-Kerner)."""
    n = len(coeffs) - 1
    zs = [complex(0.4, 0.9) ** k for k in range(n)]
    poly = lambda z: sum(c * z ** (n - i) for i, c in enumerate(coeffs))
    for _ in range(500):
        zs = [z - poly(z) / math.prod(z - w for j, w in enumerate(zs) if j != i) for i, z in enumerate(zs)]
    return zs


def _poly_mul(a, b):
    out = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return out


def _angle(p, q, r):
    """The angle at q, in degrees."""
    a = complex(*p) - complex(*q)
    b = complex(*r) - complex(*q)
    return math.degrees(abs(cmath.phase(b / a)))


def _triangle(a, b, c):
    """Vertices A, B, C for sides a = BC, b = CA, c = AB, with B at the origin and C on the x-axis."""
    x = (c * c + a * a - b * b) / (2 * a)
    return (x, math.sqrt(c * c - x * x)), (0.0, 0.0), (float(a), 0.0)


def _rank(rows):
    rows = [list(map(F, r)) for r in rows]
    rank, col = 0, 0
    while rank < len(rows) and col < len(rows[0]):
        pivot = next((i for i in range(rank, len(rows)) if rows[i][col]), None)
        if pivot is None:
            col += 1
            continue
        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        for i in range(len(rows)):
            if i != rank and rows[i][col]:
                f = rows[i][col] / rows[rank][col]
                rows[i] = [x - f * y for x, y in zip(rows[i], rows[rank])]
        rank, col = rank + 1, col + 1
    return rank


def _pentagon_diagonal():
    pts = [cmath.exp(2j * math.pi * k / 5) for k in range(5)]
    return abs(pts[0] - pts[2]) / abs(pts[0] - pts[1])


def _rotate_square():
    # B at the origin, C = (s, 0), A = (0, s). PB = 2, PC = 3, PA = 1 give
    # x = (s^2 - 5) / 2s, y = (s^2 + 3) / 2s and s^4 - 10s^2 + 17 = 0; P is inside for s^2 = 5 + 2 sqrt 2.
    s = math.sqrt(5 + 2 * math.sqrt(2))
    p = ((s * s - 5) / (2 * s), (s * s + 3) / (2 * s))
    assert math.isclose(math.dist(p, (0, 0)), 2) and math.isclose(math.dist(p, (s, 0)), 3) and math.isclose(math.dist(p, (0, s)), 1)
    return _angle((0.0, s), p, (0.0, 0.0))


def _games(n):
    win = [False] * (n + 1)
    for k in range(1, n + 1):
        win[k] = any(not win[k - t] for t in (1, 2, 3) if t <= k)
    return next(t for t in (1, 2, 3) if not win[n - t])


def _expected_hh():
    # Probability the first HH ends at flip n, by a two-state chain, summed far enough out.
    total, state = 0.0, {0: 1.0, 1: 0.0}
    for n in range(1, 3000):
        done = state[1] * 0.5
        total += n * done
        state = {0: 0.5 * (state[0] + state[1]), 1: 0.5 * state[0]}
    return total


def _ints_in_triangle(p, q, r):
    def inside(x, y):
        d = [((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) for a, b in ((p, q), (q, r), (r, p))]
        return all(v > 0 for v in d) or all(v < 0 for v in d)
    return sum(inside(x, y) for x in range(0, 10) for y in range(0, 10))


def _necklaces(n):
    seen = set()
    for c in itertools.product((0, 1), repeat=n):
        seen.add(min(c[i:] + c[:i] for i in range(n)))
    return len(seen)


def _balanced(n):
    return sum(1 for s in itertools.product('()', repeat=2 * n)
               if all(s[:i + 1].count('(') >= s[:i + 1].count(')') for i in range(2 * n)) and s.count('(') == n)


def _knights():
    out = set()
    for a, b, c in itertools.product((True, False), repeat=3):
        if a == (not b) and b == (not c) and c == (not a and not b):
            out.add(a + b + c)
    (only,) = out
    return only


def _close_pair_area(d, n=1000):
    # Exact by the trapezoid rule: the length of the good y-interval is piecewise linear in x,
    # with its corners on the grid.
    f = lambda x: min(F(1), x + d) - max(F(0), x - d)
    xs = [F(i, n) for i in range(n + 1)]
    return sum((f(a) + f(b)) / 2 * (b - a) for a, b in zip(xs, xs[1:]))


CHECKS = {
    # Algebra
    'setting-up-equations': lambda: next(s for s in range(1, 100) if 3 * s + 12 == 2 * (s + 12)),
    'percents-and-percent-change': lambda: F(12, 10) * F(8, 10),
    'rates-work-and-speed': lambda: 1 / (F(1, 3) + F(1, 6)),
    'laws-of-exponents': lambda: next(x for x in range(-10, 10) if F(8) ** x == F(4) ** (x + 1)),
    'special-products': lambda: 1001 ** 2 - 999 ** 2,
    'clearing-denominators': lambda: next(x for x in range(1, 100) if F(1, x) + F(1, x + 2) == F(5, 12)),
    'lines-and-linear-systems': lambda: (lambda x, y: x + y)(F(17 * 3 - 13 * 2, 5), F(13 * 3 - 17 * 2, 5)),
    'substitution': lambda: sum(x for x in range(1, 20) if x ** 4 - 13 * x ** 2 + 36 == 0),
    'absolute-value': lambda: sum(F(k, 6) for k in range(-600, 600) if abs(2 * F(k, 6) - 1) == F(k, 6) + 4),
    'arithmetic-sequences-and-sums': lambda: sum(range(3, 100, 4)),
    'quadratic-formula-and-discriminant': lambda: sum(1 for k in range(-50, 51) if k * k - 36 < 0),
    'completing-the-square': lambda: math.sqrt(3 ** 2 + 4 ** 2 - 0),
    'vietas-formulas': lambda: sum(1 / r for r in _roots([1, -7, 3])).real,
    'symmetric-expressions': lambda: sum(r ** 3 for r in _roots([1, -5, 3])).real,
    'simons-favorite-factoring-trick': lambda: sum(1 for x in range(1, 200) for y in range(1, 200) if x * y - 2 * x - 3 * y == 0),
    'squaring': lambda: (lambda x: x * x + 1 / (x * x))(2 + math.sqrt(3)),
    'geometric-sequences-and-series': lambda: sum((2 / 3) ** k for k in range(200)),
    'telescoping': lambda: sum(F(1, k * (k + 1)) for k in range(1, 100)),
    'functions-composition-and-inverses': lambda: (lambda f, g: f(g(3)) - g(f(1)))(lambda x: 2 * x + 3, lambda x: x * x - 1),
    'graph-transformations': lambda: (0 - 3) ** 2 - 2,
    'logarithm-rules': lambda: math.prod(math.log(k + 1) / math.log(k) for k in range(2, 64)),
    'floor-and-fractional-part': lambda: next(F(17, n) for n in range(1, 18) if math.floor(F(17, n)) == n),
    'remainder-and-factor-theorems': lambda: (-1) ** 51 + 3 * (-1) ** 2 - 5,
    'rational-root-theorem': lambda: next(x for x in (F(s * p, q) for p in (1, 2) for q in (1, 2) for s in (1, -1))
                                         if 2 * x ** 3 - x ** 2 + 4 * x - 2 == 0),
    'binomial-theorem': lambda: math.comb(6, 3) * 2 ** 3 * (-1) ** 3,
    'complex-numbers': lambda: (lambda z: z.real + z.imag)((3 + 1j) / (1 - 1j)),
    'am-gm': lambda: min(x / 1000 + 9 / (x / 1000) for x in range(1, 20000)),
    'repeated-squaring': lambda: pow(3, 20, 7),
    'reciprocal-substitution': lambda: (lambda a: [a := a / (1 + a) for _ in range(49)][-1])(F(1)),
    'polar-form-and-de-moivre': lambda: ((1 + 1j) ** 8).real,
    'roots-of-unity': lambda: ((1 - cmath.exp(2j * math.pi / 3)) * (1 - cmath.exp(4j * math.pi / 3))).real,
    'newtons-sums': lambda: sum(r ** 3 for r in _roots([1, -3, 1, -2])).real,
    # The bound, and (1, 2, 3) on the sphere reaching it.
    'cauchy-schwarz': lambda: (lambda bound, reached: reached if math.isclose(reached, bound) else None)(
        math.sqrt((1 + 4 + 9) * 14), 1 + 2 * 2 + 3 * 3),
    'factoring-identities-worth-knowing': lambda: sum(r ** 3 for r in _roots([1, 0, -3, -4])).real,
    'nonlinear-systems': lambda: next(abs(x - (7 - x)) for x in range(-20, 20) if x * x + (7 - x) ** 2 == 29),
    # Number theory
    'divisibility-rules': lambda: sum(1 for a in range(10) for b in range(10) if (3070 + 100 * a + b) % 36 == 0),
    'parity': lambda: sum(1 for a in range(1, 11) for b in range(1, 11) if (a * a + b * b) % 2),
    'prime-factorization': lambda: next(k for k in range(1, 1000) if round((72 * k) ** (1 / 3)) ** 3 == 72 * k),
    'counting-divisors': lambda: sum(1 for d in range(1, 721) if 720 % d == 0),
    'gcd-and-lcm': lambda: next(x for x in range(1, 1000) if math.gcd(36, x) == 6 and math.lcm(36, x) == 180),
    'remainders-and-modular-arithmetic': lambda: 1234 * 5678 % 9,
    'units-digits-and-cycles': lambda: pow(3, 2026, 10),
    'digits-and-bases': lambda: next(b for b in range(3, 64) if b * b + 2 * b + 1 == 64),
    'repeating-decimals': lambda: (lambda f: f.numerator + f.denominator)(F(36, 99)),
    'euclidean-algorithm': lambda: math.gcd(2 ** 24 - 1, 2 ** 18 - 1),
    'sum-and-product-of-divisors': lambda: sum(d for d in range(1, 73) if 72 % d == 0),
    'legendres-formula-and-trailing-zeros': lambda: len(str(math.factorial(125))) - len(str(math.factorial(125)).rstrip('0')),
    'chinese-remainder-theorem': lambda: next(n for n in range(1, 200) if n % 3 == 2 and n % 5 == 3 and n % 7 == 2),
    'linear-diophantine-equations': lambda: sum(1 for x in range(1, 40) for y in range(1, 30) if 3 * x + 5 * y == 100),
    'differences-of-squares': lambda: sum(1 for a in range(1, 100) for b in range(1, a) if a * a - b * b == 45),
    'perfect-squares-and-cubes': lambda: next(n for n in range(1, 1000) if math.isqrt(540 * n) ** 2 == 540 * n),
    'fermats-little-theorem': lambda: pow(2, 100, 13),
    'eulers-totient': lambda: sum(1 for k in range(1, 101) if math.gcd(k, 100) == 1),
    'orders': lambda: next(k for k in range(1, 41) if pow(10, k, 41) == 1),
    'wilsons-theorem': lambda: math.factorial(15) % 17,
    'lifting-the-exponent': lambda: (lambda n: (n & -n).bit_length() - 1)(3 ** 16 - 1),
    'sums-of-two-squares': lambda: sum(1 for x in range(-6, 7) for y in range(-6, 7) if x * x + y * y == 25),
    'binomial-coefficients-mod-a-prime': lambda: sum(math.comb(10, k) % 2 for k in range(11)),
    # Counting & probability
    'multiplication-principle': lambda: sum(1 for n in range(100, 1000)
                                           if all(int(c) % 2 for c in str(n)) and len(set(str(n))) == 3),
    'casework': lambda: sum(1 for n in range(1, 100) if sum(map(int, str(n))) == 9),
    'permutations': lambda: len(set(itertools.permutations('BANANA'))),
    'combinations': lambda: sum(1 for c in itertools.combinations(range(9), 3) if sum(1 for i in c if i >= 5) == 2),
    'complementary-counting': lambda: sum(1 for n in range(1000, 10000) if '7' in str(n)),
    'probability-basics': lambda: F(sum(1 for a in range(1, 7) for b in range(1, 7) if a + b == 8), 36),
    'overcounting-and-dividing-out': lambda: len(list(itertools.combinations(range(10), 2))),
    'symmetry': lambda: F(sum(1 for p in itertools.permutations(range(5)) if p.index(0) < p.index(1)), 120),
    'pigeonhole-principle': lambda: next(k for k in range(1, 10)
                                        if all(len(set(c)) < k for c in itertools.product(range(3), repeat=k))),
    'stars-and-bars': lambda: sum(1 for c in itertools.product(range(1, 11), repeat=4) if sum(c) == 10),
    'pascals-triangle-and-the-hockey-stick': lambda: sum(math.comb(n, 3) for n in range(3, 11)),
    'inclusion-exclusion': lambda: sum(1 for n in range(1, 101) if n % 2 == 0 or n % 3 == 0 or n % 5 == 0),
    'lattice-paths': lambda: sum(1 for p in set(itertools.permutations('RRRRUUU'))
                                 if any(p[:i].count('R') == 2 and p[:i].count('U') == 1 for i in range(8))),
    'conditional-probability': lambda: F(1, sum(1 for c in itertools.product('HT', repeat=2) if 'H' in c)),
    'expected-value-and-linearity': lambda: F(sum(sum(p[i] == i for i in range(6)) for p in itertools.permutations(range(6))), 720),
    'geometric-probability': lambda: _close_pair_area(F(1, 2)),
    'bijection': lambda: sum(1 for a, b, c in itertools.combinations(range(1, 11), 3) if b - a > 1 and c - b > 1),
    'recursion': lambda: (lambda f: f(f, 10))(lambda f, n: 1 if n <= 1 else f(f, n - 1) + f(f, n - 2)),
    'states': _expected_hh,
    'reflection-principle-and-catalan-numbers': lambda: _balanced(4),
    'burnsides-lemma': lambda: _necklaces(6),
    'generating-functions': lambda: sum(1 for c in itertools.product(range(1, 7), repeat=3) if sum(c) == 10),
    'graph-theory': lambda: 2 - 12 + 30,
    # Geometry
    # A at the origin, AB = AC = 1: D = tC on AC with BD = BC has t = 2cos 40 - 1 (t = 1 is C).
    'angle-chasing': lambda: (lambda c: _angle((0.0, 0.0), (1.0, 0.0), ((2 * c[0] - 1) * c[0], (2 * c[0] - 1) * c[1])))(
        (math.cos(math.radians(40)), math.sin(math.radians(40)))),
    'polygon-angles-and-diagonals': lambda: next(n for n in range(3, 100) if F(180 * (n - 2), n) == 156),
    'pythagorean-theorem-and-triples': lambda: math.sqrt(25 ** 2 - 7 ** 2),
    'special-right-triangles': lambda: 0.5 * (10 * math.sin(math.radians(30))) * (10 * math.cos(math.radians(30))),
    'area-formulas': lambda: (8 + 14) * math.sqrt(5 ** 2 - 3 ** 2) / 2,
    'circle-basics': lambda: math.pi * 36 * 120 / 360,
    'triangle-inequality-and-side-facts': lambda: sum(1 for x in range(1, 30) if x < 14 and 5 < x + 9 and 9 < x + 5),
    'decomposition': lambda: 100 - 4 * F(9, 2),
    'coordinates': lambda: min(math.dist((1, 2), (x / 1000, (21 - 3 * x / 1000) / 4)) for x in range(-5000, 10000)),
    'similar-triangles': lambda: 8 * F(10, 4) ** 2,
    'auxiliary-lines': lambda: math.hypot(8, 6),
    'area-ratios': lambda: 28 * F(2, 7),
    'inscribed-angles': lambda: _angle((1.0, 0.0),
                                       (math.cos(math.radians(235)), math.sin(math.radians(235))),
                                       (math.cos(math.radians(110)), math.sin(math.radians(110)))),
    'power-of-a-point': lambda: 36 / 4 - 4,
    'inradius-circumradius-and-tangent-lengths': lambda: F(8 * 15, 2) / F(8 + 15 + 17, 2),
    'angle-bisector-theorem': lambda: (lambda a, b, c: math.dist(b, next(
        d for d in (tuple(b[i] + (c[i] - b[i]) * t / 100000 for i in range(2)) for t in range(1, 100000))
        if abs(_angle(b, a, d) - _angle(d, a, c)) < 1e-3)))(*_triangle(10, 9, 6)),
    'herons-formula': lambda: (lambda a, b, c: abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2)(
        *_triangle(7, 8, 9)),
    'area-from-two-sides-and-an-angle': lambda: 0.5 * 8 * 10 * math.sin(math.radians(150)),
    'shoelace-formula': lambda: (lambda p: abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1]
                                                   for i in range(len(p)))) / 2)([(0, 0), (5, 1), (6, 6), (1, 4)]),
    'picks-theorem': lambda: _ints_in_triangle((0, 0), (7, 2), (3, 5)),
    'solid-geometry': lambda: math.pi * 9 * math.sqrt(25 - 9) / 3,
    'mass-points': lambda: (lambda a, b, c: (lambda d, e: (lambda p: math.dist(b, p) / math.dist(p, e))(
        # AD and BE meet: solve a + s(d - a) = b + t(e - b).
        (lambda s: (a[0] + s * (d[0] - a[0]), a[1] + s * (d[1] - a[1])))(
            ((e[0] - b[0]) * (a[1] - b[1]) - (e[1] - b[1]) * (a[0] - b[0]))
            / ((e[1] - b[1]) * (d[0] - a[0]) - (e[0] - b[0]) * (d[1] - a[1])))))(
        ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2), (a[0] + (c[0] - a[0]) / 3, a[1] + (c[1] - a[1]) / 3)))(
        (0.3, 4.0), (0.0, 0.0), (6.0, 0.0)),
    'reflect-the-figure': lambda: min(math.dist((0, 3), (x / 1000, 0)) + math.dist((x / 1000, 0), (8, 5))
                                      for x in range(0, 8001)),
    'rotate-the-figure': _rotate_square,
    'british-flag-theorem': lambda: (lambda a2, b2, c2, d2: math.sqrt(a2 + d2))(5, 4, 12, 13),
    'stewarts-theorem-and-medians': lambda: (lambda a, b, c: math.dist(a, ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2)))(
        *_triangle(8, 9, 7)),
    'cyclic-quadrilaterals': lambda: (lambda a, b, c, d: (lambda cb: 0.5 * (a * b + c * d) * math.sqrt(1 - cb * cb))(
        (a * a + b * b - c * c - d * d) / (2 * (a * b + c * d))))(2, 3, 4, 5),
    'ptolemys-theorem': _pentagon_diagonal,
    'tangent-circles': lambda: math.sqrt(13 ** 2 - 5 ** 2),
    'triangle-centers': lambda: (lambda a, b, c: (lambda o, i: math.dist(o, i))(
        # Circumcenter: equidistant from all three; incenter: weighted by the opposite sides.
        (lambda ax, ay, bx, by, cx, cy: (lambda d: (
            ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d,
            ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d))(
            2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))))(*a, *b, *c),
        ((14 * a[0] + 15 * b[0] + 13 * c[0]) / 42, (14 * a[1] + 15 * b[1] + 13 * c[1]) / 42)))(*_triangle(14, 15, 13)),
    'complex-coordinates': lambda: next(z.real for z in ((4 + 2j) * cmath.exp(1j * math.pi / 3),
                                                         (4 + 2j) * cmath.exp(-1j * math.pi / 3)) if z.imag > 0),
    'conics': lambda: 2 * math.sqrt(25 - 9),
    # Trigonometry
    'right-triangle-trig': lambda: math.tan(math.asin(5 / 13)),
    'pythagorean-identities': lambda: next(math.sin(t) * math.cos(t) for t in (math.atan2(3, 4),)
                                           if math.isclose(math.sin(t) + math.cos(t), 1.4)),
    'unit-circle-and-symmetry': lambda: sum(1 for x in range(360)
                                            if math.isclose(math.sin(math.radians(2 * x)), math.sin(math.radians(x)), abs_tol=1e-12)),
    'law-of-sines': lambda: 6 / math.sin(math.radians(30)) * math.sin(math.radians(45)),
    'law-of-cosines': lambda: math.degrees(math.acos((9 + 25 - 49) / 30)),
    'double-angle-and-angle-sum': lambda: math.cos(2 * math.acos(1 / 3)),
    'values-worth-knowing': lambda: math.tan(math.radians(75)),
    'sum-to-product-and-product-to-sum': lambda: math.sin(math.radians(75)) - math.sin(math.radians(15)),
    'triple-and-half-angles': lambda: math.cos(3 * math.acos(1 / 4)),
    'inverse-tangents': lambda: math.degrees(math.atan(2) + math.atan(3)),
    # Statistics, logic & misc
    'mean-median-mode-and-range': lambda: 5 * 12 - 4 * 10,
    'weighted-averages-and-mixtures': lambda: F(20 * 80 + 30 * 90, 50),
    'clocks-and-calendars': lambda: (lambda d: min(d, 360 - d))(abs((3 * 30 + 40 * 0.5) - 40 * 6)),
    'logic-puzzles': _knights,
    'games-and-strategy': lambda: _games(21),
    'reading-data-and-graphs': lambda: 240 * F(30, 100) - 240 * F(1, 4),
    'variance-and-standard-deviation': lambda: statistics.pstdev([2, 4, 4, 4, 5, 5, 7, 9]),
    # General problem solving
    'direct-computation': lambda: F(2 ** 10 - 2 ** 8, 2 ** 7 - 2 ** 5),
    'know-the-standard-formula': lambda: sum(k * k for k in range(1, 11)),
    'plug-in-the-answer-choices': lambda: next(x for x in range(1, 6) if 2 ** x + x * x == 32),
    'try-small-cases': lambda: sum(math.factorial(k) for k in range(1, 101)) % 10,
    'make-a-table': lambda: sum(1 for n in range(1, 51) if (n * n + 1) % 5 == 0),
    'work-backwards': lambda: next(x for x in range(-100, 100) if (2 * x - 5) * 3 == 51),
    'estimate': lambda: min((44, 45, 46, 47), key=lambda k: abs(k - math.sqrt(2026))),
    'pairing': lambda: sum(math.sin(math.radians(k)) ** 2 for k in range(1, 90)),
    'graph-it': lambda: sum(1 for i in range(-20000, 20000)
                            if (lambda f: f(i / 1000 + 0.0005) * f((i + 1) / 1000 + 0.0005) < 0)(lambda x: x * x - 2 ** x)),
    'bounding': lambda: sum(1 for a in range(1, 100) for b in range(a, 1000) if F(1, a) + F(1, b) == F(1, 6)),
    'without-loss-of-generality': lambda: next(a * a + b * b + c * c for a in range(1, 50) for b in range(a, 50)
                                               for c in range(b, 50) if a * b * c == a + b + c),
    'invariants': lambda: functools.reduce(lambda a, b: a + b + a * b, range(1, 11)),
    'extremal-principle': lambda: 7 * 10 if _rank([[2 if j == i else -1 if (j - i) % 10 in (1, 9) else 0
                                                     for j in range(10)] for i in range(10)]) == 9 else None,
}


def _value(tex):
    return value(tex.replace(r'^\circ', ''))


def test_every_technique_has_a_worked_example():
    for e in _entries():
        ex = e['example']
        assert ex and ex['problem'] and ex['answer'] and ex['steps'], e['id']
        for text in [ex['problem'], ex['answer'], *ex['steps']]:
            assert len(re.findall(r'(?<!\\)\$', text)) % 2 == 0, (e['id'], text)
    assert set(CHECKS) == {e['id'] for e in _entries()}


@pytest.mark.parametrize('tid', sorted(techniques.BY_ID))
def test_each_example_s_answer_is_right(tid):
    entry, _ = techniques.BY_ID[tid]
    expected = _value(entry['example']['answer'])
    got = CHECKS[tid]()
    assert not isinstance(expected, str), (tid, expected)
    assert math.isclose(float(got), float(expected), rel_tol=1e-6, abs_tol=1e-6), (tid, got, expected)
