"""A worked example for every technique on the Techniques page
(backend/amc/techniques.py), shown on the technique's own page: a short problem
the technique cracks, its steps and the answer. Keyed by the technique's id.
Every answer is recomputed in tests/test_amc_techniques.py.
"""


def E(problem, answer, steps):
    return {'problem': problem, 'answer': answer, 'steps': steps}


EXAMPLES = {
    # -- Algebra -------------------------------------------------------------
    'setting-up-equations': E(
        r'A father is $3$ times as old as his son. In $12$ years he will be twice as old as his son. How old is the son now?',
        '$12$',
        [r'Let the son be $s$, so the father is $3s$.',
         r'In $12$ years: $3s + 12 = 2(s + 12)$, so $s = 12$.']),
    'percents-and-percent-change': E(
        r'A price rises $20\%$ and then falls $20\%$. The final price is what percent of the original?',
        r'$96\%$',
        [r'The changes multiply: $1.2 \cdot 0.8 = 0.96$.',
         r'So the final price is $96\%$ of the original, a $4\%$ loss.']),
    'rates-work-and-speed': E(
        r'Alice paints a room in $3$ hours and Bob in $6$ hours. Working together, how many hours do they take?',
        '$2$',
        [r'Their rates add: $\frac13 + \frac16 = \frac12$ of a room per hour.',
         r'So the room takes $2$ hours.']),
    'laws-of-exponents': E(
        r'Solve $8^x = 4^{x + 1}$.',
        '$2$',
        [r'Over base $2$: $2^{3x} = 2^{2x + 2}$.',
         r'So $3x = 2x + 2$ and $x = 2$.']),
    'special-products': E(
        r'Compute $1001^2 - 999^2$.',
        '$4000$',
        [r'Difference of squares: $(1001 - 999)(1001 + 999) = 2 \cdot 2000$.',
         r'That is $4000$.']),
    'clearing-denominators': E(
        r'Find the positive $x$ with $\frac{1}{x} + \frac{1}{x + 2} = \frac{5}{12}$.',
        '$4$',
        [r'Multiply by $12x(x + 2)$: $12(x + 2) + 12x = 5x(x + 2)$.',
         r'So $5x^2 - 14x - 24 = 0$, that is $(x - 4)(5x + 6) = 0$, and $x = 4$.']),
    'lines-and-linear-systems': E(
        r'If $3x + 2y = 17$ and $2x + 3y = 13$, what is $x + y$?',
        '$6$',
        [r'Add the equations: $5x + 5y = 30$.',
         r'So $x + y = 6$, without finding $x$ or $y$.']),
    'substitution': E(
        r'What is the sum of the positive solutions of $x^4 - 13x^2 + 36 = 0$?',
        '$5$',
        [r'Let $u = x^2$: $u^2 - 13u + 36 = (u - 4)(u - 9) = 0$.',
         r'So $x^2 = 4$ or $9$; the positive solutions are $2$ and $3$, with sum $5$.']),
    'absolute-value': E(
        r'Find the sum of all solutions of $|2x - 1| = x + 4$.',
        '$4$',
        [r'Either $2x - 1 = x + 4$, so $x = 5$, or $2x - 1 = -(x + 4)$, so $x = -1$.',
         r'Both keep $x + 4 \ge 0$, so both count: the sum is $4$.']),
    'arithmetic-sequences-and-sums': E(
        r'Compute $3 + 7 + 11 + \cdots + 99$.',
        '$1275$',
        [r'There are $\frac{99 - 3}{4} + 1 = 25$ terms, and the average of the ends is $\frac{3 + 99}{2} = 51$.',
         r'The sum is $25 \cdot 51 = 1275$.']),
    'quadratic-formula-and-discriminant': E(
        r'For how many integers $k$ does $x^2 + kx + 9 = 0$ have no real roots?',
        '$11$',
        [r'No real roots means $k^2 - 36 < 0$, that is $-6 < k < 6$.',
         r'That is $k = -5, \ldots, 5$: $11$ integers.']),
    'completing-the-square': E(
        r'What is the radius of the circle $x^2 + y^2 - 6x + 8y = 0$?',
        '$5$',
        [r'Complete both squares: $(x - 3)^2 + (y + 4)^2 = 9 + 16$.',
         r'So the radius is $\sqrt{25} = 5$.']),
    'vietas-formulas': E(
        r'The roots of $x^2 - 7x + 3 = 0$ are $r$ and $s$. Find $\frac{1}{r} + \frac{1}{s}$.',
        r'$\frac{7}{3}$',
        [r'$\frac1r + \frac1s = \frac{r + s}{rs}$.',
         r'By Vieta, $r + s = 7$ and $rs = 3$, so the answer is $\frac73$.']),
    'symmetric-expressions': E(
        r'If $x + y = 5$ and $xy = 3$, find $x^3 + y^3$.',
        '$80$',
        [r'$x^3 + y^3 = (x + y)^3 - 3xy(x + y)$.',
         r'That is $125 - 45 = 80$.']),
    'simons-favorite-factoring-trick': E(
        r'How many ordered pairs of positive integers $(x, y)$ satisfy $xy - 2x - 3y = 0$?',
        '$4$',
        [r'Add $6$ to both sides: $(x - 3)(y - 2) = 6$.',
         r'Negative factors would make $x$ or $y$ negative, so use the positive pairs $1 \cdot 6$, $2 \cdot 3$, $3 \cdot 2$, $6 \cdot 1$.',
         r'That is $4$ pairs, for example $(4, 8)$.']),
    'squaring': E(
        r'If $x + \frac{1}{x} = 4$, find $x^2 + \frac{1}{x^2}$.',
        '$14$',
        [r'Square: $x^2 + 2 + \frac{1}{x^2} = 16$.',
         r'So $x^2 + \frac{1}{x^2} = 14$.']),
    'geometric-sequences-and-series': E(
        r'Find $1 + \frac{2}{3} + \frac{4}{9} + \frac{8}{27} + \cdots$.',
        '$3$',
        [r'A geometric series with $a = 1$ and $r = \frac23$.',
         r'Its sum is $\frac{1}{1 - \frac23} = 3$.']),
    'telescoping': E(
        r'Compute $\frac{1}{1 \cdot 2} + \frac{1}{2 \cdot 3} + \cdots + \frac{1}{99 \cdot 100}$.',
        r'$\frac{99}{100}$',
        [r'Each term is $\frac1k - \frac{1}{k + 1}$, so the middle cancels.',
         r'What is left is $1 - \frac{1}{100} = \frac{99}{100}$.']),
    'functions-composition-and-inverses': E(
        r'Let $f(x) = 2x + 3$ and $g(x) = x^2 - 1$. Find $f(g(3)) - g(f(1))$.',
        '$-5$',
        [r'$g(3) = 8$, so $f(g(3)) = 19$.',
         r'$f(1) = 5$, so $g(f(1)) = 24$. The difference is $-5$.']),
    'graph-transformations': E(
        r'The graph of $y = x^2$ is moved $3$ units right and $2$ units down. Where does the new graph cross the $y$-axis?',
        '$7$',
        [r'The new graph is $y = (x - 3)^2 - 2$.',
         r'At $x = 0$: $y = 9 - 2 = 7$.']),
    'logarithm-rules': E(
        r'Compute $\log_2 3 \cdot \log_3 4 \cdot \log_4 5 \cdots \log_{63} 64$.',
        '$6$',
        [r'Chain the change of base: $\log_a b \cdot \log_b c = \log_a c$, all the way along.',
         r'The product is $\log_2 64 = 6$.']),
    'floor-and-fractional-part': E(
        r'Find the positive $x$ with $x \lfloor x \rfloor = 17$.',
        r'$\frac{17}{4}$',
        [r'Let $n = \lfloor x \rfloor$, so $n \le x < n + 1$ and $n^2 \le 17 < n^2 + n$.',
         r'Only $n = 4$ works ($16 \le 17 < 20$), so $x = \frac{17}{4}$.']),
    'remainder-and-factor-theorems': E(
        r'What is the remainder when $x^{51} + 3x^2 - 5$ is divided by $x + 1$?',
        '$-3$',
        [r'The remainder is $P(-1)$.',
         r'$P(-1) = -1 + 3 - 5 = -3$.']),
    'rational-root-theorem': E(
        r'Find the rational root of $2x^3 - x^2 + 4x - 2 = 0$.',
        r'$\frac{1}{2}$',
        [r'Candidates are $\pm 1, \pm 2, \pm \frac12$.',
         r'$x = \frac12$ works: $\frac14 - \frac14 + 2 - 2 = 0$. In fact $2x^3 - x^2 + 4x - 2 = (2x - 1)(x^2 + 2)$.']),
    'binomial-theorem': E(
        r'What is the coefficient of $x^3$ in $(2x - 1)^6$?',
        '$-160$',
        [r'The term is $\binom63 (2x)^3 (-1)^3$.',
         r'That is $20 \cdot 8 \cdot (-1) = -160$.']),
    'complex-numbers': E(
        r'Write $\frac{3 + i}{1 - i}$ as $a + bi$. What is $a + b$?',
        '$3$',
        [r'Multiply top and bottom by $1 + i$: $\frac{(3 + i)(1 + i)}{2} = \frac{2 + 4i}{2}$.',
         r'That is $1 + 2i$, so $a + b = 3$.']),
    'am-gm': E(
        r'What is the least value of $x + \frac{9}{x}$ for $x > 0$?',
        '$6$',
        [r'By AM-GM, $x + \frac9x \ge 2\sqrt{x \cdot \frac9x} = 6$.',
         r'Equality when $x = \frac9x$, at $x = 3$. So the least value is $6$.']),
    'repeated-squaring': E(
        r'Find the remainder when $3^{20}$ is divided by $7$.',
        '$2$',
        [r'Mod $7$: $3^2 \equiv 2$, $3^4 \equiv 4$, $3^8 \equiv 2$, $3^{16} \equiv 4$.',
         r'$3^{20} = 3^{16} \cdot 3^4 \equiv 4 \cdot 4 = 16 \equiv 2$.']),
    'reciprocal-substitution': E(
        r'Let $a_1 = 1$ and $a_{n+1} = \frac{a_n}{1 + a_n}$. Find $a_{50}$.',
        r'$\frac{1}{50}$',
        [r'Flip it: $\frac{1}{a_{n+1}} = \frac{1}{a_n} + 1$, so $\frac{1}{a_n}$ goes up by $1$ each step.',
         r'$\frac{1}{a_n} = n$, so $a_{50} = \frac{1}{50}$.']),
    'polar-form-and-de-moivre': E(
        r'Compute $(1 + i)^8$.',
        '$16$',
        [r'$1 + i$ has modulus $\sqrt2$ and angle $45^\circ$.',
         r'So $(1 + i)^8$ has modulus $(\sqrt2)^8 = 16$ and angle $360^\circ$: it is $16$.']),
    'roots-of-unity': E(
        r'Let $\omega \ne 1$ satisfy $\omega^3 = 1$. Compute $(1 - \omega)(1 - \omega^2)$.',
        '$3$',
        [r'$\omega$ and $\omega^2$ are the roots of $x^2 + x + 1$, so $(x - \omega)(x - \omega^2) = x^2 + x + 1$.',
         r'Put $x = 1$: the product is $3$.']),
    'newtons-sums': E(
        r'Let $a$, $b$, $c$ be the roots of $x^3 - 3x^2 + x - 2 = 0$. Find $a^3 + b^3 + c^3$.',
        '$24$',
        [r'$e_1 = 3$, $e_2 = 1$, $e_3 = 2$. Then $p_1 = 3$ and $p_2 = e_1 p_1 - 2e_2 = 7$.',
         r'$p_3 = e_1 p_2 - e_2 p_1 + 3e_3 = 21 - 3 + 6 = 24$.']),
    'cauchy-schwarz': E(
        r'If $x^2 + y^2 + z^2 = 14$, what is the largest possible value of $x + 2y + 3z$?',
        '$14$',
        [r'$(1^2 + 2^2 + 3^2)(x^2 + y^2 + z^2) \ge (x + 2y + 3z)^2$, so $(x + 2y + 3z)^2 \le 14 \cdot 14$.',
         r'Equality at $(x, y, z) = (1, 2, 3)$, so the largest value is $14$.']),
    'factoring-identities-worth-knowing': E(
        r'Real numbers $a$, $b$, $c$ have $a + b + c = 0$ and $abc = 4$. Find $a^3 + b^3 + c^3$.',
        '$12$',
        [r'$a^3 + b^3 + c^3 - 3abc = (a + b + c)(\cdots) = 0$.',
         r'So $a^3 + b^3 + c^3 = 3abc = 12$.']),
    'nonlinear-systems': E(
        r'Real numbers $x$ and $y$ satisfy $x + y = 7$ and $x^2 + y^2 = 29$. Find $|x - y|$.',
        '$3$',
        [r'$2xy = (x + y)^2 - (x^2 + y^2) = 20$, so $xy = 10$.',
         r'$(x - y)^2 = (x + y)^2 - 4xy = 9$, so $|x - y| = 3$ (the numbers are $5$ and $2$).']),

    # -- Number theory -------------------------------------------------------
    'divisibility-rules': E(
        r'The four-digit number $\overline{3a7b}$ is divisible by $36$. How many choices of the digits $a$ and $b$ are there?',
        '$2$',
        [r'Divisible by $4$: the last two digits $\overline{7b}$ are $72$ or $76$.',
         r'Divisible by $9$: $3 + a + 7 + b$ is a multiple of $9$. With $b = 2$, $a = 6$; with $b = 6$, $a = 2$.',
         r'So $2$ choices: $3672$ and $3276$.']),
    'parity': E(
        r'How many ordered pairs $(a, b)$ with $1 \le a, b \le 10$ make $a^2 + b^2$ odd?',
        '$50$',
        [r'$a^2 + b^2$ is odd exactly when one of $a$, $b$ is odd and the other even.',
         r'That is $5 \cdot 5 + 5 \cdot 5 = 50$ pairs.']),
    'prime-factorization': E(
        r'What is the smallest positive integer $k$ that makes $72k$ a perfect cube?',
        '$3$',
        [r'$72 = 2^3 \cdot 3^2$. Every exponent must be a multiple of $3$.',
         r'One more $3$ is needed: $k = 3$, and $216 = 6^3$.']),
    'counting-divisors': E(
        r'How many positive divisors does $720$ have?',
        '$30$',
        [r'$720 = 2^4 \cdot 3^2 \cdot 5$.',
         r'So it has $(4 + 1)(2 + 1)(1 + 1) = 30$ divisors.']),
    'gcd-and-lcm': E(
        r'Two numbers have greatest common divisor $6$ and least common multiple $180$. One of them is $36$. What is the other?',
        '$30$',
        [r'$\gcd \cdot \operatorname{lcm} = $ the product of the numbers: $6 \cdot 180 = 36 \cdot x$.',
         r'So $x = 30$.']),
    'remainders-and-modular-arithmetic': E(
        r'What is the remainder when $1234 \cdot 5678$ is divided by $9$?',
        '$8$',
        [r'Mod $9$, a number is its digit sum: $1234 \equiv 10 \equiv 1$ and $5678 \equiv 26 \equiv 8$.',
         r'The product is $\equiv 1 \cdot 8 = 8$.']),
    'units-digits-and-cycles': E(
        r'What is the units digit of $3^{2026}$?',
        '$9$',
        [r'Units digits of powers of $3$ cycle $3, 9, 7, 1$.',
         r'$2026 = 4 \cdot 506 + 2$, so the units digit is the second: $9$.']),
    'digits-and-bases': E(
        r'In what base $b$ is $121_b = 64$?',
        '$7$',
        [r'$121_b = b^2 + 2b + 1 = (b + 1)^2$.',
         r'$(b + 1)^2 = 64$ gives $b = 7$.']),
    'repeating-decimals': E(
        r'Written as a fraction in lowest terms, $0.\overline{36} = \frac{m}{n}$. Find $m + n$.',
        '$15$',
        [r'$0.\overline{36} = \frac{36}{99} = \frac{4}{11}$.',
         r'So $m + n = 15$.']),
    'euclidean-algorithm': E(
        r'Find $\gcd(2^{24} - 1, 2^{18} - 1)$.',
        '$63$',
        [r'$\gcd(2^a - 1, 2^b - 1) = 2^{\gcd(a, b)} - 1$, and $\gcd(24, 18) = 6$.',
         r'So the answer is $2^6 - 1 = 63$.']),
    'sum-and-product-of-divisors': E(
        r'What is the sum of the positive divisors of $72$?',
        '$195$',
        [r'$72 = 2^3 \cdot 3^2$.',
         r'$\sigma(72) = (1 + 2 + 4 + 8)(1 + 3 + 9) = 15 \cdot 13 = 195$.']),
    'legendres-formula-and-trailing-zeros': E(
        r'How many zeros does $125!$ end in?',
        '$31$',
        [r'Count the factors of $5$: $\left\lfloor \frac{125}{5} \right\rfloor + \left\lfloor \frac{125}{25} \right\rfloor + \left\lfloor \frac{125}{125} \right\rfloor$.',
         r'That is $25 + 5 + 1 = 31$.']),
    'chinese-remainder-theorem': E(
        r'Find the smallest positive integer that leaves remainder $2$ when divided by $3$, $3$ when divided by $5$, and $2$ when divided by $7$.',
        '$23$',
        [r'Remainder $2$ mod $3$ and mod $7$ means $n \equiv 2 \pmod{21}$: $2, 23, 44, \ldots$',
         r'The first that is $3 \bmod 5$ is $23$.']),
    'linear-diophantine-equations': E(
        r'How many pairs of positive integers $(x, y)$ satisfy $3x + 5y = 100$?',
        '$6$',
        [r'$5y \equiv 100 \equiv 1 \pmod 3$ means $y \equiv 2 \pmod 3$, and $5y < 100$ means $y < 20$.',
         r'So $y = 2, 5, 8, 11, 14, 17$: $6$ pairs.']),
    'differences-of-squares': E(
        r'How many pairs of positive integers $(a, b)$ satisfy $a^2 - b^2 = 45$?',
        '$3$',
        [r'$(a - b)(a + b) = 45$ with $a - b < a + b$: $1 \cdot 45$, $3 \cdot 15$, $5 \cdot 9$.',
         r'Each gives a pair: $(23, 22)$, $(9, 6)$, $(7, 2)$. So $3$.']),
    'perfect-squares-and-cubes': E(
        r'What is the smallest positive integer $n$ that makes $540n$ a perfect square?',
        '$15$',
        [r'$540 = 2^2 \cdot 3^3 \cdot 5$; the odd exponents are on $3$ and $5$.',
         r'So $n = 3 \cdot 5 = 15$, and $8100 = 90^2$.']),
    'fermats-little-theorem': E(
        r'Find the remainder when $2^{100}$ is divided by $13$.',
        '$3$',
        [r'By Fermat, $2^{12} \equiv 1 \pmod{13}$, and $100 = 12 \cdot 8 + 4$.',
         r'So $2^{100} \equiv 2^4 = 16 \equiv 3$.']),
    'eulers-totient': E(
        r'How many of the integers $1, 2, \ldots, 100$ are relatively prime to $100$?',
        '$40$',
        [r'$100 = 2^2 \cdot 5^2$.',
         r'$\varphi(100) = 100 \cdot \frac12 \cdot \frac45 = 40$.']),
    'orders': E(
        r'What is the smallest positive $k$ with $10^k \equiv 1 \pmod{41}$?',
        '$5$',
        [r'$10^5 - 1 = 99999 = 41 \cdot 2439$, so the order divides $5$.',
         r'It is not $1$, so it is $5$. (That is why $\frac{1}{41} = 0.\overline{02439}$ repeats every $5$ digits.)']),
    'wilsons-theorem': E(
        r'Find the remainder when $15!$ is divided by $17$.',
        '$1$',
        [r'By Wilson, $16! \equiv -1 \pmod{17}$, and $16 \equiv -1$.',
         r'So $15! \cdot (-1) \equiv -1$, and $15! \equiv 1$.']),
    'lifting-the-exponent': E(
        r'Find the largest $k$ such that $2^k$ divides $3^{16} - 1$.',
        '$6$',
        [r'$v_2(3^{16} - 1) = v_2(3 - 1) + v_2(3 + 1) + v_2(16) - 1$.',
         r'That is $1 + 2 + 4 - 1 = 6$.']),
    'sums-of-two-squares': E(
        r'How many ordered pairs of integers $(x, y)$ satisfy $x^2 + y^2 = 25$?',
        '$12$',
        [r'The divisors of $25$ are $1, 5, 25$, all $\equiv 1 \pmod 4$, so there are $4 \cdot 3 = 12$.',
         r'They are $(\pm 5, 0)$, $(0, \pm 5)$, $(\pm 3, \pm 4)$ and $(\pm 4, \pm 3)$.']),
    'binomial-coefficients-mod-a-prime': E(
        r'How many of $\binom{10}{0}, \binom{10}{1}, \ldots, \binom{10}{10}$ are odd?',
        '$4$',
        [r'$10 = 1010_2$. By Lucas, $\binom{10}{k}$ is odd exactly when the binary $1$s of $k$ sit among those of $10$.',
         r'That is $k = 0, 2, 8, 10$: $2^2 = 4$ of them.']),

    # -- Counting & probability ----------------------------------------------
    'multiplication-principle': E(
        r'How many three-digit numbers have three different odd digits?',
        '$60$',
        [r'$5$ odd digits for the first place, then $4$, then $3$.',
         r'$5 \cdot 4 \cdot 3 = 60$.']),
    'casework': E(
        r'How many positive integers less than $100$ have digits that add to $9$?',
        '$10$',
        [r'One digit: just $9$.',
         r'Two digits: the tens digit is $1$ to $9$ and fixes the units, $18, 27, \ldots, 90$: $9$ more. In all $10$.']),
    'permutations': E(
        r'How many different arrangements are there of the letters of BANANA?',
        '$60$',
        [r'Six letters with three $A$s and two $N$s.',
         r'$\frac{6!}{3!\,2!} = 60$.']),
    'combinations': E(
        r'A committee of $3$ is chosen from $5$ boys and $4$ girls. How many committees have exactly $2$ girls?',
        '$30$',
        [r'Choose the girls, $\binom42 = 6$, and the boy, $5$.',
         r'$6 \cdot 5 = 30$.']),
    'complementary-counting': E(
        r'How many four-digit numbers have at least one digit equal to $7$?',
        '$3168$',
        [r'Those with no $7$: $8 \cdot 9 \cdot 9 \cdot 9 = 5832$ (the first digit is not $0$ or $7$).',
         r'So $9000 - 5832 = 3168$.']),
    'probability-basics': E(
        r'Two fair dice are rolled. What is the probability that the sum is $8$?',
        r'$\frac{5}{36}$',
        [r'There are $36$ equally likely rolls; the sum is $8$ for $(2,6), (3,5), (4,4), (5,3), (6,2)$.',
         r'So the probability is $\frac{5}{36}$.']),
    'overcounting-and-dividing-out': E(
        r'Ten people each shake hands once with everyone else. How many handshakes are there?',
        '$45$',
        [r'Each person shakes $9$ hands: $10 \cdot 9 = 90$ counts.',
         r'Each handshake was counted twice, once per person: $45$.']),
    'symmetry': E(
        r'Five people line up in random order. What is the probability that Alice is ahead of Bob?',
        r'$\frac{1}{2}$',
        [r'Swapping Alice and Bob pairs each order with Alice ahead with one with Bob ahead.',
         r'So the probability is $\frac12$.']),
    'pigeonhole-principle': E(
        r'A drawer holds $10$ red, $10$ blue and $10$ green socks. How many must you take without looking to be sure of two of the same color?',
        '$4$',
        [r'Three socks can all be different colors.',
         r'A fourth must repeat one of the three colors: $4$.']),
    'stars-and-bars': E(
        r'In how many ways can $10$ identical candies be shared among $4$ children if each gets at least one?',
        '$84$',
        [r'Positive solutions of $x_1 + x_2 + x_3 + x_4 = 10$.',
         r'$\binom{9}{3} = 84$.']),
    'pascals-triangle-and-the-hockey-stick': E(
        r'Compute $\binom{3}{3} + \binom{4}{3} + \binom{5}{3} + \cdots + \binom{10}{3}$.',
        '$330$',
        [r'By the hockey stick identity the sum is $\binom{11}{4}$.',
         r'That is $330$.']),
    'inclusion-exclusion': E(
        r'How many integers from $1$ to $100$ are divisible by $2$, $3$ or $5$?',
        '$74$',
        [r'$50 + 33 + 20$ for each one alone, minus $16 + 10 + 6$ for the multiples of $6$, $10$ and $15$.',
         r'Plus $3$ for the multiples of $30$: $103 - 32 + 3 = 74$.']),
    'lattice-paths': E(
        r'How many shortest grid paths go from $(0, 0)$ to $(4, 3)$ through $(2, 1)$?',
        '$18$',
        [r'To $(2, 1)$: $\binom31 = 3$ paths. From there to $(4, 3)$: $\binom42 = 6$.',
         r'$3 \cdot 6 = 18$.']),
    'conditional-probability': E(
        r'Two fair coins are flipped. Given that at least one shows heads, what is the probability that both do?',
        r'$\frac{1}{3}$',
        [r'Knowing at least one is heads leaves $HH$, $HT$, $TH$, equally likely.',
         r'Only $HH$ has both: $\frac13$.']),
    'expected-value-and-linearity': E(
        r'Six people put their hats in a pile and each takes one back at random. What is the expected number who get their own hat?',
        '$1$',
        [r'Each person gets their own hat with probability $\frac16$.',
         r'By linearity the expected number is $6 \cdot \frac16 = 1$, even though the events depend on each other.']),
    'geometric-probability': E(
        r'Two numbers are chosen at random from $[0, 1]$. What is the probability that they differ by less than $\frac12$?',
        r'$\frac{3}{4}$',
        [r'In the unit square the bad region is two corner triangles with legs $\frac12$, area $\frac18$ each.',
         r'So the probability is $1 - \frac14 = \frac34$.']),
    'bijection': E(
        r'In how many ways can you choose $3$ numbers from $1$ to $10$ with no two consecutive?',
        '$56$',
        [r'Send $a < b < c$ to $a < b - 1 < c - 2$: three different numbers from $1$ to $8$, and back again.',
         r'So the count is $\binom83 = 56$.']),
    'recursion': E(
        r'In how many ways can you climb $10$ stairs taking $1$ or $2$ steps at a time?',
        '$89$',
        [r'The last step is $1$ or $2$, so $a_n = a_{n-1} + a_{n-2}$ with $a_1 = 1$, $a_2 = 2$.',
         r'$1, 2, 3, 5, 8, 13, 21, 34, 55, 89$.']),
    'states': E(
        r'A fair coin is flipped until two heads in a row appear. What is the expected number of flips?',
        '$6$',
        [r'Let $E_0$ be the expected flips from the start and $E_1$ just after a head.',
         r'$E_0 = 1 + \frac12 E_1 + \frac12 E_0$ and $E_1 = 1 + \frac12 \cdot 0 + \frac12 E_0$.',
         r'Solving, $E_0 = 6$.']),
    'reflection-principle-and-catalan-numbers': E(
        r'In how many ways can $4$ pairs of parentheses be arranged so that they balance?',
        '$14$',
        [r'Balanced strings are counted by the Catalan numbers.',
         r'$C_4 = \frac{1}{5}\binom84 = 14$.']),
    'burnsides-lemma': E(
        r'How many necklaces of $6$ beads, each black or white, are there if rotations count as the same?',
        '$14$',
        [r'Rotations by $0, 1, 2, 3, 4, 5$ places fix $64, 2, 4, 8, 4, 2$ colorings.',
         r'The average is $\frac{84}{6} = 14$.']),
    'generating-functions': E(
        r'Three fair dice are rolled. In how many of the $216$ outcomes is the sum $10$?',
        '$27$',
        [r'It is the coefficient of $x^{10}$ in $(x + x^2 + \cdots + x^6)^3$.',
         r'Counting it out (or by stars and bars minus the overflow): $\binom92 - 3\binom32 = 36 - 9 = 27$.']),
    'graph-theory': E(
        r'A convex polyhedron has $12$ vertices and $30$ edges. How many faces does it have?',
        '$20$',
        [r'Euler: $V - E + F = 2$.',
         r'$F = 2 - 12 + 30 = 20$, as on an icosahedron.']),

    # -- Geometry ------------------------------------------------------------
    'angle-chasing': E(
        r'In triangle $ABC$, $AB = AC$ and $\angle A = 40^\circ$. Point $D$ on $\overline{AC}$ has $BD = BC$. Find $\angle ABD$.',
        r'$30^\circ$',
        [r'The base angles are $70^\circ$. In isosceles triangle $BDC$, $\angle BDC = \angle C = 70^\circ$, so $\angle DBC = 40^\circ$.',
         r'So $\angle ABD = 70^\circ - 40^\circ = 30^\circ$.']),
    'polygon-angles-and-diagonals': E(
        r'Each interior angle of a regular polygon is $156^\circ$. How many sides does it have?',
        '$15$',
        [r'Each exterior angle is $180^\circ - 156^\circ = 24^\circ$.',
         r'They add to $360^\circ$, so there are $\frac{360}{24} = 15$ sides.']),
    'pythagorean-theorem-and-triples': E(
        r'A $25$-foot ladder leans against a wall with its foot $7$ feet from the wall. How high up the wall does it reach?',
        '$24$',
        [r'$7^2 + h^2 = 25^2$, so $h^2 = 576$.',
         r'$h = 24$: the $7, 24, 25$ triple.']),
    'special-right-triangles': E(
        r'A $30^\circ$-$60^\circ$-$90^\circ$ triangle has hypotenuse $10$. What is its area?',
        r'$\frac{25\sqrt{3}}{2}$',
        [r'The legs are $5$ and $5\sqrt3$.',
         r'The area is $\frac12 \cdot 5 \cdot 5\sqrt3 = \frac{25\sqrt3}{2}$.']),
    'area-formulas': E(
        r'A trapezoid has bases $8$ and $14$ and both legs $5$. What is its area?',
        '$44$',
        [r'Each leg overhangs by $\frac{14 - 8}{2} = 3$, so the height is $\sqrt{25 - 9} = 4$.',
         r'The area is $\frac{(8 + 14) \cdot 4}{2} = 44$.']),
    'circle-basics': E(
        r'A sector of a circle of radius $6$ has a central angle of $120^\circ$. What is its area?',
        r'$12\pi$',
        [r'It is $\frac{120}{360} = \frac13$ of the circle.',
         r'$\frac13 \cdot 36\pi = 12\pi$.']),
    'triangle-inequality-and-side-facts': E(
        r'How many integers $x$ make $5$, $9$ and $x$ the sides of a triangle?',
        '$9$',
        [r'$9 - 5 < x < 9 + 5$, so $4 < x < 14$.',
         r'That is $x = 5, \ldots, 13$: $9$ integers.']),
    'decomposition': E(
        r'A right triangle with legs $3$ and $3$ is cut from each corner of a $10 \times 10$ square. What is the area of the octagon left?',
        '$82$',
        [r'Each corner triangle has area $\frac92$.',
         r'$100 - 4 \cdot \frac92 = 82$.']),
    'coordinates': E(
        r'What is the distance from the point $(1, 2)$ to the line $3x + 4y = 21$?',
        '$2$',
        [r'$\frac{|3 \cdot 1 + 4 \cdot 2 - 21|}{\sqrt{3^2 + 4^2}} = \frac{10}{5}$.',
         r'That is $2$.']),
    'similar-triangles': E(
        r'In triangle $ABC$, $D$ is on $\overline{AB}$ and $E$ on $\overline{AC}$ with $\overline{DE} \parallel \overline{BC}$, $AD = 4$ and $DB = 6$. Triangle $ADE$ has area $8$. What is the area of $ABC$?',
        '$50$',
        [r'$ADE \sim ABC$ with ratio $\frac{4}{10} = \frac25$, so the areas are in ratio $\frac{4}{25}$.',
         r'The area of $ABC$ is $8 \cdot \frac{25}{4} = 50$.']),
    'auxiliary-lines': E(
        r'A chord of length $16$ is $6$ units from the center of a circle. What is the radius?',
        '$10$',
        [r'Draw the radius to an end of the chord and the perpendicular from the center, which halves the chord.',
         r'$r^2 = 8^2 + 6^2 = 100$, so $r = 10$.']),
    'area-ratios': E(
        r'In triangle $ABC$, $D$ is on $\overline{BC}$ with $BD = 2$ and $DC = 5$. The area of $ABC$ is $28$. Find the area of triangle $ABD$.',
        '$8$',
        [r'Triangles $ABD$ and $ABC$ share the height from $A$, so their areas are in the ratio $2 : 7$.',
         r'$28 \cdot \frac27 = 8$.']),
    'inscribed-angles': E(
        r'Points $A$, $B$, $C$ lie on a circle with center $O$, $\angle AOB = 110^\circ$, and $C$ is on the major arc $AB$. Find $\angle ACB$.',
        r'$55^\circ$',
        [r'$\angle ACB$ is inscribed in the minor arc $AB$, which measures $110^\circ$.',
         r'So it is half of that: $55^\circ$.']),
    'power-of-a-point': E(
        r'From a point $P$ outside a circle, a tangent of length $6$ is drawn, and a line through $P$ meets the circle at $A$ and then $B$, with $PA = 4$. Find $AB$.',
        '$5$',
        [r'$PT^2 = PA \cdot PB$: $36 = 4 \cdot PB$, so $PB = 9$.',
         r'$AB = 9 - 4 = 5$.']),
    'inradius-circumradius-and-tangent-lengths': E(
        r'What is the radius of the circle inscribed in a right triangle with legs $8$ and $15$?',
        '$3$',
        [r'The hypotenuse is $17$.',
         r'$r = \frac{8 + 15 - 17}{2} = 3$ (or area over semiperimeter, $\frac{60}{20}$).']),
    'angle-bisector-theorem': E(
        r'Triangle $ABC$ has $AB = 6$, $AC = 9$ and $BC = 10$. The bisector of $\angle A$ meets $\overline{BC}$ at $D$. Find $BD$.',
        '$4$',
        [r'$\frac{BD}{DC} = \frac{6}{9} = \frac23$.',
         r'So $BD = \frac25 \cdot 10 = 4$.']),
    'herons-formula': E(
        r'Find the area of the triangle with sides $7$, $8$ and $9$.',
        r'$12\sqrt{5}$',
        [r'$s = 12$, so the area is $\sqrt{12 \cdot 5 \cdot 4 \cdot 3} = \sqrt{720}$.',
         r'That is $12\sqrt5$.']),
    'area-from-two-sides-and-an-angle': E(
        r'Two sides of a triangle are $8$ and $10$, and the angle between them is $150^\circ$. What is the area?',
        '$20$',
        [r'$\frac12 \cdot 8 \cdot 10 \cdot \sin 150^\circ$.',
         r'$\sin 150^\circ = \frac12$, so the area is $20$.']),
    'shoelace-formula': E(
        r'Find the area of the quadrilateral with vertices $(0, 0)$, $(5, 1)$, $(6, 6)$, $(1, 4)$, in that order.',
        '$21$',
        [r'$\sum (x_i y_{i+1} - x_{i+1} y_i) = 0 + (30 - 6) + (24 - 6) + 0 = 42$.',
         r'The area is $\frac{42}{2} = 21$.']),
    'picks-theorem': E(
        r'How many lattice points lie strictly inside the triangle with vertices $(0, 0)$, $(7, 2)$ and $(3, 5)$?',
        '$14$',
        [r'By shoelace the area is $\frac{|7 \cdot 5 - 3 \cdot 2|}{2} = \frac{29}{2}$. No edge has a lattice point but its ends, so $B = 3$.',
         r'$\frac{29}{2} = I + \frac32 - 1$ gives $I = 14$.']),
    'solid-geometry': E(
        r'A cone has base radius $3$ and slant height $5$. What is its volume?',
        r'$12\pi$',
        [r'The height is $\sqrt{25 - 9} = 4$.',
         r'$V = \frac13 \pi \cdot 3^2 \cdot 4 = 12\pi$.']),
    'mass-points': E(
        r'In triangle $ABC$, $D$ is the midpoint of $\overline{BC}$ and $E$ is on $\overline{AC}$ with $AE : EC = 1 : 2$. Segments $\overline{AD}$ and $\overline{BE}$ meet at $P$. Find $\frac{BP}{PE}$.',
        '$3$',
        [r'Put mass $1$ at $C$. Then $A$ gets $2$ (to balance at $E$) and $B$ gets $1$ (to balance at $D$).',
         r'$E$ carries $2 + 1 = 3$, so $\frac{BP}{PE} = \frac{3}{1} = 3$.']),
    'reflect-the-figure': E(
        r'What is the length of the shortest path from $(0, 3)$ to a point on the $x$-axis and then to $(8, 5)$?',
        r'$8\sqrt{2}$',
        [r'Reflect $(0, 3)$ across the $x$-axis to $(0, -3)$; every path has the same length as one from there.',
         r'The straight segment to $(8, 5)$ is $\sqrt{64 + 64} = 8\sqrt2$.']),
    'rotate-the-figure': E(
        r'Point $P$ is inside square $ABCD$ with $PA = 1$, $PB = 2$ and $PC = 3$. Find $\angle APB$.',
        r'$135^\circ$',
        [r'Rotate triangle $BPA$ by $90^\circ$ about $B$ so that $A$ goes to $C$ and $P$ to $Q$. Then $BPQ$ is a right isosceles triangle, $PQ = 2\sqrt2$, and $QC = 1$.',
         r'$PQ^2 + QC^2 = 8 + 1 = 9 = PC^2$, so $\angle PQC = 90^\circ$.',
         r'$\angle APB = \angle CQB = 45^\circ + 90^\circ = 135^\circ$.']),
    'british-flag-theorem': E(
        r'Point $P$ inside rectangle $ABCD$ has $PA = 3$, $PB = 4$ and $PC = 5$. Find $PD$.',
        r'$3\sqrt{2}$',
        [r'$PA^2 + PC^2 = PB^2 + PD^2$: $9 + 25 = 16 + PD^2$.',
         r'$PD^2 = 18$, so $PD = 3\sqrt2$.']),
    'stewarts-theorem-and-medians': E(
        r'Triangle $ABC$ has $AB = 7$, $AC = 9$ and $BC = 8$. How long is the median from $A$?',
        '$7$',
        [r'$m_a^2 = \frac{2 \cdot 49 + 2 \cdot 81 - 64}{4} = \frac{196}{4} = 49$.',
         r'So the median is $7$.']),
    'cyclic-quadrilaterals': E(
        r'A cyclic quadrilateral has sides $2$, $3$, $4$ and $5$. What is its area?',
        r'$2\sqrt{30}$',
        [r'$s = 7$, so by Brahmagupta the area is $\sqrt{5 \cdot 4 \cdot 3 \cdot 2} = \sqrt{120}$.',
         r'That is $2\sqrt{30}$.']),
    'ptolemys-theorem': E(
        r'A regular pentagon has side $1$. How long is a diagonal?',
        r'$\frac{1 + \sqrt{5}}{2}$',
        [r'Four of its vertices make a cyclic quadrilateral with three sides $1$ and the fourth side and both diagonals $d$.',
         r'Ptolemy: $d \cdot d = 1 \cdot 1 + 1 \cdot d$, so $d^2 - d - 1 = 0$ and $d = \frac{1 + \sqrt5}{2}$.']),
    'tangent-circles': E(
        r'Circles of radius $4$ and $9$ are externally tangent. How long is a common external tangent, between its points of tangency?',
        '$12$',
        [r'The centers are $13$ apart, and the radii differ by $5$.',
         r'The tangent is $\sqrt{13^2 - 5^2} = 12$, which is $2\sqrt{4 \cdot 9}$.']),
    'triangle-centers': E(
        r'Triangle $ABC$ has sides $13$, $14$, $15$. How far apart are its circumcenter and incenter?',
        r'$\frac{\sqrt{65}}{8}$',
        [r'The area is $84$ and $s = 21$, so $r = 4$ and $R = \frac{13 \cdot 14 \cdot 15}{4 \cdot 84} = \frac{65}{8}$.',
         r'$OI^2 = R(R - 2r) = \frac{65}{8} \cdot \frac{1}{8} = \frac{65}{64}$, so $OI = \frac{\sqrt{65}}{8}$.']),
    'complex-coordinates': E(
        r'An equilateral triangle has two vertices at $0$ and $4 + 2i$ in the complex plane, and the third in the upper half-plane. What is the real part of the third vertex?',
        r'$2 - \sqrt{3}$',
        [r'Rotate $4 + 2i$ by $60^\circ$ about $0$: multiply by $\frac12 + \frac{\sqrt3}{2}i$.',
         r'$(4 + 2i)\left(\frac12 + \frac{\sqrt3}{2}i\right) = (2 - \sqrt3) + (1 + 2\sqrt3)i$, in the upper half-plane. The real part is $2 - \sqrt3$.']),
    'conics': E(
        r'How far apart are the foci of the ellipse $\frac{x^2}{25} + \frac{y^2}{9} = 1$?',
        '$8$',
        [r'$c^2 = a^2 - b^2 = 25 - 9 = 16$, so the foci are at $(\pm 4, 0)$.',
         r'They are $8$ apart.']),

    # -- Trigonometry --------------------------------------------------------
    'right-triangle-trig': E(
        r'In a right triangle, $\sin A = \frac{5}{13}$. Find $\tan A$.',
        r'$\frac{5}{12}$',
        [r'Opposite $5$ and hypotenuse $13$ leave an adjacent side of $12$.',
         r'$\tan A = \frac{5}{12}$.']),
    'pythagorean-identities': E(
        r'If $\sin\theta + \cos\theta = \frac{7}{5}$, find $\sin\theta\cos\theta$.',
        r'$\frac{12}{25}$',
        [r'Square: $\sin^2\theta + 2\sin\theta\cos\theta + \cos^2\theta = \frac{49}{25}$.',
         r'So $1 + 2\sin\theta\cos\theta = \frac{49}{25}$ and $\sin\theta\cos\theta = \frac{12}{25}$.']),
    'unit-circle-and-symmetry': E(
        r'How many angles $x$ with $0^\circ \le x < 360^\circ$ satisfy $\sin 2x = \sin x$?',
        '$4$',
        [r'$2\sin x\cos x = \sin x$, so $\sin x = 0$ or $\cos x = \frac12$.',
         r'That is $x = 0^\circ, 180^\circ$ or $60^\circ, 300^\circ$: $4$ angles.']),
    'law-of-sines': E(
        r'In triangle $ABC$, $\angle A = 30^\circ$, $\angle B = 45^\circ$ and $BC = 6$. Find $AC$.',
        r'$6\sqrt{2}$',
        [r'$\frac{BC}{\sin A} = \frac{AC}{\sin B}$: $\frac{6}{1/2} = \frac{AC}{\sqrt2/2}$.',
         r'So $AC = 12 \cdot \frac{\sqrt2}{2} = 6\sqrt2$.']),
    'law-of-cosines': E(
        r'A triangle has sides $3$, $5$ and $7$. What is its largest angle?',
        r'$120^\circ$',
        [r'The largest angle is opposite $7$: $\cos C = \frac{9 + 25 - 49}{2 \cdot 3 \cdot 5} = -\frac12$.',
         r'So it is $120^\circ$.']),
    'double-angle-and-angle-sum': E(
        r'If $\cos\theta = \frac{1}{3}$, find $\cos 2\theta$.',
        r'$-\frac{7}{9}$',
        [r'$\cos 2\theta = 2\cos^2\theta - 1$.',
         r'$2 \cdot \frac19 - 1 = -\frac79$.']),
    'values-worth-knowing': E(
        r'Find $\tan 75^\circ$.',
        r'$2 + \sqrt{3}$',
        [r'$\tan(45^\circ + 30^\circ) = \frac{1 + \frac{1}{\sqrt3}}{1 - \frac{1}{\sqrt3}} = \frac{\sqrt3 + 1}{\sqrt3 - 1}$.',
         r'Rationalized, that is $2 + \sqrt3$.']),
    'sum-to-product-and-product-to-sum': E(
        r'Compute $\sin 75^\circ - \sin 15^\circ$.',
        r'$\frac{\sqrt{2}}{2}$',
        [r'$\sin a - \sin b = 2\cos\frac{a + b}{2}\sin\frac{a - b}{2} = 2\cos 45^\circ \sin 30^\circ$.',
         r'That is $2 \cdot \frac{\sqrt2}{2} \cdot \frac12 = \frac{\sqrt2}{2}$.']),
    'triple-and-half-angles': E(
        r'If $\cos\theta = \frac{1}{4}$, find $\cos 3\theta$.',
        r'$-\frac{11}{16}$',
        [r'$\cos 3\theta = 4\cos^3\theta - 3\cos\theta$.',
         r'$4 \cdot \frac{1}{64} - \frac34 = \frac{1}{16} - \frac{12}{16} = -\frac{11}{16}$.']),
    'inverse-tangents': E(
        r'Compute $\arctan 2 + \arctan 3$, in degrees.',
        r'$135^\circ$',
        [r'$\tan$ of the sum is $\frac{2 + 3}{1 - 6} = -1$.',
         r'Both angles are between $45^\circ$ and $90^\circ$, so the sum is between $90^\circ$ and $180^\circ$: $135^\circ$.']),

    # -- Statistics, logic & misc --------------------------------------------
    'mean-median-mode-and-range': E(
        r'The mean of five numbers is $12$. One is removed and the mean of the other four is $10$. Which number was removed?',
        '$20$',
        [r'The sums are $5 \cdot 12 = 60$ and $4 \cdot 10 = 40$.',
         r'The removed number is $60 - 40 = 20$.']),
    'weighted-averages-and-mixtures': E(
        r'A class of $20$ averages $80$ on a test and a class of $30$ averages $90$. What is the average of all $50$?',
        '$86$',
        [r'Total points: $20 \cdot 80 + 30 \cdot 90 = 4300$.',
         r'$\frac{4300}{50} = 86$, nearer the bigger class.']),
    'clocks-and-calendars': E(
        r'What is the smaller angle between the hands of a clock at $3{:}40$?',
        r'$130^\circ$',
        [r'The hour hand is at $3 \cdot 30 + 40 \cdot \frac12 = 110^\circ$, the minute hand at $240^\circ$.',
         r'They are $130^\circ$ apart.']),
    'logic-puzzles': E(
        r'Amy says “Ben is lying.” Ben says “Cal is lying.” Cal says “Amy and Ben are both lying.” Each of them always tells the truth or always lies. How many are telling the truth?',
        '$1$',
        [r'If Cal tells the truth, Amy and Ben lie; but Ben lying means Cal lies. So Cal lies.',
         r'Then Ben tells the truth, Amy lies, and Cal’s claim is false as it should be: only Ben tells the truth, $1$.']),
    'games-and-strategy': E(
        r'Two players take turns removing $1$, $2$ or $3$ stones from a pile of $21$. Whoever takes the last stone wins. How many stones should the first player take?',
        '$1$',
        [r'Piles that are multiples of $4$ lose for the player to move: whatever they take, the other takes enough to make $4$.',
         r'So take $1$, leaving $20$, and keep the pile a multiple of $4$.']),
    'reading-data-and-graphs': E(
        r'Of $240$ students, $30\%$ walk to school and $\frac14$ ride bikes. How many more walk than ride bikes?',
        '$12$',
        [r'$30\%$ of $240$ is $72$; a quarter is $60$.',
         r'$72 - 60 = 12$.']),
    'variance-and-standard-deviation': E(
        r'Find the standard deviation of $2, 4, 4, 4, 5, 5, 7, 9$.',
        '$2$',
        [r'The mean is $\frac{40}{8} = 5$. The squared deviations are $9, 1, 1, 1, 0, 0, 4, 16$, which add to $32$.',
         r'The variance is $\frac{32}{8} = 4$, so the standard deviation is $2$.']),

    # -- General problem solving ---------------------------------------------
    'direct-computation': E(
        r'Compute $\frac{2^{10} - 2^8}{2^7 - 2^5}$.',
        '$8$',
        [r'Factor: $\frac{2^8(4 - 1)}{2^5(4 - 1)}$.',
         r'That is $2^3 = 8$.']),
    'know-the-standard-formula': E(
        r'Compute $1^2 + 2^2 + \cdots + 10^2$.',
        '$385$',
        [r'$\sum k^2 = \frac{n(n + 1)(2n + 1)}{6}$.',
         r'$\frac{10 \cdot 11 \cdot 21}{6} = 385$.']),
    'plug-in-the-answer-choices': E(
        r'Which of $1, 2, 3, 4, 5$ satisfies $2^x + x^2 = 32$?',
        '$4$',
        [r'Try the middle one: $2^3 + 9 = 17$, too small, so only $4$ or $5$ can work.',
         r'$2^4 + 16 = 32$: it is $4$.']),
    'try-small-cases': E(
        r'What is the units digit of $1! + 2! + 3! + \cdots + 100!$?',
        '$3$',
        [r'From $5!$ on, every term ends in $0$.',
         r'$1 + 2 + 6 + 24 = 33$, so the units digit is $3$.']),
    'make-a-table': E(
        r'For how many $n$ from $1$ to $50$ is $n^2 + 1$ divisible by $5$?',
        '$20$',
        [r'A table of $n \bmod 5$ against $n^2 + 1 \bmod 5$: $0 \to 1$, $1 \to 2$, $2 \to 0$, $3 \to 0$, $4 \to 2$.',
         r'So $n \equiv 2$ or $3 \pmod 5$: $2$ in every $5$, $20$ of the $50$.']),
    'work-backwards': E(
        r'A number is doubled, then $5$ is subtracted, then the result is tripled, giving $51$. What was the number?',
        '$11$',
        [r'Undo each step from the end: $51 \div 3 = 17$, $17 + 5 = 22$, $22 \div 2 = 11$.']),
    'estimate': E(
        r'Which is closest to $\sqrt{2026}$: $44$, $45$, $46$ or $47$?',
        '$45$',
        [r'$45^2 = 2025$, just below $2026$.',
         r'So $\sqrt{2026}$ is a hair above $45$.']),
    'pairing': E(
        r'Compute $\sin^2 1^\circ + \sin^2 2^\circ + \cdots + \sin^2 89^\circ$.',
        r'$\frac{89}{2}$',
        [r'Pair $\sin^2 k^\circ$ with $\sin^2 (90 - k)^\circ = \cos^2 k^\circ$: each pair is $1$.',
         r'$44$ pairs and $\sin^2 45^\circ = \frac12$ give $\frac{89}{2}$.']),
    'graph-it': E(
        r'How many real numbers $x$ satisfy $x^2 = 2^x$?',
        '$3$',
        [r'$x = 2$ and $x = 4$ work.',
         r'Sketching both graphs, they also cross once for negative $x$, where $2^x$ falls below $x^2$ rising: $3$ in all.']),
    'bounding': E(
        r'How many pairs of positive integers $a \le b$ satisfy $\frac{1}{a} + \frac{1}{b} = \frac{1}{6}$?',
        '$5$',
        [r'$a \le b$ means $\frac1a \ge \frac{1}{12}$, so $a \le 12$; and $\frac1a < \frac16$, so $a > 6$.',
         r'Check $a = 7$ to $12$: $b = 42, 24, 18, 15$ and $12$ work, $a = 11$ does not. So $5$ pairs.']),
    'without-loss-of-generality': E(
        r'Positive integers $a$, $b$, $c$ satisfy $abc = a + b + c$. Find $a^2 + b^2 + c^2$.',
        '$14$',
        [r'Say $a \le b \le c$. Then $abc = a + b + c \le 3c$, so $ab \le 3$.',
         r'$ab = 1$ gives $c = c + 2$, no; $ab = 2$ gives $(1, 2, 3)$; $ab = 3$ gives $c = 2 < b$, no.',
         r'So the numbers are $1, 2, 3$, and $1 + 4 + 9 = 14$.']),
    'invariants': E(
        r'The numbers $1, 2, \ldots, 10$ are on a board. Two numbers $a$ and $b$ are erased and $a + b + ab$ written in their place, until one number is left. What is it?',
        '$39916799$',
        [r'$a + b + ab = (1 + a)(1 + b) - 1$, so the product of all the (number $+ 1$)s never changes.',
         r'It starts at $2 \cdot 3 \cdots 11 = 11!$, so the last number is $11! - 1 = 39916799$.']),
    'extremal-principle': E(
        r'Ten integers are written around a circle, each the average of its two neighbors. One of them is $7$. What is their sum?',
        '$70$',
        [r'Look at the largest number. It is the average of two numbers no bigger than it, so both neighbors equal it.',
         r'Going around, all ten are equal, so all are $7$, and the sum is $70$.']),
}
