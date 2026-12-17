"""What each Guide entry's own page says about it (backend/amc/guide.py,
frontend/src/pages/amc/GuideEntry.tsx): the idea in a short paragraph, the
signs that a problem wants it, and the mistake to watch for.

Each subject maps an entry's name to its explanation, made with `X`. Every
entry has one (tests/test_amc_guide.py). Math is written in `$...$` only, as on
the rest of the site.
"""


def X(idea, when, trap):
    return {'idea': idea, 'when': when, 'trap': trap}


ALGEBRA = {
    # -- Level 1 ---------------------------------------------------------------
    'Fractions and order of operations': X(
        r'Most early problems are arithmetic in disguise, and the fastest way through is to keep everything as exact fractions. To add or subtract, use a common denominator; to divide, multiply by the flip. A fraction with fractions inside it gets simpler when you multiply its top and bottom by the least common denominator of the small fractions: every small fraction clears at once, and the value does not change, because you multiplied by $1$.',
        [r'A fraction has other fractions in its top or bottom.',
         r'The numbers would be messy as decimals, such as thirds and sevenths.'],
        r'Multiply the top and the bottom by the same number. Clearing only the top changes the value.'),
    'Turning words into equations': X(
        r'A word problem is an equation written in sentences. Choose one unknown, usually the thing the question asks for or the smallest quantity, and write every other quantity in terms of it. Then each sentence that says two things are equal becomes an equation. Fewer unknowns means fewer equations to juggle, so one well-chosen letter is often enough.',
        [r'The problem compares people or things: "three times as many", "five more than".',
         r'Something changes hands and two amounts end up equal.'],
        r'Solving for $x$ is not the end: read the question again, since it often asks for a different quantity.'),
    'Percents as multipliers': X(
        r'A change of $p\%$ is a single multiplication: up by $p\%$ multiplies by $1 + \frac{p}{100}$, down by $p\%$ multiplies by $1 - \frac{p}{100}$. Thinking this way makes several changes in a row easy, because the multipliers just multiply together. It also tells you how to undo a change: divide by the same multiplier.',
        [r'A price, a population or a score goes up or down by a percent, maybe more than once.',
         r'You know the amount after a change and want the amount before.'],
        r'A rise of $20\%$ and a fall of $20\%$ do not cancel: $1.2 \cdot 0.8 = 0.96$.'),
    'Laws of exponents': X(
        r'Powers are easy to combine when they share a base: multiplying adds the exponents, dividing subtracts them, and a power of a power multiplies them. So the first move is to rewrite every number over one small base, such as $2$ or $3$. Once everything is a power of the same base, an equation between powers becomes an equation between exponents.',
        [r'The problem mixes $4$, $8$, $16$ and $32$, or $9$ and $27$.',
         r'An unknown sits in an exponent.'],
        r'$(2^3)^4$ is $2^{12}$, not $2^7$; and $2^3 + 2^3$ is $2^4$, not $2^6$.'),
    'Adding an evenly spaced list': X(
        r'In a list that goes up by the same step each time, the terms pair up: the first and last, the second and second to last, and so on, all have the same sum. So the total is the number of terms times the average of the first and last. The only care needed is the count: it is the last minus the first, divided by the step, plus one.',
        [r'You are asked for the sum of the odd numbers, of the multiples of $7$, or of any list that steps evenly.',
         r'Rows of seats or stacks that grow by the same amount each time.'],
        r'Forgetting the "plus one" when counting terms: from $5$ to $50$ in steps of $5$ there are $10$ terms, not $9$.'),
    # -- Level 2 ---------------------------------------------------------------
    'Rates and average speed': X(
        r'Distance is rate times time, and the same is true of work: jobs done is rate times time. Rates of people working together add; times do not. Average speed over a whole trip is the total distance divided by the total time, which is not the average of the speeds. When no distance is given, pick a convenient one, such as a number every speed divides.',
        [r'A trip has two legs at different speeds, or there and back.',
         r'Two people or machines share one job.'],
        r'Averaging the two speeds. Going $30$ out and $60$ back averages $40$, not $45$, because you spend longer at the slow speed.'),
    'Systems you can add up': X(
        r'Before substituting, look at the equations as wholes. Adding or subtracting two equations can cancel a variable at once, and in a system where each equation uses the variables in turn, adding all of them gives the sum of the unknowns in one step. From that total, each equation hands you one unknown.',
        [r'The same coefficients appear in each equation, just in a different order.',
         r'The question asks for $x + y + z$ rather than each unknown.'],
        r'Solving for every variable by substitution when the question only needs their sum.'),
    'Difference of squares': X(
        r'$a^2 - b^2 = (a - b)(a + b)$. Read backward, it turns a subtraction of two big squares into a product of small numbers that is easy to work out. Read forward, it says a number is a difference of two squares exactly when it splits into two factors of the same parity.',
        [r'Two large squares are subtracted, like $1003^2 - 997^2$.',
         r'A product like $99 \cdot 101$ sits next to a square.'],
        r'Writing $a^2 - b^2$ as $(a - b)^2$. The cross terms do not vanish that way.'),
    'Factoring a quadratic': X(
        r'To factor $x^2 + bx + c$, find two numbers whose product is $c$ and whose sum is $b$. Then $x^2 + bx + c = (x + m)(x + n)$, and the roots are $-m$ and $-n$, with the signs flipped. Factoring beats the quadratic formula whenever the numbers are whole, and it shows the roots at a glance.',
        [r'A quadratic with whole-number coefficients and a small constant term.',
         r'A question about where a product is zero or which values make an expression vanish.'],
        r'Reading the roots off with the wrong sign: $(x - 3)(x + 5) = 0$ gives $x = 3$ and $x = -5$.'),
    'Absolute value equations': X(
        r'$|x|$ is the distance from $x$ to $0$, so $|x - a| = d$ means $x$ is $d$ away from $a$: either $a + d$ or $a - d$. In general, split the problem into cases at each point where the inside of an absolute value is zero, solve each case without the bars, and keep only the answers that fall inside their case.',
        [r'An equation or inequality with $|\ldots|$ in it.',
         r'"Distance from" a number on the line.'],
        r'Keeping a solution from a case it does not belong to. Always check each answer in the original equation.'),
    # -- Level 3 ---------------------------------------------------------------
    "Vieta's formulas for a quadratic": X(
        r'If $ax^2 + bx + c = 0$ has roots $r$ and $s$, then $r + s = -\frac{b}{a}$ and $rs = \frac{c}{a}$. Many questions ask about the roots without ever needing them: $r^2 + s^2$, $\frac1r + \frac1s$ or $(r - s)^2$ can all be written in terms of the sum and product. That is faster than the quadratic formula and avoids square roots.',
        [r'The question asks for a symmetric expression in the roots, like $r^2 + s^2$.',
         r'The roots themselves would be ugly, but the coefficients are simple.'],
        r'The sum is $-\frac{b}{a}$, with a minus sign; dropping it is the most common slip.'),
    'The discriminant': X(
        r'For $ax^2 + bx + c$, the discriminant $b^2 - 4ac$ tells you how many real roots there are without finding them: two if it is positive, one if it is zero, none if it is negative. So "the equation has exactly one solution" is the equation $b^2 - 4ac = 0$, and "no real solutions" is the inequality $b^2 - 4ac < 0$.',
        [r'A parameter $k$ in the quadratic, and a condition on how many solutions there are.',
         r'A line touching a parabola at exactly one point.'],
        r'Forgetting that $a$ must not be $0$; then it is not a quadratic at all.'),
    'Infinite geometric series': X(
        r'A geometric series multiplies by the same ratio $r$ each time. If $|r| < 1$ the terms shrink fast enough that the whole infinite sum is finite, and it equals $\frac{a}{1 - r}$, where $a$ is the first term. Given the sum and one other fact, this formula becomes an equation for $a$ or $r$.',
        [r'A sum that goes on forever, each term a fixed fraction of the one before.',
         r'A bouncing ball or a repeating decimal.'],
        r'Using the formula when $|r| \ge 1$: then the sum has no value.'),
    'Reading a function rule': X(
        r'A rule like $f(2x + 1) = x^2$ tells you $f$ of one particular input. To find $f(7)$, choose $x$ so the inside equals $7$: here $x = 3$, so $f(7) = 9$. Treat $f$ as a machine: what goes in is the whole expression in the brackets, and the letter in the rule is only a placeholder.',
        [r'$f$ of an expression is given, and you want $f$ of a number.',
         r'A rule given for one input asked about another.'],
        r'Plugging the number straight in for $x$, so that $f(7)$ becomes $7^2$.'),
    r'Powers of $x + \frac1x$': X(
        r'Squaring $x + \frac1x$ gives $x^2 + 2 + \frac{1}{x^2}$, because the cross terms multiply to $1$. So knowing $x + \frac1x$ gives $x^2 + \frac{1}{x^2}$ by squaring and subtracting $2$, and cubing gives $x^3 + \frac{1}{x^3}$ in the same way. You climb from one power to the next without ever finding $x$.',
        [r'The expression pairs $x^n$ with $\frac{1}{x^n}$.',
         r'Solving for $x$ would mean square roots that never cancel.'],
        r'Forgetting the middle term: $(x + \frac1x)^2$ is not $x^2 + \frac{1}{x^2}$.'),
    # -- Level 4 ---------------------------------------------------------------
    'Logarithm rules': X(
        r'A logarithm is an exponent: $\log_a b$ is the power you raise $a$ to in order to get $b$. The rules follow from the rules of exponents: logs of a product add, logs of a power bring the power out front, and changing base divides two logs. A chain like $\log_2 3 \cdot \log_3 4 \cdot \log_4 5$ telescopes to $\log_2 5$.',
        [r'Several logs with different bases are multiplied.',
         r'An equation mixes logs and you want one log on each side.'],
        r'$\log(a + b)$ is not $\log a + \log b$; the rule is for products.'),
    "Simon's favorite factoring trick": X(
        r'An equation like $xy + 3x + 2y = 20$ looks stuck, but adding $6$ to both sides lets the left side factor: $(x + 2)(y + 3) = 26$. With whole numbers, that is a short list of factor pairs to check. The constant to add is the product of the two coefficients.',
        [r'An equation in whole numbers with an $xy$ term and single $x$ and $y$ terms.',
         r'You are asked how many pairs of positive integers work.'],
        r'Missing factor pairs: list them all, including the negative ones if the unknowns may be negative.'),
    'Completing the square for a minimum': X(
        r'Rewrite $x^2 + bx$ as $(x + \frac{b}{2})^2 - \frac{b^2}{4}$. A square is never negative, so the expression is smallest when the square is $0$. With two or more variables, complete the square in each one; the minimum is the constant left over, as long as every square can be zero at the same time.',
        [r'The question asks for the smallest or largest value of a quadratic expression.',
         r'An expression in $x$ and $y$ with $x^2$ and $y^2$ terms.'],
        r'Claiming a minimum the variables cannot reach. Check that all the squares can be zero together.'),
    'Telescoping sums': X(
        r'If each term of a sum is a difference $f(k) - f(k + 1)$, the sum collapses: every middle part cancels with the next term, and only the first and last pieces are left. The work is in writing the term as a difference, for example $\frac{1}{k(k + 1)} = \frac1k - \frac{1}{k + 1}$, or rationalizing $\frac{1}{\sqrt{k} + \sqrt{k + 1}}$.',
        [r'A long sum of fractions whose denominators are products of neighbors.',
         r'Square roots of consecutive numbers in a denominator.'],
        r'Keeping the wrong ends: write the first two and last two terms out to see exactly what survives.'),
    'Counting solutions on a graph': X(
        r'An equation $f(x) = c$ has as many solutions as there are crossings between the graph of $f$ and the horizontal line $y = c$. So sketch the graph, built by shifting, stretching and folding a simple one, then slide the line up and down. The answer usually changes at the turning points, so check those heights carefully.',
        [r'Absolute values inside absolute values, or a piecewise function.',
         r'"For how many values of $c$ does the equation have exactly $n$ solutions?"'],
        r'Missing a crossing at a corner of the graph, where the line just touches.'),
    # -- Level 5 ---------------------------------------------------------------
    'Floor equations': X(
        r'$\lfloor x \rfloor$ is the largest whole number at most $x$. Writing $\lfloor x \rfloor = n$ turns the floor into an inequality, $n \le x < n + 1$, and the fractional part $x - n$ is between $0$ and $1$. Usually you substitute $x = n + f$, find which whole numbers $n$ are possible, then solve for $f$ in each case.',
        [r'An equation with $\lfloor x \rfloor$ and $x$ itself.',
         r'"How many real $x$" with a floor or a fractional part.'],
        r'Forgetting the bound $0 \le f < 1$, which is what limits $n$.'),
    'AM-GM with a split term': X(
        r'For positive numbers, the average is at least the geometric mean: $\frac{a + b}{2} \ge \sqrt{ab}$, with equality when $a = b$. To find a minimum, split the expression into pieces whose product is constant. For $x + \frac{4}{x^2}$, use $\frac{x}{2} + \frac{x}{2} + \frac{4}{x^2}$: the product of the three pieces is $1$.',
        [r'Minimize a sum of positive terms whose product does not depend on the variable.',
         r'Powers of $x$ in the top and the bottom.'],
        r'Using AM-GM when equality cannot happen. Then the bound is true but not the minimum.'),
    'A polynomial as a product of its roots': X(
        r'A polynomial with leading coefficient $1$ and roots $a$, $b$, $c$ is $(x - a)(x - b)(x - c)$. Plugging in a clever $x$ turns a question about the roots into arithmetic: $P(1) = (1 - a)(1 - b)(1 - c)$, and $P(-1)$ gives $(1 + a)(1 + b)(1 + c)$ up to a sign.',
        [r'A product like $(1 - a)(1 - b)(1 - c)$ over the roots.',
         r'You know the polynomial but not its roots.'],
        r'Signs: $(1 + a)$ is $-(-1 - a)$, so an odd number of factors flips the sign.'),
    'Logarithms as one unknown': X(
        r'$\log_x y$ and $\log_y x$ are reciprocals. So an equation with both becomes an equation in one unknown $t = \log_x y$, often a quadratic. Solve for $t$, then go back to exponents: $\log_x y = t$ means $y = x^t$.',
        [r'Logs to base $x$ and base $y$ appear together.',
         r'Unknowns are in both the base and the argument.'],
        r'Forgetting the conditions: a base must be positive and not $1$.'),
    'Functional equations': X(
        r'When a rule ties $f(x)$ to $f$ of something else, such as $f(\frac1x)$, substitute that something else into the rule. You get a second equation with the same two unknowns, $f(x)$ and $f(\frac1x)$, and can solve the pair like any linear system. Try $x \to \frac1x$, $x \to -x$ and $x \to 1 - x$ first.',
        [r'An equation with $f(x)$ and $f$ of a simple change of $x$.',
         r'Asked for one value, like $f(2)$, but the rule mixes two inputs.'],
        r'Plugging in numbers too early. Keep $x$ general until you have both equations.'),
    # -- Level 6 ---------------------------------------------------------------
    'Systems in the sum and product': X(
        r'When swapping $x$ and $y$ leaves a system unchanged, write it in terms of $s = x + y$ and $p = xy$. Expressions like $x^2 + y^2 = s^2 - 2p$ and $x^3 + y^3 = s^3 - 3ps$ make the system much smaller. Once you have $s$ and $p$, $x$ and $y$ are the roots of $t^2 - st + p = 0$.',
        [r'A symmetric system in two unknowns with squares or cubes.',
         r'The question asks for $x + y$ or $xy$ directly.'],
        r'Accepting a pair $(s, p)$ that gives no real $x$ and $y$: check that $s^2 - 4p \ge 0$.'),
    'Remainders of polynomials': X(
        r'Dividing $P(x)$ by $x - a$ leaves the remainder $P(a)$. Dividing by a quadratic leaves a remainder of degree at most $1$, so write it as $mx + n$ with unknowns, then plug in the roots of the divisor: each root gives one equation for $m$ and $n$. This finds a remainder without any long division.',
        [r'The remainder when one polynomial is divided by another.',
         r'Values like $P(1)$ and $P(2)$ are given, and a remainder is asked for.'],
        r'Giving the remainder too high a degree: it is always lower than the divisor.'),
    'Coefficients with the binomial theorem': X(
        r'$(a + b)^n$ is the sum of $\binom{n}{k} a^{n - k} b^k$. To pick out the coefficient of one power of $x$, find which $k$ gives that power, then compute that one term. If $a$ or $b$ has a number in front, raise that number to the power too.',
        [r'"What is the coefficient of $x^5$ in" a power of a binomial.',
         r'A sum of binomial coefficients times powers of a number.'],
        r'Raising only the $x$ to the power and leaving out the coefficient, as in $(2x)^3 = 8x^3$.'),
    'Taking the log of both sides': X(
        r'When the unknown is in both the base and the exponent, as in $x^{\log x} = 100x$, take a log of both sides. The powers come down and you get an equation in $\log x$, often a quadratic. If the question asks for the product of the solutions, add the values of $\log x$ instead of finding each $x$.',
        [r'An unknown raised to a power that also contains it.',
         r'The product of all solutions is asked for.'],
        r'Dividing by $\log x$ and losing the solution $x = 1$.'),
    'Arithmetic meets geometric': X(
        r'Three terms of an arithmetic sequence are best written $a - d$, $a$, $a + d$, which makes their sum simply $3a$. Three numbers $p$, $q$, $r$ are geometric exactly when $q^2 = pr$. A problem that moves between the two kinds gives one equation from each, and the symmetric form keeps them short.',
        [r'Numbers in an arithmetic sequence become geometric after a change.',
         r'Two kinds of sequence in one problem.'],
        r'Forgetting that the ratio can be negative, or that $d$ can be $0$.'),
    # -- Level 7 ---------------------------------------------------------------
    "Newton's sums": X(
        r"For a polynomial, let $p_k$ be the sum of the $k$th powers of its roots. Newton's sums link $p_1, p_2, p_3, \ldots$ to the coefficients: each new $p_k$ comes from the earlier ones and the coefficients. For $x^3 + ax^2 + bx + c$, $p_1 = -a$, $p_2 = -a p_1 - 2b$, and $p_3 = -a p_2 - b p_1 - 3c$.",
        [r'The sum of squares or cubes of the roots of a cubic or higher.',
         r'Power sums are given and the polynomial is asked for.'],
        r'Mixing up the signs of the coefficients. Start from $p_1 = -a$ and check each step on a small example.'),
    'Polar form of a complex number': X(
        r'A complex number is a point with a length and an angle. Multiplying two of them multiplies the lengths and adds the angles, so the $n$th power multiplies the angle by $n$. That makes powers easy: $z^n$ is real when its angle is a multiple of $180^\circ$, and positive real when it is a multiple of $360^\circ$.',
        [r'A high power of a complex number.',
         r'Roots of $z^n = $ a number, spread evenly around a circle.'],
        r'Reading the angle from the wrong quadrant: draw the point before naming its angle.'),
    'Telescoping products': X(
        r'In a product like $\prod (1 - \frac{1}{k^2})$, factor each term: $\frac{(k - 1)(k + 1)}{k \cdot k}$. Now the factors cancel diagonally between neighboring terms, and only a few at the ends survive. Writing out the first two and last two terms shows exactly which ones.',
        [r'A long product of fractions with consecutive numbers.',
         r'Each factor is $1$ plus or minus a simple fraction.'],
        r'Assuming the product cancels to $1$ or to the first term. Write the ends out.'),
    'Cauchy-Schwarz': X(
        r'For two lists of numbers, $(a_1 b_1 + a_2 b_2 + \cdots)^2 \le (a_1^2 + a_2^2 + \cdots)(b_1^2 + b_2^2 + \cdots)$. It bounds a linear expression when a sum of squares is fixed, or bounds a sum of squares when a linear sum is fixed. Equality holds when the two lists are proportional, which is also how you find where the extreme happens.',
        [r'A sum of squares is fixed and a linear expression should be as large as possible.',
         r'A sum like $\frac{a^2}{x} + \frac{b^2}{y}$ is to be made small.'],
        r'Not checking that the proportional case is allowed by the other conditions.'),
    'Sums of floors': X(
        r'To add $\lfloor \sqrt{1} \rfloor + \lfloor \sqrt{2} \rfloor + \cdots$, group the terms by the value the floor takes. The floor of $\sqrt{k}$ equals $n$ for $2n + 1$ values of $k$, so the sum becomes a short sum of $n(2n + 1)$. The last group is usually cut short, so count it by itself.',
        [r'A long sum of floors of a simple function.',
         r'The floor takes the same value on long runs of inputs.'],
        r'Counting the last group as a full one.'),
    # -- Level 8 ---------------------------------------------------------------
    'Roots of unity as a polynomial': X(
        r'The $n$th roots of unity are the roots of $x^n - 1$, so $x^n - 1 = \prod (x - \omega^k)$. Plugging in a chosen value of $x$ turns a product over all the roots into one number. Sums of $\frac{1}{a - \omega^k}$ come from the derivative, or from building a new polynomial whose roots are $a - \omega^k$.',
        [r'A product or sum over all $n$th roots of unity.',
         r'$\omega$ with $\omega^n = 1$ and $\omega \ne 1$.'],
        r'Forgetting the root $\omega^0 = 1$ when the product should skip it.'),
    'The roots of unity filter': X(
        r'If $\omega$ is a cube root of unity, then $1 + \omega^k + \omega^{2k}$ is $3$ when $3$ divides $k$ and $0$ otherwise. So averaging $P(1)$, $P(\omega)$ and $P(\omega^2)$ keeps exactly the coefficients of powers divisible by $3$. The same works for any $n$ with the $n$th roots of unity.',
        [r'The sum of every third (or fourth) binomial coefficient.',
         r'Counting subsets whose size or sum is a multiple of $3$.'],
        r'Simplifying $1 + \omega$ wrongly: it equals $-\omega^2$.'),
    'Building a polynomial from its values': X(
        r'If $P(k) = \frac{1}{k}$ for $k = 1, \ldots, n$, then $Q(x) = xP(x) - 1$ is a polynomial with roots $1, \ldots, n$. So $Q(x) = c(x - 1)\cdots(x - n)$, and plugging in $x = 0$ finds $c$. Then any value of $P$ follows. The trick is to choose $Q$ so its roots are the values you know.',
        [r'A polynomial of degree $n$ is given at $n + 1$ points by a simple rule.',
         r'The value at one more point is asked for.'],
        r'Getting the degree of $Q$ wrong: it is one more than the degree of $P$ when you multiply by $x$.'),
    'Recursions hidden in a system': X(
        r'If $S_n = ax^n + by^n$, then $S_{n+1} = (x + y)S_n - xy \cdot S_{n-1}$, because $x$ and $y$ are roots of $t^2 - (x + y)t + xy$. So given four values like $S_1, S_2, S_3, S_4$, you can solve for $x + y$ and $xy$ from the recursion, and then find $S_5$, without ever finding $a$, $b$, $x$ or $y$.',
        [r'Four equations like $ax + by = 3$, $ax^2 + by^2 = 7$ and so on.',
         r'The next value in the pattern is asked for.'],
        r'Trying to solve for all four unknowns, which is long and often impossible by hand.'),
    'A system that is really a picture': X(
        r'$x^2 + xy + y^2$ is the law of cosines with a $120^\circ$ angle: it is the square of the side opposite that angle in a triangle with sides $x$ and $y$. Three such equations describe three triangles sharing a point, fitting into one bigger triangle. Then the quantity asked for, like $xy + yz + zx$, is an area in disguise.',
        [r'Three equations of the form $x^2 + xy + y^2 = $ a number.',
         r'A symmetric expression is asked for, not the unknowns.'],
        r'Missing the angle: $x^2 - xy + y^2$ is the $60^\circ$ case, not $120^\circ$.'),
}


NUMBER_THEORY = {
    # -- Level 1 ---------------------------------------------------------------
    'Divisibility rules': X(
        r'Each rule comes from place value. Since $10$ leaves remainder $1$ when divided by $3$ or $9$, a number leaves the same remainder as its digit sum. Since $100$ is a multiple of $4$, only the last two digits matter for $4$. Since $10$ is $1$ less than $11$, the digits alternate in sign for $11$. For a bigger divisor, split it into parts with no common factor and test each part.',
        [r'A missing digit must make a number divisible by something.',
         r'Divisibility by $6$, $12$, $15$, $18$ or $36$.'],
        r'Splitting a test into parts that share a factor: divisible by $2$ and by $4$ does not mean divisible by $8$.'),
    'Knowing your primes': X(
        r'A prime has exactly two divisors, $1$ and itself, so $1$ is not prime, and $2$ is the only even one. To test whether $n$ is prime, you only need to try primes up to $\sqrt{n}$: if $n$ had two factors both bigger than $\sqrt{n}$, their product would be bigger than $n$. Knowing the $25$ primes below $100$ by heart saves time on almost every paper.',
        [r'"How many primes" between two numbers, or a sum of primes.',
         r'A number must be checked for being prime.'],
        r'Counting $1$ as a prime, or forgetting that $2$ is one.'),
    'Prime factorization': X(
        r'Every whole number above $1$ breaks into primes in exactly one way. Written as prime powers, like $360 = 2^3 \cdot 3^2 \cdot 5$, a number shows everything about its divisors: $a$ divides $b$ exactly when each prime has an exponent in $a$ no bigger than in $b$. Most number theory problems start with this one step.',
        [r'Questions about divisors, multiples, squares or the gcd.',
         r'A product of several numbers must be a square or a cube.'],
        r'Stopping too early: $12 = 4 \cdot 3$ is not finished until $4$ is $2^2$.'),
    'Remainders': X(
        r'Dividing $n$ by $d$ gives $n = dq + r$, where the remainder $r$ is from $0$ to $d - 1$. Anything that repeats with period $d$, like days of the week, beads in a pattern or seats around a table, depends only on the remainder. So find where you are in one cycle instead of counting through all of them.',
        [r'A pattern repeats and you need the $100$th item.',
         r'A day of the week many days from now.'],
        r'A remainder of $0$ means the last item of the cycle, not the first.'),
    'Place value': X(
        r'A two-digit number with digits $a$ and $b$ is $10a + b$, and its reversal is $10b + a$. Their difference is $9(a - b)$ and their sum is $11(a + b)$, which explains many puzzles at once. The digits are whole numbers from $0$ to $9$, and the first digit is not $0$, which keeps the number of cases small.',
        [r'A number and its reversal.',
         r'A condition on the digits of an unknown number.'],
        r'Forgetting that a leading digit cannot be $0$.'),
    # -- Level 2 ---------------------------------------------------------------
    'GCD and LCM from primes': X(
        r'Write both numbers as prime powers. The gcd takes the smaller exponent of each prime, the lcm the larger. Since each prime contributes the smaller and the larger exponent once each, $\gcd(a, b) \cdot \mathrm{lcm}(a, b) = ab$. That identity finds a missing number when three of the four are known.',
        [r'Two events repeat and you want when they next happen together.',
         r'The gcd or lcm and one number are given.'],
        r'The product rule $\gcd \cdot \mathrm{lcm} = ab$ holds for two numbers, not for three.'),
    'Odd and even': X(
        r'Odd plus odd is even, odd times odd is odd, and anything times an even number is even. So a product is odd only when every factor is odd, and a sum is odd exactly when it has an odd number of odd terms. Checking parity is a fast way to rule out answers before computing anything.',
        [r'A sum or product of many numbers, and only whether it is odd matters.',
         r'An answer choice can be ruled out because it has the wrong parity.'],
        r'Assuming $n^2$ and $n$ can have different parity. They never do.'),
    'Terminating and repeating decimals': X(
        r'A fraction in lowest terms is a terminating decimal exactly when its denominator has no prime factors other than $2$ and $5$, because only then can it be scaled to a power of $10$. Every other fraction repeats. A repeating block of length $k$ is the block over $k$ nines: $0.\overline{27} = \frac{27}{99} = \frac{3}{11}$.',
        [r'"For how many $n$ is $\frac{1}{n}$ a terminating decimal?"',
         r'A repeating decimal must be written as a fraction.'],
        r'Testing the denominator before reducing the fraction: $\frac{3}{6}$ terminates although $6$ has a $3$.'),
    'Counting divisors': X(
        r'A divisor of $2^3 \cdot 3^2$ picks an exponent of $2$ from $0$ to $3$ and an exponent of $3$ from $0$ to $2$, so there are $4 \cdot 3 = 12$ of them. In general, add $1$ to each exponent and multiply. To count only some divisors, limit the choices: an odd divisor takes exponent $0$ for $2$, and a square divisor takes only even exponents.',
        [r'"How many divisors" or "how many factors" of a number.',
         r'Only the odd, even, square or multiple-of-$k$ divisors are wanted.'],
        r'Multiplying the exponents instead of the exponents plus one.'),
    'Recognizing squares and cubes': X(
        r'A number is a perfect square exactly when every exponent in its prime factorization is even, and a cube when every exponent is a multiple of $3$. To make a number a square with the smallest multiplier, multiply by one more copy of each prime with an odd exponent.',
        [r'The smallest $k$ that makes $kn$ a square or a cube.',
         r'Whether a product is a perfect power.'],
        r'Using the digits or the size of a number to judge whether it is a square, instead of its prime exponents.'),
    # -- Level 3 ---------------------------------------------------------------
    'Units digits and cycles': X(
        r'The last digit of a product depends only on the last digits of the factors. So the units digits of $2, 2^2, 2^3, \ldots$ run $2, 4, 8, 6$ and then repeat. Every digit cycles with length $1$, $2$ or $4$. To find the last digit of a huge power, divide the exponent by the cycle length and use the remainder.',
        [r'The units digit of a large power or of a sum of powers.',
         r'A huge number like $7^{2024}$ appears.'],
        r'A remainder of $0$ means the last place in the cycle: $2^4$ ends in $6$, not $2$.'),
    'Trailing zeros': X(
        r'Each zero at the end of a number is one factor of $10 = 2 \cdot 5$. In $n!$ there are far more twos than fives, so count the fives: one for each multiple of $5$ up to $n$, one more for each multiple of $25$, and so on. So $100!$ ends in $20 + 4 = 24$ zeros.',
        [r'"How many zeros at the end of" a factorial or a product.',
         r'The last nonzero digit of a factorial.'],
        r'Counting a multiple of $25$ only once.'),
    'Numbers in other bases': X(
        r'In base $b$, the places are $1, b, b^2, \ldots$ instead of $1, 10, 100$. So $213_5 = 2 \cdot 25 + 1 \cdot 5 + 3 = 58$. To convert from base $10$, divide by $b$ again and again; the remainders are the digits, read from the last one up. Every digit must be smaller than the base, which often pins down an unknown base.',
        [r'A number written with a small subscript base.',
         r'An unknown base $b$ in an equation.'],
        r'Writing a digit equal to the base, like a $5$ in base $5$.'),
    'Factor pairs that solve an equation': X(
        r'When an equation in whole numbers can be arranged as a product equal to a number, like $(x - 3)(y + 2) = 12$, the factors must be a factor pair of that number. That turns an equation with infinitely many real solutions into a short list of cases. Remember the negative pairs if the unknowns can be negative.',
        [r'Two unknown integers multiplied together.',
         r'"How many ordered pairs of integers" satisfy an equation.'],
        r'Missing pairs: both $(2, 6)$ and $(6, 2)$ count when the pairs are ordered.'),
    'Factor first, then test': X(
        r'Before asking what divides $n^3 - n$, factor it: $(n - 1)n(n + 1)$ is three consecutive integers, so it is always divisible by $6$. Factoring also helps with primes: a product of two whole numbers above $1$ is never prime, so if a factored expression is prime, one factor must be $1$.',
        [r'"For how many $n$ is this expression prime?"',
         r'"What is the largest number that always divides" an expression.'],
        r'Forgetting the case where a factor is $1$ or $-1$.'),
    'Parity to rule out cases': X(
        r'Look at whether each side of an equation is odd or even before testing numbers. If the left side is always odd and the right side always even, there are no solutions. With primes, parity is especially strong: an odd sum of two primes forces one of them to be $2$.',
        [r'An equation in integers with squares or primes.',
         r'A sum of two primes equals an odd number.'],
        r'Forgetting that $2$ is the only even prime, so it is the special case.'),
    # -- Level 4 ---------------------------------------------------------------
    'Arithmetic with remainders': X(
        r'Remainders can be added and multiplied: to find the remainder of a product, multiply the remainders and reduce. Reduce early and often to keep numbers small, and use negative remainders when they are simpler, since $99$ is $-1$ modulo $100$. Dividing is the exception: you can divide only by a number with no factor in common with the modulus.',
        [r'The remainder of a large product or sum.',
         r'A number like $n - 1$ or $n + 1$ appears in a power.'],
        r'Dividing both sides by a number that shares a factor with the modulus.'),
    'Linear equations in integers': X(
        r'$ax + by = c$ has whole-number solutions exactly when $\gcd(a, b)$ divides $c$. Once you have one solution, every other one comes from stepping $x$ by $\frac{b}{d}$ and $y$ by $-\frac{a}{d}$, where $d$ is the gcd. Then counting solutions in a range is counting steps.',
        [r'Stamps, coins or tickets of two prices that add to a total.',
         r'"How many ways" to make an amount with two sizes.'],
        r'Stepping by $b$ instead of $\frac{b}{d}$ and missing solutions.'),
    'Conditions on a GCD and an LCM': X(
        r'If $\gcd(a, b) = d$, write $a = dx$ and $b = dy$ where $x$ and $y$ share no factor. Then $\mathrm{lcm}(a, b) = dxy$. Another way is to work prime by prime: for each prime, the two exponents must have a given minimum and maximum, and you can count the choices for each prime separately and multiply.',
        [r'The gcd and lcm of unknown numbers are given.',
         r'"How many pairs have this gcd and lcm?"'],
        r'Forgetting that $x$ and $y$ must share no factor.'),
    'Digit sums': X(
        r'Since $10$ leaves remainder $1$ when divided by $9$, every number leaves the same remainder as its digit sum. So digit sums go up and down with the number modulo $9$. When you add numbers, each carry turns a $10$ in one place into a $1$ in the next, which makes the digit sum $9$ smaller.',
        [r'A digit sum of a large number or of a sum.',
         r'A number and its digit sum are related by an equation.'],
        r'Assuming the digit sum of a sum is the sum of the digit sums, which fails when there are carries.'),
    'Squares that differ by a given number': X(
        r'$a^2 - b^2 = (a - b)(a + b)$, and $a - b$ and $a + b$ have the same parity. So $n$ is a difference of two squares exactly when it splits into two factors of the same parity. That works for odd numbers and multiples of $4$, but never for a number $2$ more than a multiple of $4$.',
        [r'"Which numbers are a difference of two squares?"',
         r'Two squares that differ by a given number.'],
        r'Counting a factor pair with different parity, which gives no whole-number answer.'),
    # -- Level 5 ---------------------------------------------------------------
    'Chinese remainder theorem': X(
        r'If the moduli share no factor, knowing the remainders of a number for each modulus fixes its remainder for their product. To find it, list the numbers with the right remainder for the larger modulus and test them against the other one. For example, remainder $2$ mod $3$ and remainder $3$ mod $5$ gives $8$ mod $15$.',
        [r'A number with given remainders for two or three moduli.',
         r'Soldiers in rows of $3$, $5$ and $7$ with some left over.'],
        r'Using moduli that share a factor: then the remainders may contradict each other.'),
    'Sum and product of the divisors': X(
        r'The sum of the divisors of $p^a q^b$ is $(1 + p + \cdots + p^a)(1 + q + \cdots + q^b)$, because expanding the product lists every divisor once. For the product of all divisors, pair each divisor $d$ with $\frac{n}{d}$: each pair multiplies to $n$, so the product is $n$ raised to half the number of divisors.',
        [r'The sum of all divisors of a number.',
         r'The product of all divisors of a number.'],
        r'For a square, the middle divisor $\sqrt{n}$ pairs with itself, which the formula already handles.'),
    'Prime powers in a factorial': X(
        r'To find how many times a prime $p$ divides $n!$, add $\lfloor \frac{n}{p} \rfloor + \lfloor \frac{n}{p^2} \rfloor + \cdots$. Each multiple of $p$ gives one factor, each multiple of $p^2$ gives one more, and so on. For a fraction of factorials, like a binomial coefficient, subtract the counts.',
        [r'The highest power of a prime that divides a factorial.',
         r'Whether a prime divides a binomial coefficient.'],
        r'Stopping after the first term and missing the extra factors from $p^2$, $p^3$, and so on.'),
    'The Euclidean algorithm on expressions': X(
        r'$\gcd(a, b) = \gcd(a, b - ka)$ for any $k$, because the common divisors do not change. With expressions, keep subtracting multiples until one side is a constant: $\gcd(n^2 + 1, n + 1) = \gcd(2, n + 1)$. Then only the divisors of that constant are possible.',
        [r'The gcd of two expressions in $n$.',
         r'"For how many $n$ is this fraction in lowest terms?"'],
        r'Subtracting a multiple that is not a whole number or whole expression.'),
    'Trapping a square between two others': X(
        r'No perfect square lies strictly between $n^2$ and $(n + 1)^2$. So if an expression is bigger than one square and smaller than the next, it cannot be a square. Remainders help too: a square leaves only $0$ or $1$ when divided by $3$ or by $4$.',
        [r'"For which $n$ is this expression a perfect square?"',
         r'An expression very close to a square, like $n^2 + 3n$.'],
        r'Not checking the small values of $n$ by hand, where the trap may not yet work.'),
    # -- Level 6 ---------------------------------------------------------------
    'Counting multiples with overlaps': X(
        r'From $1$ to $N$ there are $\lfloor \frac{N}{d} \rfloor$ multiples of $d$. To count numbers divisible by $a$ or $b$, add the two counts and subtract the multiples of $\mathrm{lcm}(a, b)$, which were counted twice. This is inclusion and exclusion, and it extends to three or more divisors.',
        [r'"How many numbers up to $N$ are divisible by $3$ or $5$?"',
         r'"Divisible by neither."'],
        r'Subtracting the multiples of $ab$ instead of the lcm when $a$ and $b$ share a factor.'),
    'The last three digits of a power': X(
        r'The last three digits are the remainder modulo $1000$. Square repeatedly and reduce each time to reach a high power quickly. Or split: $1000 = 8 \cdot 125$, so find the remainder modulo $8$ and modulo $125$ separately and combine them with the Chinese remainder theorem.',
        [r'The last two or three digits of a huge power.',
         r'A power tower.'],
        r'Reducing the exponent modulo $1000$; the exponent follows a different cycle.'),
    'Equations in the digits': X(
        r'A condition on digits, like "the number is $11$ times the sum of its digits", is an equation: $100a + 10b + c = 11(a + b + c)$. Simplify it, then use the limits that each digit is from $0$ to $9$ and that remainders must match. Usually only a few cases survive.',
        [r'A number described by a property of its digits.',
         r'"How many three-digit numbers" have a digit relation.'],
        r'Forgetting that the first digit cannot be $0$.'),
    'Divisors of a square': X(
        r'$\frac{1}{x} + \frac{1}{y} = \frac{1}{n}$ rearranges to $(x - n)(y - n) = n^2$. So each solution matches a divisor of $n^2$. The divisors of $n^2$ pair up as $d$ and $\frac{n^2}{d}$, one below $n$ and one above, with $n$ itself in the middle.',
        [r'Equations with $\frac1x + \frac1y$.',
         r'The divisors of $n^2$ that are less than $n$.'],
        r'Forgetting the middle divisor $n$, which pairs with itself.'),
    'The length of a repeating block': X(
        r'The decimal of $\frac{1}{n}$, for $n$ with no factor $2$ or $5$, repeats with a block of length $k$ where $k$ is the smallest number with $n$ dividing $10^k - 1$. So to find the denominators with a given block length, factor $9$, $99$, $999$, $9999$ and so on.',
        [r'The length of the repeating part of a decimal.',
         r'"For how many $n$ does $\frac1n$ repeat every $k$ digits?"'],
        r'Counting a denominator whose block is shorter: $k$ is the smallest length that works.'),
    # -- Level 7 ---------------------------------------------------------------
    "Fermat's little theorem and Euler's theorem": X(
        r'If $p$ is prime and does not divide $a$, then $a^{p-1}$ leaves remainder $1$ when divided by $p$. More generally, $a^{\varphi(n)}$ leaves remainder $1$ modulo $n$ when $a$ and $n$ share no factor, where $\varphi(n)$ counts the numbers up to $n$ with no common factor with $n$. So exponents can be reduced modulo $\varphi(n)$.',
        [r'A remainder of a huge power modulo a prime or a small number.',
         r'A power tower modulo something.'],
        r'Using it when the base and modulus share a factor.'),
    'Counting numbers with no common factor': X(
        r'$\varphi(n)$ counts the numbers from $1$ to $n$ that share no factor with $n$. For $n = p^a q^b$, multiply $n$ by $1 - \frac1p$ and by $1 - \frac1q$. It also counts the fractions in lowest terms with denominator $n$ between $0$ and $1$.',
        [r'"How many numbers up to $n$ are relatively prime to $n$?"',
         r'Fractions in lowest terms with a given denominator.'],
        r'Forgetting a prime factor of $n$.'),
    'Bounding the unknowns': X(
        r'In an equation with several positive integers, put them in order, say $a \le b \le c$. Then the smallest one cannot be too large, since otherwise the others would make the equation too big. With $a$ limited to a few values, each case has fewer unknowns and can be finished by factoring.',
        [r'Equations like $\frac1a + \frac1b + \frac1c = 1$.',
         r'A symmetric equation in several positive integers.'],
        r'Forgetting to count the orders back in when the question asks for ordered solutions.'),
    'Reading one base as another': X(
        r'Numbers written with only the digits $0$ and $1$ in base $3$ grow in the same order as the binary numbers. So the $n$th such number comes from writing $n$ in binary and reading those digits in base $3$. When the same number is written in two bases, comparing place values limits the digits.',
        [r'A list of numbers using only certain digits in some base.',
         r'The same number written in two bases.'],
        r'Reading the binary digits in base $10$ instead of base $3$.'),
    'Divisors of a factorial': X(
        r'Write the factorial as prime powers using the floor sums. Then a divisor is a choice of exponent for each prime. A square divisor takes even exponents, a cube divisor multiples of $3$, so count the choices for each prime and multiply.',
        [r'The number of square or cube divisors of a factorial.',
         r'Products of factorials, like $1! \cdot 2! \cdots 9!$.'],
        r'Miscounting the exponent of a prime in a product of many factorials.'),
    # -- Level 8 ---------------------------------------------------------------
    'The order of a number': X(
        r'The order of $a$ modulo $n$ is the least $k$ with $a^k$ leaving remainder $1$. If $a^m$ leaves remainder $1$ too, then the order divides $m$. That is a strong restriction: for example, if a prime $p$ divides $n^4 + 1$, the order of $n$ modulo $p$ is $8$, which must divide $p - 1$.',
        [r'Primes that divide expressions like $n^4 + 1$.',
         r'The least power of a number that leaves remainder $1$.'],
        r'Assuming the order is $p - 1$; it only divides $p - 1$.'),
    'Lifting the exponent': X(
        r'For an odd prime $p$ dividing $a - b$ but not $a$ or $b$, the exponent of $p$ in $a^n - b^n$ is its exponent in $a - b$ plus its exponent in $n$. That tells you exactly how many factors of $p$ a huge expression has. The prime $2$ has its own version and must be handled separately.',
        [r'The largest power of a prime dividing $a^n - b^n$.',
         r'Huge exponents and a question about divisibility.'],
        r'Using the odd-prime rule for $p = 2$.'),
    'Solving a congruence one prime power at a time': X(
        r'To solve a congruence modulo $n$, split $n$ into prime powers and solve modulo each one. The number of solutions modulo $n$ is the product of the numbers of solutions. To go from modulo $p$ to modulo $p^2$, write $x + pt$ and solve for $t$.',
        [r'"How many $x$ less than $n$ satisfy" a polynomial congruence.',
         r'A modulus that is a product of several primes.'],
        r'Adding the numbers of solutions instead of multiplying.'),
    'Sums of two squares': X(
        r'An odd prime is a sum of two squares exactly when it is $1$ more than a multiple of $4$. Products of sums of two squares are again sums of two squares: $(a^2 + b^2)(c^2 + d^2) = (ac - bd)^2 + (ad + bc)^2$. So a number is a sum of two squares when each prime $3$ more than a multiple of $4$ appears to an even power.',
        [r'Which numbers can be written as $a^2 + b^2$.',
         r'Lattice points on a circle $x^2 + y^2 = n$.'],
        r'Forgetting the signs and orders when counting lattice points.'),
    'Divisor conditions, prime by prime': X(
        r'If $n = p^a q^b$, it has $(a + 1)(b + 1)$ divisors. A condition on the number of divisors becomes an equation in the exponents. Settle each prime separately, then multiply the counts. This works for conditions like "$n^2$ has three times as many divisors as $n$".',
        [r'A condition on how many divisors a number or its power has.',
         r'"How many numbers have exactly $k$ divisors?"'],
        r'Forgetting that a prime can appear with exponent $0$.'),
}


COUNTING = {
    # -- Level 1 ---------------------------------------------------------------
    'How many numbers are in a list': X(
        r'From $a$ to $b$ with both ends included, there are $b - a + 1$ whole numbers: the subtraction counts the gaps, and the extra $1$ counts the first number. For a list that steps by $d$, divide every term by $d$ or shift the list so it starts at $1$; then it is a plain count.',
        [r'"How many numbers are in the list $13, 17, 21, \ldots, 101$?"',
         r'Pages, seats or years from one number to another.'],
        r'Forgetting the $+1$, which is called a fencepost error.'),
    'The multiplication principle': X(
        r'If one choice can be made in $m$ ways and then a second in $n$ ways, the two together can be made in $mn$ ways. This counts license plates, outfits and numbers with digit rules. When the choices have rules, fill the most restricted place first, since its choices do not depend on the others.',
        [r'Codes, plates, menus or numbers built one place at a time.',
         r'A first digit that cannot be $0$, or a last digit that must be even.'],
        r'Filling the free places first, so the rules later depend on what was chosen.'),
    'Putting objects in order': X(
        r'$n$ different objects can be lined up in $n! = n(n - 1)\cdots 1$ orders: $n$ choices for the first place, $n - 1$ for the next, and so on. To fill only $k$ places, stop after $k$ factors. This is the count of ordered arrangements, where swapping two objects gives a new result.',
        [r'People in a line, books on a shelf, finishing orders in a race.',
         r'First, second and third place out of a group.'],
        r'Using $n!$ when only $k$ places are filled.'),
    'Probability as a fraction': X(
        r'When every outcome is equally likely, the probability of an event is the number of outcomes in it divided by the total number of outcomes. With two dice, draw the $36$ results as a $6$ by $6$ table and count the cells you want. Most early probability is careful counting.',
        [r'Dice, coins, cards or spinners.',
         r'"What is the probability that the sum is $7$?"'],
        r'Treating outcomes as equally likely when they are not: a sum of $7$ is more likely than a sum of $2$.'),
    'Organized lists': X(
        r'When there is no formula, list the possibilities in a fixed order, such as smallest first, so nothing is missed or repeated. Often a pattern appears after a few rows and you can count the rest without writing them. A good order also makes it easy to check the list at the end.',
        [r'Small cases with several rules at once.',
         r'"How many ways" with numbers small enough to write down.'],
        r'Listing in a random order and counting the same case twice.'),
    # -- Level 2 ---------------------------------------------------------------
    'Choosing a group': X(
        r'$\binom{n}{k}$ counts the ways to choose $k$ objects from $n$ when order does not matter. It equals the number of ordered choices, $n(n - 1)\cdots(n - k + 1)$, divided by $k!$, since each group can be ordered in $k!$ ways. Ask: would swapping two of the choices give something new? If not, use a combination.',
        [r'Committees, teams, handshakes or subsets.',
         r'Choosing which $k$ of $n$ places get a mark.'],
        r'Using an ordered count for a group, so each group is counted $k!$ times.'),
    'Counting the opposite': X(
        r'"At least one" usually has many cases but only one opposite: none. So count all outcomes and subtract the ones with none. The same works for probability: the probability of an event and of its opposite add to $1$.',
        [r'"At least one", "not all", or "at least two".',
         r'The direct count would need many cases.'],
        r'Taking the opposite of "at least two" to be "none"; it is "none or one".'),
    'Several draws in a row': X(
        r'For draws one after another, multiply the probabilities along the way. Without replacement, the totals shrink: after one red marble is taken, there is one fewer red and one fewer marble. When an event can happen in separate ways, find each one and add.',
        [r'Marbles or cards drawn one at a time.',
         r'"With replacement" or "without replacement".'],
        r'Forgetting to change the totals when nothing is put back.'),
    'The pigeonhole principle': X(
        r'If more than $n$ objects go into $n$ boxes, some box gets at least two. To use it, picture the unluckiest case, where everything spreads out as much as possible, then add one more object. The skill is deciding what the boxes are: colors, remainders or pairs that add to a target.',
        [r'"How many must you take to be sure" of something.',
         r'Socks, colors, birthdays or remainders.'],
        r'Answering with the unluckiest case itself instead of one more than it.'),
    'Words with repeated letters': X(
        r'If some letters repeat, swapping two equal letters gives the same word. So divide $n!$ by the factorial of each letter count. LEVEL has $5$ letters with two L and two E, so $\frac{5!}{2! \cdot 2!} = 30$ arrangements. Arranging equal objects among places is the same as choosing which places they get.',
        [r'Arrangements of a word with repeated letters.',
         r'Sequences with a fixed number of each symbol.'],
        r'Dividing by only one of the repeated groups.'),
    # -- Level 3 ---------------------------------------------------------------
    'Objects kept together or apart': X(
        r'To keep some objects together, glue them into one block, order the blocks, then order the inside of the glued block. To keep objects apart, place the others first, then choose gaps between them for the ones that must not touch. Each gap holds at most one of them.',
        [r'"Must sit together" or "must not sit next to each other".',
         r'Letters or books that stay side by side.'],
        r'Forgetting to order the objects inside the glued block.'),
    'Cases that do not overlap': X(
        r'Split the count into cases by the choice with the most rules, and count each case separately. The cases must not overlap, and together they must cover everything. Then add. A good split makes each case a simple product.',
        [r'A count where one choice changes the rules for the others.',
         r'Numbers with digit rules that depend on another digit.'],
        r'Cases that overlap, so some outcomes are counted twice.'),
    'Probability with combinations': X(
        r'When drawing several objects at once, count the groups you want and divide by all groups, using combinations on both top and bottom. Order does not matter in either, so it cancels. You can also count ordered draws on both top and bottom; the answer is the same as long as you are consistent.',
        [r'Drawing a hand of cards or a group of marbles.',
         r'"What is the probability that exactly two are red?"'],
        r'Counting order on the top but not on the bottom.'),
    'Probability as length or area': X(
        r'When a number is picked at random from an interval, probability is length. With two random numbers, picture them as one random point in a square, and probability is area. Shade the region where the condition holds and divide by the area of the square.',
        [r'"Two numbers are chosen at random between $0$ and $1$."',
         r'Two people arriving at random times.'],
        r'Trying to count outcomes when there are infinitely many.'),
    'Patterns from small cases': X(
        r'When a count is too big to do directly, try $n = 1, 2, 3, 4$ by hand. Look for a pattern, such as doubling or adding the two before. Then test the pattern on one more case and give a reason it keeps working, since a guessed pattern can fail later.',
        [r'A count that depends on $n$, with $n$ large.',
         r'Tilings, staircases or games with many steps.'],
        r'Trusting a pattern from too few cases.'),
    # -- Level 4 ---------------------------------------------------------------
    'Stars and bars': X(
        r'Sharing $n$ identical objects among $k$ people is the same as arranging $n$ stars and $k - 1$ bars in a row; the bars split the stars into $k$ groups. So there are $\binom{n + k - 1}{k - 1}$ ways. If everyone must get at least one, hand out one each first and share what is left.',
        [r'Identical objects into different boxes.',
         r'Whole-number solutions of $x_1 + x_2 + \cdots + x_k = n$.'],
        r'Using it when the objects are different; then each object chooses its box.'),
    'Paths on a grid': X(
        r'A path from one corner of a grid to the other with $a$ steps right and $b$ steps up is a sequence of $a + b$ steps, so choosing which steps go right gives $\binom{a + b}{a}$ paths. To go through a point, multiply the paths to it by the paths from it. To avoid a point, subtract those.',
        [r'Moving only right and up on a grid.',
         r'Paths that must pass through or avoid a point.'],
        r'Counting points instead of steps: a $3$ by $3$ grid of squares has $6$ steps.'),
    'Overlapping groups': X(
        r'For two groups, the total in either is the sum minus the overlap, since the overlap was counted twice. For three groups, subtract the three pairwise overlaps, then add back the part in all three. A Venn diagram keeps the regions straight.',
        [r'"How many students take French or Spanish?"',
         r'Numbers divisible by at least one of several numbers.'],
        r'Forgetting to add back the triple overlap.'),
    'Handshakes and tournaments': X(
        r'Adding up how many hands each person shook counts every handshake twice, so the total is half the sum. In a tournament where each pair plays once, there are $\binom{n}{2}$ games, and with no ties there are as many wins as games. These two facts turn many puzzles into short equations.',
        [r'Handshakes, round-robin tournaments or friendships.',
         r'The total number of wins, games or handshakes.'],
        r'Forgetting to divide by $2$ when adding up from each person.'),
    'Probability when you know something': X(
        r'If you are told that $B$ happened, throw away every outcome outside $B$ and find the probability within what is left. In symbols, $P(A \mid B) = \frac{P(A \text{ and } B)}{P(B)}$. Information changes the sample space, so the answer can be quite different from $P(A)$.',
        [r'"Given that", "if you know that" or "at least one is a boy".',
         r'Tests that are sometimes wrong.'],
        r'Dividing by the whole sample space instead of only the outcomes that fit.'),
    # -- Level 5 ---------------------------------------------------------------
    'Expected value': X(
        r'The expected value is the long-run average: multiply each possible value by its probability and add. It adds across parts: the expected value of a sum is the sum of the expected values, even when the parts depend on each other. This often turns a hard problem into a few easy ones.',
        [r'"On average", "expected number" or "expected winnings".',
         r'A total that is a sum of simpler random amounts.'],
        r'Thinking the expected value must be a possible value; it often is not.'),
    'Counting strings by how they end': X(
        r'To count strings of length $n$ with a rule, split them by their last symbol or last block. Each kind comes from a shorter string with one more step added. That gives a recursion, like $a_n = a_{n-1} + a_{n-2}$, and you can compute up to $n$ from the small cases.',
        [r'Strings with no two $1$s in a row, or no three of a letter together.',
         r'Tilings of a strip.'],
        r'Getting the starting values wrong; check $n = 1$ and $n = 2$ by hand.'),
    'Arrangements around a circle': X(
        r'Around a round table, rotating everyone gives the same seating. Fix one person, and order the rest: $(n - 1)!$. If flipping the table also counts as the same, as with a necklace, divide by $2$ more.',
        [r'People around a round table.',
         r'Beads on a bracelet or necklace.'],
        r'Dividing by $2$ for a table, where left and right are different.'),
    'Symmetry in a probability': X(
        r'If swapping two players or flipping a picture turns each outcome into another equally likely one, then the probabilities on the two sides are equal. So the probability that one beats the other is half of what is left after ties. Symmetry often saves a long count.',
        [r'"Is $A$ more likely than $B$" when the setup treats them alike.',
         r'Two players with the same chances.'],
        r'Forgetting the ties before halving.'),
    "Pascal's triangle": X(
        r"Each entry of Pascal's triangle is the sum of the two above it: $\binom{n}{k} + \binom{n}{k + 1} = \binom{n + 1}{k + 1}$. Row $n$ adds up to $2^n$, and the entries along a diagonal add up to the entry just below and to the side. These rules collapse long sums of binomial coefficients.",
        [r'A sum of several binomial coefficients.',
         r'Paths that branch left or right at each step.'],
        r'Numbering rows from $1$ instead of $0$.'),
    'Choosing the right boxes': X(
        r'Harder pigeonhole problems are about choosing the boxes well: remainders, pairs that sum to a target, or regions of a figure. Once the boxes are set, count how many objects force two into one box. Then show the bound is exact by building an example with one fewer object that avoids it.',
        [r'"Prove that two must" or "what is the smallest number that guarantees".',
         r'Points in a square, numbers with given remainders.'],
        r'Not checking that the bound is exact with an example.'),
    # -- Level 6 ---------------------------------------------------------------
    'Arrangements with several rules': X(
        r'Place the object with the most rules first, so each later choice has a fixed number of options. Split into cases only when a choice changes the options for later ones. For orders where nothing stays in its own place, know the small counts: $1$, $2$, $9$ and $44$ for $2$ to $5$ objects.',
        [r'Seating with several who-cannot-sit-where rules.',
         r'Letters put back into the wrong envelopes.'],
        r'Starting with the free objects, so the counts later depend on earlier choices.'),
    'One-to-one matches': X(
        r'If every object you want to count matches exactly one object of an easier kind, and the other way around, the two counts are equal. For example, choosing $k$ numbers from $1$ to $n$ with no two in a row matches choosing $k$ numbers from $1$ to $n - k + 1$ freely.',
        [r'A count that looks hard but resembles a simpler one.',
         r'Choices with gaps between them.'],
        r'A match that is not one-to-one, so it counts some objects twice.'),
    'Adding up yes-or-no events': X(
        r'To find the expected number of times something happens, give each chance its own yes-or-no variable, find the probability of each, and add them. Expected values add even when the events depend on each other, so no casework is needed.',
        [r'"The expected number of" fixed points, pairs, or runs.',
         r'Many overlapping events.'],
        r'Thinking the events must be independent for the sum to work.'),
    'States of a random process': X(
        r'Name each situation the process can be in, like "one head so far" or "two heads in a row". For each one, write the probability (or expected time) of finishing from there in terms of the next ones. That gives a small system of equations. Merge situations that act the same.',
        [r'A process that repeats until something happens.',
         r'Random walks, games to a target, or flipping until a pattern.'],
        r'Forgetting a state, so the equations do not close up.'),
    'Working back from the result': X(
        r'When you know the result and ask about the cause, list every way the result could have happened, with the probability of each. Then divide the one you care about by the total of the list. This is the conditional probability formula in a form that is easy to use.',
        [r'"Given that the test was positive, what is the probability" of the cause.',
         r'A coin is chosen at random, and then flipped.'],
        r'Answering with the probability of the result given the cause, which is the other way around.'),
    'Regions cut out by inequalities': X(
        r'Draw each condition as a line in the square of possible values; each one keeps the part on one side. The region that fits all of them is a polygon whose area you can find. For example, $|x - y| \le k$ in a unit square is the square minus two corner triangles.',
        [r'Two or three random numbers and inequalities between them.',
         r'Two people arriving at random and meeting.'],
        r'Shading the wrong side of a line.'),
    # -- Level 7 ---------------------------------------------------------------
    'Counting one thing in two ways': X(
        r'Count one set in two different ways and set the counts equal. Choosing $r$ people from $m$ boys and $n$ girls can be counted directly, $\binom{m + n}{r}$, or by how many are boys, $\sum_k \binom{m}{k}\binom{n}{r - k}$. Reading a long sum this way often replaces it with a single number.',
        [r'A long sum of products of binomial coefficients.',
         r'An identity that is hard to prove by algebra.'],
        r'Counting the two sides as different sets by mistake.'),
    'Recursions for a probability': X(
        r'Let $p_n$ be the probability after $n$ steps. Often $p_n = a p_{n-1} + b$. The fixed value $L$ with $L = aL + b$ never changes, and $p_n - L$ gets multiplied by $a$ each step. So $p_n = L + (p_0 - L)a^n$.',
        [r'A probability after many steps of a repeated process.',
         r'A bug moving around a triangle, or a coin passed around.'],
        r'Forgetting the starting value $p_0$.'),
    'Inclusion-exclusion with many groups': X(
        r'To count outcomes in at least one of many groups, add single groups, subtract pairs, add triples, and so on. When all groups of the same size act alike, count one of them and multiply by a binomial coefficient. The count of outcomes in none of the groups is the total minus that.',
        [r'"None of" with many conditions.',
         r'Arrangements where nothing is in its own place.'],
        r'Getting the signs wrong: they alternate.'),
    'Grid paths with rules': X(
        r'When paths have rules, like blocked squares, label each point with the number of paths that reach it: it is the sum of the labels of the points that lead in. Fill the grid from the start. For rules about turns, choose where the turns go instead.',
        [r'Paths with blocked squares or allowed diagonal steps.',
         r'Paths with a fixed number of turns.'],
        r'Adding labels from points that cannot lead in.'),
    'Coloring a network': X(
        r'Color the points one at a time; each can take any color not used by its colored neighbors. When the count depends on whether two unjoined points match, split into those two cases. A ring of $n$ points with $k$ colors has $(k - 1)^n + (-1)^n(k - 1)$ colorings with no two neighbors alike.',
        [r'Coloring regions or points so that neighbors differ.',
         r'A ring or a wheel of regions.'],
        r'Assuming each point has the same number of choices when its neighbors may already match.'),
    # -- Level 8 ---------------------------------------------------------------
    "Burnside's lemma": X(
        r'When rotations or flips count as the same, the number of different colorings is the average, over all the moves, of the number of colorings each move leaves unchanged. A coloring is unchanged by a move when every cycle of the move has one color, so a move with $c$ cycles fixes $k^c$ colorings with $k$ colors.',
        [r'Necklaces, cubes or boards where rotations count as the same.',
         r'"Up to rotation" or "up to symmetry".'],
        r'Dividing the total by the number of moves, which only works when no coloring is symmetric.'),
    'Generating functions': X(
        r'Turn each choice into a polynomial: $1 + x + x^2$ for choosing $0$, $1$ or $2$ of something. Multiplying the polynomials combines the choices, and the count you want is one coefficient of the product. To add every third coefficient, use roots of unity.',
        [r'Counting ways to make a total from several limited choices.',
         r'Dice sums or coins with limits.'],
        r'Forgetting the $1$ (the choice of none) in each factor.'),
    'Paths that stay on one side': X(
        r'To count the paths that cross the diagonal, reflect each one after its first bad step; this matches it with a path to a different endpoint, which is easy to count. So the good paths are all paths minus those. Across an $n$ by $n$ grid, the paths that never go above the diagonal number $\frac{1}{n + 1}\binom{2n}{n}$, a Catalan number.',
        [r'Paths that must stay on one side of a line.',
         r'Ballots where one side is never behind, or balanced brackets.'],
        r'Reflecting from the start instead of from the first bad step.'),
    'Several recursions at once': X(
        r'When the count depends on how a string ends, track several counts together, one for each kind of ending. Each is written from the others one step shorter. Adding or subtracting these recursions often gives one that stands alone, or you can just compute them side by side.',
        [r'Strings with rules about the last two or three symbols.',
         r'Walks with several kinds of position.'],
        r'Forgetting a kind of ending, so the counts do not add up to the total.'),
    'Expected length of a process': X(
        r'Split the process into stages, find the expected length of each, and add. For example, collecting $n$ coupons takes $\frac{n}{n} + \frac{n}{n - 1} + \cdots + \frac{n}{1}$ draws on average. For a whole-number count, the expected value is also the sum of the probabilities that it is at least $1$, at least $2$, and so on.',
        [r'"How many tries on average until" something.',
         r'Collecting all of a set.'],
        r'Using the probability of a stage instead of its expected length.'),
    'Choosing the sample space': X(
        r'The same experiment can be described in several ways, and the right description makes every outcome equally likely. For points on a circle or a line, often only their order matters, and all orders are equally likely. A good choice turns a hard probability into a count.',
        [r'Random points on a circle or a segment.',
         r'A problem where the obvious outcomes are not equally likely.'],
        r'Counting outcomes that are not equally likely as if they were.'),
}


GEOMETRY = {
    # -- Level 1 ---------------------------------------------------------------
    'Angles on lines and in triangles': X(
        r'Angles that make a straight line add to $180^\circ$, and the three angles of any triangle add to $180^\circ$ too. When a line crosses two parallel lines, it makes the same angles at both crossings. With these three facts you can chase an unknown angle through a figure, filling in one angle at a time.',
        [r'A figure with several marked angles and one unknown.',
         r'Parallel lines cut by another line.'],
        r'Assuming lines are parallel or angles are equal because the picture looks that way.'),
    'Area and perimeter of basic shapes': X(
        r'A rectangle has area length times width; a triangle, half the base times the height; a parallelogram, base times height; and a trapezoid, the average of the two parallel sides times the height. For an odd shape, cut it into pieces you know, or take a bigger shape and subtract what is outside.',
        [r'An L-shaped or stepped figure.',
         r'A shaded region inside a rectangle.'],
        r'Using a slanted side as the height. The height is always perpendicular to the base.'),
    'The Pythagorean theorem': X(
        r'In a right triangle, the squares of the two legs add up to the square of the longest side: $a^2 + b^2 = c^2$. Knowing the common triples, $3$-$4$-$5$, $5$-$12$-$13$, $8$-$15$-$17$ and $7$-$24$-$25$, and their multiples saves the arithmetic.',
        [r'A right angle and two known sides.',
         r'A distance on a grid or a diagonal of a rectangle.'],
        r'Adding the hypotenuse squared to a leg squared; the hypotenuse is always alone on its side.'),
    'Circumference and area of a circle': X(
        r'A circle of radius $r$ has circumference $2\pi r$ and area $\pi r^2$. A sector with an angle of $\theta$ degrees is $\frac{\theta}{360}$ of the circle, both its arc and its area. Always check whether a problem gives the radius or the diameter.',
        [r'Circles, semicircles or quarter circles in a figure.',
         r'A wheel rolling, or a slice of pie.'],
        r'Using the diameter in place of the radius.'),
    'Boxes and cubes': X(
        r'A box with edges $a$, $b$, $c$ has volume $abc$ and surface area $2(ab + bc + ca)$. When cubes are stacked or glued, each place two faces touch hides both faces from the outside, so subtract $2$ faces for each contact. Counting faces by direction, top, front and side, is another clean way.',
        [r'Stacks of cubes, or a painted cube cut into small cubes.',
         r'A box with some edges known and a volume or area given.'],
        r'Subtracting only one face for each contact.'),
    # -- Level 2 ---------------------------------------------------------------
    'The triangle inequality': X(
        r'In any triangle, each side is shorter than the other two together, so the longest side must be less than the sum of the others. The longest side is also across from the largest angle. These limits decide which sets of lengths can form a triangle and how big a side can be.',
        [r'"How many whole-number lengths can the third side have?"',
         r'Comparing sides or angles in a triangle.'],
        r'Allowing equality: sides $2$, $3$, $5$ lie flat and make no triangle.'),
    'Angles of a polygon': X(
        r'A polygon with $n$ sides splits into $n - 2$ triangles from one corner, so its inside angles add to $(n - 2) \cdot 180^\circ$. Walking around any convex polygon you turn a full $360^\circ$, so the outside angles add to $360^\circ$, and a regular polygon turns $\frac{360^\circ}{n}$ at each corner.',
        [r'A regular polygon and one of its angles.',
         r'Polygons fitting together around a point.'],
        r'Using $n \cdot 180^\circ$ instead of $(n - 2) \cdot 180^\circ$.'),
    'Points, distances and slopes': X(
        r'The midpoint of two points averages their coordinates, the distance comes from the Pythagorean theorem, and the slope is the rise over the run. Parallel lines have equal slopes, and perpendicular slopes multiply to $-1$. These let you check shapes and lengths with arithmetic.',
        [r'Points given by coordinates.',
         r'Whether two lines are parallel or perpendicular.'],
        r'Subtracting the coordinates in a different order on the top and the bottom of the slope.'),
    'Special quadrilaterals': X(
        r'A parallelogram has diagonals that cut each other in half; a rectangle, diagonals that are equal; a rhombus, diagonals that are perpendicular; and a kite, one diagonal that cuts the other in half at a right angle. When the diagonals are perpendicular, the area is half their product.',
        [r'A rhombus or kite with given diagonals.',
         r'A quadrilateral whose type you must work out.'],
        r'Assuming a rectangle has perpendicular diagonals; only a square does.'),
    'Flips and turns': X(
        r'Flipping over the line $y = x$ swaps the coordinates, and flipping over an axis changes one sign. Turning $90^\circ$ counterclockwise about the origin sends $(x, y)$ to $(-y, x)$. A flip or turn keeps all lengths and angles, so the image is the same shape.',
        [r'Where a point lands after a reflection or rotation.',
         r'A figure moved several times in a row.'],
        r'Turning the wrong way: counterclockwise is the usual direction.'),
    # -- Level 3 ---------------------------------------------------------------
    'Similar triangles': X(
        r'Two triangles with two equal angles are similar: one is a scaled copy of the other, so all their sides are in the same ratio. Look for parallel lines, which make equal angles, and angles that two triangles share. Write the corners in matching order so the ratios pair the right sides.',
        [r'A line parallel to one side of a triangle.',
         r'Two triangles sharing an angle, or shadows and heights.'],
        r'Pairing sides that do not match because the corners were listed in a different order.'),
    'Special right triangles': X(
        r'A $45^\circ$-$45^\circ$-$90^\circ$ triangle has sides $1 : 1 : \sqrt{2}$, and a $30^\circ$-$60^\circ$-$90^\circ$ triangle has sides $1 : \sqrt{3} : 2$, with the shortest side across from $30^\circ$. When a figure has one of these angles, drop a height to make such a triangle.',
        [r'An angle of $30^\circ$, $45^\circ$ or $60^\circ$.',
         r'An equilateral triangle or a square cut by a diagonal.'],
        r'Putting $\sqrt{3}$ across from $30^\circ$; it goes across from $60^\circ$.'),
    'Inscribed angles and tangents': X(
        r'An angle with its corner on a circle is half of the arc it cuts off, so an angle that cuts off a diameter is $90^\circ$. A radius meets a tangent line at a right angle. Two tangents from one outside point have equal lengths. These facts turn circle problems into triangle problems.',
        [r'A triangle drawn inside a circle.',
         r'Tangent lines from a point outside the circle.'],
        r'Using the full arc instead of half of it.'),
    'Cutting up an area': X(
        r'To find an unusual area, split it into shapes you know, or subtract unwanted pieces from a simple shape around it. Sometimes moving a piece shows that the region fits together into a rectangle or a triangle. Look for symmetry so you only need to compute one part.',
        [r'Shaded regions made of arcs and segments.',
         r'Overlapping shapes.'],
        r'Counting an overlap twice or missing a piece.'),
    'Pyramids, cones and cylinders': X(
        r'A cylinder has volume $\pi r^2 h$, and a cone or pyramid has a third of the volume of the cylinder or prism with the same base and height. To find a hidden length, cut through the middle: the slice is a flat figure, usually a triangle or rectangle, where the Pythagorean theorem applies.',
        [r'A cone, pyramid or cylinder with some lengths given.',
         r'A slant height or the height of a pyramid.'],
        r'Forgetting the factor $\frac13$ for a cone or pyramid.'),
    # -- Level 4 ---------------------------------------------------------------
    'Area ratios': X(
        r'Two triangles with the same height have areas in the ratio of their bases, and with the same base, in the ratio of their heights. When a figure is scaled by $k$, its area is multiplied by $k^2$ and its volume by $k^3$. Many area questions only need ratios, never the actual areas.',
        [r'Points that divide the sides of a triangle in given ratios.',
         r'A smaller similar figure inside a bigger one.'],
        r'Using $k$ instead of $k^2$ for the ratio of areas.'),
    'Area from coordinates': X(
        r"The shoelace formula gives the area of a polygon from its corners listed in order around it: half the absolute value of the sum of $x_i y_{i+1} - x_{i+1} y_i$. When every corner is a grid point, Pick's theorem also works: $A = I + \frac{B}{2} - 1$, with $I$ points inside and $B$ on the boundary.",
        [r'A polygon with corners given as coordinates.',
         r'A shape drawn on graph paper.'],
        r'Listing the corners out of order, which gives a wrong area.'),
    'Triangle area in several ways': X(
        r"A triangle's area is half the base times the height, but also $\frac12 ab\sin C$, and also $\sqrt{s(s - a)(s - b)(s - c)}$ by Heron's formula, where $s$ is half the perimeter. Writing the same area two ways gives an equation for a height or an angle.",
        [r'Three sides known and nothing else.',
         r'The height to a particular side is asked for.'],
        r'Using the full perimeter in Heron instead of half of it.'),
    'Medians and angle bisectors': X(
        r'An angle bisector splits the far side in the ratio of the two sides beside the angle. The three medians meet at the centroid, which is two thirds of the way from each corner to the midpoint of the far side, and the medians cut the triangle into six pieces of equal area.',
        [r'An angle bisector and two known sides.',
         r'Medians or the centroid of a triangle.'],
        r'Putting the larger piece of the far side next to the shorter neighboring side.'),
    'Regular hexagons and octagons': X(
        r'A regular hexagon is six equilateral triangles around its center, so its area is six times one of them. A regular octagon is a square with its four corners cut off as right isosceles triangles. Either picture turns the shape into pieces with known sides.',
        [r'Regular hexagons or octagons with a given side.',
         r'Diagonals of a regular hexagon.'],
        r'Treating the cut-off corners of an octagon as having legs equal to its side.'),
    'Right-triangle trigonometry': X(
        r'In a right triangle, the sine of an angle is the opposite side over the hypotenuse, the cosine is the side next to it over the hypotenuse, and the tangent is opposite over next to it. Know the exact values for $30^\circ$, $45^\circ$ and $60^\circ$, which come from the special right triangles.',
        [r'A right triangle with one angle and one side known.',
         r'Heights of buildings, ramps or ladders.'],
        r'Mixing up the side next to the angle and the side across from it.'),
    # -- Level 5 ---------------------------------------------------------------
    'Power of a point': X(
        r'For a point and a circle, every line through the point that meets the circle gives the same product of the two distances to the circle. So two crossing chords cut each other into pieces with equal products, and from outside, the tangent squared equals the near part of a secant times the whole secant.',
        [r'Two chords that cross inside a circle.',
         r'A tangent and a secant from the same outside point.'],
        r'Multiplying the near part by the far part alone instead of by the whole secant.'),
    'Circles that touch': X(
        r'When two circles touch from outside, their centers are the sum of the radii apart; when one is inside the other, the difference. The touching point is on the line through the centers. Joining the centers and dropping a perpendicular to a common line gives a right triangle to solve.',
        [r'Circles in a row or stacked in a corner.',
         r'Circles touching each other and a line.'],
        r'Adding the radii when one circle is inside the other.'),
    'Law of sines and law of cosines': X(
        r'The law of cosines, $c^2 = a^2 + b^2 - 2ab\cos C$, finds a side from two sides and the angle between them, or an angle from three sides. The law of sines, $\frac{a}{\sin A} = \frac{b}{\sin B} = 2R$, links each side to the angle across from it and the radius of the circle through the corners.',
        [r'A triangle that is not right, with an angle given.',
         r'The circumradius of a triangle.'],
        r'Using the law of sines when the given angle is not across from a known side.'),
    'Trapezoids and added lines': X(
        r'Drop two heights from the ends of the short base to split a trapezoid into a rectangle and two right triangles. Or slide one leg along the long base to make a triangle with the other leg. The diagonals cross to make two similar triangles in the ratio of the two bases.',
        [r'A trapezoid with all four sides known.',
         r'The diagonals of a trapezoid.'],
        r'Assuming the trapezoid is isosceles when the problem does not say so.'),
    'Shortest paths': X(
        r'The shortest path from a point to a line and then to another point is found by flipping one point over the line: the bent path becomes a straight segment. On the surface of a box or cylinder, unfold the faces flat and draw a straight line.',
        [r'"Walk to the river, then home."',
         r'An ant on the surface of a box.'],
        r'Unfolding only one way when another unfolding is shorter.'),
    'Circles and parabolas as equations': X(
        r'An equation like $x^2 + y^2 - 6x + 4y = 3$ is a circle; complete the square to find its center and radius. A parabola is the set of points as far from a focus as from a line called the directrix, which helps when distances to the focus are asked for.',
        [r'An equation with $x^2$ and $y^2$ terms.',
         r'The distance from a point on a parabola to its focus.'],
        r'Forgetting to add the same constant to both sides when completing the square.'),
    # -- Level 6 ---------------------------------------------------------------
    'Four points on one circle': X(
        r'Four points lie on one circle exactly when opposite angles of the quadrilateral they make add to $180^\circ$, or when two angles facing the same segment are equal. Spotting such a circle lets you use inscribed angles to move angles around the figure.',
        [r'Two right angles that face the same segment.',
         r'Angle chasing that gets stuck.'],
        r'Using circle facts before checking the four points really share a circle.'),
    'Mass points': X(
        r'Put weights on the corners of a triangle so that each dividing point is the balance point of its segment: weights in the opposite ratio to the lengths. Where two lines through the triangle cross, the weights give the ratio along each line at once.',
        [r'Cevians crossing inside a triangle with given ratios.',
         r'"In what ratio does this point divide that segment?"'],
        r'Putting the larger weight at the end of the longer piece; it goes at the end of the shorter one.'),
    'Inradius and circumradius': X(
        r'The area of a triangle is $rs$, where $r$ is the radius of the circle inside it and $s$ is half the perimeter. It is also $\frac{abc}{4R}$, where $R$ is the radius of the circle through its corners. From each corner, the two tangent lengths to the inner circle are equal: $s - a$, $s - b$ and $s - c$.',
        [r'The radius of the inscribed or circumscribed circle.',
         r'A circle inside a triangle touching all three sides.'],
        r'Using the whole perimeter for $s$.'),
    'Choosing good coordinates': X(
        r'Put the origin and the axes where they make the most zeros: at a right angle, at the center of a circle, or on a line of symmetry. Then lines and distances are short to write. The distance from a point $(x_0, y_0)$ to the line $ax + by + c = 0$ is $\frac{|ax_0 + by_0 + c|}{\sqrt{a^2 + b^2}}$.',
        [r'A figure with right angles or a symmetry axis.',
         r'A distance from a point to a line.'],
        r'Placing the axes where many coordinates are messy fractions.'),
    'Spheres and slices': X(
        r'Slice a figure of spheres through their centers and touching points, and the spheres become circles in a flat picture. For spheres that all touch each other, join the centers to make a solid with known edge lengths, then work with that solid.',
        [r'Spheres stacked or packed in a box.',
         r'A sphere touching the faces of a solid.'],
        r'Slicing through a plane that misses a center or touching point.'),
    # -- Level 7 ---------------------------------------------------------------
    "Ptolemy's theorem": X(
        r'For four points in order on a circle, the product of the diagonals equals the sum of the products of the two pairs of opposite sides. It gives a length in one step when three points and a fourth on the circle are known, especially with a right angle or an equilateral triangle in the circle.',
        [r'Four points on one circle with several known lengths.',
         r'A point on the circle around an equilateral triangle.'],
        r'Pairing sides that are next to each other instead of opposite.'),
    "Stewart's theorem and lines from a corner": X(
        r'A line from a corner of a triangle to the far side, splitting it into $m$ next to side $c$ and $n$ next to side $b$, has length $d$ with $b^2 m + c^2 n = a(d^2 + mn)$. You can also get the same thing by writing the law of cosines in the two smaller triangles: their angles at the foot add to $180^\circ$, so the cosines cancel when combined.',
        [r'The length of a median, an angle bisector or any segment from a corner.',
         r'A point on a side splits it into known pieces.'],
        r'Matching $b$ and $c$ to the wrong pieces $m$ and $n$.'),
    'Trigonometric identities': X(
        r'The angle-sum formulas, like $\sin(a + b) = \sin a\cos b + \cos a\sin b$, and the double-angle formulas work in both directions: to expand or to combine. Squaring and adding two equations often lets $\sin^2 x + \cos^2 x = 1$ finish the work.',
        [r'Expressions with sines and cosines of different angles.',
         r'Two equations, one with $\sin$ and one with $\cos$.'],
        r'Writing $\sin(a + b)$ as $\sin a + \sin b$.'),
    'Ellipses and hyperbolas': X(
        r'An ellipse is the set of points whose distances to two foci add to the same number $2a$; a hyperbola, whose distances differ by the same number. To find the shortest path touching an ellipse, flip a focus over a tangent line, so the two distances become one straight segment.',
        [r'An ellipse with given foci or axes.',
         r'A tangent line to an ellipse.'],
        r'Mixing up $a$ (half the long axis) with the distance from the center to a focus.'),
    'Polygons inside a circle': X(
        r'A chord that cuts off an arc of $\theta$ in a circle of radius $R$ has length $2R\sin\frac{\theta}{2}$. Joining every corner of a polygon to the center cuts it into triangles with two sides equal to $R$; you can find each one, or swap them around to see the polygon in a simpler way.',
        [r'A polygon with all corners on one circle.',
         r'Sides of different lengths around a circle.'],
        r'Using the full central angle inside the sine instead of half of it.'),
    'Chains of similar figures': X(
        r'When several triangles share an angle, follow one ratio from each to the next. Two touching circles are scaled copies of each other centered where they touch, so a chain of touching circles in a corner grows by the same ratio each time.',
        [r'A row of circles in a corner, each touching the next.',
         r'Triangles nested inside each other.'],
        r'Using the ratio of areas when the ratio of lengths is needed.'),
    # -- Level 8 ---------------------------------------------------------------
    'Triangle centers together': X(
        r'The centers of a triangle are linked: flipping the orthocenter over a side lands it on the circle through the corners, and the midpoint of an arc is the same distance from the incenter as from the two corners at the ends of that arc. These facts connect lengths that look unrelated.',
        [r'Several triangle centers in one figure.',
         r'The incenter and the circumcircle together.'],
        r'Mixing up which arc midpoint goes with which side.'),
    'Turning a piece of the figure': X(
        r'Turning part of a figure by $60^\circ$ about a corner of an equilateral triangle, or by $90^\circ$ about a corner of a square, keeps lengths the same but moves them. Three lengths that start apart can end up as the sides of one triangle, which you can then solve.',
        [r'A point inside an equilateral triangle or square with three distances given.',
         r'Lengths that would form a triangle if they were together.'],
        r'Turning about the wrong point, so the lengths do not line up.'),
    'Complex numbers as points': X(
        r'Treat each point as a complex number. Multiplying by $\cos\theta + i\sin\theta$ turns a point by $\theta$ about the origin, and $|z - w|$ is the distance between $z$ and $w$. Rotations and regular polygons become simple algebra.',
        [r'Rotations of a point, or regular polygons.',
         r'A figure with many equal angles.'],
        r'Turning about the origin when the center is another point; subtract it first.'),
    'Two circles and their common chord': X(
        r'The points with equal power with respect to two circles form a straight line, the radical axis. When the circles cross, it is the line through the two crossing points. For three circles with centers not in a line, the three axes meet at one point.',
        [r'Two crossing circles and their common chord.',
         r'Tangents of equal length to two circles from one point.'],
        r'Thinking the radical axis passes through the centers; it is perpendicular to the line joining them.'),
    'Law of sines in two triangles': X(
        r'When two triangles share a side, write the law of sines in each and divide. The shared side cancels, and you get a ratio of lengths in terms of a ratio of sines. This finds where a line cuts a side or proves two ratios equal.',
        [r'A segment from a corner splits a triangle into two.',
         r'Ratios of lengths with known angles.'],
        r'Using an angle that is not across from the side you need.'),
    'Sums and products of sines and cosines': X(
        r'Sum-to-product and product-to-sum formulas turn $\sin a + \sin b$ into a product, and $\sin a \sin b$ into a difference of cosines. A long sum of cosines of evenly spaced angles is the real part of a geometric series of complex numbers, which you can add up.',
        [r'Long sums or products of sines and cosines.',
         r'Angles in arithmetic progression.'],
        r'Losing a factor of $2$ in the product-to-sum formulas.'),
    'Tetrahedra': X(
        r'The volume of a tetrahedron is a third of the base area times the height. Finding the volume in two ways, with two different faces as the base, gives the distance from a corner to a face. The sphere inside it has radius $r = \frac{3V}{S}$, where $S$ is the total area of the four faces.',
        [r'A tetrahedron with right angles at one corner.',
         r'The distance from a corner to the opposite face.'],
        r'Forgetting the factor $\frac13$ in the volume.'),
}


MISC = {
    # -- Level 1 ---------------------------------------------------------------
    'Mean, median, mode and range': X(
        r'The mean is the total divided by the count. The median is the middle value once the list is sorted, or the average of the middle two when the count is even. The mode is the most common value, and the range is the largest minus the smallest. Sort first, and most questions become easy.',
        [r'A list of test scores, heights or ages.',
         r'A question about the middle or typical value.'],
        r'Finding the median without sorting the list first.'),
    'Days, dates and elapsed time': X(
        r'Weekdays repeat every $7$ days, so to go forward $n$ days only the remainder of $n$ when divided by $7$ matters. A year of $365$ days is $52$ weeks and $1$ day, so a date moves one weekday later each year, or two when a February $29$ comes in between. For times, count hours and minutes separately.',
        [r'"What day of the week will it be" after many days.',
         r'Elapsed time across midnight or across months.'],
        r'Counting both the first and the last day when the question asks for days in between.'),
    'Reading tables and charts': X(
        r'Read the title, the labels and the units before any numbers: values may be in thousands, and a bar chart may not start at $0$. For percents, ask "percent of what?", since a change from $40$ to $50$ is a $25\%$ rise but $50$ to $40$ is a $20\%$ fall. Copying the needed numbers into one small table avoids reading the chart twice.',
        [r'A bar graph, pie chart or table of data.',
         r'Percent change between two values in a chart.'],
        r'Mixing up percent change with percentage points.'),
    # -- Level 2 ---------------------------------------------------------------
    'Averages as totals': X(
        r'An average is a total in disguise: the total is the mean times the count. To combine two groups, add their totals and their counts, then divide. To find a missing score, compare the total needed with the total so far. Averaging two averages only works when the groups are the same size.',
        [r'"The average of the class went up by $2$ after one more test."',
         r'Two groups with different averages joined together.'],
        r'Averaging the averages of groups of different sizes.'),
    'Estimating on purpose': X(
        r'When the answer choices are far apart, you do not need an exact answer. Round so the errors pull in opposite directions, one up and one down, and the estimate stays close. Look at the gaps between the choices to decide how careful you need to be.',
        [r'Ugly numbers with answer choices far apart.',
         r'"Which is closest to" a value.'],
        r'Rounding everything the same way, so the errors add up.'),
    'Truth-tellers and liars': X(
        r'Suppose one statement is true and follow what that forces until something contradicts itself; then the supposition was wrong. Start with two statements that cannot both be true, since exactly one of them is. Each case usually settles everyone quickly.',
        [r'Knights who always tell the truth and knaves who always lie.',
         r'Several people each making a claim about the others.'],
        r'Stopping after one consistent case without checking the others.'),
    'Overlaps in a survey': X(
        r'Fill in a Venn diagram from the middle outward: first the part in every group, then the parts in two groups, then the parts in one. When every person is in one of two groups twice over, like boy or girl and left- or right-handed, use a two-way table instead.',
        [r'"How many students play both sports?"',
         r'Survey results with overlapping answers.'],
        r'Filling the outer regions first and counting the middle twice.'),
    # -- Level 3 ---------------------------------------------------------------
    'Pushing the median and the mean': X(
        r'To make one value as large as possible, fix the conditions, like the median or the mean, and push every other value as far as the rules allow in the other direction. The total stays fixed, so raising one value means lowering the others. Keep the list sorted while you do it.',
        [r'"What is the largest possible value" in a list with a given mean and median.',
         r'Lists of positive integers, possibly distinct.'],
        r'Breaking a rule, like distinct values, while pushing the others down.'),
    'The hands of a clock': X(
        r'The minute hand moves $6^\circ$ each minute and the hour hand $\frac12^\circ$, so the minute hand gains $5\frac12^\circ$ each minute. At $h$ hours and $m$ minutes, the angle between them is $|30h - 5\frac12 m|$, or $360^\circ$ minus that. Questions about when the hands line up become equations in $m$.',
        [r'The angle between the hands at a given time.',
         r'"When do the hands next overlap?"'],
        r'Forgetting that the hour hand keeps moving between the hours.'),
    'Ordering and matching puzzles': X(
        r'Draw a grid with the people along one side and the places or items along the other, and cross out each pair that a clue rules out. When a row has only one choice left, mark it and cross it out of its column. Use the most restrictive clue first.',
        [r'"Five friends each have a different pet."',
         r'Clues about who is next to or before whom.'],
        r'Writing deductions in your head instead of on the grid, and losing track.'),
    'Working backward through a process': X(
        r'When you know the result of several steps and want the start, undo the steps from the end: subtract what was added, divide what was multiplied, and so on. Then check by running the process forward from your answer.',
        [r'"After giving away half and then $3$ more, she has $5$ left."',
         r'The final state is known, the first is not.'],
        r'Undoing the steps in the wrong order.'),
    # -- Level 4 ---------------------------------------------------------------
    'Winning and losing positions': X(
        r'Work up from the end of the game. A position is losing for the player to move if every move leads to a winning position for the other player; it is winning if some move leads to a losing one. Label small positions this way until a pattern appears.',
        [r'Two players take turns removing coins or moving a piece.',
         r'"Which player can always win?"'],
        r'Calling a position winning because one bad reply loses; the other player chooses the best reply.'),
    'What never changes': X(
        r'Look for something every move keeps the same, like the parity of a sum, a total, or a remainder. If that quantity differs between the start and the goal, the goal cannot be reached, however many moves you make.',
        [r'"Is it possible to reach" a given state with allowed moves.',
         r'Numbers on a board replaced by combinations of themselves.'],
        r'Choosing a quantity that some move actually changes.'),
    'Lists with several conditions': X(
        r'Write the list in order with letters for the unknown values, like $a \le b \le c \le d \le e$. Then each condition, the mean, the median and the mode, gives a separate fact about the letters. Usually the median fixes the middle, the mode forces a repeat, and the mean fixes the total.',
        [r'A list with a given mean, median, mode and range.',
         r'"What could the largest value be?"'],
        r'Forgetting that the mode must appear more often than any other value.'),
    # -- Level 5 ---------------------------------------------------------------
    'Variance and standard deviation': X(
        r'The variance measures spread: it is the mean of the squared distances from the mean, which equals the mean of the squares minus the square of the mean. The standard deviation is its square root. Adding the same number to every value does not change the spread; doubling every value multiplies the variance by $4$.',
        [r'A question about how spread out a list is.',
         r'Comparing the spread of two lists.'],
        r'Thinking that adding a number to every value changes the variance.'),
    'Copying moves': X(
        r'In many games the second player wins by copying: answer each move with its mirror image, so there is always a reply. If the board has a center with no mirror image, the first player takes it and then copies. Find the symmetry and decide who gets the unmatched spot.',
        [r'A game on a symmetric board or a symmetric pile.',
         r'Two equal piles of coins.'],
        r'Copying when the mirror move is not allowed, such as when it would hit the center.'),
    'Puzzles with a fixed total': X(
        r'Before testing cases, count the total: all the points in a tournament, all the votes, or all the games. The total limits what each part can be and often rules out most cases at once. Then test the few that remain.',
        [r'A tournament table with some scores missing.',
         r'Votes or points shared among several people.'],
        r'Testing cases one by one without using the total to cut them down.'),
    # -- Level 6 ---------------------------------------------------------------
    'Games that repeat': X(
        r'In games where you can remove $1$ to $k$ coins, the losing positions often come every $k + 1$ coins. List the first few losing positions by hand, find the step between them, then count how many positions up to $N$ are losing using remainders.',
        [r'"For how many starting numbers up to $2024$ can the second player win?"',
         r'Removal games with a fixed set of moves.'],
        r'Assuming the pattern starts at $0$; check the first few positions.'),
    'Coloring arguments': X(
        r'Color a board so that each piece always covers the colors in a fixed way, like a domino covering one black and one white square. Then count each color on the region. If the counts do not fit the pieces, the covering is impossible.',
        [r'"Can this board be covered with these tiles?"',
         r'A board with some squares removed.'],
        r'Using a coloring the pieces do not respect, such as stripes for an L-shaped piece.'),
    # -- Level 7 ---------------------------------------------------------------
    'Numbers that only go one way': X(
        r'To show a process must stop, find a whole number that gets smaller with every step; it cannot go below zero forever. To limit what is possible, look at the largest or smallest element, where the rules leave the least freedom.',
        [r'"Prove that the process ends" or "what is the most steps".',
         r'A setup where some element must be extreme.'],
        r'Choosing a quantity that can stay the same on some steps.'),
    'Averages over every arrangement': X(
        r'When you average something over every arrangement, each element appears in each place equally often, so you can find its share once and multiply. Pairing each arrangement with its reverse often makes the two add to something fixed, so the average is half of that.',
        [r'"The average of a sum over all orders."',
         r'Expected values over random permutations.'],
        r'Listing every arrangement instead of using the equal-share argument.'),
    # -- Level 8 ---------------------------------------------------------------
    'A bound and an example': X(
        r'To find the largest or smallest possible value, prove two things: no case goes past some number, and some case reaches it. The bound alone is not enough, since it might not be reachable, and an example alone is not enough, since there might be a better one.',
        [r'"What is the largest possible" in a puzzle with many cases.',
         r'An optimization with whole numbers.'],
        r'Giving a bound that no example actually reaches.'),
    'Turning a puzzle into a count': X(
        r'Work out exactly what the rules force and what they leave free. Then count the free choices instead of the finished arrangements. A puzzle that looks like it needs a long search often comes down to a few independent choices multiplied together.',
        [r'"How many ways can the grid be filled" with several rules.',
         r'Arrangements where most of the structure is forced.'],
        r'Counting arrangements that the rules actually rule out.'),
}
