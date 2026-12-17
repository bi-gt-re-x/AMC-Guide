"""The Guide page (/guide, frontend/src/pages/amc/Guide.tsx): what to learn and in
what order, one subject at a time, from the first problems of an AMC 10 to the last
ones of an AIME. One subject for each category of the catalog.

An outline rather than a textbook. Each subject is a ladder of eight levels, each
level a few entries, and each entry is one technique: the subtopic it belongs to
(a catalog topic), what to be able to do, one sample problem of ours with its
solution, and, when the formula sheet has it, its page there (techniques.BY_ID).
The page shows the same entries by level, by subtopic or by technique, and beside
each entry a few of the bank's problems to try at its level. Each entry also has
a page of its own (below): its explanation (backend/amc/guide_explain.py), its
practice sets and the bank's problems on it.

Algebra is written here in full. The other subjects' entries are in
backend/amc/guide_outlines.py and their sample problems in
backend/amc/guide_samples.py.

The sample problems are original. tests/test_amc_guide.py and
tests/test_amc_guide_samples.py work out every answer again.
"""
import re

from backend.amc import guide_explain as explain, guide_outlines as outlines, guide_samples as samples, techniques

#: `ratings` is the part of the 1-12 scale (scale.py) a level covers: which of the
#: bank's problems the page offers beside an entry.
LEVELS = [
    {'level': 1, 'name': 'First steps', 'where': 'AMC 10 #1–5', 'ratings': (1, 2)},
    {'level': 2, 'name': 'Early AMC 10 and 12', 'where': 'AMC 10 #6–10, AMC 12 #1–7', 'ratings': (2.5, 3)},
    {'level': 3, 'name': 'Middle of the AMC 10', 'where': 'AMC 10 #11–15, AMC 12 #8–12', 'ratings': (3.5, 4.5)},
    {'level': 4, 'name': 'Late AMC 10, middle AMC 12', 'where': 'AMC 10 #16–20, AMC 12 #13–17', 'ratings': (5, 5.5)},
    {'level': 5, 'name': 'End of the AMC', 'where': 'AMC 10 and 12 #18–25', 'ratings': (6, 6.5)},
    {'level': 6, 'name': 'Early AIME', 'where': 'AIME #1–5', 'ratings': (7, 7.5)},
    {'level': 7, 'name': 'Middle of the AIME', 'where': 'AIME #6–10', 'ratings': (8, 9)},
    {'level': 8, 'name': 'Late AIME', 'where': 'AIME #11–15', 'ratings': (9.5, 12)},
]


def G(level, name, topic, sheet, learn, problem, steps, answer):
    return {'level': level, 'name': name, 'topic': topic, 'sheet': sheet, 'learn': learn,
            'sample': {'problem': problem, 'steps': steps, 'answer': answer}}


ALGEBRA_GOALS = [
    'Compute without slips and turn a sentence into an equation.',
    'Solve equations quickly, and factor instead of multiplying out.',
    'Use roots, series and functions without finding every unknown.',
    'See the rewrite that makes a hard-looking problem short.',
    'Combine two ideas in one problem and check every case.',
    'Carry a longer solution to an exact answer with no choices to lean on.',
    'Choose between several advanced tools and finish cleanly.',
    'Build the right polynomial, recursion or picture yourself.',
]

ALGEBRA = [
    # -- Level 1 ---------------------------------------------------------------
    G(1, 'Fractions and order of operations', 'arithmetic', None,
      ['Add, subtract and divide fractions without a calculator.',
       'Clear a fraction inside a fraction by multiplying top and bottom by the same number.'],
      r'What is the value of $\dfrac{\frac12 + \frac13}{\frac12 - \frac13}$?',
      [r'The small fractions have denominators $2$ and $3$, so multiply the top and the bottom by $6$. This clears every small fraction and does not change the value.',
       r'The top becomes $3 + 2 = 5$ and the bottom becomes $3 - 2 = 1$.',
       r'The value is $\frac51 = 5$.'], '$5$'),
    G(1, 'Turning words into equations', 'linear-equations', 'setting-up-equations',
      ['Name one unknown and write everything else in terms of it.',
       'Read the question again at the end: is the unknown what it asked for?'],
      r'Mia has three times as many stickers as Leo. After she gives him $14$ of hers, they have the same number. How many stickers did Mia start with?',
      [r'Let Leo start with $x$ stickers. Then Mia starts with $3x$.',
       r'After the gift Mia has $3x - 14$ and Leo has $x + 14$. These are equal: $3x - 14 = x + 14$.',
       r'So $2x = 28$ and $x = 14$.',
       r'The question asks for Mia, who started with $3 \cdot 14 = 42$.'], '$42$'),
    G(1, 'Percents as multipliers', 'word-problems', 'percents-and-percent-change',
      [r'Turn a change of $p\%$ into one multiplication.',
       'Undo a percent change by dividing, not by adding the percent back.'],
      r'A store raises the price of a lamp by $25\%$. A week later it takes $20\%$ off the new price, and the lamp costs $\$60$. What was the original price, in dollars?',
      [r'A $25\%$ rise multiplies the price by $1.25$, and $20\%$ off multiplies it by $0.80$.',
       r'Together they multiply the price by $1.25 \cdot 0.80 = 1$, so the two changes cancel exactly.',
       r'The original price was $\$60$.'], '$60$'),
    G(1, 'Laws of exponents', 'exponents', 'laws-of-exponents',
      ['Rewrite every power over the same base.', 'Add exponents when multiplying, multiply them for a power of a power.'],
      r'If $8^4 \cdot 4^3 = 2^n$, what is $n$?',
      [r'Write both bases as powers of $2$: $8 = 2^3$ and $4 = 2^2$.',
       r'Then $8^4 = 2^{3 \cdot 4} = 2^{12}$ and $4^3 = 2^{2 \cdot 3} = 2^6$.',
       r'Multiplying adds the exponents: $2^{12} \cdot 2^6 = 2^{18}$, so $n = 18$.'], '$18$'),
    G(1, 'Adding an evenly spaced list', 'sequences-series', 'arithmetic-sequences-and-sums',
      ['Count the terms: last minus first, divided by the step, plus one.',
       'The sum is the number of terms times the average of the first and last.'],
      r'What is $7 + 11 + 15 + \cdots + 83$?',
      [r'The terms go up by $4$. From $7$ to $83$ is $76$, which is $76 \div 4 = 19$ steps, so there are $20$ terms.',
       r'The average of the terms is the average of the ends: $\frac{7 + 83}{2} = 45$.',
       r'The sum is $20 \cdot 45 = 900$.'], '$900$'),
    # -- Level 2 ---------------------------------------------------------------
    G(2, 'Rates and average speed', 'word-problems', 'rates-work-and-speed',
      ['Average speed is total distance over total time.', 'Pick a convenient distance when none is given.'],
      r'Ana rides to school at $12$ miles per hour and rides home along the same road at $6$ miles per hour. What is her average speed for the whole trip, in miles per hour?',
      [r'The distance is not given and does not matter, so choose one that both speeds divide: $12$ miles each way.',
       r'Going takes $12 \div 12 = 1$ hour and coming back takes $12 \div 6 = 2$ hours.',
       r'She rides $24$ miles in $3$ hours, so her average speed is $24 \div 3 = 8$. It is below $9$, the plain average, because she spends more time at the slower speed.'], '$8$'),
    G(2, 'Systems you can add up', 'linear-equations', 'lines-and-linear-systems',
      ['Add or subtract whole equations before substituting.', 'In a cyclic system, add all the equations first.'],
      r'If $x + y = 11$, $y + z = 16$ and $z + x = 13$, what is $xyz$?',
      [r'Add all three equations. Each unknown appears twice, so $2(x + y + z) = 40$ and $x + y + z = 20$.',
       r'Subtract each equation from this sum: $z = 20 - 11 = 9$, $x = 20 - 16 = 4$ and $y = 20 - 13 = 7$.',
       r'So $xyz = 4 \cdot 7 \cdot 9 = 252$.'], '$252$'),
    G(2, 'Difference of squares', 'arithmetic', 'special-products',
      [r'Spot $a^2 - b^2 = (a - b)(a + b)$ when the numbers look too big to square.'],
      r'What is $2026^2 - 2024^2$?',
      [r'Factor instead of squaring: $2026^2 - 2024^2 = (2026 - 2024)(2026 + 2024)$.',
       r'That is $2 \cdot 4050 = 8100$.'], '$8100$'),
    G(2, 'Factoring a quadratic', 'quadratics', 'quadratic-formula-and-discriminant',
      ['Find two numbers with the right product and sum.', 'Read the roots off the factors, signs flipped.'],
      r'What is the positive difference between the two roots of $x^2 - 9x - 36 = 0$?',
      [r'Look for two numbers with product $-36$ and sum $-9$: they are $-12$ and $3$.',
       r'So $x^2 - 9x - 36 = (x - 12)(x + 3)$, and the roots are $12$ and $-3$.',
       r'Their difference is $12 - (-3) = 15$.'], '$15$'),
    G(2, 'Absolute value equations', 'absolute-value', 'absolute-value',
      ['Split into two cases at the point where the inside is zero.', 'Check each answer in the original equation.'],
      r'What is the sum of all solutions of $|2x - 7| = x + 1$?',
      [r'Case 1, the inside is not negative: $2x - 7 = x + 1$ gives $x = 8$.',
       r'Case 2, the inside is negative: $7 - 2x = x + 1$ gives $3x = 6$, so $x = 2$.',
       r'Check both: $|16 - 7| = 9 = 8 + 1$ and $|4 - 7| = 3 = 2 + 1$. Both work.',
       r'The sum is $8 + 2 = 10$.'], '$10$'),
    # -- Level 3 ---------------------------------------------------------------
    G(3, "Vieta's formulas for a quadratic", 'quadratics', 'vietas-formulas',
      ['Read the sum and product of the roots off the coefficients.',
       'Write a symmetric expression using only that sum and product.'],
      r'Let $r$ and $s$ be the roots of $x^2 - 7x + 5 = 0$. What is $r^2 + s^2$?',
      [r"The roots are not whole numbers, so do not solve for them. Vieta's formulas give $r + s = 7$ and $rs = 5$.",
       r'Squaring the sum gives $(r + s)^2 = r^2 + 2rs + s^2$, so $r^2 + s^2 = (r + s)^2 - 2rs$.',
       r'That is $49 - 10 = 39$.'], '$39$'),
    G(3, 'The discriminant', 'quadratics', 'quadratic-formula-and-discriminant',
      [r'Use $b^2 - 4ac$ to count real roots without finding them.',
       'Turn "no real roots" into an inequality.'],
      r'For how many integers $k$ does $x^2 + kx + 9 = 0$ have no real solutions?',
      [r'A quadratic has no real solutions exactly when its discriminant is negative: $k^2 - 4 \cdot 9 < 0$.',
       r'So $k^2 < 36$, which means $-6 < k < 6$. The ends are left out, because $k = \pm 6$ gives one real solution.',
       r'The integers from $-5$ to $5$ number $11$.'], '$11$'),
    G(3, 'Infinite geometric series', 'sequences-series', 'geometric-sequences-and-series',
      [r'Know $S = \frac{a}{1 - r}$ and when it applies ($|r| < 1$).', 'Solve for the ratio when the sum is given.'],
      r'An infinite geometric series has first term $12$ and sum $18$. What is its second term?',
      [r'With first term $12$ and common ratio $r$, the sum is $\frac{12}{1 - r} = 18$.',
       r'So $1 - r = \frac{12}{18} = \frac23$ and $r = \frac13$, which is between $-1$ and $1$, as it must be.',
       r'The second term is $12 \cdot \frac13 = 4$.'], '$4$'),
    G(3, 'Reading a function rule', 'functions', 'functions-composition-and-inverses',
      ['Choose the input that makes the inside what you need.', r'Avoid mixing up $x$ with the number going into $f$.'],
      r'If $f(2x + 1) = x^2 + 3x$ for every real number $x$, what is $f(7)$?',
      [r'We need the number going into $f$ to be $7$, so solve $2x + 1 = 7$. This gives $x = 3$.',
       r'Put $x = 3$ into the rule: $f(7) = 3^2 + 3 \cdot 3 = 18$.'], '$18$'),
    G(3, r'Powers of $x + \frac1x$', 'exponents', 'squaring',
      [r'Square or cube $x + \frac1x$ to reach $x^n + \frac{1}{x^n}$.', r'Never solve for $x$ itself.'],
      r'If $x + \dfrac1x = 4$, what is $x^3 + \dfrac{1}{x^3}$?',
      [r'Cube the sum: $\left(x + \frac1x\right)^3 = x^3 + 3x + \frac3x + \frac{1}{x^3}$.',
       r'The middle terms are $3\left(x + \frac1x\right)$, so $x^3 + \frac{1}{x^3} = 4^3 - 3 \cdot 4$.',
       r'That is $64 - 12 = 52$.'], '$52$'),
    # -- Level 4 ---------------------------------------------------------------
    G(4, 'Logarithm rules', 'logarithms', 'logarithm-rules',
      [r'Chain logs with $\log_a b \cdot \log_b c = \log_a c$.', 'Change every log to one base when nothing cancels.'],
      r'What is $\log_2 3 \cdot \log_3 5 \cdot \log_5 64$?',
      [r'Write each log over a common base: $\frac{\log 3}{\log 2} \cdot \frac{\log 5}{\log 3} \cdot \frac{\log 64}{\log 5}$.',
       r'The $\log 3$ and $\log 5$ cancel, leaving $\frac{\log 64}{\log 2} = \log_2 64$.',
       r'Since $2^6 = 64$, the value is $6$.'], '$6$'),
    G(4, "Simon's favorite factoring trick", 'nonlinear-systems', 'simons-favorite-factoring-trick',
      [r'Add a constant to make $xy + ax + by$ factor.', 'List factor pairs, then check which ones are allowed.'],
      r'How many ordered pairs of positive integers $(x, y)$ satisfy $xy - 3x - 2y = 12$?',
      [r'The left side is almost $(x - 2)(y - 3)$, which equals $xy - 3x - 2y + 6$. Add $6$ to both sides: $(x - 2)(y - 3) = 18$.',
       r'Both factors could be negative. But $x \ge 1$ and $y \ge 1$ make $x - 2 \ge -1$ and $y - 3 \ge -2$, so the product of two negative factors is at most $2$. Both factors must be positive.',
       r'Each positive divisor of $18$ can be $x - 2$: $1, 2, 3, 6, 9, 18$. Each gives one $y$.',
       r'There are $6$ pairs.'], '$6$'),
    G(4, 'Completing the square for a minimum', 'inequalities', 'completing-the-square',
      ['Group each variable and complete its square.', 'A sum of squares plus a constant is smallest when every square is zero.'],
      r'What is the least possible value of $x^2 + y^2 - 6x + 4y + 20$ for real numbers $x$ and $y$?',
      [r'Complete the square in each variable: $x^2 - 6x = (x - 3)^2 - 9$ and $y^2 + 4y = (y + 2)^2 - 4$.',
       r'The expression is $(x - 3)^2 + (y + 2)^2 + 20 - 9 - 4 = (x - 3)^2 + (y + 2)^2 + 7$.',
       r'Squares are never negative, so the value is at least $7$, and $x = 3$, $y = -2$ reaches it.'], '$7$'),
    G(4, 'Telescoping sums', 'sequences-series', 'telescoping',
      ['Write each term as a difference so the middle cancels.', 'Rationalize a denominator with two square roots.'],
      r'What is $\displaystyle\sum_{k=1}^{24} \frac{1}{\sqrt{k} + \sqrt{k + 1}}$?',
      [r'Multiply the top and bottom of each term by $\sqrt{k+1} - \sqrt{k}$. The bottom becomes $(k + 1) - k = 1$.',
       r'So each term is $\sqrt{k + 1} - \sqrt{k}$, and the sum is $(\sqrt2 - \sqrt1) + (\sqrt3 - \sqrt2) + \cdots + (\sqrt{25} - \sqrt{24})$.',
       r'Everything cancels except $\sqrt{25} - \sqrt{1} = 5 - 1 = 4$.'], '$4$'),
    G(4, 'Counting solutions on a graph', 'graphs-transformations', 'graph-transformations',
      ['Build a graph by shifting and folding a simple one.', 'Count crossings with a horizontal line as it moves.'],
      r'For how many integers $k$ does $\big||x| - 6\big| = k$ have exactly four real solutions?',
      [r'Draw $y = |x| - 6$: a V with its point at $(0, -6)$, crossing the axis at $x = \pm 6$. The outer absolute value folds the part below the axis up, making a W with its middle peak at $(0, 6)$.',
       r'Slide a horizontal line $y = k$ up. At $k = 0$ it touches $2$ points. For $0 < k < 6$ it crosses all four arms. At $k = 6$ it meets the peak and the two outer arms, $3$ points. Above that it meets only $2$.',
       r'So $k$ is $1, 2, 3, 4$ or $5$, which is $5$ integers.'], '$5$'),
    # -- Level 5 ---------------------------------------------------------------
    G(5, 'Floor equations', 'floor-ceiling', 'floor-and-fractional-part',
      [r'Write $\lfloor x \rfloor = n$ and turn it into $n \le x < n + 1$.', 'Bound $n$ first, then solve.'],
      r'The positive number $x$ satisfies $x \lfloor x \rfloor = 29$. If $x = \frac{m}{n}$ in lowest terms, what is $m + n$?',
      [r'Let $\lfloor x \rfloor = a$, a positive integer. Then $x = \frac{29}{a}$, and the floor means $a \le \frac{29}{a} < a + 1$.',
       r'Multiply by $a$: $a^2 \le 29 < a^2 + a$. Trying $a = 5$ gives $25 \le 29 < 30$, which works. For $a \le 4$, $a^2 + a \le 20$ is too small, and for $a \ge 6$, $a^2 \ge 36$ is too big.',
       r'So $x = \frac{29}{5}$, and $m + n = 34$.'], '$34$'),
    G(5, 'AM-GM with a split term', 'inequalities', 'am-gm',
      ['Split a term so the product of the pieces is constant.', 'Always check that equality can happen.'],
      r'What is the least value of $x^2 + \dfrac{16}{x}$ for $x > 0$?',
      [r'AM-GM needs terms whose product has no $x$. Split $\frac{16}{x}$ into two equal pieces: $x^2 + \frac8x + \frac8x$. Their product is $x^2 \cdot \frac{64}{x^2} = 64$.',
       r'The average of three positive numbers is at least the cube root of their product, so $x^2 + \frac8x + \frac8x \ge 3\sqrt[3]{64} = 12$.',
       r'Equality needs $x^2 = \frac8x$, so $x^3 = 8$ and $x = 2$. Check: $4 + 8 = 12$. The least value is $12$.'], '$12$'),
    G(5, 'A polynomial as a product of its roots', 'polynomials', 'remainder-and-factor-theorems',
      [r'Write $P(x) = (x - a)(x - b)(x - c)$ and plug in a useful $x$.', 'Keep track of the sign when a factor is turned around.'],
      r'Let $a$, $b$ and $c$ be the roots of $P(x) = x^3 - 4x^2 + 2x + 3$. What is $(1 + a)(1 + b)(1 + c)$?',
      [r'The leading coefficient is $1$, so $P(x) = (x - a)(x - b)(x - c)$ for every $x$.',
       r'Put in $x = -1$: $P(-1) = (-1 - a)(-1 - b)(-1 - c) = -(1 + a)(1 + b)(1 + c)$.',
       r'Now compute $P(-1) = -1 - 4 - 2 + 3 = -4$.',
       r'So the product is $4$.'], '$4$'),
    G(5, 'Logarithms as one unknown', 'logarithms', 'logarithm-rules',
      [r'Use $\log_y x = \frac{1}{\log_x y}$ to get an equation in one unknown.', 'Go back to exponents at the end.'],
      r'Real numbers $x$ and $y$ with $1 < x < y$ satisfy $\log_x y + \log_y x = \dfrac{10}{3}$ and $xy = 256$. What is $x + y$?',
      [r'Let $u = \log_x y$. Then $\log_y x = \frac1u$, so $u + \frac1u = \frac{10}{3}$.',
       r'Multiply by $3u$: $3u^2 - 10u + 3 = 0$, which factors as $(3u - 1)(u - 3) = 0$. Since $y > x > 1$, $u > 1$, so $u = 3$.',
       r'That means $y = x^3$. Then $xy = x^4 = 256$, so $x = 4$ and $y = 64$.',
       r'The sum is $68$.'], '$68$'),
    G(5, 'Functional equations', 'functions', 'functions-composition-and-inverses',
      ['Substitute twice to get two equations in the same two unknowns.', r'Common swaps: $x \to \frac1x$, $x \to -x$, $x \to 1 - x$.'],
      r'A function satisfies $f(x) + 2f\!\left(\frac1x\right) = 3x$ for every $x \ne 0$. What is $f(2)$?',
      [r'Put in $x = 2$: $f(2) + 2f\left(\frac12\right) = 6$. This brings in $f\left(\frac12\right)$, so we need a second equation with the same two values.',
       r'Put in $x = \frac12$: $f\left(\frac12\right) + 2f(2) = \frac32$.',
       r'From the second, $f\left(\frac12\right) = \frac32 - 2f(2)$. Substitute into the first: $f(2) + 3 - 4f(2) = 6$.',
       r'So $-3f(2) = 3$ and $f(2) = -1$.'], '$-1$'),
    # -- Level 6 ---------------------------------------------------------------
    G(6, 'Systems in the sum and product', 'nonlinear-systems', 'symmetric-expressions',
      [r'Let $s = x + y$ and $p = xy$ when swapping $x$ and $y$ changes nothing.', 'Find $s$ and $p$ first, then test which pairs are possible.'],
      r'Positive integers $x$ and $y$ satisfy $x + y + xy = 23$ and $x^2y + xy^2 = 120$. What is $x^2 + y^2$?',
      [r'Both equations stay the same if $x$ and $y$ trade places, so let $s = x + y$ and $p = xy$. The first is $s + p = 23$, and the second factors as $xy(x + y) = sp = 120$.',
       r'So $s$ and $p$ are the roots of $t^2 - 23t + 120 = (t - 8)(t - 15)$: one is $8$ and the other is $15$.',
       r'If $s = 15$ and $p = 8$, then $x$ and $y$ are roots of $z^2 - 15z + 8$, whose discriminant $225 - 32 = 193$ is not a square, so they are not integers.',
       r'If $s = 8$ and $p = 15$, then $x$ and $y$ are $3$ and $5$. So $x^2 + y^2 = 9 + 25 = 34$.'], '$34$'),
    G(6, 'Remainders of polynomials', 'polynomials', 'remainder-and-factor-theorems',
      [r'$P(a)$ is the remainder on division by $x - a$.', 'A remainder has smaller degree than the divisor, so give it unknown coefficients.'],
      r'A polynomial $P(x)$ leaves remainder $5$ when divided by $x - 1$ and remainder $11$ when divided by $x - 3$. Let $R(x)$ be the remainder when $P(x)$ is divided by $(x - 1)(x - 3)$. What is $R(100)$?',
      [r'The divisor has degree $2$, so the remainder has degree at most $1$. Write $P(x) = (x - 1)(x - 3)Q(x) + ax + b$.',
       r'The remainder theorem gives $P(1) = 5$ and $P(3) = 11$. At both of these the product term is zero, so $a + b = 5$ and $3a + b = 11$.',
       r'Subtract: $2a = 6$, so $a = 3$ and $b = 2$.',
       r'So $R(x) = 3x + 2$ and $R(100) = 302$.'], '$302$'),
    G(6, 'Coefficients with the binomial theorem', 'binomial-theorem', 'binomial-theorem',
      [r'Pick out one term of $(a + b)^n$ without expanding.', 'Raise the whole term, coefficient included, to the power.'],
      r'What is the coefficient of $x^4$ in the expansion of $(1 + 2x)^7$?',
      [r'Each term of the expansion chooses $2x$ from some of the $7$ factors and $1$ from the rest. To get $x^4$, choose $2x$ from exactly $4$ of them.',
       r'There are $\binom74 = 35$ ways to choose them, and each gives $(2x)^4 = 16x^4$.',
       r'The coefficient is $35 \cdot 16 = 560$.'], '$560$'),
    G(6, 'Taking the log of both sides', 'logarithms', 'logarithm-rules',
      ['Take a log when the unknown is in the exponent and the base.', 'Solve the quadratic in $\\log x$, then multiply the answers by adding their logs.'],
      r'What is the product of all positive numbers $x$ with $x^{\log_{10} x} = 1000x^2$?',
      [r'Take the base-$10$ log of both sides. The left side becomes $(\log_{10} x)(\log_{10} x)$ and the right side becomes $3 + 2\log_{10} x$.',
       r'With $u = \log_{10} x$ this is $u^2 - 2u - 3 = 0$, or $(u - 3)(u + 1) = 0$. So $u = 3$ or $u = -1$.',
       r'The solutions are $x = 10^3$ and $x = 10^{-1}$, both positive.',
       r'Their product is $10^{3 - 1} = 100$.'], '$100$'),
    G(6, 'Arithmetic meets geometric', 'sequences-series', 'geometric-sequences-and-series',
      [r'Write three arithmetic terms as $a - d, a, a + d$.', r'Three numbers are geometric exactly when the middle one squared is the product of the ends.'],
      r'Three positive integers form an increasing arithmetic sequence with sum $30$. Adding $1$, $2$ and $5$ to them, in that order, makes a geometric sequence. What is the product of the three original integers?',
      [r'Write them as $a - d$, $a$, $a + d$ with $d > 0$. Their sum is $3a = 30$, so $a = 10$.',
       r'The new numbers are $11 - d$, $12$ and $15 + d$. They are geometric when $12^2 = (11 - d)(15 + d)$.',
       r'Expand: $144 = 165 - 4d - d^2$, so $d^2 + 4d - 21 = 0$, which is $(d - 3)(d + 7) = 0$. Since $d > 0$, $d = 3$.',
       r'The integers are $7, 10, 13$ (and $8, 12, 18$ is geometric). Their product is $910$.'], '$910$'),
    # -- Level 7 ---------------------------------------------------------------
    G(7, "Newton's sums", 'polynomials', 'newtons-sums',
      ['Move between sums of powers and the coefficients.', 'Each new power sum comes from the three before it.'],
      r'Numbers $a$, $b$, $c$ satisfy $a + b + c = 2$, $a^2 + b^2 + c^2 = 6$ and $a^3 + b^3 + c^3 = 8$. What is $a^4 + b^4 + c^4$?',
      [r'Let $e_1 = a + b + c$, $e_2 = ab + bc + ca$, $e_3 = abc$ and $p_n = a^n + b^n + c^n$. Then $e_1 = 2$, and $e_2 = \frac{e_1^2 - p_2}{2} = \frac{4 - 6}{2} = -1$.',
       r'$a$, $b$, $c$ are roots of $t^3 - e_1t^2 + e_2t - e_3 = 0$. Put each root in and add: $p_3 = e_1p_2 - e_2p_1 + 3e_3$.',
       r'So $8 = 2 \cdot 6 + 1 \cdot 2 + 3e_3$, which gives $e_3 = -2$.',
       r'Multiply the cubic by $t$ and add over the roots again: $p_4 = e_1p_3 - e_2p_2 + e_3p_1 = 16 + 6 - 4 = 18$.'], '$18$'),
    G(7, 'Polar form of a complex number', 'complex-numbers', 'polar-form-and-de-moivre',
      ['Multiply lengths and add angles.', 'A power is real when its angle is a multiple of $180^\\circ$, positive when it is a multiple of $360^\\circ$.'],
      r'Let $n$ be the least positive integer for which $(\sqrt3 + i)^n$ is a positive real number. What is the value of $(\sqrt3 + i)^n$?',
      [r'Find the length and angle of $\sqrt3 + i$. The length is $\sqrt{3 + 1} = 2$, and the angle has tangent $\frac{1}{\sqrt3}$, so it is $30^\circ$.',
       r'By De Moivre, $(\sqrt3 + i)^n$ has length $2^n$ and angle $30n^\circ$.',
       r'It is a positive real number when $30n$ is a multiple of $360$. The least such $n$ is $12$.',
       r'The value is $2^{12} = 4096$.'], '$4096$'),
    G(7, 'Telescoping products', 'sequences-series', 'telescoping',
      ['Factor every term, then see which factors reappear one step later.', 'Write the first two and last two factors of each product to see what survives.'],
      r'The product $\displaystyle\prod_{k=2}^{10} \frac{k^3 - 1}{k^3 + 1}$ equals $\frac{m}{n}$ in lowest terms. What is $m + n$?',
      [r'Factor: $\frac{k^3 - 1}{k^3 + 1} = \frac{(k - 1)(k^2 + k + 1)}{(k + 1)(k^2 - k + 1)}$. The key fact is that $k^2 - k + 1 = (k - 1)^2 + (k - 1) + 1$, the same expression one step earlier.',
       r'First part: $\prod_{k=2}^{10} \frac{k - 1}{k + 1} = \frac{1 \cdot 2 \cdots 9}{3 \cdot 4 \cdots 11} = \frac{1 \cdot 2}{10 \cdot 11} = \frac{1}{55}$.',
       r'Second part: with $g(k) = k^2 + k + 1$, $\prod_{k=2}^{10} \frac{g(k)}{g(k - 1)} = \frac{g(10)}{g(1)} = \frac{111}{3} = 37$.',
       r'The product is $\frac{37}{55}$, already in lowest terms, so $m + n = 92$.'], '$92$'),
    G(7, 'Cauchy-Schwarz', 'inequalities', 'cauchy-schwarz',
      ['Compare a linear expression with a sum of squares.', 'Equality happens when the two lists are proportional.'],
      r'Real numbers $x$, $y$, $z$ satisfy $x + 2y + 2z = 18$. What is the least possible value of $x^2 + y^2 + z^2$?',
      [r'Cauchy-Schwarz on the lists $(1, 2, 2)$ and $(x, y, z)$ says $(x + 2y + 2z)^2 \le (1^2 + 2^2 + 2^2)(x^2 + y^2 + z^2)$.',
       r'The left side is $18^2 = 324$ and the first factor on the right is $9$, so $x^2 + y^2 + z^2 \ge 36$.',
       r'Equality needs $(x, y, z)$ to be a multiple of $(1, 2, 2)$, say $(t, 2t, 2t)$. Then $9t = 18$ and $t = 2$, giving $(2, 4, 4)$ with $4 + 16 + 16 = 36$.',
       r'The least value is $36$.'], '$36$'),
    G(7, 'Sums of floors', 'floor-ceiling', 'floor-and-fractional-part',
      ['Group the terms by the value the floor takes.', 'Count each group, and handle the last, partial group by itself.'],
      r'What is $\displaystyle\sum_{k=1}^{100} \lfloor \sqrt{k} \rfloor$?',
      [r'$\lfloor \sqrt k \rfloor = m$ exactly when $m^2 \le k < (m + 1)^2$. That is $(m + 1)^2 - m^2 = 2m + 1$ values of $k$.',
       r'The groups $m = 1$ to $9$ cover $k = 1$ to $99$ and add $\sum_{m=1}^{9} m(2m + 1) = 2\sum m^2 + \sum m = 2 \cdot 285 + 45 = 615$.',
       r'The last term, $k = 100$, is a group cut short: it adds $10$.',
       r'The total is $625$.'], '$625$'),
    # -- Level 8 ---------------------------------------------------------------
    G(8, 'Roots of unity as a polynomial', 'complex-numbers', 'roots-of-unity',
      [r'Use $x^n - 1 = \prod (x - \omega^k)$ at a chosen $x$.', r"A sum of $\frac{1}{x - r}$ over the roots is a symmetric sum: shift the polynomial so each $x - r$ is itself a root."],
      r'Let $\omega = \cos\frac{2\pi}{7} + i\sin\frac{2\pi}{7}$. The sum $\displaystyle\sum_{k=1}^{6} \frac{1}{2 - \omega^k}$ equals $\frac{m}{n}$ in lowest terms. What is $m + n$?',
      [r'The seven numbers $\omega^0, \ldots, \omega^6$ are the roots of $x^7 - 1 = 0$. Include $k = 0$ for now; its term is $\frac{1}{2 - 1} = 1$.',
       r'Let $y = 2 - \omega^k$. Then $\omega^k = 2 - y$, so the seven values of $y$ are the roots of $(2 - y)^7 - 1 = 0$. We want the sum of $\frac1y$ over them.',
       r'For any polynomial $c_0 + c_1y + \cdots$ with nonzero roots, the sum of the reciprocals is $-\frac{c_1}{c_0}$. Here $c_0 = 2^7 - 1 = 127$ and $c_1 = -7 \cdot 2^6 = -448$, so the sum is $\frac{448}{127}$.',
       r'Take away the $k = 0$ term: $\frac{448}{127} - 1 = \frac{321}{127}$. Since $127$ is prime and does not divide $321$, this is in lowest terms, and $m + n = 448$.'], '$448$'),
    G(8, 'The roots of unity filter', 'binomial-theorem', 'roots-of-unity',
      [r'Average a polynomial over the cube roots of unity to keep every third coefficient.', r'Use $1 + \omega + \omega^2 = 0$ to simplify $1 + \omega$.'],
      r'What is $\binom{12}{0} + \binom{12}{3} + \binom{12}{6} + \binom{12}{9} + \binom{12}{12}$?',
      [r'Let $f(x) = (1 + x)^{12}$ and let $\omega$ be a cube root of unity other than $1$. For each $j$, $1^j + \omega^j + \omega^{2j}$ is $3$ when $j$ is a multiple of $3$ and $0$ otherwise. So the sum we want is $\frac{f(1) + f(\omega) + f(\omega^2)}{3}$.',
       r'$f(1) = 2^{12} = 4096$.',
       r'Since $1 + \omega + \omega^2 = 0$, $1 + \omega = -\omega^2$, so $f(\omega) = (-\omega^2)^{12} = \omega^{24} = 1$. In the same way $f(\omega^2) = 1$.',
       r'The sum is $\frac{4096 + 1 + 1}{3} = 1366$. (Check: $1 + 220 + 924 + 220 + 1 = 1366$.)'], '$1366$'),
    G(8, 'Building a polynomial from its values', 'polynomials', 'remainder-and-factor-theorems',
      ['Combine $P$ with the rule it follows to make a polynomial whose roots you know.', 'Find the leading constant by plugging in a value that kills the unknown part.'],
      r'A polynomial $P$ of degree $4$ satisfies $P(k) = \frac1k$ for $k = 1, 2, 3, 4, 5$. What is $P(6)$?',
      [r'The rule $P(k) = \frac1k$ says $k P(k) - 1 = 0$. So let $Q(x) = xP(x) - 1$. It has degree $5$ and its roots are exactly $1, 2, 3, 4, 5$.',
       r'So $Q(x) = c(x - 1)(x - 2)(x - 3)(x - 4)(x - 5)$ for some constant $c$.',
       r'Put in $x = 0$, where the unknown $xP(x)$ is zero: $-1 = c \cdot (-1)(-2)(-3)(-4)(-5) = -120c$, so $c = \frac{1}{120}$.',
       r'Put in $x = 6$: $6P(6) - 1 = \frac{1}{120} \cdot 5 \cdot 4 \cdot 3 \cdot 2 \cdot 1 = 1$, so $P(6) = \frac26 = \frac13$.'], r'$\frac{1}{3}$'),
    G(8, 'Recursions hidden in a system', 'sequences-series', 'newtons-sums',
      [r'Numbers of the form $ax^n + by^n$ follow $S_{n+1} = (x + y)S_n - xy\,S_{n-1}$.', 'Solve for the sum and product, never for the four unknowns.'],
      r'Real numbers $a$, $b$, $x$, $y$ satisfy $ax + by = 3$, $ax^2 + by^2 = 9$, $ax^3 + by^3 = 15$ and $ax^4 + by^4 = 33$. What is $ax^5 + by^5$?',
      [r'Let $S_n = ax^n + by^n$, $s = x + y$ and $p = xy$. Multiplying out, $(x + y)(ax^n + by^n) = S_{n+1} + xy\,S_{n-1}$, so $S_{n+1} = sS_n - pS_{n-1}$.',
       r'Use it twice with the given values: $15 = 9s - 3p$ and $33 = 15s - 9p$.',
       r'The first gives $p = 3s - 5$. Then $33 = 15s - 27s + 45$, so $s = 1$ and $p = -2$.',
       r'Once more: $S_5 = sS_4 - pS_3 = 33 + 2 \cdot 15 = 63$.'], '$63$'),
    G(8, 'A system that is really a picture', 'nonlinear-systems', 'nonlinear-systems',
      [r'Read $x^2 + xy + y^2$ as the law of cosines with a $120^\circ$ angle.', 'Find the quantity asked for as an area instead of solving for the unknowns.'],
      r'Positive numbers $x$, $y$, $z$ satisfy $x^2 + xy + y^2 = 9$, $y^2 + yz + z^2 = 16$ and $z^2 + zx + x^2 = 25$. What is $xy + yz + zx$?',
      [r'The law of cosines with a $120^\circ$ angle says $c^2 = x^2 + y^2 - 2xy\cos 120^\circ = x^2 + xy + y^2$. So draw segments of lengths $x$, $y$, $z$ from one point $P$, with $120^\circ$ between each two.',
       r'Their ends are the corners of a triangle whose sides are $\sqrt9 = 3$, $\sqrt{16} = 4$ and $\sqrt{25} = 5$. It is a right triangle with area $\frac12 \cdot 3 \cdot 4 = 6$.',
       r'The three segments cut it into three triangles, with areas $\frac12xy\sin 120^\circ$ and so on. Together they are $\frac{\sqrt3}{4}(xy + yz + zx)$.',
       r'So $\frac{\sqrt3}{4}(xy + yz + zx) = 6$, and $xy + yz + zx = \frac{24}{\sqrt3} = 8\sqrt3$.'], r'$8\sqrt{3}$'),
]



def _outline(rows, problems):
    """Entries from backend/amc/guide_outlines.py, each with its sample problem
    (backend/amc/guide_samples.py, by the entry's name). Every row has one."""
    assert set(problems) == {row[1] for row in rows}, set(problems) ^ {row[1] for row in rows}
    return [{'level': level, 'name': name, 'topic': topic, 'sheet': sheet, 'learn': learn, 'sample': problems[name]}
            for level, name, topic, sheet, learn in rows]


#: `goals` is what each level is for in that subject, one line per level.
SUBJECTS = [
    {'id': 'algebra', 'name': 'Algebra', 'color': 'blue', 'goals': ALGEBRA_GOALS, 'entries': ALGEBRA,
     'blurb': 'From your first equation to the last problems on the AIME.'},
    {'id': 'number-theory', 'name': 'Number Theory', 'color': 'amber', 'goals': outlines.NUMBER_THEORY_GOALS,
     'entries': _outline(outlines.NUMBER_THEORY, samples.NUMBER_THEORY),
     'blurb': 'From divisibility rules to orders and prime powers.'},
    {'id': 'counting', 'name': 'Counting & Probability', 'color': 'green', 'goals': outlines.COUNTING_GOALS,
     'entries': _outline(outlines.COUNTING, samples.COUNTING),
     'blurb': 'From organized lists to generating functions.'},
    {'id': 'geometry', 'name': 'Geometry', 'color': 'rose', 'goals': outlines.GEOMETRY_GOALS,
     'entries': _outline(outlines.GEOMETRY, samples.GEOMETRY),
     'blurb': 'From angles in a triangle to triangle centers and solids.'},
    {'id': 'misc', 'name': 'Logic, Statistics & Misc', 'color': 'slate', 'goals': outlines.MISC_GOALS,
     'entries': _outline(outlines.MISC, samples.MISC),
     'blurb': 'Averages, clocks, puzzles, games and proofs of the best possible. Most of it is on the AMC.'},
]

for _subject in SUBJECTS:
    for _number, _entry in enumerate(_subject['entries'], 1):
        _entry['number'] = _number
        _entry['id'] = '{}-{}'.format(_entry['level'], techniques.slug(
            'powers of x plus 1 over x' if '$' in _entry['name'] else _entry['name']))


def suits(entry, problem):
    """Whether a problem of the bank is practice for this entry: its subtopic, at its level."""
    low, high = LEVELS[entry['level'] - 1]['ratings']
    return problem['topic'] == entry['topic'] and low <= (problem.get('rating') or 0) <= high


#: Each subject's explanations (backend/amc/guide_explain.py), by the entry's name.
EXPLAIN = {'algebra': explain.ALGEBRA, 'number-theory': explain.NUMBER_THEORY, 'counting': explain.COUNTING,
           'geometry': explain.GEOMETRY, 'misc': explain.MISC}

#: Every entry by its id, with its subject.
BY_ID = {e['id']: (e, s) for s in SUBJECTS for e in s['entries']}


def explanation(entry, subject):
    """An entry's explanation for its own page: the idea, when to use it, the mistake to watch for."""
    return EXPLAIN[subject['id']][entry['name']]

# -- An entry's own page (/guide/<subject>/<entry>) ------------------------------
#
# Each entry has a page of its own: the explanation (backend/amc/guide_explain.py),
# what to be able to do, the formulas, the sample problem, practice sets made of
# its own problems, and the bank's problems on it, a level below, at and above.
#
# An entry's problems are the bank's problems on its subtopic (or with it as a
# second subtopic), and the ones that use its technique on another subtopic,
# rated within a level's window. Where the window holds too few, the nearest
# outside it come next, up to WIDEN points away.

#: How far outside a level's window an entry's problems may reach to fill a set.
WIDEN = 1.5

#: A Guide set's id: 'guide~' and its entry's id (/practice/guide~3-vieta-s-formulas).
SET = 'guide~'

#: The sets each entry offers, in the practice set's modes (backend/amc/practice.py):
#: `step` is the level it draws from, against the entry's. At level 1 the warm-up
#: takes the easiest at the entry's own level, and at level 8 the stretch the
#: hardest (`edge`).
SETS = (
    {'mode': 'learn', 'title': 'Warm-up', 'step': -1, 'size': 5,
     'about': 'From the level below, untimed, to get the idea moving.',
     'edge': 'The easiest at this level, untimed, to get the idea moving.'},
    {'mode': 'practice', 'title': 'Practice set', 'step': 0, 'size': 8,
     'about': 'At this level, untimed. Use the idea on each one.'},
    {'mode': 'timed', 'title': 'Timed set', 'step': 0, 'size': 8,
     'about': 'At this level, on the contest clock.'},
    {'mode': 'challenge', 'title': 'Stretch', 'step': 1, 'size': 5,
     'about': 'From the level above, with extra time for each.',
     'edge': 'The hardest at this level, with extra time for each.'},
)
SET_BY_MODE = {s['mode']: s for s in SETS}


def set_id(entry):
    return SET + entry['id']


def set_entry(set_id_):
    """The entry and subject of a Guide set's id, or None if it is not one."""
    text = str(set_id_ or '')
    return BY_ID.get(text[len(SET):]) if text.startswith(SET) else None


def set_level(entry, kind):
    """The level a set's problems come from, and whether that is the edge of the ladder (its own level instead)."""
    want = entry['level'] + kind['step']
    level = max(1, min(len(LEVELS), want))
    return level, level != want


def about(entry, kind):
    """What a set is, in a line."""
    return kind['edge'] if set_level(entry, kind)[1] else kind['about']


def contest_of(level):
    """The contest a Guide level is sat on, for a set's clock: the AIME from level 6."""
    return 'AIME' if level >= 6 else 'AMC 10'


def gap(level, rating):
    """How far a rating is outside a level's window: 0 inside it."""
    low, high = LEVELS[level - 1]['ratings']
    r = rating or 0
    return max(low - r, r - high, 0)


def relation(entry, problem, sheet=None):
    """How close a problem is to an entry: 0 on its subtopic and using its
    technique, 1 on its subtopic, 2 its technique on another subtopic, None
    neither. `sheet` is the entry's formula sheet entry (techniques.BY_ID)."""
    on_topic = problem['topic'] == entry['topic'] or entry['topic'] in (problem.get('also') or ())
    uses = bool(sheet) and techniques.uses(sheet, problem)
    if on_topic:
        return 0 if uses else 1
    return 2 if uses else None


#: How many of an entry's problems count as its level when its window holds fewer:
#: the nearest just outside it make up the numbers (its page's progress and list).
AT_LEAST = 8


def at_level(entry, bank):
    """The entry's problems at its own level: its window, made up to AT_LEAST from just outside it."""
    return problems_for(entry, bank, 0, AT_LEAST)


def problems_for(entry, bank, step=0, want=0):
    """The bank's problems for an entry, a level `step` from its own (kept
    within 1-8), closest first: inside the level's window, then, while there
    are fewer than `want`, the nearest outside it up to WIDEN away (and when
    none are that near, the nearest `want` at all). Closest by how far outside,
    then how close to the entry, then easiest."""
    level = max(1, min(len(LEVELS), entry['level'] + step))
    sheet = techniques.BY_ID[entry['sheet']][0] if entry['sheet'] else None
    rows = []
    for p in bank:
        near = relation(entry, p, sheet)
        if near is not None:
            rows.append((gap(level, p.get('rating')), near, p.get('rating') or 0, p['id'], p))
    rows.sort(key=lambda r: r[:4])
    # A problem set on two papers (the AMC 10 and 12 share some) is listed once.
    seen = set()
    rows = [r for r in rows if not (same(r[-1]) in seen or seen.add(same(r[-1])))]
    inside = [r[-1] for r in rows if r[0] == 0]
    outside = [r[-1] for r in rows if 0 < r[0] <= WIDEN]
    found = inside + outside[:max(0, want - len(inside))]
    # Nothing near at all: the closest there is, however far.
    return found or [r[-1] for r in rows[:want]]


def same(problem):
    """What makes two of the bank's problems the same one: the start of their
    statement, letters and digits only (a paper's copy can differ in spacing,
    markup or its answer choices)."""
    return re.sub(r'[^a-z0-9]', '', str(problem.get('statement') or problem['id']).lower())[:60]


#: What comes first in a set: problems not met yet, then ones missed, then solved ones.
FRESH = {'new': 0, 'missed': 1, 'review': 1, 'solved': 2}


def deal(entry, mode, bank, status):
    """The problems of one of an entry's sets, easiest first: its size from the
    entry's problems at that set's level, the ones not met yet first.
    `status(pid)` is the account's 'new', 'missed', 'review' or 'solved'.
    At the edge of the ladder the stretch takes the hardest first."""
    kind = SET_BY_MODE.get(mode) or SET_BY_MODE['practice']
    found = problems_for(entry, bank, kind['step'], kind['size'])
    if set_level(entry, kind)[1] and kind['step'] > 0:
        found = at_level(entry, bank)
        found.sort(key=lambda p: -(p.get('rating') or 0))
    order = {p['id']: i for i, p in enumerate(found)}
    found.sort(key=lambda p: (FRESH.get(status(p['id']), 0), order[p['id']]))
    return sorted(found[:kind['size']], key=lambda p: (p.get('rating') or 0, p['id']))
