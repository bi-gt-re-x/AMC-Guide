"""Repair the math in official problems already in the database, so the page
can draw them. Imports now go through these rules (backend/amc/official.py),
but papers imported before them keep what they were saved with.

    .venv-fastapi/bin/python scripts/repair_amc_math.py            # report only
    .venv-fastapi/bin/python scripts/repair_amc_math.py --apply    # save the repairs

What it mends, in each statement and choice:

- LaTeX KaTeX does not have (`\\mathdollar`, `\\mbox`, `\\hdots`, `tabular` and
  `\\multicolumn`, a no-break space after a backslash), through
  `official.katex_compat`.
- Dollar signs that throw the page's `$`-splitting out of step: a price typed
  as `$$3$` or `$$ $1$` (a bare dollar sign before the math), two inline maths
  touching (`$\\triangle$$EBD$`) or running into a display block
  (`$b,$$$f(a+b)...$$`), and a lone `$` left at the end.
- A dollar sign left as its HTML code (`&#36;`).
- Text cut short or wrong on import (`RESTORE`): three formulas, the question in
  2015 AMC 12A #25, the lists of conditions seven AIME problems lost (in our own
  words), the equations in 2000 AIME II #15 and 2010 AMC 10B #25, a stray word,
  and 2013 AIME II #15's triangle, which cannot be acute.
- 2013 AMC 12B #11's answer choices, split in the wrong places (`CHOICES`).
- What the page around a problem left in it: "(Solution)", and the file names of
  pictures. If the problem needs that picture, it is marked as missing one.

Run it again after re-importing a paper: these are the importers' sources' faults.

A row is changed only if it is broken now and the repair leaves it whole; the
report lists every change. Development tool. Writes to whatever database the
app is configured for.
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from backend.config import settings  # noqa: E402

settings.load_dotenv()

from backend.amc import official  # noqa: E402

#: Text cut short on import, by problem: (as stored, as on the paper).
RESTORE = {
    '2001-amc-10-24': ('In trapezoid $ABCD$ $\\overline{AB}$ and', 'In trapezoid $ABCD$, $\\overline{AB}$ and'),
    '2004-amc-10a-18': ('sequence of three real', 'A sequence of three real'),
    '2004-amc-10b-21': (
        'Let $1$ $4$ $\\ldots$ and $9$ $16$ $\\ldots$ be', 'Let $1$, $4$, $\\ldots$ and $9$, $16$, $\\ldots$ be',
    ),
    '2005-amc-10b-25': ('subset $B$ of the', 'A subset $B$ of the'),
    '2006-amc-10a-8': ('parabola with equation', 'A parabola with equation'),
    '2006-amc-10b-5': (
        '$2 \\times 3$ rectangle and a $3', 'A $2 \\times 3$ rectangle and a $3',
    ),
    '2007-amc-10a-21': ('sphere is inscribed in a cube', 'A sphere is inscribed in a cube'),
    '2000-amc-12-17': ('right\n\nA circle centered', 'A circle centered'),
    '2000-amc-12-24': ('right If circular', 'If circular'),
    '2000-aime-ii-1': (
        'The number can be written',
        'The number\n\n$$\\frac{2}{\\log_4 2000^6}+\\frac{3}{\\log_5 2000^6}$$\n\ncan be written',
    ),
    '2000-aime-ii-7': (
        'Given that find',
        'Given that\n\n$$\\frac{1}{2!\\,17!}+\\frac{1}{3!\\,16!}+\\frac{1}{4!\\,15!}+\\cdots+\\frac{1}{9!\\,10!}'
        '=\\frac{N}{1!\\,18!},$$\n\nfind',
    ),
    '2002-aime-ii-7': (
        'for all positive integers $k$ Find',
        'for all positive integers $k$\n\n$$1^2+2^2+3^2+\\ldots+k^2=\\frac{k(k+1)(2k+1)}{6}.$$\n\nFind',
    ),
    '2003-aime-i-1': (
        'Given that where',
        'Given that\n\n$$\\frac{((3!)!)!}{3!}=k\\cdot n!,$$\n\nwhere',
    ),
    '2003-aime-ii-15': (
        'are real numbers. Let where',
        'are real numbers. Let\n\n$$|b_1|+|b_2|+\\cdots+|b_r|=m+n\\sqrt{p},$$\n\nwhere',
    ),
    '2004-aime-i-8': (
        'such that There are no',
        'such that\n\n- the points $P_1, P_2, \\ldots, P_n$ lie in one plane and no three of them are on a line,\n'
        '- each segment crosses at least one other segment at a point that is not an endpoint,\n'
        '- all the angles at $P_1, P_2, \\ldots, P_n$ are equal,\n'
        '- all $n$ segments are equally long, and\n'
        '- the path $P_1P_2\\cdots P_nP_1$ turns counterclockwise by less than $180^\\circ$ at each vertex.\n\n'
        'There are no',
    ),
    '2006-aime-ii-4': (
        'for which An example',
        'for which\n\n$$a_1>a_2>a_3>a_4>a_5>a_6\\text{ and }a_6<a_7<a_8<a_9<a_{10}<a_{11}<a_{12}.$$\n\nAn example',
    ),
    '2007-aime-ii-8': (
        'is called basic if Given',
        'is called basic if\n\n(i) all four of its sides are parts of drawn lines, and\n\n'
        '(ii) no part of a drawn line lies inside it.\n\nGiven',
    ),
    '2019-amc-12a-21': (
        r'\left(z^{1^2}+z^{2^2}+z^{3^2}+\dots+z^+\frac{1}{z^{2^2}}+\frac{1}{z^{3^2}}+\dots+\frac{1}{z^\right)?',
        r'\left(z^{1^2}+z^{2^2}+z^{3^2}+\dots+z^{{12}^2}\right) \cdot '
        r'\left(\frac{1}{z^{1^2}}+\frac{1}{z^{2^2}}+\frac{1}{z^{3^2}}+\dots+\frac{1}{z^{{12}^2}}\right)?',
    ),
    '2023-amc-12a-15': (
        r'What angle $\theta$$\angle PAB=',
        r'What angle $\theta=\angle PAB=',
    ),
    '2015-amc-12a-25': (
        'its radius. What is',
        'its radius. What is $$\\sum_{C\\in S}\\frac{1}{\\sqrt{r(C)}}?$$',
    ),
    '2013-aime-ii-15': ('angles of an acute triangle', 'angles of a triangle'),
    '2013-aime-i-2': (
        'the following conditions:',
        'the following conditions:\n\n'
        '(a) $n$ is divisible by $5$;\n\n'
        '(b) the first and last digits of $n$ are equal; and\n\n'
        '(c) the sum of the digits of $n$ is divisible by $5$.',
    ),
    '2010-aime-ii-8': (
        'following properties: Find $N$',
        'following properties:\n\n'
        r'(a) $\mathcal{A} \cup \mathcal{B} = \{1, 2, 3, \ldots, 12\}$;' '\n\n'
        r'(b) $\mathcal{A} \cap \mathcal{B} = \emptyset$;' '\n\n'
        r'(c) the number of elements of $\mathcal{A}$ is not an element of $\mathcal{A}$; and' '\n\n'
        r'(d) the number of elements of $\mathcal{B}$ is not an element of $\mathcal{B}$.' '\n\n'
        'Find $N$.',
    ),
    '2010-aime-ii-11': (
        'two properties: Find the number of distinct T-grids',
        'two properties:\n\n'
        '(a) five of its entries are $1$ and the other four are $0$; and\n\n'
        '(b) of its three rows, three columns and two long diagonals, at most one has all three entries equal.\n\n'
        'Find the number of distinct T-grids.',
    ),
    '2008-aime-ii-15': (
        'the following conditions:',
        'the following conditions:\n\n'
        '(a) $n^2$ is the difference of two consecutive cubes; and\n\n'
        '(b) $2n + 79$ is a perfect square.',
    ),
    '2006-aime-i-11': (
        'according to the rules: Let $T$ be the number of different towers than can',
        'according to the rules:\n\n'
        '(a) any cube may be at the bottom; and\n\n'
        '(b) the cube directly on top of a cube with edge length $k$ must have edge length at most $k + 2$.\n\n'
        'Let $T$ be the number of different towers that can',
    ),
    '2005-aime-i-13': (
        'the following rules: How many different paths can the particle take from $(0,0)$ to $(5,5)$',
        'the following rules:\n\n'
        '(a) from a lattice point $(a,b)$ it may move only to $(a+1,b)$, $(a,b+1)$ or $(a+1,b+1)$; and\n\n'
        '(b) its path has no right-angle turn: a move to the right is never followed directly by a move up, '
        'nor a move up by a move to the right.\n\n'
        'How many different paths can the particle take from $(0,0)$ to $(5,5)$?',
    ),
    '2000-aime-ii-15': (
        'positive integer $n$ such that',
        'positive integer $n$ such that '
        r'$$\frac{1}{\sin 45^\circ\sin 46^\circ}+\frac{1}{\sin 47^\circ\sin 48^\circ}+\cdots'
        r'+\frac{1}{\sin 133^\circ\sin 134^\circ}=\frac{1}{\sin n^\circ}.$$',
    ),
    '2012-aime-i-15': (
        'there is a positive integer $a$ such that Find the number',
        'there is a positive integer $a$ such that\n\n'
        '(1) for each $k$, whoever sat in seat $k$ before the break sits in seat $ka$ after it '
        '(where seat $i + n$ is seat $i$); and\n\n'
        '(2) for every pair of mathematicians, the number sitting between them after the break, '
        'counted clockwise or counterclockwise, is different from both of the numbers '
        'that sat between them before the break.\n\n'
        'Find the number',
    ),
    '2010-amc-10b-25': (
        'integer coefficients such that What is the smallest possible value of $a$',
        'integer coefficients such that $$P(1) = P(3) = P(5) = P(7) = a \\quad\\text{and}\\quad '
        'P(2) = P(4) = P(6) = P(8) = -a.$$ What is the smallest possible value of $a$?',
    ),
    '2025-aime-i-11': ('$a + b + c + d$. Graph', '$a + b + c + d$.'),
    '2005-amc-10a-8': ('inner square $EFGH$ AMC102005Aq.png', 'inner square $EFGH$?'),
}

#: Answer choices split in the wrong places: (as stored, as on the paper, what
#: had strayed into the statement).
CHOICES = {
    '2007-amc-12a-21': (
        ['\\textrm{the coefficient of }x^{2}', '$\\textrm{the coefficient of }x$',
         '$\\textrm{the y-intercept of the graph of }y=f(x)$',
         '$\\textrm{one of the x-intercepts of the graph of }y=f(x)$',
         '$\\textrm{the mean of the x-intercepts of the graph of }y=f(x)$'],
        ['the coefficient of $x^2$', 'the coefficient of $x$', 'the $y$-intercept of the graph of $y=f(x)$',
         'one of the $x$-intercepts of the graph of $y=f(x)$',
         'the mean of the $x$-intercepts of the graph of $y=f(x)$'],
        '',
    ),
    '2013-amc-12b-11': (
        ['A$east,$B$west$', 'A$north,$B$south$', 'A$north,$B$west$', 'A$up,$B$south$', 'A'],
        ['$A$ east, $B$ west', '$A$ north, $B$ south', '$A$ north, $B$ west', '$A$ up, $B$ south', '$A$ up, $B$ west'],
        'up, $B$ west',
    ),
}

_KATEX_GAPS = re.compile(r'\\(?:mathdollar|textdollar|mbox|hdots|overarc)(?![A-Za-z])|\\begin\{tabular\}'
                         r'|\\begin\{array\}\s*\[|\\multicolumn| ')


#: A list that lost its commas on import: `$a$ $b$ , and $c$`.
_LIST = re.compile(r'(?:\$[^$\n]*[^$\n= ]\$ )+\$[^$\n]+\$ , and (?=\$)')


def commas(text):
    """Put the commas back into lists of inline math."""
    return _LIST.sub(lambda m: m.group().replace('$ $', '$, $').replace('$ , and', '$, and'), text)


def steps(text):
    """Where `text` throws the page's splitter out of step (MathText.splitMath):
    a `$$` closing inline math, a `$` closing display math, or math left open."""
    bad, mode, i = [], 'text', 0
    while i < len(text):
        if text.startswith('\\$', i):
            i += 2
            continue
        if text[i] != '$':
            i += 1
            continue
        double = text.startswith('$$', i)
        if mode == 'text':
            mode = 'display' if double else 'inline'
        else:
            if (mode == 'inline') == double:
                bad.append(i)
            mode = 'text'
        i += 2 if double else 1
    if mode != 'text':
        bad.append(len(text))
    return bad


def mend_dollars(text):
    """The dollar-sign repairs, left to right as the splitter reads."""
    # A price: a bare dollar sign straight before inline math (`$$3$`, `$$ $1$`).
    text = re.sub(r'(?<![\\$])\$\$ ?\$(?=[\d.,]+\$(?!\$))', r'\\$$', text)
    text = re.sub(r'(?<![\\$])\$\$(?=[\d.,]+\$(?!\$))', r'\\$$', text)
    out, mode, i = [], 'text', 0
    while i < len(text):
        if text.startswith('\\$', i):
            out.append('\\$')
            i += 2
            continue
        if text[i] != '$':
            out.append(text[i])
            i += 1
            continue
        if mode == 'inline' and text.startswith('$$$', i):
            # Inline math running into a display block: close one, open the other.
            out.append('$ $$')
            mode = 'display'
            i += 3
        elif mode == 'inline' and text.startswith('$$', i):
            # Two inline maths touching.
            out.append('$ $')
            i += 2
        elif text.startswith('$$', i):
            out.append('$$')
            mode = 'display' if mode == 'text' else 'text'
            i += 2
        else:
            out.append('$')
            mode = 'inline' if mode == 'text' else 'text'
            i += 1
    text = ''.join(out)
    # A lone `$` with nothing after it.
    if steps(text) == [len(text)]:
        text = re.sub(r'\s*(?<!\\)\$\s*$', '', text)
    return text


def cut(pid, text):
    """Whether `text` is still as it was imported. Most restored texts hold the words
    they were cut at, so finding those is not enough."""
    if pid not in RESTORE:
        return False
    was, now = RESTORE[pid]
    return was in text and not (was in now and now in text)


def mend(pid, text):
    if cut(pid, text):
        text = text.replace(*RESTORE[pid])
    text = text.replace('&#36;', '\\$')
    return mend_dollars(official.katex_compat(official.drop_leftovers(commas(text))[0])).strip()


def broken(pid, text):
    return bool('&#36;' in text or steps(text) or _KATEX_GAPS.search(text) or cut(pid, text)
                or commas(text) != text
                or official.drop_leftovers(text)[0] != text)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--apply', action='store_true', help='save the repairs (default: report only)')
    args = ap.parse_args()

    con = official.connect()
    changes = []
    try:
        rows = con.execute('SELECT contest_id, number, statement, choices, diagram FROM amc_official').fetchall()
        for r in rows:
            pid = official.problem_id(r['contest_id'], r['number'])
            statement = r['statement'] or ''
            choices = json.loads(r['choices']) if r['choices'] else None
            texts = [statement] + (choices or [])
            diagram = r['diagram'] or ('image' if official.drop_leftovers(statement)[1] else '')
            if pid in CHOICES and choices == CHOICES[pid][0]:
                statement = statement.removesuffix(CHOICES[pid][2]).rstrip()
                choices = CHOICES[pid][1]
            elif not any(broken(pid, t) for t in texts):
                continue
            new_statement = mend(pid, statement) if broken(pid, statement) else statement
            new_choices = [mend(pid, c) if broken(pid, c) else c for c in choices] if choices else choices
            after = [new_statement] + (new_choices or [])
            left = [t for t in after if broken(pid, t)]
            if left:
                print('NOT MENDED', pid, '|', left[0][:120].replace('\n', ' '))
                continue
            changes.append(pid)
            print('==', pid, '(needs a picture)' if diagram == 'image' != r['diagram'] else '')
            for old, new in zip(texts, after):
                if old != new:
                    print('  -', old[-200:].replace('\n', ' '))
                    print('  +', new[-200:].replace('\n', ' '))
            if args.apply:
                with con:
                    con.execute('UPDATE amc_official SET statement = ?, choices = ?, diagram = ? '
                                'WHERE contest_id = ? AND number = ?',
                                (new_statement, json.dumps(new_choices) if new_choices else None, diagram,
                                 r['contest_id'], r['number']))
    finally:
        con.close()
    official.forget()
    print('{} {} problems'.format('Repaired' if args.apply else 'Would repair', len(changes)))


if __name__ == '__main__':
    main()
