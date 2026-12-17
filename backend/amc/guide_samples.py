"""The sample problems of the Guide's other subjects (backend/amc/guide.py): number
theory, counting and probability, geometry, and logic, statistics and misc.

Each subject maps an entry's name (backend/amc/guide_outlines.py) to its sample
problem: the problem, its solution step by step, and the answer, as algebra's
are written. The problems are original, and tests/test_amc_guide_samples.py
works out every answer again, by brute force where it can.
"""


def S(problem, steps, answer):
    return {'problem': problem, 'steps': steps, 'answer': answer}


NUMBER_THEORY = {
    # -- Level 1 ---------------------------------------------------------------
    'Divisibility rules': S(
        r'For how many digits $d$ is the four-digit number $\underline{5}\,\underline{d}\,\underline{2}\,\underline{4}$ divisible by $12$?',
        [r'Since $12 = 3 \cdot 4$ and $3$ and $4$ have no common factor, the number must pass the test for $4$ and the test for $3$.',
         r'The last two digits are $24$, a multiple of $4$, so the test for $4$ passes whatever $d$ is.',
         r'For $3$, the digit sum $5 + d + 2 + 4 = 11 + d$ must be a multiple of $3$. That happens for $d = 1$, $4$ and $7$.',
         r'So $3$ digits work: $5124$, $5424$ and $5724$.'], '$3$'),
    'Knowing your primes': S(
        r'How many of the numbers $91$, $97$, $111$, $119$, $127$, $133$ and $143$ are prime?',
        [r'Each number is below $144 = 12^2$, so it is enough to try the primes $2$, $3$, $5$, $7$ and $11$.',
         r'$111 = 3 \cdot 37$ (its digit sum is $3$). Then $91 = 7 \cdot 13$, $119 = 7 \cdot 17$ and $133 = 7 \cdot 19$, and $143 = 11 \cdot 13$.',
         r'No prime up to $11$ divides $97$ or $127$, so those two are prime.',
         r'The answer is $2$.'], '$2$'),
    'Prime factorization': S(
        r'What is the smallest positive integer $n$ for which $18n$ is a multiple of $840$?',
        [r'Factor both numbers: $840 = 2^3 \cdot 3 \cdot 5 \cdot 7$ and $18 = 2 \cdot 3^2$.',
         r'For $840$ to divide $18n$, each prime needs at least the exponent it has in $840$.',
         r'The $2$ in $18$ gives one of the three $2$s, so $n$ needs $2^2$. The $3$s are covered. $n$ needs a $5$ and a $7$.',
         r'The smallest choice is $n = 2^2 \cdot 5 \cdot 7 = 140$.'], '$140$'),
    'Remainders': S(
        r'Ana counts on her fingers $1, 2, 3, 4, 5$, then back down $4, 3, 2$, then up again $1, 2, 3, 4, 5$, and so on. What is the $2026$th number she says?',
        [r'The list repeats in blocks of $8$: $1, 2, 3, 4, 5, 4, 3, 2$.',
         r'Divide: $2026 = 8 \cdot 253 + 2$, so $253$ whole blocks come first.',
         r'The $2026$th number is the $2$nd number of a block, which is $2$.'], '$2$'),
    'Place value': S(
        r'A two-digit number is $4$ times the sum of its digits. Reversing its digits makes it $27$ larger. What is the number?',
        [r'Write the number as $10a + b$. The first fact says $10a + b = 4(a + b)$, so $6a = 3b$ and $b = 2a$.',
         r'The reversal is $10b + a$, and $(10b + a) - (10a + b) = 9(b - a) = 27$, so $b - a = 3$.',
         r'With $b = 2a$ this gives $a = 3$ and $b = 6$.',
         r'The number is $36$. Check: $4 \cdot (3 + 6) = 36$ and $63 - 36 = 27$.'], '$36$'),
    # -- Level 2 ---------------------------------------------------------------
    'GCD and LCM from primes': S(
        r'A positive integer $a$ has $\gcd(a, 72) = 12$ and $\mathrm{lcm}(a, 72) = 360$. What is $a$?',
        [r'The product of the gcd and the lcm is the product of the two numbers: $12 \cdot 360 = 72a$.',
         r'So $a = \frac{4320}{72} = 60$.',
         r'Check with primes: $60 = 2^2 \cdot 3 \cdot 5$ and $72 = 2^3 \cdot 3^2$. The smaller exponents give $2^2 \cdot 3 = 12$, and the larger ones give $2^3 \cdot 3^2 \cdot 5 = 360$.'], '$60$'),
    'Odd and even': S(
        r'For how many ordered pairs $(a, b)$ of integers from $1$ to $10$ is $ab + a + b$ odd?',
        [r'If $a$ and $b$ are both odd, the sum is odd $+$ odd $+$ odd, which is odd.',
         r'If one is odd and one is even, then $ab$ is even and exactly one of $a$ and $b$ is odd, so the sum is odd.',
         r'If both are even, every term is even and the sum is even.',
         r'So every pair works except the $5 \cdot 5 = 25$ pairs of two even numbers: $100 - 25 = 75$.'], '$75$'),
    'Terminating and repeating decimals': S(
        r'For how many integers $n$ from $1$ to $50$ does $\frac{n}{120}$ have a decimal that ends?',
        [r'Factor the denominator: $120 = 2^3 \cdot 3 \cdot 5$.',
         r'In lowest terms the decimal ends exactly when no prime but $2$ and $5$ is left in the denominator, so the $3$ must cancel.',
         r'That happens exactly when $n$ is a multiple of $3$.',
         r'From $1$ to $50$ there are $16$ multiples of $3$.'], '$16$'),
    'Counting divisors': S(
        r'How many positive divisors of $720$ are even?',
        [r'Factor: $720 = 2^4 \cdot 3^2 \cdot 5$.',
         r'A divisor is $2^a 3^b 5^c$ with $0 \le a \le 4$, $0 \le b \le 2$ and $0 \le c \le 1$.',
         r'It is even exactly when $a \ge 1$, so $a$ has $4$ choices, $b$ has $3$ and $c$ has $2$.',
         r'That makes $4 \cdot 3 \cdot 2 = 24$ even divisors.'], '$24$'),
    'Recognizing squares and cubes': S(
        r'What is the smallest positive integer $k$ for which $540k$ is a perfect cube?',
        [r'Factor: $540 = 2^2 \cdot 3^3 \cdot 5$.',
         r'In a cube every exponent is a multiple of $3$. The $3^3$ is fine already.',
         r'The $2^2$ needs one more $2$, and the $5$ needs two more $5$s.',
         r'So $k = 2 \cdot 5^2 = 50$, and $540 \cdot 50 = 27000 = 30^3$.'], '$50$'),
    # -- Level 3 ---------------------------------------------------------------
    'Units digits and cycles': S(
        r'What is the units digit of $7^{2026} + 3^{2026}$?',
        [r'The units digits of the powers of $7$ go $7, 9, 3, 1$ and repeat. Those of $3$ go $3, 9, 7, 1$ and repeat.',
         r'Both cycles have length $4$, and $2026 = 4 \cdot 506 + 2$, so each power is at the $2$nd place of its cycle.',
         r'So $7^{2026}$ ends in $9$ and $3^{2026}$ ends in $9$.',
         r'The sum ends in the units digit of $9 + 9 = 18$, which is $8$.'], '$8$'),
    'Trailing zeros': S(
        r'How many zeros are at the end of $250!$?',
        [r'Each zero needs a factor $10 = 2 \cdot 5$. There are far more $2$s than $5$s, so count the $5$s.',
         r'There are $50$ multiples of $5$ up to $250$, and each gives one $5$.',
         r'The $10$ multiples of $25$ give a second $5$ each, and the $2$ multiples of $125$ give a third.',
         r'In all $50 + 10 + 2 = 62$ fives, so $62$ zeros.'], '$62$'),
    'Numbers in other bases': S(
        r'In which base $b$ is the number $52_b$ exactly twice the number $25_b$?',
        [r'By place value, $52_b = 5b + 2$ and $25_b = 2b + 5$.',
         r'The condition is $5b + 2 = 2(2b + 5) = 4b + 10$, so $b = 8$.',
         r'Check that the digits are allowed: $5$ is less than $8$. In base ten, $52_8 = 42$ and $25_8 = 21$.'], '$8$'),
    'Factor pairs that solve an equation': S(
        r'How many ordered pairs of positive integers $(x, y)$ satisfy $xy - 2x - 3y = 0$?',
        [r'Add $6$ to both sides to make a product: $xy - 2x - 3y + 6 = 6$, which is $(x - 3)(y - 2) = 6$.',
         r'Since $x \ge 1$ and $y \ge 1$, we have $x - 3 \ge -2$ and $y - 2 \ge -1$. Two negative factors with product $6$ would need one of them to be $-3$ or less, which is not allowed.',
         r'So both factors are positive: $(1, 6)$, $(2, 3)$, $(3, 2)$ or $(6, 1)$.',
         r'These give $4$ pairs: $(4, 8)$, $(5, 5)$, $(6, 4)$ and $(9, 3)$.'], '$4$'),
    'Factor first, then test': S(
        r'What is the sum of all positive integers $n$ for which $n^2 - 10n + 21$ is a prime number?',
        [r'Factor: $n^2 - 10n + 21 = (n - 3)(n - 7)$.',
         r'A prime is positive, so both factors have the same sign, and one of them must be $1$ or $-1$ (the one closer to $0$).',
         r'Both positive: $n - 7 = 1$ gives $n = 8$ and the value $5 \cdot 1 = 5$, a prime.',
         r'Both negative: $n - 3 = -1$ gives $n = 2$ and the value $(-1)(-5) = 5$, a prime.',
         r'The sum is $2 + 8 = 10$.'], '$10$'),
    'Parity to rule out cases': S(
        r'How many triples of primes $p < q < r$ satisfy $p + q = r$ with $r < 30$?',
        [r'The prime $r$ is at least $5$, so it is odd. Then $p + q$ is odd, so one of $p$ and $q$ is even.',
         r'The only even prime is $2$, and it is the smaller one: $p = 2$ and $r = q + 2$.',
         r'So $q$ and $q + 2$ are both prime with $q + 2 < 30$: $q = 3$, $5$, $11$ or $17$.',
         r'That makes $4$ triples.'], '$4$'),
    # -- Level 4 ---------------------------------------------------------------
    'Arithmetic with remainders': S(
        r'What is the remainder when $99 \cdot 98 \cdot 97$ is divided by $100$?',
        [r'Modulo $100$, $99 \equiv -1$, $98 \equiv -2$ and $97 \equiv -3$.',
         r'So the product is $\equiv (-1)(-2)(-3) = -6$.',
         r'A remainder must be from $0$ to $99$, and $-6 + 100 = 94$.'], '$94$'),
    'Linear equations in integers': S(
        r'How many ordered pairs of positive integers $(x, y)$ satisfy $7x + 4y = 100$?',
        [r'Since $4y$ and $100$ are multiples of $4$, so is $7x$, and so $x$ is a multiple of $4$.',
         r'Try $x = 4$, $8$, $12$: they give $4y = 72$, $44$, $16$, so $y = 18$, $11$, $4$.',
         r'At $x = 16$, $7x = 112$ is already more than $100$.',
         r'So there are $3$ pairs.'], '$3$'),
    'Conditions on a GCD and an LCM': S(
        r'How many ordered pairs of positive integers $(a, b)$ have $\gcd(a, b) = 6$ and $\mathrm{lcm}(a, b) = 360$?',
        [r'Write $a = 6x$ and $b = 6y$ with $\gcd(x, y) = 1$. Then $\mathrm{lcm}(a, b) = 6xy$, so $xy = 60$.',
         r'Factor: $60 = 2^2 \cdot 3 \cdot 5$. Since $x$ and $y$ share no prime, each prime power goes wholly to $x$ or wholly to $y$.',
         r'There are $3$ prime powers, each with $2$ choices: $2^3 = 8$ ordered pairs.'], '$8$'),
    'Digit sums': S(
        r'What is the remainder when $1 + 12 + 123 + 1234 + \cdots + 123456789$ is divided by $9$?',
        [r'Each number leaves the same remainder as its digit sum when divided by $9$.',
         r'The digit sums of the nine numbers are $1, 3, 6, 10, 15, 21, 28, 36, 45$.',
         r'Their total is $165$, and $165 = 9 \cdot 18 + 3$.',
         r'The remainder is $3$.'], '$3$'),
    'Squares that differ by a given number': S(
        r'How many ordered pairs of positive integers $(a, b)$ satisfy $a^2 - b^2 = 96$?',
        [r'Factor: $(a - b)(a + b) = 96$, with $0 < a - b < a + b$.',
         r'The two factors add to $2a$, so they are both even or both odd. Their product is even, so both are even.',
         r'The even pairs are $2 \cdot 48$, $4 \cdot 24$, $6 \cdot 16$ and $8 \cdot 12$.',
         r'They give $(a, b) = (25, 23)$, $(14, 10)$, $(11, 5)$ and $(10, 2)$: $4$ pairs.'], '$4$'),
    # -- Level 5 ---------------------------------------------------------------
    'Chinese remainder theorem': S(
        r'What is the smallest positive integer that leaves remainder $2$ when divided by $5$, remainder $3$ when divided by $7$, and remainder $4$ when divided by $9$?',
        [r'Start with the largest modulus. The numbers with remainder $4$ mod $9$ are $4, 13, 22, 31, \ldots$',
         r'Their remainders mod $7$ are $4, 6, 1, 3$, so $31$ is the first that fits both. The numbers fitting both are $31 + 63k$.',
         r'Their remainders mod $5$: $31 \to 1$, $94 \to 4$, $157 \to 2$.',
         r'The answer is $157$.'], '$157$'),
    'Sum and product of the divisors': S(
        r'The positive divisors of $72$ add up to $S$, and their product is $72^k$. What is $S + k$?',
        [r'Factor: $72 = 2^3 \cdot 3^2$. The sum of the divisors is $(1 + 2 + 4 + 8)(1 + 3 + 9) = 15 \cdot 13 = 195$.',
         r'$72$ has $4 \cdot 3 = 12$ divisors. Pair each $d$ with $\frac{72}{d}$: each pair multiplies to $72$, and there are $6$ pairs.',
         r'So the product is $72^6$ and $k = 6$.',
         r'Then $S + k = 195 + 6 = 201$.'], '$201$'),
    'Prime powers in a factorial': S(
        r'What is the largest integer $k$ for which $12^k$ divides $40!$?',
        [r'Since $12^k = 2^{2k} 3^k$, count the $2$s and the $3$s in $40!$.',
         r'The $2$s: $20 + 10 + 5 + 2 + 1 = 38$, so $2k \le 38$ and $k \le 19$.',
         r'The $3$s: $13 + 4 + 1 = 18$, so $k \le 18$.',
         r'The $3$s run out first, and $k = 18$.'], '$18$'),
    'The Euclidean algorithm on expressions': S(
        r'As $n$ runs over the positive integers, what is the largest possible value of $\gcd(n^2 + 3, n + 2)$?',
        [r'Subtract a multiple of $n + 2$ from $n^2 + 3$: $n^2 + 3 - (n - 2)(n + 2) = 7$.',
         r'So $\gcd(n^2 + 3, n + 2) = \gcd(7, n + 2)$, which is $1$ or $7$.',
         r'It is $7$ when $n + 2$ is a multiple of $7$, for example $n = 5$: $\gcd(28, 7) = 7$.'], '$7$'),
    'Trapping a square between two others': S(
        r'For which positive integer $n$ is $n^2 + 5n + 16$ a perfect square?',
        [r'For every positive $n$, $n^2 + 5n + 16 > n^2 + 4n + 4 = (n + 2)^2$.',
         r'Also $n^2 + 5n + 16 < (n + 3)^2 = n^2 + 6n + 9$ exactly when $n > 7$. Then the number lies strictly between two neighboring squares.',
         r'So $n \le 7$, and the square must be $(n + 3)^2$ or smaller. Trying $n = 1$ to $7$ gives $22, 30, 40, 52, 66, 82, 100$.',
         r'Only $n = 7$ gives a square: $100 = 10^2$.'], '$7$'),
    # -- Level 6 ---------------------------------------------------------------
    'Counting multiples with overlaps': S(
        r'How many integers from $1$ to $2026$ are divisible by $6$ or by $15$, but not by $10$?',
        [r'There are $\lfloor 2026/6 \rfloor = 337$ multiples of $6$ and $\lfloor 2026/15 \rfloor = 135$ multiples of $15$.',
         r'Both is a multiple of $\mathrm{lcm}(6, 15) = 30$: there are $67$. So $337 + 135 - 67 = 405$ are divisible by $6$ or $15$.',
         r'One of these is also divisible by $10$ exactly when it is a multiple of $\mathrm{lcm}(6, 10) = 30$ or of $\mathrm{lcm}(15, 10) = 30$, so these are the $67$ multiples of $30$.',
         r'That leaves $405 - 67 = 338$.'], '$338$'),
    'The last three digits of a power': S(
        r'What are the last three digits of $7^{2026}$? Give them as a number from $0$ to $999$.',
        [r'Start with a small power: $7^4 = 2401$, which ends in $401$.',
         r'Then $7^{20} \equiv 401^5 = (1 + 400)^5 \pmod{1000}$. Every term of the expansion with $400^2$ or more ends in $000$, so it is $\equiv 1 + 5 \cdot 400 = 2001 \equiv 1$.',
         r'Since $2026 = 20 \cdot 101 + 6$, we get $7^{2026} \equiv 7^6 \pmod{1000}$.',
         r'And $7^6 = 117649$, so the last three digits are $649$.'], '$649$'),
    'Equations in the digits': S(
        r'How many three-digit numbers are equal to $19$ times the sum of their digits?',
        [r'Write the number as $100a + 10b + c$. The condition is $100a + 10b + c = 19(a + b + c)$, which simplifies to $81a = 9b + 18c$, or $9a = b + 2c$.',
         r'The right side is at most $9 + 18 = 27$, so $a$ is $1$, $2$ or $3$.',
         r'For $a = 1$, $b + 2c = 9$ has $5$ solutions ($c = 0$ to $4$). For $a = 2$, $b + 2c = 18$ has $5$ ($c = 5$ to $9$). For $a = 3$, $b + 2c = 27$ needs $c = 9$ and $b = 9$: $1$ solution.',
         r'In all $5 + 5 + 1 = 11$ numbers, such as $114$ and $399$.'], '$11$'),
    'Divisors of a square': S(
        r'How many ordered pairs of positive integers $(x, y)$ satisfy $\frac{1}{x} + \frac{1}{y} = \frac{1}{12}$?',
        [r'Clear the fractions: $12y + 12x = xy$, so $xy - 12x - 12y + 144 = 144$, which is $(x - 12)(y - 12) = 144$.',
         r'Both $x$ and $y$ are more than $12$ (each fraction is smaller than $\frac{1}{12}$), so both factors are positive.',
         r'Each positive divisor of $144 = 2^4 \cdot 3^2$ gives one pair, and there are $5 \cdot 3 = 15$ of them.'], '$15$'),
    'The length of a repeating block': S(
        r'For how many positive integers $n$ does the decimal of $\frac{1}{n}$ repeat in a block of exactly $3$ digits from the start, with no shorter block?',
        [r'The decimal repeats in blocks of $3$ from the start exactly when $\frac{1}{n} = \frac{m}{999}$ for some whole $m$, that is when $n$ divides $999$.',
         r'Factor: $999 = 3^3 \cdot 37$, with divisors $1, 3, 9, 27, 37, 111, 333, 999$.',
         r'Those dividing $9$ repeat in a block of $1$ digit (and $\frac{1}{1}$ does not repeat at all): $1$, $3$ and $9$.',
         r'The other $5$ need a block of exactly $3$, for example $\frac{1}{27} = 0.\overline{037}$.'], '$5$'),
    # -- Level 7 ---------------------------------------------------------------
    "Fermat's little theorem and Euler's theorem": S(
        r'What is the remainder when $3^{2026}$ is divided by $50$?',
        [r'$3$ has no factor in common with $50$, and $\varphi(50) = 50 \cdot \frac{1}{2} \cdot \frac{4}{5} = 20$. So $3^{20} \equiv 1 \pmod{50}$.',
         r'Reduce the exponent: $2026 = 20 \cdot 101 + 6$, so $3^{2026} \equiv 3^6 \pmod{50}$.',
         r'And $3^6 = 729 = 14 \cdot 50 + 29$.',
         r'The remainder is $29$.'], '$29$'),
    'Counting numbers with no common factor': S(
        r'How many of the fractions $\frac{1}{360}, \frac{2}{360}, \ldots, \frac{359}{360}$ are already in lowest terms?',
        [r'$\frac{a}{360}$ is in lowest terms exactly when $a$ has no factor in common with $360$.',
         r'Factor: $360 = 2^3 \cdot 3^2 \cdot 5$.',
         r'The count is $360 \cdot \left(1 - \frac{1}{2}\right)\left(1 - \frac{1}{3}\right)\left(1 - \frac{1}{5}\right) = 360 \cdot \frac{1}{2} \cdot \frac{2}{3} \cdot \frac{4}{5} = 96$.'], '$96$'),
    'Bounding the unknowns': S(
        r'How many triples of positive integers $a \le b \le c$ satisfy $abc = 2(a + b + c)$?',
        [r'Since $c$ is the largest, $abc = 2(a + b + c) \le 6c$, so $ab \le 6$.',
         r'For each pair, solve for $c$: $(ab - 2)c = 2(a + b)$.',
         r'$(1, 1)$ and $(1, 2)$ make the left side $0$ or negative. $(1, 3)$ gives $c = 8$. $(1, 4)$ gives $2c = 10$, $c = 5$. $(1, 5)$ gives $c = 4$, less than $b$. $(1, 6)$ gives $4c = 14$, not whole.',
         r'$(2, 2)$ gives $2c = 8$, $c = 4$. $(2, 3)$ gives $4c = 10$, not whole.',
         r'So there are $3$ triples: $(1, 3, 8)$, $(1, 4, 5)$ and $(2, 2, 4)$.'], '$3$'),
    'Reading one base as another': S(
        r'The positive integers whose base-$3$ digits are all $0$ or $1$ are listed in order: $1, 3, 4, 9, 10, 12, 13, \ldots$ What is the $50$th number in the list?',
        [r'Written in base $3$, the list is $1, 10, 11, 100, 101, 110, 111, \ldots$, the same strings as the binary numbers $1, 2, 3, \ldots$ in order.',
         r'So the $50$th number has the base-$3$ digits of $50$ in binary: $50 = 110010_2$.',
         r'Read in base $3$: $3^5 + 3^4 + 3 = 243 + 81 + 3 = 327$.'], '$327$'),
    'Divisors of a factorial': S(
        r'How many positive divisors of $10!$ are perfect squares?',
        [r'Count each prime: $10! = 2^8 \cdot 3^4 \cdot 5^2 \cdot 7$.',
         r'A square divisor has an even exponent of each prime, no larger than the one in $10!$.',
         r'The exponent of $2$ can be $0, 2, 4, 6, 8$ ($5$ choices), of $3$ can be $0, 2, 4$ ($3$), of $5$ can be $0, 2$ ($2$), and of $7$ only $0$ ($1$).',
         r'That makes $5 \cdot 3 \cdot 2 \cdot 1 = 30$.'], '$30$'),
    # -- Level 8 ---------------------------------------------------------------
    'The order of a number': S(
        r'What is the least positive integer $k$ for which $3^k - 1$ is divisible by $1000$?',
        [r'Since $1000 = 8 \cdot 125$, $k$ must be a multiple of the order of $3$ modulo $8$ and of its order modulo $125$.',
         r'Modulo $8$, $3^2 = 9 \equiv 1$, so the order is $2$.',
         r'Modulo $125$ the order divides $\varphi(125) = 100$. Work up: $3^5 = 243 \equiv -7$, $3^{10} \equiv 49$, $3^{20} \equiv 49^2 = 2401 \equiv 26$, and $3^{50} = 3^{40} \cdot 3^{10} \equiv 26^2 \cdot 49 \equiv 51 \cdot 49 = 2499 \equiv -1$.',
         r'Neither $3^{20}$ nor $3^{50}$ is $1$, so the order does not divide $20$ or $50$. Every other proper divisor of $100$ divides one of those, so the order modulo $125$ is $100$.',
         r'The least $k$ is $\mathrm{lcm}(2, 100) = 100$.'], '$100$'),
    'Lifting the exponent': S(
        r'What is the largest integer $k$ for which $3^k$ divides $5^{54} - 2^{54}$?',
        [r'The prime $3$ divides $5 - 2 = 3$, but not $5$ or $2$, so lifting the exponent applies.',
         r'The exponent of $3$ in $5^{54} - 2^{54}$ is its exponent in $5 - 2$ plus its exponent in $54$.',
         r'$5 - 2 = 3$ has one $3$, and $54 = 2 \cdot 3^3$ has three.',
         r'So $k = 1 + 3 = 4$.'], '$4$'),
    'Solving a congruence one prime power at a time': S(
        r'How many integers $x$ with $0 \le x < 1000$ have a square that ends in the digits $321$?',
        [r'We need $x^2 \equiv 321 \pmod{1000}$, so solve modulo $8$ and modulo $125$ and multiply the counts.',
         r'Modulo $8$, $321 \equiv 1$, and every odd number squares to $1$: $4$ solutions.',
         r'Modulo $5$, $x^2 \equiv 1$ gives $x \equiv \pm 1$. Lift $x = 1 + 5t$ to modulo $25$: $1 + 10t \equiv 321 \equiv 21$, so $t \equiv 2$ and $x \equiv 11$. Lift $x = 11 + 25s$ to modulo $125$: $121 + 550s \equiv 71$, so $50s \equiv 75$ and $s \equiv 4$, giving $x \equiv 111$. The other root is $-111 \equiv 14$.',
         r'So there are $2$ solutions modulo $125$, and $4 \cdot 2 = 8$ in all. For example, $111^2 = 12321$.'], '$8$'),
    'Sums of two squares': S(
        r'In how many ways can $1105$ be written as $a^2 + b^2$ with integers $a > b > 0$?',
        [r'Factor: $1105 = 5 \cdot 13 \cdot 17$. Each prime is $1$ more than a multiple of $4$: $5 = 2^2 + 1^2$, $13 = 3^2 + 2^2$, $17 = 4^2 + 1^2$.',
         r'Combine two at a time with $(a^2 + b^2)(c^2 + d^2) = (ac - bd)^2 + (ad + bc)^2$, and with the sign of $b$ switched: $5 \cdot 13 = 65 = 1^2 + 8^2 = 7^2 + 4^2$.',
         r'Combine each with $17 = 4^2 + 1^2$ in both ways: $1105 = 4^2 + 33^2 = 12^2 + 31^2 = 9^2 + 32^2 = 23^2 + 24^2$.',
         r'Each of the $2 \cdot 2 = 4$ sign choices gives a different way, so there are $4$.'], '$4$'),
    'Divisor conditions, prime by prime': S(
        r'How many positive integers $n < 1000$ have the property that $n^2$ has exactly $3$ times as many positive divisors as $n$?',
        [r'If $n = p_1^{a_1} \cdots p_r^{a_r}$, then $n$ has $\prod (a_i + 1)$ divisors and $n^2$ has $\prod (2a_i + 1)$. So the condition is $\prod \frac{2a_i + 1}{a_i + 1} = 3$.',
         r'Each factor is at least $\frac{3}{2}$ and less than $2$. One factor alone is less than $3$, and three or more make at least $\frac{27}{8} > 3$, so $n$ has exactly two primes.',
         r'Solve $(2a + 1)(2b + 1) = 3(a + 1)(b + 1)$ with $a \le b$: $a = 1$ fails, $a = 2$ gives $5(2b + 1) = 9(b + 1)$, so $b = 4$, and larger $a$ give no whole $b \ge a$. So $n = p^4 q^2$.',
         r'Below $1000$: $2^4 q^2$ with $q = 3, 5, 7$, and $3^4 \cdot 2^2 = 324$. That is $4$ numbers.'], '$4$'),
}


COUNTING = {
    # -- Level 1 ---------------------------------------------------------------
    'How many numbers are in a list': S(
        r'How many multiples of $7$ are there between $100$ and $500$?',
        [r'The first multiple of $7$ above $100$ is $105 = 7 \cdot 15$, and the last below $500$ is $497 = 7 \cdot 71$.',
         r'Divide every term by $7$: the list $105, 112, \ldots, 497$ becomes $15, 16, \ldots, 71$.',
         r'That list has $71 - 15 + 1 = 57$ numbers.'], '$57$'),
    'The multiplication principle': S(
        r'How many odd three-digit numbers have three different digits?',
        [r'The units digit has the most rules, so choose it first: it is odd, $5$ choices.',
         r'The hundreds digit cannot be $0$ or the units digit: $8$ choices.',
         r'The tens digit can be anything except the two digits used: $8$ choices.',
         r'In all $5 \cdot 8 \cdot 8 = 320$.'], '$320$'),
    'Putting objects in order': S(
        r'A club of $8$ people chooses a president, a vice president and a treasurer, three different people. In how many ways can it do this?',
        [r'The order matters: Ann as president and Bo as treasurer is not the same as the other way around.',
         r'There are $8$ choices for president, then $7$ for vice president, then $6$ for treasurer.',
         r'So there are $8 \cdot 7 \cdot 6 = 336$ ways.'], '$336$'),
    'Probability as a fraction': S(
        r'Two fair dice are rolled. What is the probability that the sum is a prime number?',
        [r'The $36$ ordered results are equally likely. The prime sums possible are $2, 3, 5, 7$ and $11$.',
         r'Count them in the $6$ by $6$ table: sum $2$ once, $3$ twice, $5$ four times, $7$ six times and $11$ twice.',
         r'That is $1 + 2 + 4 + 6 + 2 = 15$ results, so the probability is $\frac{15}{36} = \frac{5}{12}$.'], r'$\frac{5}{12}$'),
    'Organized lists': S(
        r'In how many ways can you make $25$ cents with pennies, nickels and dimes?',
        [r'List by the number of dimes, from the most to the fewest, so nothing is missed.',
         r'Two dimes leave $5$ cents: $0$ or $1$ nickel, $2$ ways.',
         r'One dime leaves $15$ cents: $0$ to $3$ nickels, $4$ ways.',
         r'No dimes leave $25$ cents: $0$ to $5$ nickels, $6$ ways. The pennies make up the rest each time.',
         r'In all $2 + 4 + 6 = 12$ ways.'], '$12$'),
    # -- Level 2 ---------------------------------------------------------------
    'Choosing a group': S(
        r'A committee of $4$ is chosen from $6$ girls and $5$ boys. How many committees have exactly $2$ girls and $2$ boys?',
        [r'Swapping two members of a committee gives the same committee, so order does not matter.',
         r'Choose the girls in $\binom{6}{2} = 15$ ways and the boys in $\binom{5}{2} = 10$ ways.',
         r'Each choice of girls goes with each choice of boys: $15 \cdot 10 = 150$.'], '$150$'),
    'Counting the opposite': S(
        r'How many four-digit numbers have at least one digit equal to $7$?',
        [r'There are $9000$ four-digit numbers, from $1000$ to $9999$.',
         r'Count the opposite, numbers with no $7$: the first digit has $8$ choices (not $0$ or $7$) and each other digit has $9$.',
         r'That is $8 \cdot 9 \cdot 9 \cdot 9 = 5832$ numbers with no $7$.',
         r'So $9000 - 5832 = 3168$ have at least one.'], '$3168$'),
    'Several draws in a row': S(
        r'A bag holds $4$ red and $3$ blue marbles. Two are drawn without putting the first back. What is the probability that they are the same color?',
        [r'Both red: $\frac{4}{7} \cdot \frac{3}{6} = \frac{12}{42}$. After one red is gone, $3$ of the $6$ left are red.',
         r'Both blue: $\frac{3}{7} \cdot \frac{2}{6} = \frac{6}{42}$.',
         r'The two cases cannot both happen, so add: $\frac{18}{42} = \frac{3}{7}$.'], r'$\frac{3}{7}$'),
    'The pigeonhole principle': S(
        r'A drawer holds $10$ red, $8$ blue and $6$ green socks. In the dark, how many socks must you take to be sure of having $4$ of the same color?',
        [r'The boxes are the $3$ colors, and the socks go into them.',
         r'The unluckiest case is $3$ socks of each color: $9$ socks with no $4$ alike. Each color has at least $3$, so this can happen.',
         r'The next sock makes $4$ of some color, so $10$ socks are enough.'], '$10$'),
    'Words with repeated letters': S(
        r'How many different orders are there of the letters of BANANA?',
        [r'If the six letters were all different, there would be $6! = 720$ orders.',
         r'The three A can be swapped among themselves in $3! = 6$ ways and the two N in $2! = 2$ ways without changing the word.',
         r'So there are $\frac{720}{6 \cdot 2} = 60$ different orders.'], '$60$'),
    # -- Level 3 ---------------------------------------------------------------
    'Objects kept together or apart': S(
        r'In how many ways can $4$ boys and $3$ girls stand in a row if no two girls stand next to each other?',
        [r'Line up the boys first: $4! = 24$ ways.',
         r'The boys leave $5$ gaps: before, between and after them. Each girl goes into a different gap.',
         r'Put the $3$ girls into $3$ of the $5$ gaps, in order: $5 \cdot 4 \cdot 3 = 60$ ways.',
         r'In all $24 \cdot 60 = 1440$.'], '$1440$'),
    'Cases that do not overlap': S(
        r'How many even three-digit numbers have three different digits?',
        [r'The units digit has the most rules, so split on it. If it is $0$, there are $9$ choices for the hundreds digit and $8$ for the tens: $72$.',
         r'If it is $2$, $4$, $6$ or $8$, the hundreds digit cannot be $0$ or the units digit, $8$ choices, and the tens digit has $8$: $4 \cdot 64 = 256$.',
         r'Each number falls in exactly one case, so the total is $72 + 256 = 328$.'], '$328$'),
    'Probability with combinations': S(
        r'A committee of $3$ is chosen at random from $5$ women and $4$ men. What is the probability that it has exactly $2$ women?',
        [r'Count groups on both top and bottom. All committees: $\binom{9}{3} = 84$.',
         r'Committees with $2$ women and $1$ man: $\binom{5}{2} \cdot \binom{4}{1} = 10 \cdot 4 = 40$.',
         r'The probability is $\frac{40}{84} = \frac{10}{21}$.'], r'$\frac{10}{21}$'),
    'Probability as length or area': S(
        r'Two numbers $x$ and $y$ are chosen at random from $0$ to $3$. What is the probability that $x + y \le 2$?',
        [r'Draw the pair as a point in a $3$ by $3$ square, of area $9$.',
         r'The points with $x + y \le 2$ form the triangle with corners $(0, 0)$, $(2, 0)$ and $(0, 2)$, of area $\frac{1}{2} \cdot 2 \cdot 2 = 2$.',
         r'The probability is $\frac{2}{9}$.'], r'$\frac{2}{9}$'),
    'Patterns from small cases': S(
        r'You climb a staircase of $8$ steps, taking $1$ or $2$ steps at a time. In how many ways can you reach the top?',
        [r'Work out small cases. $1$ step: $1$ way. $2$ steps: $2$ ways ($1 + 1$ or $2$). $3$ steps: $3$ ways.',
         r'The rule: your last move was $1$ step or $2$ steps, so the ways to reach step $n$ are the ways to reach step $n - 1$ plus the ways to reach step $n - 2$.',
         r'Keep going: $1, 2, 3, 5, 8, 13, 21, 34$.',
         r'There are $34$ ways to climb $8$ steps.'], '$34$'),
    # -- Level 4 ---------------------------------------------------------------
    'Stars and bars': S(
        r'In how many ways can $12$ identical candies be shared among $4$ children if each child gets at least $2$?',
        [r'Hand out the minimums first: $2$ candies to each child uses $8$, leaving $4$.',
         r'Now share $4$ candies among $4$ children with no limit: $4$ stars and $3$ bars.',
         r'That is $\binom{7}{3} = 35$ ways.'], '$35$'),
    'Paths on a grid': S(
        r'A path goes from $(0, 0)$ to $(5, 4)$ in steps of one unit right or up. How many such paths avoid the point $(2, 2)$?',
        [r'Every path has $9$ steps, $5$ of them right: $\binom{9}{5} = 126$ paths.',
         r'Paths through $(2, 2)$: $\binom{4}{2} = 6$ ways to get there, and $\binom{5}{3} = 10$ ways on from there to $(5, 4)$, so $60$.',
         r'The paths that avoid it number $126 - 60 = 66$.'], '$66$'),
    'Overlapping groups': S(
        r'In a class of $50$, $22$ study French, $18$ Spanish and $15$ Latin. $8$ study French and Spanish, $6$ French and Latin, $5$ Spanish and Latin, and $3$ all three. How many study none of them?',
        [r'Add the three groups: $22 + 18 + 15 = 55$. Students in two languages were counted twice, so subtract the overlaps: $55 - 8 - 6 - 5 = 36$.',
         r'The $3$ who study all three were added $3$ times and then subtracted $3$ times, so add them back: $36 + 3 = 39$ study at least one.',
         r'So $50 - 39 = 11$ study none.'], '$11$'),
    'Handshakes and tournaments': S(
        r'Eight teams each play each other once, and no game is a tie. Seven of the teams won $3$, $4$, $4$, $5$, $2$, $3$ and $4$ games. How many games did the eighth team win?',
        [r'There are $\binom{8}{2} = 28$ games, and each one has exactly one winner, so the teams won $28$ games in all.',
         r'The seven teams won $3 + 4 + 4 + 5 + 2 + 3 + 4 = 25$.',
         r'The eighth team won $28 - 25 = 3$.'], '$3$'),
    'Probability when you know something': S(
        r'Two fair dice are rolled and their sum is $8$. What is the probability that one of them shows a $3$?',
        [r'Keep only the results with sum $8$: $(2, 6)$, $(3, 5)$, $(4, 4)$, $(5, 3)$ and $(6, 2)$, which are equally likely.',
         r'Two of them have a $3$: $(3, 5)$ and $(5, 3)$.',
         r'The probability is $\frac{2}{5}$.'], r'$\frac{2}{5}$'),
    # -- Level 5 ---------------------------------------------------------------
    'Expected value': S(
        r'Three different tickets are drawn at random from tickets numbered $1$ to $10$. What is the expected sum of the three numbers?',
        [r'The sum is the first ticket plus the second plus the third.',
         r'Each draw on its own is equally likely to be any of the $10$ tickets, so each has expected value $\frac{1 + 10}{2} = \frac{11}{2}$.',
         r'The expected value of a sum is the sum of the expected values, even though the draws affect each other: $3 \cdot \frac{11}{2} = \frac{33}{2}$.'], r'$\frac{33}{2}$'),
    'Counting strings by how they end': S(
        r'How many strings of $8$ letters, each A or B, have no three B in a row?',
        [r'Let $t_n$ count the good strings of length $n$. Once $n \ge 4$, a good string ends in A, in AB or in ABB, since BBB is not allowed.',
         r'Take off that ending and what is left is any good string of length $n - 1$, $n - 2$ or $n - 3$. So $t_n = t_{n-1} + t_{n-2} + t_{n-3}$.',
         r'Small cases: $t_1 = 2$, $t_2 = 4$, $t_3 = 7$ (all $8$ but BBB).',
         r'Then $t_4 = 13$, $t_5 = 24$, $t_6 = 44$, $t_7 = 81$ and $t_8 = 149$.'], '$149$'),
    'Arrangements around a circle': S(
        r'Six people sit at a round table. Seatings that differ only by a rotation count as the same. In how many seatings do Ann and Bo sit next to each other?',
        [r'Glue Ann and Bo into one block. Now $5$ units sit around the table.',
         r'Seat one unit first to take out the rotations: the other $4$ go in $4! = 24$ orders.',
         r"Inside the block, Ann can be on Bo's left or right: $2$ ways.",
         r'In all $24 \cdot 2 = 48$.'], '$48$'),
    'Symmetry in a probability': S(
        r'Ann and Bo each flip $5$ fair coins. What is the probability that Ann gets more heads than Bo?',
        [r'Ann more and Bo more are mirror images, so they are equally likely. Find the tie first.',
         r'Both get $k$ heads with probability $\frac{\binom{5}{k}^2}{1024}$. The tie has $\frac{1 + 25 + 100 + 100 + 25 + 1}{1024} = \frac{252}{1024} = \frac{63}{256}$.',
         r'What is left, $1 - \frac{63}{256} = \frac{193}{256}$, is shared equally.',
         r'So Ann gets more with probability $\frac{193}{512}$.'], r'$\frac{193}{512}$'),
    "Pascal's triangle": S(
        r'What is $\binom{4}{4} + \binom{5}{4} + \binom{6}{4} + \cdots + \binom{10}{4}$?',
        [r'Replace $\binom{4}{4}$ by $\binom{5}{5}$, which is also $1$.',
         r'Then $\binom{5}{5} + \binom{5}{4} = \binom{6}{5}$, and $\binom{6}{5} + \binom{6}{4} = \binom{7}{5}$, and so on down the list.',
         r'Each step joins the next term, and the last gives $\binom{10}{5} + \binom{10}{4} = \binom{11}{5}$.',
         r'So the sum is $\binom{11}{5} = 462$.'], '$462$'),
    'Choosing the right boxes': S(
        r'What is the smallest $n$ such that any $n$ different numbers chosen from $1$ to $20$ must include two that add to $21$?',
        [r'Use pairs as the boxes: $\{1, 20\}, \{2, 19\}, \ldots, \{10, 11\}$. That is $10$ boxes, and each number is in exactly one.',
         r'With $11$ numbers, two land in the same box, and those two add to $21$.',
         r'With $10$ it can fail: $1, 2, \ldots, 10$ has no two adding to $21$. So the answer is $11$.'], '$11$'),
    # -- Level 6 ---------------------------------------------------------------
    'Arrangements with several rules': S(
        r'Five students put their name tags in a box, and each draws one at random. In how many ways does exactly one student get their own tag?',
        [r'Choose the student who gets their own tag: $5$ ways.',
         r"The other $4$ must all get someone else's tag. The number of ways for $4$ objects with none in its own place is $9$.",
         r'So there are $5 \cdot 9 = 45$ ways.'], '$45$'),
    'One-to-one matches': S(
        r'In how many ways can you choose $4$ numbers from $1$ to $15$ with no two of them in a row?',
        [r'Write the chosen numbers in order as $a < b < c < d$, with gaps of at least $2$.',
         r'Match them with $a$, $b - 1$, $c - 2$, $d - 3$. These are $4$ different numbers from $1$ to $12$, with no other rule.',
         r'Every choice from $1$ to $12$ comes from exactly one good choice, so the count is $\binom{12}{4} = 495$.'], '$495$'),
    'Adding up yes-or-no events': S(
        r'A fair coin is flipped $20$ times. On average, how many times do two heads in a row appear? (HHH counts as two times.)',
        [r'There are $19$ places for a pair: flips $1$ and $2$, flips $2$ and $3$, and so on.',
         r'Each place shows two heads with probability $\frac{1}{4}$.',
         r'The expected count is the sum of these probabilities, even though the pairs overlap: $19 \cdot \frac{1}{4} = \frac{19}{4}$.'], r'$\frac{19}{4}$'),
    'States of a random process': S(
        r'A bug starts at $1$ on a number line. Each second it moves $1$ to the right with probability $\frac{2}{3}$ or $1$ to the left with probability $\frac{1}{3}$. It stops when it reaches $0$ or $4$. What is the probability that it stops at $4$?',
        [r'Let $p_1$, $p_2$, $p_3$ be the probabilities of stopping at $4$ from $1$, $2$ and $3$. From $0$ it is $0$, and from $4$ it is $1$.',
         r'One equation for each state: $p_1 = \frac{2}{3} p_2$, $p_2 = \frac{2}{3} p_3 + \frac{1}{3} p_1$ and $p_3 = \frac{2}{3} + \frac{1}{3} p_2$.',
         r'Put the first and third into the second: $p_2 = \frac{4}{9} + \frac{2}{9} p_2 + \frac{2}{9} p_2$, so $\frac{5}{9} p_2 = \frac{4}{9}$ and $p_2 = \frac{4}{5}$.',
         r'Then $p_1 = \frac{2}{3} \cdot \frac{4}{5} = \frac{8}{15}$.'], r'$\frac{8}{15}$'),
    'Working back from the result': S(
        r'A box holds three coins: two fair ones and one with heads on both sides. A coin is picked at random and flipped twice, and it lands heads both times. What is the probability that it is the two-headed coin?',
        [r'List the ways two heads can happen. The two-headed coin: $\frac{1}{3} \cdot 1 = \frac{1}{3}$.',
         r'A fair coin: $\frac{2}{3} \cdot \frac{1}{4} = \frac{1}{6}$.',
         r'Divide the one you want by the total: $\frac{1/3}{1/3 + 1/6} = \frac{1/3}{1/2} = \frac{2}{3}$.'], r'$\frac{2}{3}$'),
    'Regions cut out by inequalities': S(
        r'Ann and Bo each arrive at a random time between $1{:}00$ and $1{:}10$. Each waits $3$ minutes for the other and then leaves. What is the probability that they meet?',
        [r'Let $x$ and $y$ be their arrival times in minutes after $1{:}00$: a point in a $10$ by $10$ square.',
         r'They meet when $|x - y| \le 3$, a band along the diagonal.',
         r'Outside it are two corner triangles with legs $7$, of area $\frac{49}{2}$ each, so $49$ together.',
         r'The probability is $\frac{100 - 49}{100} = \frac{51}{100}$.'], r'$\frac{51}{100}$'),
    # -- Level 7 ---------------------------------------------------------------
    'Counting one thing in two ways': S(
        r'What is $\sum_{k=0}^{5} \binom{5}{k}\binom{7}{k}$?',
        [r'Rewrite $\binom{7}{k}$ as $\binom{7}{7 - k}$.',
         r'Then $\binom{5}{k}\binom{7}{7 - k}$ counts the groups of $7$ people from $5$ women and $7$ men with exactly $k$ women.',
         r'Adding over every $k$ counts all groups of $7$ from the $12$ people: $\binom{12}{7} = 792$.'], '$792$'),
    'Recursions for a probability': S(
        r'A token starts at corner $A$ of a triangle $ABC$. Each move it goes to one of the other two corners, each with probability $\frac{1}{2}$. What is the probability that it is at $A$ after $6$ moves?',
        [r'Let $p_n$ be the probability of being at $A$ after $n$ moves, with $p_0 = 1$. To be at $A$, the token must be elsewhere and then pick $A$: $p_n = \frac{1}{2}(1 - p_{n-1})$.',
         r'The value that never changes is $\frac{1}{3}$. Subtract it: $p_n - \frac{1}{3} = -\frac{1}{2}\left(p_{n-1} - \frac{1}{3}\right)$.',
         r'So $p_n - \frac{1}{3} = \left(-\frac{1}{2}\right)^n \cdot \frac{2}{3}$, and $p_6 = \frac{1}{3} + \frac{1}{64} \cdot \frac{2}{3} = \frac{1}{3} + \frac{1}{96} = \frac{11}{32}$.'], r'$\frac{11}{32}$'),
    'Inclusion-exclusion with many groups': S(
        r'In how many ways can $5$ different balls be put into $3$ different boxes so that no box is empty?',
        [r'Without the rule there are $3^5 = 243$ ways.',
         r'Subtract the ways with a given box empty: $3$ choices of box, $2^5 = 32$ ways each, so $96$.',
         r'Ways with two given boxes empty were subtracted twice: add back $3 \cdot 1^5 = 3$.',
         r'So $243 - 96 + 3 = 150$.'], '$150$'),
    'Grid paths with rules': S(
        r'A path from $(0, 0)$ to $(6, 6)$ takes unit steps right or up. How many such paths change direction exactly $4$ times?',
        [r'With $4$ turns the path has $5$ straight runs. If it starts going right, the runs go right, up, right, up, right.',
         r'The $3$ right runs are positive and add to $6$: $\binom{5}{2} = 10$ ways. The $2$ up runs add to $6$: $\binom{5}{1} = 5$ ways. So $50$ paths.',
         r'Starting up is the mirror case, with $50$ more.',
         r'In all $100$.'], '$100$'),
    'Coloring a network': S(
        r'Each corner of a hexagon is painted red, white or blue, with no two neighboring corners the same color. How many colorings are there?',
        [r'Color the corners in order as if they were a path: the first has $3$ colors and each next one $2$, so $3 \cdot 2^5 = 96$. The ones that fail give corners $6$ and $1$ the same color.',
         r'In a failing coloring, merge corner $6$ into corner $1$: what is left is a good coloring of a ring of $5$. So a ring of $n$ has (a path of $n$) minus (a ring of $n - 1$) colorings.',
         r'A ring of $3$ needs three different colors: $6$ ways. Then a ring of $4$ has $24 - 6 = 18$, a ring of $5$ has $48 - 18 = 30$, and the hexagon has $96 - 30 = 66$.',
         r'This matches the formula $(k - 1)^n + (-1)^n(k - 1) = 2^6 + 2 = 66$.'], '$66$'),
    # -- Level 8 ---------------------------------------------------------------
    "Burnside's lemma": S(
        r'A necklace has $6$ beads in a ring, each red or blue. Necklaces that differ only by a rotation count as the same. How many different necklaces are there?',
        [r'Average, over the $6$ rotations, the number of colorings each one leaves unchanged.',
         r'A turn by $k$ beads splits the ring into $\gcd(k, 6)$ cycles, and each cycle has one color: $2^{\gcd(k, 6)}$ colorings.',
         r'For $k = 0$ to $5$ that is $64, 2, 4, 8, 4, 2$, which adds to $84$.',
         r'So there are $\frac{84}{6} = 14$ necklaces.'], '$14$'),
    'Generating functions': S(
        r'How many subsets of $\{1, 2, \ldots, 12\}$, counting the empty set, have a sum that is a multiple of $3$?',
        [r'The product $(1 + x)(1 + x^2)\cdots(1 + x^{12})$ has one term $x^{\text{sum}}$ for each subset. We need the coefficients of the powers that are multiples of $3$.',
         r'Let $\omega$ be a cube root of $1$ other than $1$. The answer is $\frac{1}{3}\left(f(1) + f(\omega) + f(\omega^2)\right)$, and $f(1) = 2^{12} = 4096$.',
         r'In $f(\omega)$, the four $k$ that are multiples of $3$ give $(1 + 1)$ each, and the others pair up as $(1 + \omega)(1 + \omega^2) = 2 + \omega + \omega^2 = 1$. So $f(\omega) = 2^4 = 16$, and $f(\omega^2) = 16$ too.',
         r'The count is $\frac{4096 + 16 + 16}{3} = 1376$.'], '$1376$'),
    'Paths that stay on one side': S(
        r'How many strings of six X and six Y have, reading from the left, never more Y than X so far?',
        [r'Read X as a step right and Y as a step up. The strings are the paths across a $6$ by $6$ grid that never go above the diagonal.',
         r'All paths: $\binom{12}{6} = 924$.',
         r'A bad path touches the line one above the diagonal. Flip the part after its first touch: it becomes a path to $(5, 7)$, and every such path comes from exactly one bad path. There are $\binom{12}{5} = 792$.',
         r'So $924 - 792 = 132$, the Catalan number $\frac{1}{7}\binom{12}{6}$.'], '$132$'),
    'Several recursions at once': S(
        r'How many strings of $8$ digits, each $0$, $1$ or $2$, never have a $0$ right next to a $1$?',
        [r'Let $a_n$, $b_n$, $c_n$ count the good strings of length $n$ ending in $0$, $1$ and $2$.',
         r'A $0$ cannot follow a $1$, a $1$ cannot follow a $0$, and a $2$ can follow anything: $a_n = a_{n-1} + c_{n-1}$, $b_n = b_{n-1} + c_{n-1}$ and $c_n = a_{n-1} + b_{n-1} + c_{n-1}$.',
         r'Add the three: $t_n = a_n + b_n + c_n = 2t_{n-1} + c_{n-1}$. A $2$ can follow any good string, so $c_{n-1} = t_{n-2}$, and $t_n = 2t_{n-1} + t_{n-2}$ stands alone.',
         r'With $t_1 = 3$ and $t_2 = 7$: $17, 41, 99, 239, 577, 1393$.'], '$1393$'),
    'Expected length of a process': S(
        r'A fair die is rolled until every number from $1$ to $6$ has appeared. What is the expected number of rolls?',
        [r'Split the process into stages: stage $k$ starts when $k - 1$ numbers have appeared and ends when a new one does.',
         r'In stage $k$ each roll is new with probability $\frac{7 - k}{6}$, so the stage lasts $\frac{6}{7 - k}$ rolls on average.',
         r'Add the stages: $\frac{6}{6} + \frac{6}{5} + \frac{6}{4} + \frac{6}{3} + \frac{6}{2} + \frac{6}{1} = 6 \cdot \frac{49}{20} = \frac{147}{10}$.'], r'$\frac{147}{10}$'),
    'Choosing the sample space': S(
        r'Four points $A$, $B$, $C$, $D$ are chosen at random on a circle. What is the probability that the chords $AB$ and $CD$ cross?',
        [r'Only the order of the points around the circle matters, and every order is equally likely.',
         r'Start at $A$ and go around. The other three points come in one of $6$ orders.',
         r'The chords cross exactly when $B$ is the middle one of the three, so $C$ and $D$ are on opposite sides of $AB$: $2$ of the $6$ orders.',
         r'The probability is $\frac{1}{3}$.'], r'$\frac{1}{3}$'),
}


GEOMETRY = {
    # -- Level 1 ---------------------------------------------------------------
    'Angles on lines and in triangles': S(
        r'In triangle $ABC$, $\angle A = 48^\circ$ and $\angle B$ is twice $\angle C$. What is $\angle C$, in degrees?',
        [r'The three angles add to $180^\circ$, so $\angle B + \angle C = 180^\circ - 48^\circ = 132^\circ$.',
         r'With $\angle B = 2\angle C$, this is $3\angle C = 132^\circ$.',
         r'So $\angle C = 44^\circ$, and $\angle B = 88^\circ$.'], '$44$'),
    'Area and perimeter of basic shapes': S(
        r"A $12$ by $9$ rectangle has a right triangle cut off one corner. The triangle's legs lie along the two sides at that corner and have lengths $6$ and $4$. What is the area of what is left?",
        [r'Subtract from the bigger shape: the rectangle has area $12 \cdot 9 = 108$.',
         r'The triangle cut off has area $\frac{1}{2} \cdot 6 \cdot 4 = 12$.',
         r'What is left has area $108 - 12 = 96$.'], '$96$'),
    'The Pythagorean theorem': S(
        r'A $25$-foot ladder leans against a wall with its foot $7$ feet from the wall. The top slides $4$ feet down the wall. How many feet does the foot slide out?',
        [r'At first the top is $\sqrt{25^2 - 7^2} = \sqrt{576} = 24$ feet up: a $7$-$24$-$25$ triangle.',
         r'After sliding it is $20$ feet up, and the foot is $\sqrt{25^2 - 20^2} = \sqrt{225} = 15$ feet out: a $15$-$20$-$25$ triangle, five times $3$-$4$-$5$.',
         r'The foot slides $15 - 7 = 8$ feet.'], '$8$'),
    'Circumference and area of a circle': S(
        r'A circle has circumference $10\pi$. What is the area of a sector of it with a central angle of $72^\circ$?',
        [r'From $2\pi r = 10\pi$, the radius is $5$, so the whole circle has area $25\pi$.',
         r'A $72^\circ$ sector is $\frac{72}{360} = \frac{1}{5}$ of the circle.',
         r'Its area is $\frac{25\pi}{5} = 5\pi$.'], r'$5\pi$'),
    'Boxes and cubes': S(
        r'A box has faces of areas $12$, $15$ and $20$. What is its volume?',
        [r'Call the edges $a$, $b$, $c$, with $ab = 12$, $bc = 15$ and $ca = 20$.',
         r'Multiply the three: $(abc)^2 = 12 \cdot 15 \cdot 20 = 3600$.',
         r'So the volume is $abc = 60$. (The edges are $4$, $3$ and $5$.)'], '$60$'),
    # -- Level 2 ---------------------------------------------------------------
    'The triangle inequality': S(
        r'For how many integers $x$ are $5$, $9$ and $x$ the side lengths of a triangle?',
        [r'Each side must be shorter than the other two together.',
         r'$x < 5 + 9 = 14$, and $9 < 5 + x$, so $x > 4$. The third condition, $5 < 9 + x$, always holds.',
         r'So $x$ is from $5$ to $13$: $9$ integers.'], '$9$'),
    'Angles of a polygon': S(
        r'Each inside angle of a regular polygon is $156^\circ$. How many sides does it have?',
        [r'Each outside angle is $180^\circ - 156^\circ = 24^\circ$.',
         r'The outside angles add to $360^\circ$, so there are $\frac{360}{24} = 15$ of them.',
         r'The polygon has $15$ sides.'], '$15$'),
    'Points, distances and slopes': S(
        r'The perpendicular bisector of the segment from $(1, 2)$ to $(5, 4)$ crosses the $y$-axis at $(0, b)$. What is $b$?',
        [r'The midpoint of the segment is $(3, 3)$, and its slope is $\frac{4 - 2}{5 - 1} = \frac{1}{2}$.',
         r'A perpendicular line has slope $-2$, since $\frac{1}{2} \cdot (-2) = -1$.',
         r'The bisector is $y - 3 = -2(x - 3)$, or $y = -2x + 9$. At $x = 0$, $y = 9$.'], '$9$'),
    'Special quadrilaterals': S(
        r'A rhombus has sides of length $13$ and one diagonal of length $24$. What is its area?',
        [r'The diagonals of a rhombus cut each other in half at right angles.',
         r'So half the known diagonal, $12$, and half the other make a right triangle with the side $13$: the other half is $5$.',
         r'The diagonals are $24$ and $10$, and the area is half their product: $\frac{24 \cdot 10}{2} = 120$.'], '$120$'),
    'Flips and turns': S(
        r'The point $(3, -5)$ is flipped over the line $y = x$ and then turned $90^\circ$ counterclockwise about the origin. It lands at $(a, b)$. What is $a + b$?',
        [r'Flipping over $y = x$ swaps the coordinates: $(-5, 3)$.',
         r'Turning $90^\circ$ counterclockwise sends $(x, y)$ to $(-y, x)$: $(-3, -5)$.',
         r'So $a + b = -8$.'], '$-8$'),
    # -- Level 3 ---------------------------------------------------------------
    'Similar triangles': S(
        r'In triangle $ABC$, point $D$ is on $AB$ and $E$ is on $AC$, with $DE$ parallel to $BC$. If $AD = 4$, $DB = 6$ and $DE = 6$, what is $BC$?',
        [r'Since $DE \parallel BC$, triangles $ADE$ and $ABC$ have the same angles, so they are similar, with $D$ matching $B$ and $E$ matching $C$.',
         r'The ratio is $\frac{AD}{AB} = \frac{4}{10} = \frac{2}{5}$.',
         r'So $\frac{DE}{BC} = \frac{2}{5}$, and $BC = 6 \cdot \frac{5}{2} = 15$.'], '$15$'),
    'Special right triangles': S(
        r'In triangle $ABC$, $\angle B = 45^\circ$, $\angle C = 30^\circ$ and $AB = 6\sqrt{2}$. What is $BC$?',
        [r'Drop the height from $A$ to $BC$, meeting it at $H$. This splits the triangle into a $45^\circ$-$45^\circ$-$90^\circ$ triangle and a $30^\circ$-$60^\circ$-$90^\circ$ triangle.',
         r'In triangle $ABH$, $AB = 6\sqrt{2}$ is the long side, so $AH = BH = 6$.',
         r'In triangle $ACH$, $AH = 6$ is across from the $30^\circ$ angle, so $HC = 6\sqrt{3}$.',
         r'So $BC = 6 + 6\sqrt{3}$.'], r'$6 + 6\sqrt{3}$'),
    'Inscribed angles and tangents': S(
        r'From a point $P$ outside a circle, two tangents touch it at $A$ and $B$, and $\angle APB = 50^\circ$. Point $C$ is on the larger arc $AB$. What is $\angle ACB$, in degrees?',
        [r'Let $O$ be the center. Each radius meets its tangent at a right angle: $\angle OAP = \angle OBP = 90^\circ$.',
         r'The angles of quadrilateral $OAPB$ add to $360^\circ$, so $\angle AOB = 360^\circ - 90^\circ - 90^\circ - 50^\circ = 130^\circ$.',
         r'$\angle ACB$ has its corner on the circle and cuts off the same arc, so it is half: $65^\circ$.'], '$65$'),
    'Cutting up an area': S(
        r'Square $ABCD$ has side $6$. Quarter circles of radius $6$ are drawn inside it, one centered at $A$ and one at $C$. What is the area of the region inside both quarter circles?',
        [r'Both arcs run from $B$ to $D$, so the region is a lens cut in two by the diagonal $BD$.',
         r'Each half is a quarter circle minus a triangle: the quarter circle at $A$ has area $\frac{1}{4} \cdot 36\pi = 9\pi$, and triangle $ABD$ has area $18$.',
         r'So each half is $9\pi - 18$, and the lens is $2(9\pi - 18) = 18\pi - 36$.'], r'$18\pi - 36$'),
    'Pyramids, cones and cylinders': S(
        r'A cone has a base of radius $5$, and the distance from the tip to any point on the edge of the base is $13$. What is its volume?',
        [r'Cut the cone through its tip and the center of the base: a right triangle with legs the height $h$ and the radius $5$, and long side $13$.',
         r'So $h = \sqrt{13^2 - 5^2} = 12$.',
         r'The volume is a third of the cylinder around it: $\frac{1}{3} \pi \cdot 5^2 \cdot 12 = 100\pi$.'], r'$100\pi$'),
    # -- Level 4 ---------------------------------------------------------------
    'Area ratios': S(
        r'Triangle $ABC$ has area $40$. Point $D$ is on $BC$ with $BD : DC = 2 : 3$, and $E$ is on $AD$ with $AE : ED = 3 : 1$. What is the area of triangle $BED$?',
        [r'Triangles $ABD$ and $ABC$ have the same height from $A$, so their areas are in the ratio of the bases: $[ABD] = \frac{2}{5} \cdot 40 = 16$.',
         r'Triangles $BED$ and $BAD$ have the same height from $B$, and their bases on line $AD$ are $ED$ and $AD$, in the ratio $1 : 4$.',
         r'So $[BED] = \frac{1}{4} \cdot 16 = 4$.'], '$4$'),
    'Area from coordinates': S(
        r'What is the area of the quadrilateral with corners $(0, 0)$, $(6, 1)$, $(5, 5)$ and $(1, 4)$, in that order?',
        [r'Use the shoelace formula, with the corners in order around the figure.',
         r'The products across, $x_1y_2 - x_2y_1$ and so on, are $0 \cdot 1 - 6 \cdot 0 = 0$, $6 \cdot 5 - 5 \cdot 1 = 25$, $5 \cdot 4 - 1 \cdot 5 = 15$ and $1 \cdot 0 - 0 \cdot 4 = 0$.',
         r'They add to $40$, and the area is half of that: $20$.',
         r"Check with Pick's theorem: there are $17$ grid points inside and $8$ on the edges, and $17 + \frac{8}{2} - 1 = 20$."], '$20$'),
    'Triangle area in several ways': S(
        r'A triangle has sides $10$, $17$ and $21$. What is the height to the side of length $21$?',
        [r"Half the perimeter is $s = 24$. By Heron's formula the area is $\sqrt{24 \cdot 14 \cdot 7 \cdot 3} = \sqrt{7056} = 84$.",
         r'Write the area again as half of base times height, with base $21$: $\frac{1}{2} \cdot 21 \cdot h = 84$.',
         r'So $h = 8$.'], '$8$'),
    'Medians and angle bisectors': S(
        r'In triangle $ABC$, $AB = 6$, $AC = 9$ and $BC = 10$. The bisector of $\angle A$ meets $BC$ at $D$. What is $BD$?',
        [r'The bisector splits $BC$ in the ratio of the sides next to it: $BD : DC = AB : AC = 6 : 9 = 2 : 3$.',
         r'So $BD$ is $\frac{2}{5}$ of $BC$.',
         r'$BD = \frac{2}{5} \cdot 10 = 4$.'], '$4$'),
    'Regular hexagons and octagons': S(
        r'A regular octagon has sides of length $2$. What is its area?',
        [r'See the octagon as a square with its four corners cut off. Each corner cut is a $45^\circ$-$45^\circ$-$90^\circ$ triangle with long side $2$, so legs $\sqrt{2}$.',
         r'The square has side $\sqrt{2} + 2 + \sqrt{2} = 2 + 2\sqrt{2}$, so area $(2 + 2\sqrt{2})^2 = 12 + 8\sqrt{2}$.',
         r'Each corner has area $\frac{1}{2} \cdot \sqrt{2} \cdot \sqrt{2} = 1$, so the four have area $4$.',
         r'The octagon has area $12 + 8\sqrt{2} - 4 = 8 + 8\sqrt{2}$.'], r'$8 + 8\sqrt{2}$'),
    'Right-triangle trigonometry': S(
        r'Triangle $ABC$ has a right angle at $C$, $\tan A = \frac{3}{4}$ and $AB = 20$. What is its perimeter?',
        [r'$\tan A$ is the side across from $A$ over the side next to it: $\frac{BC}{AC} = \frac{3}{4}$.',
         r'So the sides are $3k$, $4k$ and, by the Pythagorean theorem, $5k$ for the long side.',
         r'From $5k = 20$, $k = 4$, and the sides are $12$, $16$ and $20$. The perimeter is $48$.'], '$48$'),
    # -- Level 5 ---------------------------------------------------------------
    'Power of a point': S(
        r'From a point $P$ outside a circle, a tangent touches it at $T$ with $PT = 12$. A line from $P$ cuts the circle at $A$ and then $B$, with $PA = 8$. What is $AB$?',
        [r'The tangent squared is the near part of the secant times the whole secant: $PT^2 = PA \cdot PB$.',
         r'So $144 = 8 \cdot PB$, and $PB = 18$.',
         r'Then $AB = PB - PA = 10$.'], '$10$'),
    'Circles that touch': S(
        r'Two circles of radius $4$ and $9$ touch from outside. A line touches both of them, at $A$ and $B$, without passing between them. What is $AB$?',
        [r'The centers are $4 + 9 = 13$ apart.',
         r'Both radii to $A$ and $B$ are perpendicular to the line, so they are parallel. Drop a perpendicular from the small center to the radius of the big circle: this makes a right triangle with long side $13$ and one leg $9 - 4 = 5$.',
         r'The other leg equals $AB$: $\sqrt{13^2 - 5^2} = 12$.'], '$12$'),
    'Law of sines and law of cosines': S(
        r'Two sides of a triangle are $7$ and $8$, and the angle between them is $120^\circ$. What is the third side?',
        [r'Use the law of cosines with the two sides and the angle between them: $c^2 = 7^2 + 8^2 - 2 \cdot 7 \cdot 8 \cos 120^\circ$.',
         r'Since $\cos 120^\circ = -\frac{1}{2}$, this is $49 + 64 + 56 = 169$.',
         r'So $c = 13$.'], '$13$'),
    'Trapezoids and added lines': S(
        r'An isosceles trapezoid has bases $10$ and $24$ and legs $25$. What is its area?',
        [r'Drop two heights from the ends of the short base. They cut off $\frac{24 - 10}{2} = 7$ at each end of the long base.',
         r'Each leg is the long side of a right triangle with leg $7$, so the height is $\sqrt{25^2 - 7^2} = 24$.',
         r'The area is the average of the bases times the height: $\frac{10 + 24}{2} \cdot 24 = 408$.'], '$408$'),
    'Shortest paths': S(
        r'A path goes from $A = (0, 3)$ to a point on the $x$-axis and then to $B = (8, 5)$. What is the length of the shortest such path?',
        [r"Flip $B$ over the $x$-axis to $B' = (8, -5)$. From any point $X$ on the axis, $XB = XB'$.",
         r"So the path has the same length as $A$ to $X$ to $B'$, which is shortest when it is straight.",
         r"The shortest length is $AB' = \sqrt{8^2 + 8^2} = 8\sqrt{2}$."], r'$8\sqrt{2}$'),
    'Circles and parabolas as equations': S(
        r'What is the area enclosed by the circle $x^2 + y^2 - 6x + 8y + 9 = 0$?',
        [r'Complete the square in $x$ and in $y$: $(x^2 - 6x + 9) + (y^2 + 8y + 16) = -9 + 9 + 16$.',
         r'So $(x - 3)^2 + (y + 4)^2 = 16$: the center is $(3, -4)$ and the radius is $4$.',
         r'The area is $16\pi$.'], r'$16\pi$'),
    # -- Level 6 ---------------------------------------------------------------
    'Four points on one circle': S(
        r'Quadrilateral $ABCD$ has its corners on a circle, with $\angle DAB = 100^\circ$ and $\angle ACB = 40^\circ$. What is $\angle ABD$, in degrees?',
        [r'Angles on the same arc are equal: $\angle ADB$ and $\angle ACB$ both stand on arc $AB$, so $\angle ADB = 40^\circ$.',
         r'In triangle $ABD$, the angles add to $180^\circ$.',
         r'So $\angle ABD = 180^\circ - 100^\circ - 40^\circ = 40^\circ$.'], '$40$'),
    'Mass points': S(
        r'In triangle $ABC$, $D$ is on $BC$ with $BD : DC = 3 : 2$, and $E$ is on $AC$ with $AE : EC = 2 : 1$. Segments $AD$ and $BE$ cross at $P$. What is $\frac{AP}{PD}$?',
        [r'Put weights on the corners so that $D$ and $E$ balance. For $D$: weight $\times$ distance must match, so $B = 2$ and $C = 3$.',
         r'For $E$: $A \cdot 2 = C \cdot 1 = 3$, so $A = \frac{3}{2}$.',
         r'Then $D$ carries $B + C = 5$, and along $AD$ the ratio is $\frac{AP}{PD} = \frac{5}{3/2} = \frac{10}{3}$.'], r'$\frac{10}{3}$'),
    'Inradius and circumradius': S(
        r'A triangle has sides $13$, $14$ and $15$. What is the radius of the circle through its three corners?',
        [r"Half the perimeter is $s = 21$, so by Heron's formula the area is $\sqrt{21 \cdot 8 \cdot 7 \cdot 6} = 84$.",
         r'Use $A = \frac{abc}{4R}$: $84 = \frac{13 \cdot 14 \cdot 15}{4R} = \frac{2730}{4R}$.',
         r'So $R = \frac{2730}{336} = \frac{65}{8}$. (By $A = rs$, the inradius is $4$.)'], r'$\frac{65}{8}$'),
    'Choosing good coordinates': S(
        r'Square $ABCD$ has side $6$, and $E$ is the midpoint of $BC$. What is the distance from $D$ to the line $AE$?',
        [r'Put $A$ at the origin: $A = (0, 0)$, $B = (6, 0)$, $C = (6, 6)$, $D = (0, 6)$ and $E = (6, 3)$.',
         r'Line $AE$ is $y = \frac{x}{2}$, or $x - 2y = 0$.',
         r'The distance from $D = (0, 6)$ is $\frac{|0 - 12|}{\sqrt{1 + 4}} = \frac{12}{\sqrt{5}} = \frac{12\sqrt{5}}{5}$.'], r'$\frac{12\sqrt{5}}{5}$'),
    'Spheres and slices': S(
        r'A sphere of radius $13$ is cut by a plane $5$ units from its center. What is the area of the cut?',
        [r'Slice through the center, perpendicular to the plane: the sphere becomes a circle of radius $13$, and the cut is a chord $5$ from the center.',
         r'The cut is a circle whose radius is half that chord: $\sqrt{13^2 - 5^2} = 12$.',
         r'Its area is $144\pi$.'], r'$144\pi$'),
    # -- Level 7 ---------------------------------------------------------------
    "Ptolemy's theorem": S(
        r'Equilateral triangle $ABC$ has its corners on a circle. Point $P$ is on the arc $BC$ that does not contain $A$, with $PB = 3$ and $PC = 5$. What is $PA$?',
        [r"$A$, $B$, $P$, $C$ lie on the circle in that order. Ptolemy's theorem: $PA \cdot BC = PB \cdot AC + PC \cdot AB$.",
         r'The three sides of the triangle are equal, so divide by one of them: $PA = PB + PC$.',
         r'So $PA = 3 + 5 = 8$.'], '$8$'),
    "Stewart's theorem and lines from a corner": S(
        r'Triangle $ABC$ has $AB = 5$, $AC = 7$ and $BC = 8$. Point $D$ is on $BC$ with $BD = 3$. What is $AD$?',
        [r"Stewart's theorem with $BD = 3$ and $DC = 5$: $AB^2 \cdot DC + AC^2 \cdot BD = BC(AD^2 + BD \cdot DC)$.",
         r'That is $25 \cdot 5 + 49 \cdot 3 = 8(AD^2 + 15)$, or $272 = 8AD^2 + 120$.',
         r'So $AD^2 = 19$ and $AD = \sqrt{19}$.'], r'$\sqrt{19}$'),
    'Trigonometric identities': S(
        r'If $\sin x + \cos x = \frac{7}{5}$, what is $\sin^3 x + \cos^3 x$?',
        [r'Square: $\sin^2 x + 2\sin x\cos x + \cos^2 x = \frac{49}{25}$. Since $\sin^2 x + \cos^2 x = 1$, $\sin x \cos x = \frac{12}{25}$.',
         r'Factor the sum of cubes: $\sin^3 x + \cos^3 x = (\sin x + \cos x)(\sin^2 x - \sin x\cos x + \cos^2 x)$.',
         r'That is $\frac{7}{5}\left(1 - \frac{12}{25}\right) = \frac{7}{5} \cdot \frac{13}{25} = \frac{91}{125}$.'], r'$\frac{91}{125}$'),
    'Ellipses and hyperbolas': S(
        r'The ellipse $\frac{x^2}{25} + \frac{y^2}{9} = 1$ has foci $F_1$ and $F_2$. A point $P$ is on the ellipse, not on the $x$-axis. What is the perimeter of triangle $PF_1F_2$?',
        [r'Here $a = 5$ and $b = 3$, so the foci are $c = \sqrt{25 - 9} = 4$ from the center: $F_1F_2 = 8$.',
         r'For every point on the ellipse, $PF_1 + PF_2 = 2a = 10$.',
         r'So the perimeter is $10 + 8 = 18$, wherever $P$ is.'], '$18$'),
    'Polygons inside a circle': S(
        r'A regular $12$-sided polygon has its corners on a circle of radius $6$. What is its area?',
        [r'Cut it into $12$ triangles from the center. Each has two sides of length $6$ with an angle of $\frac{360^\circ}{12} = 30^\circ$ between them.',
         r'Each triangle has area $\frac{1}{2} \cdot 6 \cdot 6 \cdot \sin 30^\circ = 9$.',
         r'The polygon has area $12 \cdot 9 = 108$.'], '$108$'),
    'Chains of similar figures': S(
        r'A row of circles fits inside a $60^\circ$ angle. Each circle touches both sides of the angle and the next circle, and each is farther from the corner than the one before. The first has radius $1$. What is the radius of the fourth?',
        [r'A circle of radius $r$ touching both sides has its center on the bisector, at distance $\frac{r}{\sin 30^\circ} = 2r$ from the corner.',
         r"Two touching circles of radii $r$ and $r'$ have centers $r + r'$ apart, so $2r' - 2r = r + r'$, which gives $r' = 3r$.",
         r'Each circle is the one before it scaled by $3$ from the corner, so the radii are $1, 3, 9, 27$.'], '$27$'),
    # -- Level 8 ---------------------------------------------------------------
    'Triangle centers together': S(
        r'Acute triangle $ABC$ has $BC = 8$, and the circle through its corners has radius $5$. Let $H$ be the point where its three heights meet. What is $AH$?',
        [r'Let $O$ be the center of the circle and $M$ the midpoint of $BC$. Then $OM = \sqrt{5^2 - 4^2} = 3$.',
         r"Flip $H$ over $M$: it lands on the circle at the point opposite $A$. So $M$ is the midpoint of $H$ and that point $A'$, and $O$ is the midpoint of $AA'$.",
         r"In triangle $AHA'$, the segment $OM$ joins two midpoints, so it is half of $AH$ and parallel to it.",
         r'So $AH = 2 \cdot OM = 6$.'], '$6$'),
    'Turning a piece of the figure': S(
        r'Point $P$ is inside equilateral triangle $ABC$ with $PA = 3$, $PB = 4$ and $PC = 5$. What is $\angle APB$, in degrees?',
        [r'Turn triangle $APC$ by $60^\circ$ about $A$ so that $C$ lands on $B$. Then $P$ lands on a point $Q$ with $AQ = AP = 3$, $\angle PAQ = 60^\circ$ and $QB = PC = 5$.',
         r'Triangle $APQ$ has two sides $3$ and a $60^\circ$ angle, so it is equilateral: $PQ = 3$ and $\angle APQ = 60^\circ$.',
         r'Triangle $PQB$ has sides $3$, $4$ and $5$, so $\angle QPB = 90^\circ$.',
         r'So $\angle APB = \angle APQ + \angle QPB = 60^\circ + 90^\circ = 150^\circ$.'], '$150$'),
    'Complex numbers as points': S(
        r'Square $ABCD$ has $A = (1, 2)$ and $B = (4, 6)$, with the corners going counterclockwise. How far is $C$ from the origin?',
        [r'Write the points as complex numbers: $A = 1 + 2i$ and $B = 4 + 6i$, so $B - A = 3 + 4i$.',
         r'Going counterclockwise, the side $BC$ is $AB$ turned by $90^\circ$, which is multiplying by $i$: $C - B = i(3 + 4i) = -4 + 3i$.',
         r'So $C = 4 + 6i - 4 + 3i = 9i$, the point $(0, 9)$.',
         r'Its distance from the origin is $|9i| = 9$.'], '$9$'),
    'Two circles and their common chord': S(
        r'The circles $x^2 + y^2 = 25$ and $(x - 6)^2 + y^2 = 13$ cross at two points. How far apart are those points?',
        [r'The points with equal power to both circles satisfy $x^2 + y^2 - 25 = (x - 6)^2 + y^2 - 13$.',
         r'This simplifies to $-25 = -12x + 23$, so $x = 4$: the common chord lies on that line.',
         r'On the first circle at $x = 4$, $y^2 = 9$, so $y = \pm 3$.',
         r'The two points are $6$ apart.'], '$6$'),
    'Law of sines in two triangles': S(
        r'In triangle $ABC$, $AB = 6$ and $AC = 4$. Point $D$ is on $BC$ with $\angle BAD = 30^\circ$ and $\angle DAC = 45^\circ$. What is $\frac{BD}{DC}$?',
        [r'In triangle $ABD$, the law of sines gives $\frac{BD}{\sin 30^\circ} = \frac{AB}{\sin \angle ADB}$. In triangle $ADC$, $\frac{DC}{\sin 45^\circ} = \frac{AC}{\sin \angle ADC}$.',
         r'The angles at $D$ add to $180^\circ$, so they have the same sine. Divide the two equations: $\frac{BD}{DC} = \frac{AB \sin 30^\circ}{AC \sin 45^\circ}$.',
         r'That is $\frac{6 \cdot \frac{1}{2}}{4 \cdot \frac{\sqrt{2}}{2}} = \frac{3}{2\sqrt{2}} = \frac{3\sqrt{2}}{4}$.'], r'$\frac{3\sqrt{2}}{4}$'),
    'Sums and products of sines and cosines': S(
        r'What is $\cos\frac{2\pi}{7} + \cos\frac{4\pi}{7} + \cos\frac{6\pi}{7}$?',
        [r'Let $z = \cos\frac{2\pi}{7} + i\sin\frac{2\pi}{7}$, so $z^7 = 1$ and $1 + z + z^2 + \cdots + z^6 = \frac{z^7 - 1}{z - 1} = 0$.',
         r'Take real parts. The powers $z^k$ and $z^{7-k}$ have the same real part, $\cos\frac{2k\pi}{7}$.',
         r'So $1 + 2\left(\cos\frac{2\pi}{7} + \cos\frac{4\pi}{7} + \cos\frac{6\pi}{7}\right) = 0$.',
         r'The sum is $-\frac{1}{2}$.'], r'$-\frac{1}{2}$'),
    'Tetrahedra': S(
        r'A tetrahedron has three edges meeting at right angles at one corner $O$, of lengths $6$, $6$ and $3$. What is the distance from $O$ to the opposite face?',
        [r'With $O$ at the origin, the other corners are $(6, 0, 0)$, $(0, 6, 0)$ and $(0, 0, 3)$. The volume is $\frac{1}{6} \cdot 6 \cdot 6 \cdot 3 = 18$.',
         r'The opposite face has sides $6\sqrt{2}$, $\sqrt{45}$ and $\sqrt{45}$. Its height to the side $6\sqrt{2}$ is $\sqrt{45 - 18} = \sqrt{27}$, so its area is $\frac{1}{2} \cdot 6\sqrt{2} \cdot 3\sqrt{3} = 9\sqrt{6}$.',
         r'Find the volume again from that face: $18 = \frac{1}{3} \cdot 9\sqrt{6} \cdot h$.',
         r'So $h = \frac{6}{\sqrt{6}} = \sqrt{6}$.'], r'$\sqrt{6}$'),
}


MISC = {
    # -- Level 1 ---------------------------------------------------------------
    'Mean, median, mode and range': S(
        r'For the list $4, 9, 1, 9, 7$, what is the mean plus the median plus the mode plus the range?',
        [r'Sort it first: $1, 4, 7, 9, 9$.',
         r'The mean is $\frac{30}{5} = 6$, the median is the middle value $7$, the mode is $9$, and the range is $9 - 1 = 8$.',
         r'The total is $6 + 7 + 9 + 8 = 30$.'], '$30$'),
    'Days, dates and elapsed time': S(
        r'January $1$, $2027$ is a Friday. How many Fridays are there in $2027$ and $2028$ together? ($2028$ is a leap year.)',
        [r'$2027$ has $365 = 7 \cdot 52 + 1$ days: $52$ full weeks and one extra day, the first day of the year, a Friday. So $2027$ has $53$ Fridays.',
         r'Then January $1$, $2028$ is one weekday later, a Saturday.',
         r'$2028$ has $366 = 7 \cdot 52 + 2$ days, and its two extra days are a Saturday and a Sunday. So it has $52$ Fridays.',
         r'Together $53 + 52 = 105$.'], '$105$'),
    'Reading tables and charts': S(
        r'A school has $400$ students: $35\%$ walk, $25\%$ take the bus, and the rest come by car. Of the students who come by car, $40\%$ share a ride. How many students share a ride?',
        [r'The rest come by car: $100\% - 35\% - 25\% = 40\%$ of $400$, which is $160$ students.',
         r'The $40\%$ is a percent of the car group, not of the school: $40\%$ of $160$ is $64$.'], '$64$'),
    # -- Level 2 ---------------------------------------------------------------
    'Averages as totals': S(
        r'One class has $20$ students with an average score of $80$. Another has $30$ students with an average of $70$. What is the average of all $50$ students?',
        [r'Turn each average into a total: $20 \cdot 80 = 1600$ and $30 \cdot 70 = 2100$.',
         r'Join the groups by adding totals and counts: $3700$ points over $50$ students.',
         r'The average is $\frac{3700}{50} = 74$, not $75$, because the second class is bigger.'], '$74$'),
    'Estimating on purpose': S(
        r'Which is $4.02 \times 19.8 \div 0.198$ closest to: $40$, $400$, $4000$ or $40000$?',
        [r'Round so the errors cancel: $19.8 \div 0.198 = 100$ exactly, since moving the decimal point two places in both changes nothing.',
         r'So the value is $4.02 \times 100 = 402$.',
         r'The choices are ten times apart, so it is clearly closest to $400$.'], '$400$'),
    'Truth-tellers and liars': S(
        r'Five people each make one statement. The first says "Exactly one of us is lying," the second says "Exactly two of us are lying," and so on, up to the fifth, who says "Exactly five of us are lying." Each person always tells the truth or always lies. How many tell the truth?',
        [r'No two statements can both be true, since they name different numbers. So at most one person tells the truth.',
         r'If nobody told the truth, all five would be lying, and the fifth statement would be true. That breaks.',
         r'So exactly one tells the truth, and four lie. The second-to-last statement, "Exactly four of us are lying," is the true one.',
         r'The answer is $1$.'], '$1$'),
    'Overlaps in a survey': S(
        r'Of $30$ students, $18$ like soccer, $15$ like basketball and $5$ like neither. How many like both?',
        [r'Start from the outside: $30 - 5 = 25$ like at least one.',
         r'Adding $18 + 15 = 33$ counts the students who like both twice.',
         r'So $33 - 25 = 8$ like both.'], '$8$'),
    # -- Level 3 ---------------------------------------------------------------
    'Pushing the median and the mean': S(
        r'Five different positive integers have a mean of $10$ and a median of $12$. What is the largest possible value of the largest one?',
        [r'Write them in order: $a < b < 12 < d < e$. Their total is $50$.',
         r'To make $e$ as large as possible, make the others as small as the rules allow: $a = 1$, $b = 2$ and $d = 13$.',
         r'Then $e = 50 - 1 - 2 - 12 - 13 = 22$.'], '$22$'),
    'The hands of a clock': S(
        r'How many minutes after $3{:}00$ do the hands of a clock first point in the same direction?',
        [r'At $3{:}00$ the hour hand is $90^\circ$ ahead of the minute hand.',
         r'The minute hand turns $6^\circ$ a minute and the hour hand $\frac{1}{2}^\circ$, so the minute hand gains $5\frac{1}{2}^\circ$ a minute.',
         r'It catches up after $\frac{90}{11/2} = \frac{180}{11}$ minutes, about $16.4$.'], r'$\frac{180}{11}$'),
    'Ordering and matching puzzles': S(
        r'Ann, Bo, Cy and Di finish a race in places $1$ to $4$, with no ties. Ann finishes ahead of Bo. Cy is neither first nor last. Di finishes right after Ann. In what place does Cy finish?',
        [r'Di is right after Ann, and Bo is behind Ann, so Ann has at least two people behind her: Ann is $1$st or $2$nd.',
         r'If Ann were $2$nd, Di would be $3$rd, Bo $4$th and Cy $1$st, but Cy is not first.',
         r'So Ann is $1$st and Di is $2$nd. Cy is not last, so Cy is $3$rd and Bo is $4$th.'], '$3$'),
    'Working backward through a process': S(
        r'Ann takes half of the marbles in a bag and $1$ more. Bo then takes half of what is left and $1$ more. Cy then takes half of what is left and $1$ more, and $2$ marbles are left. How many marbles were in the bag at first?',
        [r'Undo the last step: before Cy took $1$ more there were $2 + 1 = 3$, and that was half of what Cy started with, so $6$.',
         r'Before Bo: $(6 + 1) \cdot 2 = 14$. Before Ann: $(14 + 1) \cdot 2 = 30$.',
         r'Check forward: $30 \to 30 - 16 = 14 \to 14 - 8 = 6 \to 6 - 4 = 2$.'], '$30$'),
    # -- Level 4 ---------------------------------------------------------------
    'Winning and losing positions': S(
        r'A pile has $n$ stones. Two players take turns removing $1$, $3$ or $4$ stones, and whoever takes the last stone wins. For how many $n$ from $1$ to $30$ can the second player always win?',
        [r'Work up from the end. With $0$ stones the player to move has lost. A position wins if some move leaves a losing one.',
         r'$1$, $3$, $4$ win (take everything). $2$ loses: the only move leaves $1$. Then $5$ and $6$ win (leave $2$), and $7$ loses: $6$, $4$, $3$ all win.',
         r'From here the pattern repeats every $7$: the losing positions are those leaving remainder $0$ or $2$ when divided by $7$.',
         r'From $1$ to $30$: $2, 7, 9, 14, 16, 21, 23, 28, 30$, so $9$ values.'], '$9$'),
    'What never changes': S(
        r'The numbers $1, 2, \ldots, 10$ are on a board. A move erases two numbers $a$ and $b$ and writes $a + b - 1$. After $9$ moves one number is left. What is it?',
        [r'Look at the sum minus the count of numbers. A move lowers the sum by $1$ and the count by $1$, so this never changes.',
         r'At the start it is $55 - 10 = 45$.',
         r'At the end the count is $1$, so the last number is $45 + 1 = 46$.'], '$46$'),
    'Lists with several conditions': S(
        r'A list of five positive integers has mean $7$, median $8$, and a unique mode of $9$. How many such lists are there, sorted from smallest to largest?',
        [r'Write the list as $a \le b \le 8 \le d \le e$, with total $35$.',
         r'The mode $9$ must appear at least twice, and only $d$ and $e$ can be $9$: $d = e = 9$. Then $a + b = 35 - 8 - 18 = 9$.',
         r'For $9$ to be the only mode, $a$ and $b$ are different and neither is $8$. With $a < b < 8$: $(2, 7)$, $(3, 6)$, $(4, 5)$.',
         r'So there are $3$ lists.'], '$3$'),
    # -- Level 5 ---------------------------------------------------------------
    'Variance and standard deviation': S(
        r'The data $2, 4, 4, 4, 5, 5, 7, 9$ are each doubled, and then $3$ is added to each. What is the variance of the new data?',
        [r'For the old data the mean is $\frac{40}{8} = 5$, and the mean of the squares is $\frac{4 + 48 + 50 + 49 + 81}{8} = 29$.',
         r'The variance is the mean of the squares minus the square of the mean: $29 - 25 = 4$.',
         r'Doubling every value makes the variance $4$ times as big, and adding $3$ changes nothing.',
         r'The new variance is $16$.'], '$16$'),
    'Copying moves': S(
        r'There is a row of $2027$ coins. Two players take turns removing either one coin or two coins that are next to each other, and whoever takes the last coin wins. The first player plans to take one coin so that the rest form two equal rows, and then copy every move. Which coin, counted from the left, must be taken first?',
        [r'The plan: after the first move, the coins should form two equal rows, one on each side of a gap.',
         r'Then every move the second player makes in one row can be copied in the mirror place in the other row, so the first player always has a reply and takes the last coin.',
         r'The only coin with no mirror image is the middle one. With $2027$ coins, it has $1013$ on each side.',
         r'So take coin number $1014$.'], '$1014$'),
    'Puzzles with a fixed total': S(
        r'Five soccer teams each play each other once. A win gets $3$ points, a draw $1$ point each, and a loss $0$. The teams finish with $9$, $7$, $6$, $4$ and $1$ points. How many games were draws?',
        [r'Count everything first. There are $\binom{5}{2} = 10$ games.',
         r'A game with a winner gives out $3$ points and a draw gives out $2$. So the total is $30$ minus the number of draws.',
         r'The teams have $9 + 7 + 6 + 4 + 1 = 27$ points, so there were $3$ draws.'], '$3$'),
    # -- Level 6 ---------------------------------------------------------------
    'Games that repeat': S(
        r'A pile has $n$ stones. Two players take turns removing $1$ or $4$ stones, and whoever takes the last stone wins. For how many $n$ from $1$ to $100$ can the second player always win?',
        [r'List the first losing positions (for the player to move): $0$ and $2$. Then $1$, $3$, $4$ win, $5$ loses ($4$ and $1$ both win), $6$ wins, and $7$ loses.',
         r'The losing positions are $0, 2, 5, 7, 10, 12, \ldots$: those leaving remainder $0$ or $2$ when divided by $5$.',
         r'From $1$ to $100$ there are $20$ numbers of each kind.',
         r'So there are $40$.'], '$40$'),
    'Coloring arguments': S(
        r'Two opposite corner squares are removed from an $8$ by $8$ board. What is the largest number of $1$ by $2$ dominoes that can be placed on the board without overlapping?',
        [r'Color the board like a chessboard. Opposite corners have the same color, so $32$ squares of one color and $30$ of the other are left.',
         r'Every domino covers one square of each color, so at most $30$ dominoes fit.',
         r'And $30$ do fit: cover every row but the first and last with dominoes in the usual way, and fill those two rows of $7$ squares with $3$ dominoes each.'], '$30$'),
    # -- Level 7 ---------------------------------------------------------------
    'Numbers that only go one way': S(
        r'Start with $2026$. At each step, halve the number if it is even, or add $1$ if it is odd, other than $1$. Stop at $1$. How many steps does it take?',
        [r'The process must stop: for an odd $n > 1$, two steps take it to $\frac{n + 1}{2}$, which is smaller than $n$. So the number keeps getting smaller every step or two.',
         r'Follow it: $2026, 1013, 1014, 507, 508, 254, 127, 128, 64, 32, 16, 8, 4, 2, 1$.',
         r'That is $14$ steps.'], '$14$'),
    'Averages over every arrangement': S(
        r'Each of the $120$ orders of the digits $1, 2, 3, 4, 5$ makes a five-digit number. What is the average of these numbers?',
        [r'Each digit is in each place equally often, in $\frac{120}{5} = 24$ of the numbers.',
         r'So the average digit in each place is $\frac{1 + 2 + 3 + 4 + 5}{5} = 3$.',
         r'The average number is $33333$. (A number and its reverse always add to $66666$.)'], '$33333$'),
    # -- Level 8 ---------------------------------------------------------------
    'A bound and an example': S(
        r'What is the largest number of squares of an $8$ by $8$ board that can be chosen so that no two chosen squares share a side or a corner?',
        [r'The bound: split the board into $16$ blocks of $2$ by $2$. Any two squares in one block share a side or a corner, so each block holds at most one. That allows at most $16$.',
         r'The example: choose the squares in the odd rows and odd columns. They are two apart in each direction, so no two touch, and there are $4 \cdot 4 = 16$.',
         r'Both halves give the answer $16$.'], '$16$'),
    'Turning a puzzle into a count': S(
        r'In how many ways can a $3$ by $3$ grid be filled with $0$s and $1$s so that every row and every column has an odd sum?',
        [r'Say what the rules force. Once the top-left $2$ by $2$ block is filled, the last square of each of its rows and columns is fixed by the rule for that row or column.',
         r'The bottom-right square is then fixed twice, by the bottom row and by the right column. Both give the same value: each equals the sum of the $2$ by $2$ block plus $1$, modulo $2$. So it always works.',
         r'So only the $4$ squares of the block are free: $2^4 = 16$ ways.'], '$16$'),
}
