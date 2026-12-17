"""The sample problems of the Guide's other subjects (backend/amc/guide_samples.py):
every answer worked out again here, by brute force where it can be, so that a
slip in a solution shows up as a failing test."""
import datetime
import itertools
import math
import statistics
from fractions import Fraction as F

import pytest

from backend.amc import guide
from tests.test_amc_sets import value


def _divisors(n):
    return [d for d in range(1, n + 1) if n % d == 0]


def _is_prime(n):
    return n > 1 and all(n % p for p in range(2, math.isqrt(n) + 1))


def _period(n):
    """The length of the repeating block of 1/n, for n with no factor 2 or 5."""
    k, r = 1, 10 % n
    while r != 1 % n:
        r, k = r * 10 % n, k + 1
    return k


def _digits_base(n, b):
    out = []
    while n:
        n, r = divmod(n, b)
        out.append(r)
    return out[::-1]


def _order(a, n):
    k, x = 1, a % n
    while x != 1:
        x, k = x * a % n, k + 1
    return k


def _vp(n, p):
    k = 0
    while n % p == 0:
        n, k = n // p, k + 1
    return k


def _ndiv(n):
    return len(_divisors(n))


NUMBER_THEORY = {
    'Divisibility rules': lambda: sum(1 for d in range(10) if int('5{}24'.format(d)) % 12 == 0),
    'Knowing your primes': lambda: sum(map(_is_prime, (91, 97, 111, 119, 127, 133, 143))),
    'Prime factorization': lambda: next(n for n in itertools.count(1) if 18 * n % 840 == 0),
    'Remainders': lambda: ([1, 2, 3, 4, 5, 4, 3, 2] * 300)[2025],
    'Place value': lambda: next(n for n in range(10, 100) if n == 4 * (n // 10 + n % 10)
                                and int(str(n)[::-1]) - n == 27),
    'GCD and LCM from primes': lambda: next(a for a in range(1, 1000) if math.gcd(a, 72) == 12 and math.lcm(a, 72) == 360),
    'Odd and even': lambda: sum(1 for a in range(1, 11) for b in range(1, 11) if (a * b + a + b) % 2),
    'Terminating and repeating decimals': lambda: sum(
        1 for n in range(1, 51) if set(_factor(F(n, 120).denominator)) <= {2, 5}),
    'Counting divisors': lambda: sum(1 for d in _divisors(720) if d % 2 == 0),
    'Recognizing squares and cubes': lambda: next(k for k in itertools.count(1) if round((540 * k) ** (1 / 3)) ** 3 == 540 * k),
    'Units digits and cycles': lambda: (pow(7, 2026, 10) + pow(3, 2026, 10)) % 10,
    'Trailing zeros': lambda: len(str(math.factorial(250))) - len(str(math.factorial(250)).rstrip('0')),
    'Numbers in other bases': lambda: next(b for b in range(6, 100) if 5 * b + 2 == 2 * (2 * b + 5)),
    'Factor pairs that solve an equation': lambda: sum(1 for x in range(1, 200) for y in range(1, 200) if x * y - 2 * x - 3 * y == 0),
    'Factor first, then test': lambda: sum(n for n in range(1, 1000) if _is_prime(n * n - 10 * n + 21)),
    'Parity to rule out cases': lambda: sum(1 for p in range(30) for q in range(p + 1, 30)
                                            if _is_prime(p) and _is_prime(q) and _is_prime(p + q) and p + q < 30),
    'Arithmetic with remainders': lambda: 99 * 98 * 97 % 100,
    'Linear equations in integers': lambda: sum(1 for x in range(1, 100) for y in range(1, 100) if 7 * x + 4 * y == 100),
    'Conditions on a GCD and an LCM': lambda: sum(1 for a in _divisors(360) for b in _divisors(360)
                                                  if math.gcd(a, b) == 6 and math.lcm(a, b) == 360),
    'Digit sums': lambda: sum(int('123456789'[:k]) for k in range(1, 10)) % 9,
    'Squares that differ by a given number': lambda: sum(1 for a in range(1, 100) for b in range(1, a) if a * a - b * b == 96),
    'Chinese remainder theorem': lambda: next(n for n in itertools.count(1) if n % 5 == 2 and n % 7 == 3 and n % 9 == 4),
    'Sum and product of the divisors': lambda: sum(_divisors(72)) + next(
        k for k in range(1, 20) if math.prod(_divisors(72)) == 72 ** k),
    'Prime powers in a factorial': lambda: max(k for k in range(60) if math.factorial(40) % 12 ** k == 0),
    'The Euclidean algorithm on expressions': lambda: max(math.gcd(n * n + 3, n + 2) for n in range(1, 2000)),
    'Trapping a square between two others': lambda: next(
        n for n in range(1, 10 ** 5) if math.isqrt(n * n + 5 * n + 16) ** 2 == n * n + 5 * n + 16),
    'Counting multiples with overlaps': lambda: sum(1 for n in range(1, 2027) if (n % 6 == 0 or n % 15 == 0) and n % 10),
    'The last three digits of a power': lambda: pow(7, 2026, 1000),
    'Equations in the digits': lambda: sum(1 for n in range(100, 1000) if n == 19 * sum(map(int, str(n)))),
    'Divisors of a square': lambda: sum(1 for x in range(13, 200) if (12 * x) % (x - 12) == 0),
    'The length of a repeating block': lambda: sum(1 for n in range(2, 10 ** 4) if math.gcd(n, 10) == 1 and _period(n) == 3),
    "Fermat's little theorem and Euler's theorem": lambda: pow(3, 2026, 50),
    'Counting numbers with no common factor': lambda: sum(1 for a in range(1, 360) if math.gcd(a, 360) == 1),
    'Bounding the unknowns': lambda: sum(1 for a in range(1, 50) for b in range(a, 50) for c in range(b, 200)
                                         if a * b * c == 2 * (a + b + c)),
    'Reading one base as another': lambda: [n for n in range(1, 2000) if set(_digits_base(n, 3)) <= {0, 1}][49],
    'Divisors of a factorial': lambda: sum(1 for d in _divisors_of_factor({2: 8, 3: 4, 5: 2, 7: 1}) if math.isqrt(d) ** 2 == d),
    'The order of a number': lambda: _order(3, 1000),
    'Lifting the exponent': lambda: _vp(5 ** 54 - 2 ** 54, 3),
    'Solving a congruence one prime power at a time': lambda: sum(1 for x in range(1000) if x * x % 1000 == 321),
    'Sums of two squares': lambda: sum(1 for a in range(1, 40) for b in range(1, a) if a * a + b * b == 1105),
    'Divisor conditions, prime by prime': lambda: sum(1 for n in range(1, 1000) if _ndiv(n * n) == 3 * _ndiv(n)),
}


def _factor(n):
    out, p = {}, 2
    while n > 1:
        while n % p == 0:
            out[p], n = out.get(p, 0) + 1, n // p
        p += 1
    return out


def _divisors_of_factor(f):
    ds = [1]
    for p, e in f.items():
        ds = [d * p ** k for d in ds for k in range(e + 1)]
    return ds


def _area(length, low, high, steps=600):
    """The area under a piecewise-linear `length(x)` from `low` to `high`, exactly
    (by trapezoids, whose corners land on every break of the pieces)."""
    h = F(high - low, steps)
    xs = [low + h * i for i in range(steps + 1)]
    return sum((length(a) + length(b)) * h / 2 for a, b in zip(xs, xs[1:]))


def _chance(outcomes, good):
    outcomes = list(outcomes)
    return F(sum(1 for o in outcomes if good(o)), len(outcomes))


def _paths(goal, avoid=()):
    ways = {}
    for x in range(goal[0] + 1):
        for y in range(goal[1] + 1):
            ways[x, y] = 0 if (x, y) in avoid else 1 if (x, y) == (0, 0) else \
                ways.get((x - 1, y), 0) + ways.get((x, y - 1), 0)
    return ways[goal]


def _languages():
    """A class that fits every number given, region by region; then who studies none."""
    regions = {'FSL': 3, 'FS': 5, 'FL': 3, 'SL': 2, 'F': 11, 'S': 8, 'L': 7}
    people = []
    for key, count in regions.items():
        people += [set(key)] * count
    people += [set()] * (50 - len(people))
    has = lambda *ls: sum(1 for p in people if set(ls) <= p)
    assert (has('F'), has('S'), has('L'), has('F', 'S'), has('F', 'L'), has('S', 'L'), has('F', 'S', 'L')) == \
        (22, 18, 15, 8, 6, 5, 3)
    return sum(1 for p in people if not p)


def _walk():
    p = [0.0, 0.0, 0.0, 0.0, 1.0]
    for _ in range(2000):
        p = [0.0] + [2 / 3 * p[i + 1] + 1 / 3 * p[i - 1] for i in range(1, 4)] + [1.0]
    return p[1]


def _token(moves):
    at = {'A': F(1), 'B': F(0), 'C': F(0)}
    for _ in range(moves):
        at = {v: sum(at[u] / 2 for u in at if u != v) for v in at}
    return at['A']


def _turns(path):
    return sum(1 for a, b in zip(path, path[1:]) if a != b)


def _coupons():
    # e[k]: rolls still to come with k numbers seen; e[k] = 1 + (k/6) e[k] + (1 - k/6) e[k+1].
    e = {6: F(0)}
    for k in range(5, -1, -1):
        e[k] = (1 + (1 - F(k, 6)) * e[k + 1]) / (1 - F(k, 6))
    return e[0]


def _cross(order):
    """Whether chords AB and CD cross, for the points in this order around a circle."""
    i, j = sorted((order.index('A'), order.index('B')))
    return (i < order.index('C') < j) != (i < order.index('D') < j)


def _pigeons():
    pairs = lambda chosen: any(21 - a in chosen for a in chosen)
    assert not pairs(set(range(1, 11)))
    for n in range(1, 21):
        if all(pairs(set(c)) for c in itertools.combinations(range(1, 21), n)):
            return n


def _socks():
    for n in range(1, 25):
        if all(max(r, b, n - r - b) >= 4 for r in range(11) for b in range(9) if 0 <= n - r - b <= 6):
            return n


COUNTING = {
    'How many numbers are in a list': lambda: sum(1 for n in range(101, 500) if n % 7 == 0),
    'The multiplication principle': lambda: sum(1 for n in range(100, 1000) if n % 2 and len(set(str(n))) == 3),
    'Putting objects in order': lambda: len(list(itertools.permutations(range(8), 3))),
    'Probability as a fraction': lambda: _chance(itertools.product(range(1, 7), repeat=2), lambda d: _is_prime(sum(d))),
    'Organized lists': lambda: sum(1 for d in range(3) for n in range(6) if 10 * d + 5 * n <= 25),
    'Choosing a group': lambda: sum(1 for c in itertools.combinations(range(11), 4) if sum(i < 6 for i in c) == 2),
    'Counting the opposite': lambda: sum(1 for n in range(1000, 10000) if '7' in str(n)),
    'Several draws in a row': lambda: _chance(itertools.permutations(range(7), 2), lambda d: (d[0] < 4) == (d[1] < 4)),
    'The pigeonhole principle': _socks,
    'Words with repeated letters': lambda: len(set(itertools.permutations('BANANA'))),
    'Objects kept together or apart': lambda: sum(
        1 for o in itertools.permutations(range(7)) if not any(o[i] >= 4 and o[i + 1] >= 4 for i in range(6))),
    'Cases that do not overlap': lambda: sum(1 for n in range(100, 1000) if n % 2 == 0 and len(set(str(n))) == 3),
    'Probability with combinations': lambda: _chance(itertools.combinations(range(9), 3), lambda c: sum(i < 5 for i in c) == 2),
    'Probability as length or area': lambda: _area(lambda x: min(F(3), max(F(0), 2 - x)), 0, 3) / 9,
    'Patterns from small cases': lambda: sum(1 for k in range(9) for c in itertools.product((1, 2), repeat=k) if sum(c) == 8),
    'Stars and bars': lambda: sum(1 for c in itertools.product(range(2, 13), repeat=4) if sum(c) == 12),
    'Paths on a grid': lambda: _paths((5, 4), avoid={(2, 2)}),
    'Overlapping groups': _languages,
    'Handshakes and tournaments': lambda: math.comb(8, 2) - sum((3, 4, 4, 5, 2, 3, 4)),
    'Probability when you know something': lambda: _chance(
        [d for d in itertools.product(range(1, 7), repeat=2) if sum(d) == 8], lambda d: 3 in d),
    'Expected value': lambda: F(sum(map(sum, itertools.combinations(range(1, 11), 3))), math.comb(10, 3)),
    'Counting strings by how they end': lambda: sum(1 for w in itertools.product('AB', repeat=8) if 'BBB' not in ''.join(w)),
    'Arrangements around a circle': lambda: sum(
        1 for o in itertools.permutations(range(6)) if (o.index(0) - o.index(1)) % 6 in (1, 5)) // 6,
    'Symmetry in a probability': lambda: _chance(itertools.product((0, 1), repeat=10), lambda f: sum(f[:5]) > sum(f[5:])),
    "Pascal's triangle": lambda: sum(math.comb(n, 4) for n in range(4, 11)),
    'Choosing the right boxes': _pigeons,
    'Arrangements with several rules': lambda: sum(
        1 for o in itertools.permutations(range(5)) if sum(o[i] == i for i in range(5)) == 1),
    'One-to-one matches': lambda: sum(1 for c in itertools.combinations(range(1, 16), 4)
                                      if all(b - a >= 2 for a, b in zip(c, c[1:]))),
    'Adding up yes-or-no events': lambda: F(sum(bin(x & (x >> 1)).count('1') for x in range(2 ** 20)), 2 ** 20),
    'States of a random process': _walk,
    'Working back from the result': lambda: F(1, 3) / (F(1, 3) + F(2, 3) * F(1, 4)),
    'Regions cut out by inequalities': lambda: _area(lambda x: min(F(10), x + 3) - max(F(0), x - 3), 0, 10) / 100,
    'Counting one thing in two ways': lambda: sum(math.comb(5, k) * math.comb(7, k) for k in range(6)),
    'Recursions for a probability': lambda: _token(6),
    'Inclusion-exclusion with many groups': lambda: sum(1 for f in itertools.product(range(3), repeat=5) if len(set(f)) == 3),
    'Grid paths with rules': lambda: sum(1 for ups in itertools.combinations(range(12), 6)
                                         if _turns(['U' if i in ups else 'R' for i in range(12)]) == 4),
    'Coloring a network': lambda: sum(1 for c in itertools.product(range(3), repeat=6)
                                      if all(c[i] != c[(i + 1) % 6] for i in range(6))),
    "Burnside's lemma": lambda: len({min(c[k:] + c[:k] for k in range(6)) for c in itertools.product('RB', repeat=6)}),
    'Generating functions': lambda: sum(1 for m in range(2 ** 12) if sum(i + 1 for i in range(12) if m >> i & 1) % 3 == 0),
    'Paths that stay on one side': lambda: sum(
        1 for ys in itertools.combinations(range(12), 6)
        if all(sum(1 for j in ys if j <= i) <= i + 1 - sum(1 for j in ys if j <= i) for i in range(12))),
    'Several recursions at once': lambda: sum(1 for w in itertools.product('012', repeat=8)
                                              if '01' not in ''.join(w) and '10' not in ''.join(w)),
    'Expected length of a process': _coupons,
    'Choosing the sample space': lambda: _chance(itertools.permutations('ABCD'), _cross),
}


# -- Geometry, by coordinates ----------------------------------------------------

def _dist(p, q):
    return math.dist(p, q)


def _shoelace(pts):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))) / 2


def _angle(p, at, q):
    """The angle p-at-q, in degrees."""
    u, v = (p[0] - at[0], p[1] - at[1]), (q[0] - at[0], q[1] - at[1])
    return math.degrees(math.acos((u[0] * v[0] + u[1] * v[1]) / (math.hypot(*u) * math.hypot(*v))))


def _meet(p1, p2, q1, q2):
    """Where line p1p2 meets line q1q2."""
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = p1, p2, q1, q2
    d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    a, b = x1 * y2 - y1 * x2, x3 * y4 - y3 * x4
    return ((a * (x3 - x4) - (x1 - x2) * b) / d, (a * (y3 - y4) - (y1 - y2) * b) / d)


def _corner(b, c, ab, ac):
    """The corner A above line BC (B at the origin, C on the x-axis) with the given distances."""
    x = (c[0] ** 2 + ab ** 2 - ac ** 2) / (2 * c[0])
    return (x, math.sqrt(ab ** 2 - x ** 2))


def _solve(f, lo, hi):
    """A root of f between lo and hi, by bisection (f changes sign there)."""
    flo = f(lo)
    for _ in range(200):
        mid = (lo + hi) / 2
        if (f(mid) > 0) == (flo > 0):
            lo, flo = mid, f(mid)
        else:
            hi = mid
    return (lo + hi) / 2


def _pick(pts):
    """Grid points strictly inside and on the edges of a polygon with grid corners: I + B/2 - 1."""
    edge = sum(math.gcd(abs(b[0] - a[0]), abs(b[1] - a[1])) for a, b in zip(pts, pts[1:] + pts[:1]))
    def inside(x, y):
        wins = False
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                wins = not wins
        return wins
    on_edge = lambda x, y: any(min(a[0], b[0]) <= x <= max(a[0], b[0]) and min(a[1], b[1]) <= y <= max(a[1], b[1])
                               and (b[0] - a[0]) * (y - a[1]) == (b[1] - a[1]) * (x - a[0])
                               for a, b in zip(pts, pts[1:] + pts[:1]))
    inner = sum(1 for x in range(-1, 20) for y in range(-1, 20) if inside(x, y) and not on_edge(x, y))
    return inner + F(edge, 2) - 1


def _quadrilateral():
    pts = [(0, 0), (6, 1), (5, 5), (1, 4)]
    assert _pick(pts) == _shoelace(pts)
    return _shoelace(pts)


def _tangents():
    d = 1 / math.sin(math.radians(25))                     # P this far from the center of a unit circle
    t = math.acos(1 / d)                                   # where the tangent points are seen from the center
    a, b = (math.cos(t), math.sin(t)), (math.cos(t), -math.sin(t))
    assert abs(_angle(a, (d, 0), b) - 50) < 1e-9
    return _angle(a, (-1, 0), b)


def _lens():
    quarter = lambda x: x / 2 * math.sqrt(36 - x * x) + 18 * math.asin(x / 6)     # the area under the arc, 0 to x
    return 2 * (quarter(6) - quarter(0)) - 36


def _area_ratio():
    a, b, c = (1, 16), (0, 0), (5, 0)
    d = (2, 0)
    e = (a[0] + 0.75 * (d[0] - a[0]), a[1] + 0.75 * (d[1] - a[1]))
    assert _shoelace([a, b, c]) == 40
    return _shoelace([b, e, d])


def _bisector():
    b, c = (0, 0), (10, 0)
    a = _corner(b, c, 6, 9)
    u = [(p[0] - a[0]) / _dist(a, p) for p in (b, c)], [(p[1] - a[1]) / _dist(a, p) for p in (b, c)]
    toward = (a[0] + u[0][0] + u[0][1], a[1] + u[1][0] + u[1][1])
    return _dist(b, _meet(a, toward, b, c))


def _octagon():
    r = 1 / math.sin(math.pi / 8)                          # side 2 = 2r sin(22.5 degrees)
    pts = [(r * math.cos(k * math.pi / 4), r * math.sin(k * math.pi / 4)) for k in range(8)]
    assert abs(_dist(pts[0], pts[1]) - 2) < 1e-12
    return _shoelace(pts)


def _secant():
    p = (13.0, 0.0)                                        # a circle of radius 5 at the origin: tangent 12
    def near(theta):
        c = 13 * math.cos(theta)
        return c - math.sqrt(c * c - 144), c + math.sqrt(c * c - 144)
    theta = _solve(lambda t: near(t)[0] - 8, 0, math.acos(12 / 13) - 1e-12)
    return near(theta)[1] - near(theta)[0]


def _cyclic():
    on = lambda deg: (math.cos(math.radians(deg)), math.sin(math.radians(deg)))
    a, b, c, d = on(0), on(80), on(180), on(280)
    assert abs(_angle(d, a, b) - 100) < 1e-9 and abs(_angle(a, c, b) - 40) < 1e-9
    return _angle(a, b, d)


def _masses():
    a, b, c = (1, 3), (0, 0), (5, 0)
    d = (3, 0)
    e = (a[0] + 2 / 3 * (c[0] - a[0]), a[1] + 2 / 3 * (c[1] - a[1]))
    p = _meet(a, d, b, e)
    return _dist(a, p) / _dist(p, d)


def _circumradius():
    b, c = (0, 0), (14, 0)
    a = _corner(b, c, 13, 15)
    o = _meet((7, 0), (7, 1), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2),
              ((a[0] + b[0]) / 2 - a[1], (a[1] + b[1]) / 2 + a[0]))
    return _dist(o, a)


def _ptolemy():
    on = lambda deg: (math.cos(math.radians(deg)), math.sin(math.radians(deg)))
    a, b, c = on(90), on(210), on(330)
    p = on(_solve(lambda t: _dist(on(t), b) / _dist(on(t), c) - 3 / 5, 211, 329))
    return _dist(p, a) * 3 / _dist(p, b)


def _stewart():
    a = _corner((0, 0), (8, 0), 5, 7)
    return _dist(a, (3, 0))


def _chain():
    r, out = 1.0, [1.0]
    for _ in range(3):
        d = 2 * r
        r = _solve(lambda s: 2 * s - d - (r + s), r, 100 * r)
        out.append(r)
    return out[3]


def _orthocenter():
    b, c, a = (-4, -3), (4, -3), (1, math.sqrt(24))
    assert all(abs(math.hypot(*p) - 5) < 1e-12 for p in (a, b, c)) and all(
        _angle(*t) < 90 for t in ((b, a, c), (a, b, c), (a, c, b)))
    foot = lambda p, q, r: (p, (p[0] + (r[1] - q[1]), p[1] - (r[0] - q[0])))      # the height from p, as a line
    h = _meet(*foot(a, b, c), *foot(b, a, c))
    return _dist(a, h)


def _three_four_five():
    def place(s):
        x = (s * s + 9 - 16) / (2 * s)
        return (x, math.sqrt(9 - x * x))
    s = _solve(lambda s: _dist(place(s), (s / 2, s * math.sqrt(3) / 2)) - 5, 4.5, 6.99)
    return _angle((0, 0), place(s), (s, 0))


def _common_chord():
    x = (25 - 13 + 36) / 12
    y = math.sqrt(25 - x * x)
    assert abs((x - 6) ** 2 + y * y - 13) < 1e-12
    return 2 * y


def _ratio_lemma():
    a, b = (0, 0), (6, 0)
    c = (4 * math.cos(math.radians(75)), 4 * math.sin(math.radians(75)))
    d = _meet(a, (math.cos(math.radians(30)), math.sin(math.radians(30))), b, c)
    return _dist(b, d) / _dist(d, c)


def _shortest():
    length = lambda x: _dist((0, 3), (x, 0)) + _dist((x, 0), (8, 5))
    lo, hi = 0.0, 8.0
    for _ in range(200):
        m1, m2 = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        lo, hi = (lo, m2) if length(m1) < length(m2) else (m1, hi)
    return length(lo)


def _tetrahedron():
    p, q, r = (6, 0, 0), (0, 6, 0), (0, 0, 3)
    u, v = [q[i] - p[i] for i in range(3)], [r[i] - p[i] for i in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    return abs(sum(n[i] * p[i] for i in range(3))) / math.sqrt(sum(x * x for x in n))


GEOMETRY = {
    'Angles on lines and in triangles': lambda: next(c for c in range(1, 180) if 48 + 2 * c + c == 180),
    'Area and perimeter of basic shapes': lambda: _shoelace([(0, 0), (12, 0), (12, 5), (6, 9), (0, 9)]),
    'The Pythagorean theorem': lambda: math.sqrt(25 ** 2 - (math.sqrt(25 ** 2 - 7 ** 2) - 4) ** 2) - 7,
    'Circumference and area of a circle': lambda: math.pi * (10 * math.pi / (2 * math.pi)) ** 2 * 72 / 360,
    'Boxes and cubes': lambda: next(a * b * c for a in range(1, 21) for b in range(1, 21) for c in range(1, 21)
                                    if a * b == 12 and b * c == 15 and c * a == 20),
    'The triangle inequality': lambda: sum(1 for x in range(1, 100) if x < 14 and 9 < 5 + x and 5 < 9 + x),
    'Angles of a polygon': lambda: next(n for n in range(3, 100) if (n - 2) * 180 == 156 * n),
    'Points, distances and slopes': lambda: next(b for b in range(-50, 50) if 1 + (b - 2) ** 2 == 25 + (b - 4) ** 2),
    'Special quadrilaterals': lambda: 24 * 2 * math.sqrt(13 ** 2 - 12 ** 2) / 2,
    'Flips and turns': lambda: (lambda x, y: -y + x)(*(lambda x, y: (y, x))(3, -5)),
    'Similar triangles': lambda: 6 * (4 + 6) / 4,
    'Special right triangles': lambda: (lambda a, c: (abs(_angle(a, c, (0, 0)) - 30) < 1e-9 and abs(
        _dist(a, (0, 0)) - 6 * math.sqrt(2)) < 1e-9) * c[0])((6, 6), (6 + 6 * math.sqrt(3), 0)),
    'Inscribed angles and tangents': _tangents,
    'Cutting up an area': _lens,
    'Pyramids, cones and cylinders': lambda: math.pi * 25 * math.sqrt(13 ** 2 - 5 ** 2) / 3,
    'Area ratios': _area_ratio,
    'Area from coordinates': _quadrilateral,
    'Triangle area in several ways': lambda: _corner((0, 0), (21, 0), 10, 17)[1],
    'Medians and angle bisectors': _bisector,
    'Regular hexagons and octagons': _octagon,
    'Right-triangle trigonometry': lambda: 20 + 20 * math.sin(math.atan(3 / 4)) + 20 * math.cos(math.atan(3 / 4)),
    'Power of a point': _secant,
    'Circles that touch': lambda: math.sqrt((4 + 9) ** 2 - (9 - 4) ** 2),
    'Law of sines and law of cosines': lambda: _dist((7, 0), (8 * math.cos(math.radians(120)), 8 * math.sin(math.radians(120)))),
    'Trapezoids and added lines': lambda: _shoelace([(0, 0), (24, 0), (17, math.sqrt(25 ** 2 - 7 ** 2)), (7, math.sqrt(25 ** 2 - 7 ** 2))]),
    'Shortest paths': _shortest,
    'Circles and parabolas as equations': lambda: math.pi * next(
        r * r for r in range(1, 20) if all(abs((3 + r * math.cos(t)) ** 2 + (-4 + r * math.sin(t)) ** 2
                                                - 6 * (3 + r * math.cos(t)) + 8 * (-4 + r * math.sin(t)) + 9) < 1e-9
                                            for t in (0.3, 1.7, 4.0))),
    'Four points on one circle': _cyclic,
    'Mass points': _masses,
    'Inradius and circumradius': _circumradius,
    'Choosing good coordinates': lambda: abs(0 - 2 * 6) / math.hypot(1, 2),
    'Spheres and slices': lambda: math.pi * (13 ** 2 - 5 ** 2),
    "Ptolemy's theorem": _ptolemy,
    "Stewart's theorem and lines from a corner": _stewart,
    'Trigonometric identities': lambda: (lambda x: math.sin(x) ** 3 + math.cos(x) ** 3)(
        _solve(lambda x: math.sin(x) + math.cos(x) - 7 / 5, 0, math.pi / 4)),
    'Ellipses and hyperbolas': lambda: (lambda p: _dist(p, (4, 0)) + _dist(p, (-4, 0)) + 8)((5 * math.cos(1.0), 3 * math.sin(1.0))),
    'Polygons inside a circle': lambda: _shoelace([(6 * math.cos(k * math.pi / 6), 6 * math.sin(k * math.pi / 6)) for k in range(12)]),
    'Chains of similar figures': _chain,
    'Triangle centers together': _orthocenter,
    'Turning a piece of the figure': _three_four_five,
    'Complex numbers as points': lambda: abs((4 + 6j) + 1j * ((4 + 6j) - (1 + 2j))),
    'Two circles and their common chord': _common_chord,
    'Law of sines in two triangles': _ratio_lemma,
    'Sums and products of sines and cosines': lambda: sum(math.cos(2 * k * math.pi / 7) for k in (1, 2, 3)),
    'Tetrahedra': _tetrahedron,
}


# -- Logic, statistics and misc ------------------------------------------------

def _liars():
    found = []
    for truthful in itertools.product((True, False), repeat=5):
        liars = truthful.count(False)
        if all(t == (liars == k) for k, t in enumerate(truthful, 1)):
            found.append(truthful.count(True))
    assert len(found) == 1
    return found[0]


def _race():
    found = [p for p in itertools.permutations((1, 2, 3, 4))      # places of Ann, Bo, Cy, Di
             if p[0] < p[1] and p[2] not in (1, 4) and p[3] == p[0] + 1]
    assert len(found) == 1
    return found[0][2]


def _marbles():
    def left(n):
        for _ in range(3):
            if n % 2:
                return None
            n -= n // 2 + 1
        return n
    found = [n for n in range(1, 1000) if left(n) == 2]
    assert len(found) == 1
    return found[0]


def _losing(moves, top):
    lose = []
    for n in range(top + 1):
        if not any(n - m in lose for m in moves if n >= m):
            lose.append(n)
    return [n for n in lose if n >= 1]


def _merges():
    import random
    rng, outs = random.Random(7), set()
    for _ in range(20):
        board = list(range(1, 11))
        while len(board) > 1:
            a, b = rng.sample(range(len(board)), 2)
            x, y = board[a], board[b]
            board = [v for i, v in enumerate(board) if i not in (a, b)] + [x + y - 1]
        outs.add(board[0])
    assert len(outs) == 1
    return outs.pop()


def _lists():
    return sum(1 for c in itertools.combinations_with_replacement(range(1, 36), 5)
               if sum(c) == 35 and c[2] == 8 and (lambda m: m.most_common(1)[0] == (9, max(m.values()))
                                                  and list(m.values()).count(max(m.values())) == 1
                                                  and max(m.values()) > 1)(__import__('collections').Counter(c)))


def _draws():
    games = list(itertools.combinations(range(5), 2))
    found = set()
    for results in itertools.product((0, 1, 2), repeat=10):      # first wins, draw, second wins
        pts = [0] * 5
        for (i, j), r in zip(games, results):
            if r == 0:
                pts[i] += 3
            elif r == 2:
                pts[j] += 3
            else:
                pts[i] += 1
                pts[j] += 1
        if sorted(pts) == [1, 4, 6, 7, 9]:
            found.add(results.count(1))
    assert len(found) == 1
    return found.pop()


def _dominoes():
    cells = {(r, c) for r in range(8) for c in range(8)} - {(0, 0), (7, 7)}
    black = [x for x in cells if sum(x) % 2 == 0]
    match = {}
    def grab(x, seen):
        for y in ((x[0] + 1, x[1]), (x[0] - 1, x[1]), (x[0], x[1] + 1), (x[0], x[1] - 1)):
            if y in cells and y not in seen:
                seen.add(y)
                if y not in match or grab(match[y], seen):
                    match[y] = x
                    return True
        return False
    return sum(1 for x in black if grab(x, set()))


def _kings():
    rows = [m for m in range(256) if not m & (m >> 1)]
    best = {m: bin(m).count('1') for m in rows}
    for _ in range(7):
        best = {m: bin(m).count('1') + max(v for p, v in best.items() if not (m & p or m & (p << 1) or m & (p >> 1)))
                for m in rows}
    return max(best.values())


def _steps(n):
    k = 0
    while n != 1:
        n, k = (n // 2 if n % 2 == 0 else n + 1), k + 1
    return k


MISC = {
    'Mean, median, mode and range': lambda: (lambda d: statistics.mean(d) + statistics.median(d) + statistics.mode(d)
                                             + max(d) - min(d))([4, 9, 1, 9, 7]),
    'Days, dates and elapsed time': lambda: (datetime.date(2027, 1, 1).weekday() == 4) * sum(
        1 for k in range(731) if (datetime.date(2027, 1, 1) + datetime.timedelta(days=k)).weekday() == 4),
    'Reading tables and charts': lambda: 400 * F(40, 100) * F(40, 100),
    'Averages as totals': lambda: F(20 * 80 + 30 * 70, 50),
    'Estimating on purpose': lambda: min((40, 400, 4000, 40000), key=lambda c: abs(c - 4.02 * 19.8 / 0.198)),
    'Truth-tellers and liars': _liars,
    'Overlaps in a survey': lambda: next(k for k in range(16) if 18 + 15 - k == 30 - 5),
    'Pushing the median and the mean': lambda: max(e for a in range(1, 12) for b in range(a + 1, 12) for d in range(13, 50)
                                                   for e in [50 - a - b - 12 - d] if e > d),
    'The hands of a clock': lambda: F(90) / (6 - F(1, 2)),
    'Ordering and matching puzzles': _race,
    'Working backward through a process': _marbles,
    'Winning and losing positions': lambda: len([n for n in _losing((1, 3, 4), 30)]),
    'What never changes': _merges,
    'Lists with several conditions': _lists,
    'Variance and standard deviation': lambda: statistics.pvariance([2 * x + 3 for x in (2, 4, 4, 4, 5, 5, 7, 9)]),
    'Copying moves': lambda: next(k for k in range(1, 2028) if k - 1 == 2027 - k),
    'Puzzles with a fixed total': _draws,
    'Games that repeat': lambda: len(_losing((1, 4), 100)),
    'Coloring arguments': _dominoes,
    'Numbers that only go one way': lambda: _steps(2026),
    'Averages over every arrangement': lambda: F(sum(int(''.join(p)) for p in itertools.permutations('12345')), 120),
    'A bound and an example': _kings,
    'Turning a puzzle into a count': lambda: sum(
        1 for g in itertools.product((0, 1), repeat=9)
        if all(sum(g[3 * r:3 * r + 3]) % 2 for r in range(3)) and all(sum(g[c::3]) % 2 for c in range(3))),
}


CHECKS = {'number-theory': NUMBER_THEORY, 'counting': COUNTING, 'geometry': GEOMETRY, 'misc': MISC}


def _entries():
    return [(s['id'], e) for s in guide.SUBJECTS if s['id'] in CHECKS for e in s['entries']]


def test_every_entry_of_these_subjects_has_a_sample_and_a_check():
    for subject_id, checks in CHECKS.items():
        subject = next(s for s in guide.SUBJECTS if s['id'] == subject_id)
        names = [e['name'] for e in subject['entries']]
        assert set(checks) == set(names), set(checks) ^ set(names)
        assert all(e['sample'] for e in subject['entries'])


@pytest.mark.parametrize('subject_id,entry', _entries(), ids=lambda x: x if isinstance(x, str) else x['id'])
def test_each_sample_answer_is_right(subject_id, entry):
    sample = entry['sample']
    assert len(sample['steps']) >= 2
    found = CHECKS[subject_id][entry['name']]()
    assert math.isclose(float(found), float(value(sample['answer'])), abs_tol=1e-9), (found, sample['answer'])
