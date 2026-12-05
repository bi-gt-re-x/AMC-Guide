r"""New versions of bank problems: the same problem with new numbers.

A student who has worked through the bank has met every problem in it, but not
every problem of each kind. A template takes one bank problem (`source`) and
draws new numbers in the same range, so the variant asks for the same idea at
the same difficulty: it carries its source's topic, technique and rating.

Every variant's answer is worked out twice: by the formula its solution uses
(`answer`) and by brute force (`brute`). A variant is served only when the two
agree, and tests/test_amc_variants.py checks hundreds of draws of every
template, so a new version can never carry a wrong key.

A variant is never stored. Its id, `var-<source>-<seed>`, is enough to draw it
again exactly (the numbers come from a generator seeded by the id), so it can
be answered, reviewed and looked up like any other problem
(backend/amc/problems.py). Practice sets deal variants once a topic's own
problems run low for a student (backend/amc/practice.py `build`), seed 1
first, then the next one they have not met.

A template is a subclass of `Template` with:

* `source`: the bank problem it varies;
* `draw(rng)`: the numbers, a dict;
* `statement(q)`, `steps(q)` (the solution without its last line);
* `answer(q)` and `brute(q)`: an int or a Fraction;
* `mistakes(q)`: the values the usual slips give, offered as wrong choices;
* `insight`, `trap`: in words, with no numbers in them.
"""
import math
import random
from fractions import Fraction as F
from itertools import combinations, product

from backend.amc import bank

LETTERS = 'ABCDE'
PREFIX = 'var-'


# ---------------------------------------------------------------------------
# Shared pieces
# ---------------------------------------------------------------------------
def tex(v):
    """A value as a choice: `$12$`, `$\frac{5}{14}$`, `$-3$`."""
    v = F(v)
    if v.denominator == 1:
        return '${}$'.format(v.numerator)
    sign = '-' if v < 0 else ''
    return '${}\\frac{{{}}}{{{}}}$'.format(sign, abs(v.numerator), v.denominator)


def ndiv(n):
    return sum(1 for d in range(1, n + 1) if n % d == 0)


def v5(n):
    k = 0
    while n % 5 == 0:
        n //= 5
        k += 1
    return k


def _near(answer):
    """Values near the answer, for wrong choices the mistakes leave room for."""
    a = F(answer)
    if a.denominator == 1:
        n = a.numerator
        step = max(1, round(abs(n) * 0.08))
        out = [n + d for d in (1, -1, 2, -2, step, -step, 2 * step, -2 * step, 3 * step, -3 * step)]
        out += [2 * n, n // 2]
        return [F(x) for x in out]
    num, den = a.numerator, a.denominator
    return [F(num + d, den) for d in (1, -1, 2, -2, 3)] + [F(num, den + 1), F(num, den - 1) if den > 2 else F(num + 4, den)]


class Template:
    source = ''
    insight = ''
    trap = ''

    def draw(self, rng):
        raise NotImplementedError

    def statement(self, q):
        raise NotImplementedError

    def steps(self, q):
        raise NotImplementedError

    def answer(self, q):
        raise NotImplementedError

    def brute(self, q):
        raise NotImplementedError

    def mistakes(self, q):
        return []

    def valid(self, v):
        """Whether `v` could be offered as a choice (a count is not negative)."""
        return v >= 0

    def choices(self, answer, rng, q):
        """Five values, the answer among them: up to two of the usual
        mistakes, the rest near the answer, picked so the answer is not
        always in the same place."""
        answer = F(answer)
        mistakes = []
        for m in self.mistakes(q):
            m = F(m)
            if m != answer and m not in mistakes and self.valid(m) and len(mistakes) < 2:
                mistakes.append(m)
        rest = [v for v in dict.fromkeys(_near(answer)) if v != answer and self.valid(v)]
        rng.shuffle(rest)
        # The answer's place (A to E) drawn first, then filled around it; with
        # fewer mistakes kept if they leave no room for the place drawn.
        places = list(range(5))
        rng.shuffle(places)
        for place in places:
            for keep in (2, 1, 0):
                picked = mistakes[:keep]
                low = sum(1 for m in picked if m < answer)
                below = [v for v in rest if v < answer and v not in picked]
                above = [v for v in rest if v > answer and v not in picked]
                need_low, need_high = place - low, 4 - place - (len(picked) - low)
                if 0 <= need_low <= len(below) and 0 <= need_high <= len(above):
                    return sorted(picked + below[:need_low] + above[:need_high] + [answer])
        return sorted((mistakes + rest)[:4] + [answer])


#: Every template, by the bank problem it varies.
TEMPLATES = {}


def template(cls):
    TEMPLATES[cls.source] = cls()
    return cls


# ---------------------------------------------------------------------------
# The templates
# ---------------------------------------------------------------------------
@template
class DivisorMultiples(Template):
    source = 'mock10-1-13'          # divisors of 6^6 that are multiples of 12
    insight = 'Being a multiple of a number is a lower bound on each prime exponent of the divisor.'
    trap = 'Counting the exponents from zero after the lower bound has already been applied.'

    def draw(self, rng):
        p, r = rng.choice([(2, 3), (2, 5), (3, 5), (2, 7)])
        a, b = rng.randint(3, 7), rng.randint(3, 6)
        c, d = rng.randint(1, a - 1), rng.randint(1, b - 1)
        return {'p': p, 'r': r, 'a': a, 'b': b, 'c': c, 'd': d}

    def _n(self, q):
        return q['p'] ** q['a'] * q['r'] ** q['b'], q['p'] ** q['c'] * q['r'] ** q['d']

    def statement(self, q):
        n, m = self._n(q)
        return 'How many positive divisors of ${}^{{{}}} \\cdot {}^{{{}}}$ are multiples of ${}$?'.format(
            q['p'], q['a'], q['r'], q['b'], m)

    def steps(self, q):
        n, m = self._n(q)
        return ['A divisor is ${}^x {}^y$ with $0 \\le x \\le {}$ and $0 \\le y \\le {}$.'.format(q['p'], q['r'], q['a'], q['b']),
                'A multiple of ${} = {}^{{{}}} \\cdot {}^{{{}}}$ needs $x \\ge {}$ (${}$ choices) and $y \\ge {}$ (${}$ choices).'.format(
                    m, q['p'], q['c'], q['r'], q['d'], q['c'], q['a'] - q['c'] + 1, q['d'], q['b'] - q['d'] + 1)]

    def answer(self, q):
        return (q['a'] - q['c'] + 1) * (q['b'] - q['d'] + 1)

    def brute(self, q):
        n, m = self._n(q)
        divisors = {d for k in range(1, math.isqrt(n) + 1) if n % k == 0 for d in (k, n // k)}
        return sum(1 for d in divisors if d % m == 0)

    def mistakes(self, q):
        return [(q['a'] - q['c']) * (q['b'] - q['d']), (q['a'] + 1) * (q['b'] + 1) - (q['c'] + 1) * (q['d'] + 1),
                (q['a'] - q['c'] + 1) * (q['b'] - q['d'])]


@template
class GeometricSumMod(Template):
    source = 'mock10-1-18'          # 1 + 2 + ... + 2^100 mod 7
    insight = 'Sum the geometric series first, then find the cycle of the base modulo the divisor.'
    trap = 'Using the exponent of the last term instead of one more than it.'

    def draw(self, rng):
        b, m = rng.choice([(2, 7), (2, 5), (3, 7), (2, 9), (3, 5), (2, 11)])
        return {'b': b, 'm': m, 'n': rng.randint(40, 120)}

    def statement(self, q):
        b = q['b']
        return 'What is the remainder when $1 + {b} + {b}^2 + {b}^3 + \\cdots + {b}^{{{n}}}$ is divided by ${m}$?'.format(
            b=b, n=q['n'], m=q['m'])

    def _period(self, q):
        return next(k for k in range(1, 20) if pow(q['b'], k, q['m']) == 1)

    def steps(self, q):
        b, n, m, k = q['b'], q['n'], q['m'], self._period(q)
        total = 'is ${}^{{{}}} - 1$'.format(b, n + 1) if b == 2 else 'is $\\frac{{{}^{{{}}} - 1}}{{{}}}$'.format(b, n + 1, b - 1)
        return ['The sum {}.'.format(total),
                'Modulo ${}$ the powers of ${}$ repeat every ${}$, so ${}^{{{}}} \\equiv {}^{{{}}} \\equiv {}$.'.format(
                    m, b, k, b, n + 1, b, (n + 1) % k, pow(b, n + 1, m)),
                'Working the sum modulo ${}$ from there gives the remainder.'.format(m)]

    def answer(self, q):
        b, n, m = q['b'], q['n'], q['m']
        mod = m * (b - 1)
        return ((pow(b, n + 1, mod) - 1) % mod) // (b - 1) % m

    def brute(self, q):
        return sum(q['b'] ** i for i in range(q['n'] + 1)) % q['m']

    def mistakes(self, q):
        b, n, m = q['b'], q['n'], q['m']
        return [pow(b, n, m), (pow(b, n + 1, m) - 1) % m, pow(b, n + 1, m)]

    def choices(self, answer, rng, q):
        # A remainder is under the divisor: every choice is one, the usual
        # mistakes first.
        answer = F(answer)
        picked = [m for m in dict.fromkeys(F(x) for x in self.mistakes(q)) if m != answer][:2]
        rest = [F(v) for v in range(q['m']) if F(v) != answer and F(v) not in picked]
        rng.shuffle(rest)
        return sorted(picked + rest[:4 - len(picked)] + [answer])


@template
class IntegerRootsK(Template):
    source = 'mock10-2-15'          # integers k with x^2 + kx + 24 = 0 having two integer roots
    insight = 'Two integer roots multiply to the constant term, and k is minus their sum.'
    trap = 'Counting only the positive factor pairs, and forgetting the negative ones.'

    def draw(self, rng):
        return {'c': rng.choice([12, 18, 20, 24, 28, 30, 40, 42, 44, 45, 48, 50, 54, 56, 60, 63, 66, 70, 72, 80, 90])}

    def statement(self, q):
        return 'For how many integers $k$ does $x^2 + kx + {} = 0$ have two different integer roots?'.format(q['c'])

    def steps(self, q):
        return ['Integer roots $r$ and $s$ have $rs = {}$ and $k = -(r + s)$.'.format(q['c']),
                '${}$ has ${}$ positive divisors, so ${}$ pairs of positive factors, none equal; each pair and its negative give a different $k$.'.format(
                    q['c'], ndiv(q['c']), ndiv(q['c']) // 2)]

    def answer(self, q):
        return ndiv(q['c'])

    def brute(self, q):
        c, found = q['c'], 0
        for k in range(-c - 1, c + 2):
            d = k * k - 4 * c
            if d > 0 and math.isqrt(d) ** 2 == d and (-k + math.isqrt(d)) % 2 == 0:
                found += 1
        return found

    def mistakes(self, q):
        return [ndiv(q['c']) // 2, ndiv(q['c']) + 2]


@template
class QuadraticResidueCount(Template):
    source = 'mock10-2-17'          # n with n^2 + n + 1 divisible by 7, 1 <= n <= 100
    insight = 'Only the remainder of n matters: test each remainder once, then count each in the range.'
    trap = 'Counting each good remainder the same number of times when the range does not split evenly.'

    def draw(self, rng):
        while True:
            p = rng.choice([5, 7, 11, 13])
            a, b = rng.randint(1, p - 1), rng.randint(1, p - 1)
            roots = [r for r in range(p) if (r * r + a * r + b) % p == 0]
            if len(roots) == 2:
                return {'p': p, 'a': a, 'b': b, 'N': rng.choice([100, 120, 150, 200])}

    def _roots(self, q):
        return [r for r in range(q['p']) if (r * r + q['a'] * r + q['b']) % q['p'] == 0]

    def statement(self, q):
        return 'For how many integers $n$ with $1 \\le n \\le {}$ is $n^2 + {}n + {}$ divisible by ${}$?'.format(
            q['N'], q['a'] if q['a'] > 1 else '', q['b'], q['p'])

    def steps(self, q):
        r1, r2 = self._roots(q)
        return ['Checking $n = 0, 1, \\ldots, {}$ modulo ${}$, the expression is divisible only for $n \\equiv {}$ and $n \\equiv {}$.'.format(
            q['p'] - 1, q['p'], r1, r2),
            'Count the numbers in $1$ to ${}$ with each of those remainders and add.'.format(q['N'])]

    def _count(self, q, r):
        return sum(1 for n in range(1, q['N'] + 1) if n % q['p'] == r)

    def answer(self, q):
        return sum(self._count(q, r) for r in self._roots(q))

    def brute(self, q):
        return sum(1 for n in range(1, q['N'] + 1) if (n * n + q['a'] * n + q['b']) % q['p'] == 0)

    def mistakes(self, q):
        return [2 * (q['N'] // q['p']), 2 * (q['N'] // q['p']) + 2, q['N'] // q['p']]


@template
class BoundedBalls(Template):
    source = 'mock10-3-13'          # 6 identical balls in 3 boxes, at most 3 each
    insight = 'Count without the limit by stars and bars, then take away the ways a box goes over it.'
    trap = 'Taking away the over-full boxes without checking whether two can be over at once.'

    def draw(self, rng):
        while True:
            n, m = rng.randint(5, 10), rng.randint(2, 5)
            if m < n <= 3 * m:
                return {'n': n, 'm': m}

    def statement(self, q):
        return 'In how many ways can ${}$ identical balls be put into $3$ different boxes so that no box holds more than ${}$ balls?'.format(
            q['n'], q['m'])

    def steps(self, q):
        n, m = q['n'], q['m']
        return ['Without a limit there are $\\binom{{{}}}{{2}} = {}$ ways.'.format(n + 2, math.comb(n + 2, 2)),
                'Take away the ways some box holds ${}$ or more, by inclusion-exclusion over the boxes.'.format(m + 1)]

    def answer(self, q):
        n, m = q['n'], q['m']
        return sum((-1) ** j * math.comb(3, j) * math.comb(n - j * (m + 1) + 2, 2)
                   for j in range(4) if n - j * (m + 1) >= 0)

    def brute(self, q):
        return sum(1 for a, b in product(range(q['m'] + 1), repeat=2) if 0 <= q['n'] - a - b <= q['m'])

    def mistakes(self, q):
        n, m = q['n'], q['m']
        over = n - (m + 1)
        return [math.comb(n + 2, 2) - 3 * math.comb(over + 2, 2) if over >= 0 else math.comb(n + 2, 2), math.comb(n + 2, 2)]


@template
class LastTwoDigits(Template):
    source = 'mock10-3-16'          # 13^2026 mod 100
    insight = 'Find the power at which the base comes back to 1 modulo 100, then reduce the exponent.'
    trap = 'Reducing the exponent by the wrong cycle length.'

    def draw(self, rng):
        return {'a': rng.choice([3, 7, 9, 11, 13, 17, 19, 21, 23, 27, 29, 31]), 'e': rng.randint(1000, 2999)}

    def _cycle(self, q):
        return next(k for k in range(1, 101) if pow(q['a'], k, 100) == 1)

    def statement(self, q):
        return 'What is the remainder when ${}^{{{}}}$ is divided by $100$?'.format(q['a'], q['e'])

    def steps(self, q):
        k = self._cycle(q)
        return ['${}^{{{}}} \\equiv 1 \\pmod{{100}}$, and no smaller power is.'.format(q['a'], k),
                '${} = {} \\cdot {} + {}$, so ${}^{{{}}} \\equiv {}^{{{}}} \\pmod{{100}}$.'.format(
                    q['e'], k, q['e'] // k, q['e'] % k, q['a'], q['e'], q['a'], q['e'] % k)]

    def answer(self, q):
        return pow(q['a'], q['e'] % self._cycle(q), 100)

    def brute(self, q):
        return q['a'] ** q['e'] % 100

    def mistakes(self, q):
        return [pow(q['a'], q['e'] % 4, 100), pow(q['a'], q['e'] % 10, 100), pow(q['a'], q['e'] % 20, 100)]


@template
class ExactDivisorCount(Template):
    source = 'mock10-3-20'          # n <= 100 with exactly 6 divisors
    insight = 'Write the divisor count as a product of (exponent + 1)s to list the shapes the number can take.'
    trap = 'Forgetting the shape with a single prime to a high power.'

    def draw(self, rng):
        return {'t': rng.choice([4, 6, 6, 8]), 'N': rng.choice([60, 80, 100, 120, 150])}

    def statement(self, q):
        return 'How many positive integers less than or equal to ${}$ have exactly ${}$ positive divisors?'.format(q['N'], q['t'])

    def steps(self, q):
        shapes = {4: '$p^3$ or $pq$', 6: '$p^5$ or $p^2 q$', 8: '$p^7$, $p^3 q$ or $pqr$'}[q['t']]
        return ['Exactly ${}$ divisors means $n$ is {} with distinct primes.'.format(q['t'], shapes),
                'List each shape up to ${}$ and count.'.format(q['N'])]

    def answer(self, q):
        n, t = q['N'], q['t']
        primes = [p for p in range(2, n + 1) if all(p % d for d in range(2, int(p ** 0.5) + 1))]
        found = set()
        for p in primes:
            if t == 4:
                found |= {p ** 3} | {p * r for r in primes if r > p}
            elif t == 6:
                found |= {p ** 5} | {p * p * r for r in primes if r != p}
            else:
                found |= {p ** 7} | {p ** 3 * r for r in primes if r != p} | {p * r * s for r in primes for s in primes if p < r < s}
        return sum(1 for x in found if x <= n)

    def brute(self, q):
        return sum(1 for k in range(1, q['N'] + 1) if ndiv(k) == q['t'])

    def mistakes(self, q):
        right = self.answer(q)
        return [right - 1, right + 1]


@template
class TrailingZerosSum(Template):
    source = 'mock10-4-13'          # zeros at the end of 50! + 51!
    insight = 'Factor out the smaller factorial: what is left can add factors of 5 of its own.'
    trap = 'Counting the zeros of the larger factorial alone.'

    def draw(self, rng):
        return {'a': rng.randint(30, 90)}

    def statement(self, q):
        return 'How many zeros are at the end of ${}! + {}!$?'.format(q['a'], q['a'] + 1)

    def steps(self, q):
        a = q['a']
        return ['${a}! + {b}! = {a}!(1 + {b}) = {c} \\cdot {a}!$.'.format(a=a, b=a + 1, c=a + 2),
                '${}!$ has ${}$ factors of $5$, ${}$ adds ${}$, and factors of $2$ are plentiful.'.format(
                    a, sum(a // 5 ** k for k in (1, 2, 3)), a + 2, v5(a + 2))]

    def answer(self, q):
        a = q['a']
        return sum(a // 5 ** k for k in (1, 2, 3)) + v5(a + 2)

    def brute(self, q):
        s = str(math.factorial(q['a']) + math.factorial(q['a'] + 1))
        return len(s) - len(s.rstrip('0'))

    def mistakes(self, q):
        a = q['a']
        return [sum((a + 1) // 5 ** k for k in (1, 2, 3)), a // 5, sum(a // 5 ** k for k in (1, 2, 3))]


@template
class CommonTerms(Template):
    source = 'mock10-4-20'          # terms in both 7, 12, 17, ... and 3, 10, 17, ...
    insight = 'The common terms form their own arithmetic sequence, with difference the lcm of the two.'
    trap = 'Using the product of the differences when they share a factor, or miscounting the last term.'

    def draw(self, rng):
        while True:
            d1, d2 = rng.sample([3, 4, 5, 6, 7, 9, 11], 2)
            a1, a2 = rng.randint(1, 12), rng.randint(1, 12)
            hi = rng.randint(1500, 2500)
            last1, last2 = a1 + d1 * ((hi - a1) // d1), a2 + d2 * ((hi - 7 - a2) // d2)
            common = sorted(set(range(a1, last1 + 1, d1)) & set(range(a2, last2 + 1, d2)))
            if len(common) >= 5:
                return {'a1': a1, 'd1': d1, 'l1': last1, 'a2': a2, 'd2': d2, 'l2': last2}

    def statement(self, q):
        s = lambda a, d, l: '${}, {}, {}, \\ldots, {}$'.format(a, a + d, a + 2 * d, l)
        return 'How many numbers appear in both of the arithmetic sequences {} and {}?'.format(
            s(q['a1'], q['d1'], q['l1']), s(q['a2'], q['d2'], q['l2']))

    def steps(self, q):
        L = q['d1'] * q['d2'] // math.gcd(q['d1'], q['d2'])
        first = min(set(range(q['a1'], q['l1'] + 1, q['d1'])) & set(range(q['a2'], q['l2'] + 1, q['d2'])))
        return ['The common terms start at ${}$ and go up by $\\operatorname{{lcm}}({}, {}) = {}$.'.format(first, q['d1'], q['d2'], L),
                'Count them up to ${}$.'.format(min(q['l1'], q['l2']))]

    def answer(self, q):
        L = q['d1'] * q['d2'] // math.gcd(q['d1'], q['d2'])
        start = next(x for x in range(max(q['a1'], q['a2']), max(q['a1'], q['a2']) + L + 1)
                     if (x - q['a1']) % q['d1'] == 0 and (x - q['a2']) % q['d2'] == 0)
        return (min(q['l1'], q['l2']) - start) // L + 1

    def brute(self, q):
        return len(set(range(q['a1'], q['l1'] + 1, q['d1'])) & set(range(q['a2'], q['l2'] + 1, q['d2'])))

    def mistakes(self, q):
        right = self.answer(q)
        return [right - 1, right + 1, min(q['l1'], q['l2']) // (q['d1'] * q['d2'])]


@template
class DivisibleButNot(Template):
    source = 'mock10-5-13'          # below 1000, divisible by 7 but by neither 11 nor 13
    insight = 'Count the multiples, then take away those also divisible by each excluded number, adding back both.'
    trap = 'Forgetting to add back the numbers divisible by both excluded primes.'

    def draw(self, rng):
        p, r, s = rng.sample([3, 5, 7, 11, 13], 3)
        return {'p': p, 'r': r, 's': s, 'N': rng.choice([500, 600, 800, 1000, 1200])}

    def statement(self, q):
        return 'How many positive integers less than ${}$ are divisible by ${}$ but by neither ${}$ nor ${}$?'.format(
            q['N'], q['p'], q['r'], q['s'])

    def steps(self, q):
        p, r, s, n = q['p'], q['r'], q['s'], q['N'] - 1
        return ['Multiples of ${}$ below ${}$: ${}$. Of ${}$: ${}$. Of ${}$: ${}$. Of ${}$: ${}$.'.format(
            p, q['N'], n // p, p * r, n // (p * r), p * s, n // (p * s), p * r * s, n // (p * r * s)),
            'Inclusion-exclusion: the first, minus the next two, plus the last.']

    def answer(self, q):
        p, r, s, n = q['p'], q['r'], q['s'], q['N'] - 1
        return n // p - n // (p * r) - n // (p * s) + n // (p * r * s)

    def brute(self, q):
        return sum(1 for k in range(1, q['N']) if k % q['p'] == 0 and k % q['r'] and k % q['s'])

    def mistakes(self, q):
        p, r, s, n = q['p'], q['r'], q['s'], q['N'] - 1
        return [n // p - n // (p * r) - n // (p * s), n // p - n // (p * r)]


@template
class FactoringTrick(Template):
    source = 'mock10-6-15'          # positive (x, y) with xy - 3x - 4y = 0
    insight = 'Add the product of the coefficients to both sides so the left side factors.'
    trap = 'Missing that the negative factor pairs cannot work, or counting a pair twice.'

    def draw(self, rng):
        a, b = rng.randint(2, 9), rng.randint(2, 9)
        return {'a': a, 'b': b}

    def statement(self, q):
        return 'How many ordered pairs $(x, y)$ of positive integers satisfy $xy - {}x - {}y = 0$?'.format(q['a'], q['b'])

    def steps(self, q):
        a, b = q['a'], q['b']
        return ['Add ${}$: $xy - {}x - {}y + {} = {}$, so $(x - {})(y - {}) = {}$.'.format(a * b, a, b, a * b, a * b, b, a, a * b),
                'Both factors negative would need a product of at most ${}$, too small. So both are positive: one pair per positive divisor of ${}$.'.format(
                    (a - 1) * (b - 1), a * b)]

    def answer(self, q):
        return ndiv(q['a'] * q['b'])

    def brute(self, q):
        a, b = q['a'], q['b']
        top = a * b + a + b + 1
        return sum(1 for x in range(1, top + 1) for y in range(1, top + 1) if x * y - a * x - b * y == 0)

    def mistakes(self, q):
        n = ndiv(q['a'] * q['b'])
        return [n // 2, 2 * n]


@template
class SumDivisibleByThree(Template):
    source = 'mock10-6-17'          # three of 1..9, sum divisible by 3
    insight = 'Sort the numbers by remainder mod 3: the sum works when all three remainders match or all differ.'
    trap = 'Counting only the all-different case.'

    def draw(self, rng):
        return {'N': rng.randint(9, 24)}

    def _groups(self, q):
        return [sum(1 for k in range(1, q['N'] + 1) if k % 3 == r) for r in range(3)]

    def statement(self, q):
        return 'Three different numbers are chosen at random from $\\{{1, 2, 3, \\ldots, {}\\}}$. What is the probability that their sum is divisible by $3$?'.format(q['N'])

    def steps(self, q):
        g = self._groups(q)
        return ['Remainders $0$, $1$, $2$ are held by ${}$, ${}$ and ${}$ of the numbers.'.format(*g),
                'All three the same: ${}$ ways. All different: ${}$ ways. Out of $\\binom{{{}}}{{3}} = {}$.'.format(
                    sum(math.comb(x, 3) for x in g), g[0] * g[1] * g[2], q['N'], math.comb(q['N'], 3))]

    def answer(self, q):
        g = self._groups(q)
        return F(sum(math.comb(x, 3) for x in g) + g[0] * g[1] * g[2], math.comb(q['N'], 3))

    def brute(self, q):
        trios = list(combinations(range(1, q['N'] + 1), 3))
        return F(sum(1 for t in trios if sum(t) % 3 == 0), len(trios))

    def mistakes(self, q):
        g = self._groups(q)
        return [F(g[0] * g[1] * g[2], math.comb(q['N'], 3)), F(1, 3)]

    def valid(self, v):
        return 0 < v < 1


# ---------------------------------------------------------------------------
# Making and looking up variants
# ---------------------------------------------------------------------------
def variant_id(source, seed):
    return '{}{}-{}'.format(PREFIX, source, seed)


def split_id(pid):
    """(source, seed) from a variant's id, or None."""
    if not pid.startswith(PREFIX):
        return None
    source, _, seed = pid[len(PREFIX):].rpartition('-')
    return (source, int(seed)) if seed.isdigit() and source in TEMPLATES else None


def make(source, seed):
    """The variant of bank problem `source` drawn from `seed`, bank-shaped,
    or None when the draw's two answers disagree (never served)."""
    t, base = TEMPLATES.get(source), bank.BY_ID.get(source)
    if not t or not base:
        return None
    rng = random.Random('{}|{}'.format(source, seed))
    q = t.draw(rng)
    right = F(t.answer(q))
    if right != F(t.brute(q)):
        return None
    values = t.choices(right, rng, q)
    if len(set(values)) != 5 or right not in values:
        return None
    letter = LETTERS[values.index(right)]
    return {
        'id': variant_id(source, seed), 'level': base['level'], 'topic': base['topic'], 'also': list(base['also']),
        'technique': base['technique'], 'statement': t.statement(q), 'choices': [tex(v) for v in values],
        'answer': letter, 'insight': t.insight, 'trap': t.trap,
        'rating': base['rating'], 'aops': base.get('aops'), 'slot': base.get('slot'), 'difficulty': base['difficulty'],
        'solution': t.steps(q) + ['The answer is $\\textbf{{({})}}\\ {}$.'.format(letter, tex(right)[1:-1])],
        'variant_of': source,
    }


def slips(pid):
    """The values the usual slips give on variant `pid` (its template's
    `mistakes`), or [] for anything else. The tutor (backend/amc/tutor.py)
    reads a wrong answer that is one of them as that slip."""
    found = split_id(pid)
    if not found:
        return []
    source, seed = found
    t = TEMPLATES[source]
    q = t.draw(random.Random('{}|{}'.format(source, seed)))
    return [F(m) for m in t.mistakes(q)]


def unseen(pid, seen):
    """A variant of the same template as `pid` (a bank problem with a template,
    or one of its variants) that is not `pid` and not in `seen`, lowest seed
    first; None when `pid` has no template or every seed is used."""
    found = split_id(pid)
    source = found[0] if found else pid
    if source not in TEMPLATES:
        return None
    for seed in range(1, SEEDS + 1):
        vid = variant_id(source, seed)
        if vid != pid and vid not in seen:
            p = get(vid)
            if p:
                return p
    return None


_CACHE = {}


def get(pid):
    """The variant with this id, or None."""
    found = split_id(pid)
    if not found:
        return None
    if pid not in _CACHE:
        _CACHE[pid] = make(*found)
    return _CACHE[pid]


#: The most seeds tried per source when looking for ones a student has not met.
SEEDS = 500


def fresh(topic_id, level, seen, count):
    """Up to `count` variants in `topic_id` (as the main topic) at `level` the
    student has not met (`seen`, a set of problem ids): from each template in
    the topic in turn, the lowest seeds first, the templates whose own source
    the student has met leading."""
    sources = [s for s in TEMPLATES if bank.BY_ID[s]['topic'] == topic_id and bank.BY_ID[s]['level'] == level]
    sources.sort(key=lambda s: (s not in seen, s))
    out, seeds = [], {s: 0 for s in sources}
    while len(out) < count and sources:
        for s in list(sources):
            while True:
                seeds[s] += 1
                if seeds[s] > SEEDS:
                    sources.remove(s)
                    break
                pid = variant_id(s, seeds[s])
                if pid in seen:
                    continue
                p = get(pid)
                if p:
                    out.append(p)
                    break
            if len(out) >= count:
                break
    return out
