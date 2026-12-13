r"""Official AMC and AIME problems, imported by pasting them in.

## Why pasting, not fetching

The obvious design is for the server to fetch each contest from the AoPS wiki
on demand. It cannot: the wiki sits behind a Cloudflare bot check that answers
every non-browser request (the API, `action=raw`, the rendered page) with a
challenge page, and getting around a bot check is not something this app does.
So a contest comes in the way a person reads it: open the AoPS page, choose
"View source", copy, paste. The answer key comes the same way.

The problem text is the Mathematical Association of America's. It is stored in
this install's own database (table `amc_official`), shared by every account on
it, and is not part of the repository.

## What the parser accepts

* **AoPS wiki source** — `==Problem 1==` headings, math in `<math>`, `<imath>`,
  `$...$` or `<cmath>`, choices as `\textbf{(A)}` (or `\mathrm`, `\text`, `\qquad`
  separated), `[[...|Solution]]` links, and `<asy>` diagrams.
* **Plain text** copied from a PDF or a page — `1.` / `Problem 1` headings and
  `(A) ... (E)` choices. Text copied from the rendered AoPS page works too: its
  `[asy]` diagrams are kept like `<asy>` ones and its "Solution" link lines are
  dropped.

Answer keys: AoPS's `# B` list, `1. B` lines, `1B 2C ...`, or the bare letters
(`BCDAE...`). AIME keys are integers.

Asymptote diagrams cannot be drawn here (that needs the Asymptote compiler), so
a problem with one is flagged and its source kept, and the page says so.
"""
import json
import os
import re
import time
from datetime import datetime

from backend.amc import catalog, official_solutions, store, tagging
from backend.config.settings import database_url
from backend.database.connection import connect

LETTERS = 'ABCDE'


# ---------------------------------------------------------------------------
# Parsing a contest
# ---------------------------------------------------------------------------
_CHOICE_MARK = re.compile(
    # \textbf{(A)}, and the older pages' \mathrm{(A) \ } with its spacing inside the braces.
    r'(?:\\(?:textbf|mathrm|text|textrm|mathbf|bf|rm)\s*\{\s*\(\s*([A-E])\s*\)(?:\s|\\[ ,;:]|~)*\}'
    r'|\(\s*\\(?:textbf|mathrm|text|textrm|mathbf)\s*\{\s*([A-E])\s*\}\s*\)'               # (\mathrm{A})
    r'|\\(?:textbf|mathrm|text|textrm|mathbf)\s*\{\s*([A-E])\s*\}'                          # \textbf{A}
    r'|\(\s*([A-E])\s*\))')                                                                 # (A)


def _outside_math(text, at):
    """True when position `at` is not inside `$...$` or `$$...$$` (escaped `\\$` aside)."""
    # `$$` opens or closes one display block, so it counts once, not twice.
    return len(re.findall(r'(?<!\\)\$\$|(?<!\\)\$', text[:at])) % 2 == 0


def katex_compat(text):
    """LaTeX the wiki uses that KaTeX cannot draw, as LaTeX it can. Safe to run
    twice, and on text already in `$...$` (scripts/repair_amc_math.py does)."""
    # KaTeX has `array` but no `tabular`, nor tabular's position argument
    # (`\begin{tabular}[t]{|c|c|}`, 2008 AMC 10B #2).
    text = re.sub(r'\\(begin|end)\{tabular\}', r'\\\1{array}', text)
    text = re.sub(r'\\begin\{array\}\s*\[[tbc]\]', r'\\begin{array}', text)
    # Nor `\multicolumn`: an empty one is a spacer row and goes (2008 AMC 10B #2);
    # one with text keeps the text in its first cell.
    text = re.sub(r'\\multicolumn\{\d+\}\{[^{}]*\}\{\s*\}\s*\\\\', '', text)
    text = re.sub(r'\\multicolumn\{\d+\}\{[^{}]*\}\{([^{}]*)\}', r'\1', text)
    # `\overgroup` but no `\overarc` (2019 AMC 10B #20).
    text = re.sub(r'\\overarc(?![A-Za-z])', r'\\overgroup', text)
    # No `\textdollar` (2014 AMC 10A #3, #11) or `\mathdollar` (2007 AMC 10A #5): `\$`.
    text = re.sub(r'\\(?:text|math)dollar(?![A-Za-z])\s*', r'\\$', text)
    # No `\mbox` (2004 AIME I #15) or `\hdots` (2003 AMC 12A #23).
    text = re.sub(r'\\mbox(?![A-Za-z])', r'\\text', text)
    text = re.sub(r'\\hdots(?![A-Za-z])', r'\\cdots', text)
    # A no-break space after a backslash is not a command (2005 AMC 10A #13); anywhere, a space.
    return text.replace('\u00a0', ' ')


_BEFORE_TAG = re.compile(r'\s*<(?:i|c)?math>')


def _escape_bare_dollars(text):
    """`$` straight before a math tag, read left to right: in text it is a dollar
    sign (`\\$`); closing `$...$` math (a pasted post's `$x$<math>y</math>`) it stays."""
    out, in_math, i = [], False, 0
    while i < len(text):
        if text.startswith('\\$', i):
            out.append('\\$')
            i += 2
            continue
        ch = text[i]
        if ch == '$' and not in_math and not text.startswith('$$', i) and _BEFORE_TAG.match(text, i + 1):
            out.append('\\$')
        elif ch == '$' and in_math and not text.startswith('$$', i) and text.startswith('<', i + 1) \
                and _BEFORE_TAG.match(text, i + 1):
            # Closing `$x$` straight into a tag would meet its `$` as `$$`.
            in_math = False
            out.append('$ ')
        else:
            if ch == '$':
                in_math = not in_math
            out.append(ch)
        i += 1
    return ''.join(out)


def _math_to_dollars(text):
    """<math>, <imath>, <cmath> and \\[ \\] into $...$ / $$...$$, and the LaTeX
    environments KaTeX cannot draw into ones it can."""
    # Math tags written back to back (`<math>\triangle</math><math>EBD</math>`,
    # 2011 AMC 10B #9) would meet as `$$`, which opens display math instead.
    text = re.sub(r'(</(?:i|c)?math>)(?=<(?:i|c)?math>)', r'\1 ', text)
    # A bare `$` in the wiki's text is a dollar sign, not math: `cost $<math>3</math>`
    # (2006 AMC 10A #1) would otherwise run into the math as `$$3$`.
    text = _escape_bare_dollars(text)
    text = re.sub(r'<cmath>(.*?)</cmath>', lambda m: '$$' + m.group(1).strip() + '$$', text, flags=re.S)
    # The wiki writes inline math as <math> or, on newer pages, <imath>.
    text = re.sub(r'<i?math>(.*?)</i?math>', lambda m: '$' + m.group(1).strip() + '$', text, flags=re.S)
    # A math block that only breaks the line (`<imath>\newline</imath>`) is just a line break.
    text = re.sub(r'\$\s*\\newline\s*\$', '\n', text)
    # A display block on its own line, so one that runs straight into the next
    # math (`\[a\]\[b\]`, or `...?\]$\textbf{(A)}`) stays apart from it.
    text = re.sub(r'\\\[(.*?)\\\]', lambda m: '\n$$' + m.group(1).strip() + '$$\n', text, flags=re.S)
    text = text.replace('$$$$', '$$\n$$')
    # `\( ... \)` is inline math too (2023 AMC 10B #18 writes its choices so).
    text = re.sub(r'\\\((.*?)\\\)', lambda m: m.group(0) if not _outside_math(text, m.start())
                  else '$' + m.group(1).strip() + '$', text, flags=re.S)
    text = katex_compat(text)
    out, last = [], 0
    for m in re.finditer(r'\\begin\{(align|eqnarray)\*?\}(.*?)\\end\{\1\*?\}', text, flags=re.S):
        block = '\\begin{aligned}' + m.group(2).strip() + '\\end{aligned}'
        # Written bare in the text (as the AoPS wiki does), it needs its own `$$`.
        out.append(text[last:m.start()] + ('\n$$' + block + '$$\n' if _outside_math(text, m.start()) else block))
        last = m.end()
    return ''.join(out) + text[last:]


_EMPHASIS = {'i': r'\textit', 'em': r'\textit', 'b': r'\textbf', 'strong': r'\textbf', 'u': r'\underline'}


def _emphasis_to_math(text):
    """HTML emphasis (`<i><u>not</u></i>`, 2019 AMC 10B #5) as KaTeX, since the
    page escapes plain text: `$\\textit{\\underline{\\text{not}}}$`."""
    open_, close = '\x00', '\x01'
    def latex(inner):
        # Words become \text{...}; spans already converted keep their LaTeX.
        return ''.join(part[1:-1] if part.startswith(open_) else (r'\text{' + part + '}' if part else '')
                       for part in re.split('(%s[^%s]*%s)' % (open_, close, close), inner))
    innermost = r'<(i|em|b|strong|u)>([^<]*?)</\1>'
    while re.search(innermost, text, flags=re.I):
        text = re.sub(innermost, lambda m: open_ + _EMPHASIS[m.group(1).lower()] + '{' + latex(m.group(2)) + '}' + close,
                      text, flags=re.I)
    return re.sub('%s([^%s]*)%s' % (open_, close, close), r'$\1$', text)


def _clean_wiki(text):
    """Wiki markup that is not math, removed or reduced to its words."""
    # Before `{{...}}` templates go: a choice letter wrapped in doubled braces, `\textbf{{(B)}}` (2013 AMC 10B #5).
    text = re.sub(r'\\(textbf|mathrm|text|textrm|mathbf)\s*\{\{\s*(\(\s*[A-E]\s*\))\s*\}\}', r'\\\1{\2}', text)
    text = re.sub(r'<!--.*?-->', '', text, flags=re.S)
    # A dollar sign typed as an HTML entity (`&#36;<math>0.50</math>`, 2010 AMC 10A #8)
    # is an escaped one, which the page draws as `$` in text and in math alike.
    text = re.sub(r'&#0*36;|&dollar;', r'\\$', text)
    text = re.sub(r'\[\[(?:Image|File):[^\]]*\]\]', '', text, flags=re.I)
    # A full stop typed after the link goes with it (2015 AMC 10A #25).
    text = re.sub(r'\[\[[^\]|]*\|\s*Solution[^\]]*\]\][ \t]*\.?', '', text, flags=re.I)
    text = re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]', r'\1', text)
    text = re.sub(r'\[https?://\S+\s+([^\]]*)\]', r'\1', text)
    # Wiki bold and italics (`''word''`) go, but not inside math, where `P''`
    # is a double prime (2021 Fall AMC 10B #17).
    parts = re.split(r'(<(?:i|c)?math>.*?</(?:i|c)?math>|(?<!\\)\$\$.*?(?<!\\)\$\$|(?<!\\)\$.*?(?<!\\)\$)',
                     text, flags=re.S)
    text = ''.join(part if i % 2 else re.sub(r"'''?", '', part) for i, part in enumerate(parts))
    text = _emphasis_to_math(text)
    # A tag name ends at a space, `/` or `>`: `p<\dfrac{1}{8}` ... `p>` in a
    # choices line is two inequalities, not a <p> tag (2016 AMC 10A #12).
    text = re.sub(r'</?(?:center|div|span|p|br|small|big|sup|sub)(?:\s[^>]*)?/?>', ' ', text, flags=re.I)
    # Wiki templates (`{{AMC10 Problems|...}}`) go, but not inside math, where
    # `{{{2008}}}` is braces around a choice (2008 AMC 10B #13, #17): just `{2008}`.
    parts = re.split(r'(<(?:i|c)?math>.*?</(?:i|c)?math>|(?<!\\)\$\$.*?(?<!\\)\$\$|(?<!\\)\$.*?(?<!\\)\$)',
                     text, flags=re.S)
    text = ''.join(re.sub(r'\{\{\{([^{}]*)\}\}\}', r'{\1}', part) if i % 2 else re.sub(r'\{\{[^}]*\}\}', '', part)
                   for i, part in enumerate(parts))
    # Wiki list items (`* item`, `*item`) as bullet lines.
    text = re.sub(r'^\s*\*+\s*', '• ', text, flags=re.M)
    return text


def _split_choices(block, keep_math=False):
    """`\\textbf{(A) } 3 \\qquad \\textbf{(B) } 4 ...` into five strings, or None.

    With `keep_math`, each choice keeps its own `$...$`, for choices one to a
    line that mix math and words (`$\\textbf{(A)}\\: x>y$ and $y=z$`).
    """
    marks = list(_CHOICE_MARK.finditer(block))
    letters = [next(g for g in m.groups() if g) for m in marks]
    # The first run of A, B, C, D, E in order.
    for start in range(len(marks)):
        if letters[start:start + 5] == list(LETTERS):
            picked = marks[start:start + 5]
            break
    else:
        return None
    out = []
    for i, m in enumerate(picked):
        end = picked[i + 1].start() if i + 1 < 5 else len(block)
        part = block[m.end():end]
        part = re.sub(r'\\(?:qquad|quad|hspace\{[^}]*\}|hfill|\\|newline|;|,|:)|~|&', ' ', part)
        # A `\ ` before or after the choice is padding; one inside it is a space
        # math would otherwise drop (`2\ \text{by}\ 4`, 2012 AMC 10A #2).
        part = re.sub(r'^(?:\s|\\ )+|(?:\s|\\ )+$', ' ', part)
        if keep_math:
            part = _own_math(part, opens_in_math=not _outside_math(block, m.start()))
        else:
            # Math delimiters go; an escaped `\$` is a dollar sign and stays (`\textbf{(A) }\$46`).
            part = re.sub(r'(?<!\\)\$', ' ', part)
        part = re.sub(r'\s+', ' ', part).strip().rstrip(',;').strip()
        if not part:
            return None
        out.append(part)
    return out


def _own_math(part, opens_in_math):
    """One choice cut from running text, with balanced `$...$` of its own.

    A choice whose letter sat in math (`$\\textbf{(A)}\\: x>y$ and $y=z$`)
    starts inside that math, and ends on the next choice's opening `$`.
    """
    if opens_in_math:
        part = '$' + part
    if len(re.findall(r'(?<!\\)\$', part)) % 2:
        part = re.sub(r'(?<!\\)\$(?!.*(?<!\\)\$)', ' ', part, flags=re.S)
    # Pair the delimiters left to right; an empty pair is what a letter on its
    # own left behind (`$\\textbf{(A) }$ Purple ...`).
    return re.sub(r'(?<!\\)\$(.*?)(?<!\\)\$',
                  lambda m: '$' + m.group(1).strip() + '$' if m.group(1).strip() else ' ', part, flags=re.S)


def _choice_text(raw):
    """One choice as display text: math if it looks like math, words if not."""
    # Words need a word in them: `I only` is words, `B - A` (2011 AMC 10B #4) is math.
    if re.fullmatch(r'[A-Za-z][A-Za-z ,.\'-]*', raw) and ' ' in raw and re.search(r'[A-Za-z]{2}', raw):
        return raw
    # Only a choice that is one \text{...} and nothing else is plain words;
    # `\text{The node } \dfrac{20}{27} \text{ does not ...}` is still math.
    words = re.fullmatch(r'\\text\{([^{}]*)\}', raw)
    if words:
        return words.group(1).strip()
    return '$' + raw + '$'


def _find_choices(body):
    """The choices in a problem body, and the body without them."""
    # Math blocks first: AoPS writes the choices as one (sometimes two) of them.
    # `\$` is a dollar sign, not a delimiter.
    blocks = list(re.finditer(r'(?<!\\)\$\$(.+?)(?<!\\)\$\$|(?<!\\)\$(.+?)(?<!\\)\$', body, flags=re.S))
    for i, m in enumerate(blocks):
        inner = m.group(1) or m.group(2)
        if not _CHOICE_MARK.search(inner):
            continue
        # Join this block with the ones right after it, for choices split
        # across lines (A-C on one, D-E on the next) or into a run of math
        # tags mid-choice (`ac-ad</math> <math>+bc-bd`, 2011 AMC 10A #9).
        joined, end = inner, m.end()
        for nxt in blocks[i + 1:i + 9]:
            between = body[end:nxt.start()]
            if between.strip():
                break
            joined += ' ' + (nxt.group(1) or nxt.group(2))
            end = nxt.end()
        choices = _split_choices(joined)
        if choices:
            return [_choice_text(c) for c in choices], (body[:m.start()] + body[end:]).strip()
    # Plain text: (A) 3 (B) 4 ...
    choices = _split_choices(body)
    if choices:
        first = _CHOICE_MARK.search(body)
        statement = body[:first.start()]
        # Choices one to a line (`<math>\\textbf{(A) }</math> All schools ...`)
        # are found here, and the first one's opening `$` is left behind.
        if not _outside_math(body, first.start()):
            statement = re.sub(r'(?<!\\)\$+\s*$', '', statement.rstrip())
        # Choices that mix math and words keep their own math.
        mixed = _split_choices(body, keep_math=True)
        if mixed and any(re.search(r'(?<!\\)\$', c) for c in mixed):
            whole = [re.fullmatch(r'\$([^$]*)\$', c) for c in mixed]
            return [_choice_text(w.group(1)) if w else c for w, c in zip(whole, mixed)], statement.strip()
        return [_choice_text(c) if re.search(r'[\\^_{}]', c) else c for c in choices], statement.strip()
    return None, body


def _tidy(text):
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


#: A picture's file name left in the text (`2006amc10b04.gif`, `AIME I 2007-10.png`).
_FILE_NAME = re.compile(r'\s*(?<![\w:/|])(?:(?:AIME|AMC|(?:19|20)\d\d)[\w \t-]{0,40}?)\.(?:png|gif|jpe?g|svg)\b', re.I)
#: Lines that were links or layout on the page, not part of the problem.
_LEFTOVER_LINE = re.compile(r'^\s*(?:\[?Solutions?(?:\s+\d+)?\]?(?:\([^)\n]*\))?|\(Solutions?\)|</?center>|center)\s*$',
                            re.M | re.I)
#: A problem that cannot do without its picture.
_NEEDS_FIGURE = re.compile(r'\b(?:shown|in the figure|the diagram|the graph below)\b', re.I)


def drop_leftovers(text):
    """(`text` without what the page around it left behind, whether the problem
    speaks of a picture that is not here: only its file name or its centering was)."""
    without = _FILE_NAME.sub('', _LEFTOVER_LINE.sub('', text))
    gone = bool(_FILE_NAME.search(text) or re.search(r'^\s*</?center>\s*$|^\s*center\s*$', text, re.M | re.I))
    return without, gone and bool(_NEEDS_FIGURE.search(without))


def _split_problems(source):
    """{number: body} from `==Problem N==` headings, or `N.` / `Problem N` lines."""
    heads = list(re.finditer(r'^\s*==+\s*Problem\s*(\d+)\s*==+\s*$', source, flags=re.M | re.I))
    if not heads:
        heads = list(re.finditer(r'^\s*(?:Problem\s+(\d+)\s*[:.]?|(\d+)\s*[.)])\s+', source, flags=re.M | re.I))
    out = {}
    for i, h in enumerate(heads):
        number = int(next(g for g in h.groups() if g))
        end = heads[i + 1].start() if i + 1 < len(heads) else len(source)
        body = source[h.end():end]
        # A later `==See also==` or similar section ends the last problem.
        body = re.split(r'^\s*==+\s*(?:See also|Solution|Answer|Video)', body, flags=re.M | re.I)[0]
        if number not in out:
            out[number] = body
    return out


def parse_contest(source, level):
    """The pasted page as [{'number', 'statement', 'choices', 'diagram'}]."""
    count = catalog.FORMATS[level]['count']
    problems = []
    for number, body in sorted(_split_problems(source).items()):
        if not 1 <= number <= count:
            continue
        # <asy> in wiki source; [asy] in text copied from the rendered page.
        diagrams = [a or b for a, b in re.findall(r'<asy>(.*?)</asy>|\[asy\](.*?)\[/asy\]', body, flags=re.S)]
        body = re.sub(r'<asy>.*?</asy>|\[asy\].*?\[/asy\]', '\n\n', body, flags=re.S)
        # A page copied as text keeps its "Solution" links as lines of their own
        # (as markdown, `[Solution](...)`, from some browsers' copy).
        # A picture the wiki failed to render arrives as this message (sometimes
        # as a markdown link). The problem has a figure we do not have.
        thumbnail = r'\[?Error creating thumbnail:[^\]\n$]*?(?:destination|\])\]?(?:\([^)\n]*\))?'
        missing_image = bool(re.search(thumbnail, body, flags=re.I))
        body = re.sub(thumbnail, '\n\n', body, flags=re.I)
        has_image = missing_image or bool(re.search(r'\[\[(?:Image|File):', body, flags=re.I))
        body, named_image = drop_leftovers(_math_to_dollars(_clean_wiki(body)))
        has_image = has_image or named_image
        # As on the wiki, a single line break inside a paragraph is a space (the
        # source wraps long lines). Blank lines, bullets and display math stay.
        body = re.sub(r'[ \t]*(?<!\n)(?<!\$\$)\n(?!\n|\s*•|\s*\$\$)[ \t]*', ' ', body)
        choices = None
        if level != 'AIME':
            choices, body = _find_choices(body)
        problems.append({
            'number': number,
            'statement': _tidy(body),
            'choices': choices,
            'diagram': '\n\n'.join(d.strip() for d in diagrams) or ('image' if has_image else ''),
        })
    return problems


def parse_key(source, level):
    """The answer key as a list: letters for the AMC, integers for the AIME."""
    count = catalog.FORMATS[level]['count']
    text = re.sub(r'<[^>]+>|\{\{[^}]*\}\}', ' ', source)
    if level == 'AIME':
        found = []
        for line in text.splitlines():
            line = line.strip().lstrip('#*').strip()
            m = re.fullmatch(r'(?:\d+\s*[.):-]\s*)?(\d{1,3})', line)
            if m:
                found.append(int(m.group(1)))
        if len(found) < count:
            found = [int(x) for x in re.findall(r'\b\d{1,3}\b', text)]
            # "1. 204 2. 33 ..." — every other number is the problem number.
            if len(found) == 2 * count and found[0::2] == list(range(1, count + 1)):
                found = found[1::2]
        return found[:count] if len(found) >= count else found
    found = []
    for line in text.splitlines():
        line = line.strip().lstrip('#*').strip()
        m = re.fullmatch(r'(?:\d+\s*[.):-]?\s*)?\(?([A-E])\)?', line)
        if m:
            found.append(m.group(1))
    if len(found) < count:
        compact = re.sub(r'\s+', '', text)
        if re.fullmatch(r'[A-E]+', compact):
            found = list(compact)
        else:
            found = re.findall(r'(?:^|[^A-Za-z])([A-E])(?![A-Za-z])', text)
    return found[:count] if len(found) >= count else found


def check(contest_id, problems_source, key_source):
    """Parse one contest's problems and key: (problems, key, issues, complete).

    `complete` means it can be saved: every problem found with text, and a full
    answer key. Missing answer choices are reported but do not block it.
    """
    c = catalog.PAST_BY_ID[contest_id]
    level, count = c['level'], c['count']
    parsed = [p for p in parse_contest(problems_source, level) if 1 <= p['number'] <= count]
    key = parse_key(key_source, level)
    numbers = {p['number'] for p in parsed}
    missing = [n for n in range(1, count + 1) if n not in numbers]
    no_choices = [p['number'] for p in parsed if level != 'AIME' and not p['choices']]
    empty = [p['number'] for p in parsed if not p['statement']]
    key_ok = len(key) == count
    issues = []
    if missing:
        issues.append('Problems {} were not found.'.format(', '.join(map(str, missing))))
    if no_choices:
        issues.append('Problems {} have no answer choices.'.format(', '.join(map(str, no_choices))))
    if empty:
        issues.append('Problems {} have no text.'.format(', '.join(map(str, empty))))
    if not key_ok:
        issues.append('The answer key has {} of {} answers.'.format(len(key), count))
    return parsed, key, issues, not (missing or empty or not key_ok)


# ---------------------------------------------------------------------------
# Many contests at once, from the AoPS wiki's API
# ---------------------------------------------------------------------------
API = 'https://artofproblemsolving.com/wiki/api.php'
#: Contests per batch link: two pages each (problems and answer key), and a
#: size the browser shows and copies without trouble (about 1 MB).
BATCH = 8


def _page_index():
    """{'2023_AMC_10A_Problems': (contest_id, 'problems'), ...}."""
    out = {}
    for c in catalog.PAST:
        out[c['problems_url'].rsplit('/', 1)[1]] = (c['id'], 'problems')
        out[c['answers_url'].rsplit('/', 1)[1]] = (c['id'], 'key')
    return out


def batch_urls(contest_ids):
    """Links to the AoPS API that return the wiki source of these contests'
    problem pages and answer keys, BATCH contests to a link. Opened in a
    browser, each is one page of JSON to copy and paste into the importer."""
    from urllib.parse import urlencode
    rows = [catalog.PAST_BY_ID[cid] for cid in contest_ids if cid in catalog.PAST_BY_ID]
    out = []
    for i in range(0, len(rows), BATCH):
        chunk = rows[i:i + BATCH]
        titles = []
        for c in chunk:
            titles += [c['problems_url'].rsplit('/', 1)[1], c['answers_url'].rsplit('/', 1)[1]]
        query = urlencode({'action': 'query', 'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main',
                           'format': 'json', 'formatversion': '2', 'redirects': '1', 'titles': '|'.join(titles)})
        out.append({'url': API + '?' + query, 'contests': [c['id'] for c in chunk],
                    'label': '{} – {}'.format(chunk[0]['name'], chunk[-1]['name']) if len(chunk) > 1 else chunk[0]['name']})
    return out


def _json_blobs(text):
    """Every JSON object in the pasted text (one per batch page), skipping
    whatever the browser put around them."""
    decoder = json.JSONDecoder()
    i, out = 0, []
    while True:
        i = text.find('{', i)
        if i < 0:
            return out
        try:
            obj, end = decoder.raw_decode(text, i)
        except ValueError:
            i += 1
            continue
        if isinstance(obj, dict):
            out.append(obj)
        i = end


def _pages(blob):
    """[(title, wiki source)] from one API reply, formatversion 1 or 2, with
    each redirect's original title kept alongside its target."""
    query = blob.get('query') or {}
    pages = query.get('pages') or []
    if isinstance(pages, dict):
        pages = list(pages.values())
    aliases = {}
    for r in (query.get('normalized') or []) + (query.get('redirects') or []):
        aliases.setdefault(r.get('to'), []).append(r.get('from'))
    out = []
    for page in pages:
        revs = page.get('revisions') or []
        if not revs:
            continue
        rev = revs[0]
        content = (((rev.get('slots') or {}).get('main') or {}).get('content')
                   or ((rev.get('slots') or {}).get('main') or {}).get('*') or rev.get('content') or rev.get('*'))
        if not content:
            continue
        titles = [page.get('title', '')]
        frontier = list(titles)
        while frontier:
            t = frontier.pop()
            for older in aliases.get(t, []):
                if older not in titles:
                    titles.append(older)
                    frontier.append(older)
        out.append((titles, content))
    return out


def read_bundle(text):
    """{contest_id: {'problems': source, 'key': source}} from pasted API JSON."""
    index = _page_index()
    found = {}
    for blob in _json_blobs(text):
        for titles, content in _pages(blob):
            for title in titles:
                hit = index.get((title or '').replace(' ', '_'))
                if hit:
                    found.setdefault(hit[0], {})[hit[1]] = content
                    break
    return found


def import_bundle(text, save, username):
    """Check every contest in the pasted batches; with `save`, store the
    complete ones. One row per contest found, in catalogue order."""
    found = read_bundle(text)
    order = {c['id']: i for i, c in enumerate(catalog.PAST)}
    rows = []
    for cid in sorted(found, key=lambda x: order[x]):
        pages = found[cid]
        parsed, key, issues, complete = check(cid, pages.get('problems', ''), pages.get('key', ''))
        if 'problems' not in pages:
            issues = ['The problems page was not in the paste.'] + issues
        if 'key' not in pages:
            issues = ['The answer key was not in the paste.'] + [x for x in issues if not x.startswith('The answer key has')]
        saved = False
        if save and complete:
            save_contest(cid, parsed, key, username)
            saved = True
        rows.append({'id': cid, 'name': catalog.PAST_BY_ID[cid]['name'], 'problems': len(parsed),
                     'count': catalog.PAST_BY_ID[cid]['count'], 'answers': len(key), 'complete': complete,
                     'diagrams': sum(1 for p in parsed if p['diagram']), 'issues': issues, 'saved': saved})
    return rows


# ---------------------------------------------------------------------------
# Tagging: what topic and how hard
# ---------------------------------------------------------------------------
#: Keyword rules, in priority order. The first match is the problem's topic and
#: the next two distinct matches its secondary topics. A guess, and the pages
#: say so: amcstep's tags are a person's judgment and these are a regex's.
_TOPIC_RULES = [
    ('expected-value', r'expected (?:value|number)'),
    ('conditional-probability', r'given that|conditional'),
    ('geometric-probability', r'(?:random|uniformly).{0,80}(?:interval|inside|interior|on the segment|in the square|in the region|real number)'),
    ('probability', r'probabilit|at random|randomly|fair (?:coin|die|dice)'),
    ('games-strategy', r'\bgame\b|takes turns|winning strategy|players? (?:alternate|take)|guarantee a win'),
    ('clocks-calendars', r'clock|o\'clock|calendar|day of the week|monday|tuesday|wednesday|thursday|friday|saturday|sunday|a\.m\.|p\.m\.'),
    ('data-graphs', r'bar graph|pie chart|the table|histogram|the graph shows|venn'),
    ('conics', r'ellipse|hyperbola|parabola|focus|foci|directrix'),
    ('cyclic-quadrilaterals', r'cyclic|inscribed (?:in|quadrilateral)[^.]{0,40}quadrilateral|quadrilateral[^.]{0,60}inscribed'),
    ('trigonometry', r'\\sin|\\cos|\\tan|\\cot|\\sec|\\csc|sine|cosine|tangent of'),
    ('logarithms', r'\\log|logarithm|\\ln'),
    ('complex-numbers', r'complex number|\bi\^|\bz\^|imaginary|\\overline\{z\}|\bi\s*=\s*\\sqrt\{-1\}'),
    ('solid-geometry', r'cube|sphere|cylinder|cone|prism|pyramid|tetrahedr|volume|octahedr|faces?\b'),
    ('lattice-paths', r'lattice|grid|path[s]? from|unit steps|moves? (?:up|right)'),
    ('triangle-centers', r'incenter|circumcenter|centroid|orthocenter|angle bisector|median|altitude|incircle|circumcircle'),
    ('circles', r'circle|radius|radii|diameter|tangent|chord|inscribed|circumscribed|\barcs?\b|semicircle'),
    ('area-ratios', r'ratio of the areas?|area of triangle [a-z]+ to|fraction of the area'),
    ('coordinate-geometry', r'coordinate|\bxy-plane|cartesian|\(\s*-?\d+\s*,\s*-?\d+\s*\)|slope|\by\s*=\s*\d*x|line through'),
    ('transformations', r'reflect|rotat|translat|symmetr'),
    ('similar-triangles', r'similar|parallel to'),
    ('right-triangles', r'right triangle|hypotenuse|pythag|right angle|\\angle [a-z]+\s*=\s*90'),
    ('angle-chasing', r'\\angle|degrees|\^\\circ|\bangles?\b'),
    ('triangles', r'triangle'),
    ('quadrilaterals', r'trapezoid|rhombus|parallelogram|kite|quadrilateral|rectangle'),
    ('polygons', r'hexagon|pentagon|octagon|polygon|regular|decagon|dodecagon|-gon\b'),
    ('area', r'\barea\b|perimeter|square'),
    ('factorials', r'\d!|n!|factorial|trailing zeros|zeros at the end'),
    ('decimals-fractions', r'repeating decimal|decimal (?:expansion|representation)|\\overline\{\d|terminating'),
    ('gcd-lcm', r'\\gcd|\\operatorname\{lcm\}|\\text\{lcm\}|greatest common (?:divisor|factor)|least common multiple|relatively prime'),
    ('modular-arithmetic', r'remainder|divided by|\\pmod|\\bmod|\bmod\b|last (?:two |three )?digits?|units digit|ones digit'),
    ('digits-bases', r'\bdigits?\b|base[- ]\d|base \$|palindrom'),
    ('perfect-powers', r'perfect (?:square|cube|power)|square of an integer|squares? of integers'),
    ('factors-divisors', r'divisors?|factors?|prime factor'),
    ('diophantine', r'ordered pairs? of (?:positive )?integers|integer solutions|in integers|ordered triples? of (?:positive )?integers'),
    ('parity', r'\bodd\b|\beven\b'),
    ('divisibility', r'divisible|prime|multiple of'),
    ('floor-ceiling', r'\\lfloor|\\lceil|greatest integer|floor'),
    ('absolute-value', r'\|x|\|\s*[a-z]\s*[-+]|absolute value|\\lvert'),
    ('binomial-theorem', r'expansion of|coefficient of|\(\s*[a-z0-9]+\s*[+-]\s*[a-z0-9]+\s*\)\^\{?\d{2,}'),
    ('binomial-coefficients', r'\\binom|pascal|\\choose'),
    ('sequences-series', r'sequence|arithmetic progression|geometric (?:sequence|series|progression)|\ba_\{?n|sum of the first|\\sum'),
    ('polynomials', r'polynomial|roots?\b|zeros? of|\bp\(x\)|cubic'),
    ('quadratics', r'x\^2|quadratic'),
    ('functions', r'f\(|function|g\('),
    ('graphs-transformations', r'graph'),
    ('nonlinear-systems', r'xy\s*=|x\^2\s*\+\s*y\^2|system of equations'),
    ('inequalities', r'minimum|maximum|least possible|greatest possible|largest possible|smallest possible|inequalit|\\le|\\ge'),
    ('statistics', r'\bmean\b|median|\bmode\b|average|arithmetic mean'),
    ('pigeonhole', r'guarantee|must be (?:at least|true)|at least two of'),
    ('graph-theory', r'tournament|round[- ]robin|handshake|shook hands|edges?\b|vertices of a graph|friends?\b'),
    ('symmetry-counting', r'rotations? (?:are|is) considered|indistinguishable|up to rotation|colou?r(?:ed|ings?)'),
    ('invariants', r'repeatedly|operation|replaced? (?:by|with)|step(?:s)? (?:is|are) repeated|process'),
    ('logic', r'truth|liar|knight|knave|always tells|statements?|exactly one of'),
    ('permutations', r'arrange|permutation|orderings?\b|in what order|lineup|in a row|seat'),
    ('combinations', r'how many ways|choose|committee|subsets?|select'),
    ('basic-counting', r'how many'),
    ('word-problems', r'percent|\\%|\brate\b|speed|mph|miles|hours?|minutes|cost|dollars|\\\$|price|ratio'),
    ('estimation', r'closest to|approximately|nearest'),
    ('arithmetic', r'\\frac|\\cdot|\\times|value of'),
    ('linear-equations', r'.'),
]


def guess_topics(statement):
    """[primary, up to two secondary] topic ids for a problem's text."""
    low = statement.lower()
    found = []
    for topic, pattern in _TOPIC_RULES:
        if topic not in found and re.search(pattern, low):
            found.append(topic)
            if len(found) == 3:
                break
    if len(found) > 1 and found[-1] == 'linear-equations':
        found.pop()
    return found or ['linear-equations']


def guess_topic(statement):
    return guess_topics(statement)[0]


from backend.amc.scale import RATING_BY_NUMBER, SCALE_BY_NUMBER, aops_at  # noqa: E402
from backend.amc.scale import rating_at as _scale_rating_at, tier as _tier  # noqa: E402


def _bands(level):
    """[(last problem number, rating)] runs on AMC Guide's scale, for the contest guide."""
    out = []
    for number, rating in enumerate(SCALE_BY_NUMBER[level], start=1):
        if out and out[-1][1] == rating:
            out[-1] = (number, rating)
        else:
            out.append((number, rating))
    return out


RATING_BANDS = {level: _bands(level) for level in RATING_BY_NUMBER}


def rating_at(level, number):
    """AMC Guide's 1-12 rating for problem `number` of a `level` paper (backend/amc/scale.py)."""
    return _scale_rating_at(level, number)


def difficulty_at(level, number):
    """The 1-5 difficulty, from the position's rating."""
    return _tier(rating_at(level, number))


def _load_maa_ratings():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'maa_ratings.json')
    try:
        with open(path) as f:
            return {pid: float(r) for pid, r in json.load(f).items()}
    except (OSError, ValueError):
        return {}


#: Problems rated by their own difficulty, from the MAA's share of students
#: answering correctly (scripts/rate_from_maa.py), in half steps.
MAA_RATINGS = _load_maa_ratings()


def problem_rating(pid, level, number):
    """A problem's 1-12 rating: its own where the MAA figure is known, else its slot's."""
    return MAA_RATINGS.get(pid, rating_at(level, number))


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------
def problem_id(contest_id, number):
    return '{}-{}'.format(contest_id, number)


def split_id(pid):
    """('2023-amc-10a', 5), or None for anything that is not an official id."""
    head, _, tail = pid.rpartition('-')
    if head in catalog.PAST_BY_ID and tail.isdigit():
        return head, int(tail)
    return None


#: Answers the contest accepted besides the one its key lists, by problem.
#: 2012 AMC 12B #12: the MAA took (D) 380 and (E) 382, since the wording does
#: not say whether a sequence with no zeros has "all the zeros consecutive".
ALSO_ACCEPTED = {'2012-amc-12b-12': ('E',)}


def _shape(row):
    contest = catalog.PAST_BY_ID[row['contest_id']]
    number = int(row['number'])
    answer = row['answer']
    if contest['level'] == 'AIME':
        answer = int(answer)
    choices = json.loads(row['choices']) if row.get('choices') else None
    pid = problem_id(row['contest_id'], number)
    rating = problem_rating(pid, contest['level'], number)
    # AMC Guide's own write-up, when one has been written for this answer.
    ours = official_solutions.for_problem(pid, answer) or {}
    # Its topics are a person's reading. Without one, the hand-sorted tags
    # (backend/amc/tagging.py); a paper imported after those were made falls
    # back to keywords in its text.
    tags = list(ours.get('topics') or tagging.topics_for(pid) or guess_topics(row['statement']))
    return {
        'id': pid,
        'level': contest['level'],
        'topic': tags[0],
        'also': tags[1:],
        'technique': tagging.technique_for(pid) or 'official',
        'rating': rating,
        'aops': rating / 2,
        'difficulty': _tier(rating),
        'statement': row['statement'],
        'choices': choices,
        'answer': answer,
        'also_accepted': ALSO_ACCEPTED.get(pid, ()),
        'solution': ours.get('steps'), 'insight': ours.get('insight'), 'trap': ours.get('trap'),
        'official': True,
        'contest': row['contest_id'],
        'number': number,
        'diagram': row.get('diagram') or '',
        'aops_url': '{}/Problem_{}'.format(contest['problems_url'], number),
    }


#: The imported problems, read once and kept. Keyed by which database they came
#: from (the tests switch databases between cases) and re-read after a minute,
#: so a contest imported through another server process shows up here too.
#:
#: `shaped` keeps each row's shaped problem under the stored row it came from,
#: so the minute's re-read only re-shapes rows whose stored text changed. The
#: read itself is ~10 ms; shaping all ~3,400 (tagging each statement with
#: `guess_topics`) is ~250 ms, and it used to land on whichever request came
#: in after the minute was up, in every server process.
_cache = {'rows': None, 'source': None, 'at': 0.0, 'shaped': {}}
CACHE_SECONDS = 60

_COLUMNS = ('contest_id', 'number', 'statement', 'choices', 'answer', 'diagram', 'topic')


def forget():
    _cache['rows'] = None
    _cache['shaped'] = {}


def _source():
    from backend.database import connection
    return database_url() or connection.DB_PATH


def all_problems():
    """Every imported problem, in contest order (newest contest first)."""
    now = time.monotonic()
    if (_cache['rows'] is None or _cache['source'] != _source()
            or now - _cache['at'] > CACHE_SECONDS):
        if _cache['source'] != _source():
            _cache['shaped'] = {}
        _cache['source'] = _source()
        _cache['at'] = now
        con = connect()
        try:
            rows = [dict(zip(r.keys(), tuple(r))) for r in con.execute(
                'SELECT {} FROM amc_official ORDER BY contest_id DESC, number'.format(
                    ', '.join(_COLUMNS))).fetchall()]
        finally:
            con.close()
        order = {c['id']: i for i, c in enumerate(catalog.PAST)}
        rows.sort(key=lambda r: (order.get(r['contest_id'], 10 ** 6), int(r['number'])))
        before, shaped, out = _cache['shaped'], {}, []
        for r in rows:
            if r['contest_id'] not in catalog.PAST_BY_ID:
                continue
            stored = tuple(r[c] for c in _COLUMNS)
            problem = before.get(stored) or next(iter(store.shape_all([r], _shape)), None)
            if problem is None:
                continue
            shaped[stored] = problem
            out.append(problem)
        _cache['shaped'] = shaped
        _cache['rows'] = out
    return _cache['rows']


#: `all_problems()` by id, for the list it was built from. Rebuilt whenever
#: that list is a different object (the minute's re-read, `forget`, a test's
#: stand-in), so it can never answer from rows that are no longer served.
_index = {'pair': (None, {})}


def get(pid):
    """One imported problem by id, or None.

    A dict lookup, not a scan: the study plan, Insights and the bell look up
    every problem a student has answered, several times over, and a scan of
    every imported problem for each made those pages cost more with every
    answer (about 4,000 scans of 3,355 rows for a 600-answer account)."""
    if not split_id(pid):
        return None
    rows = all_problems()
    built, by_id = _index['pair']
    if built is not rows:
        # First one wins, as the scan it replaces did.
        by_id = {p['id']: p for p in reversed(rows)}
        _index['pair'] = (rows, by_id)
    return by_id.get(pid)


def imported_contests():
    """{contest_id: number of problems imported}."""
    out = {}
    for p in all_problems():
        out[p['contest']] = out.get(p['contest'], 0) + 1
    return out


def is_drawn(diagram):
    """True for a figure redrawn as SVG (drawn on the page), not Asymptote or a missing picture."""
    return bool(diagram) and diagram.lstrip().startswith('<svg')


def save_contest(contest_id, problems, key, username):
    """Store a parsed contest with its key, replacing any earlier import.

    A figure already redrawn as SVG is kept: the paste and the dataset imports
    bring Asymptote or a missing picture, and replacing a paper must not throw
    away the drawing (set with `set_figure`, scripts/figures.py)."""
    now = datetime.now().isoformat(timespec='seconds')
    con = connect()
    try:
        with con:
            drawn = {int(r[0]): r[1] for r in con.execute(
                'SELECT number, diagram FROM amc_official WHERE contest_id = ?', (contest_id,)).fetchall()
                if is_drawn(r[1])}
            con.execute('DELETE FROM amc_official WHERE contest_id = ?', (contest_id,))
            for p in problems:
                diagram = p['diagram'] if is_drawn(p['diagram']) else drawn.get(p['number'], p['diagram'])
                con.execute(
                    'INSERT INTO amc_official (contest_id, number, statement, choices, answer, diagram, topic, '
                    'imported_by, imported_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
                    (contest_id, p['number'], p['statement'],
                     json.dumps(p['choices']) if p['choices'] else None,
                     str(key[p['number'] - 1]), diagram, guess_topic(p['statement']), username, now))
    finally:
        con.close()
    forget()


_SVG_BANNED = re.compile(r'<script|<foreignObject|\bon[a-z]+\s*=|javascript:|<image\b|href\s*=\s*["\'](?!#)', re.I)


def set_figure(pid, svg):
    """Store a problem's figure, redrawn as SVG. The page shows it as an image
    (data: URL), but it is checked anyway: one self-contained <svg>, no script,
    event handlers or outside references. Returns an error sentence, or ''."""
    found = split_id(pid)
    if not found:
        return 'No such official problem: {}.'.format(pid)
    text = (svg or '').strip()
    if not (text.startswith('<svg') and text.endswith('</svg>')):
        return 'A figure must be one <svg>...</svg> element.'
    if _SVG_BANNED.search(text):
        return 'A figure may not hold scripts, event handlers, embedded images or outside links.'
    if len(text) > 200_000:
        return 'That figure is far larger than a drawing needs.'
    contest_id, number = found
    con = connect()
    try:
        with con:
            cur = con.execute('UPDATE amc_official SET diagram = ? WHERE contest_id = ? AND number = ?',
                              (text, contest_id, number))
            changed = getattr(cur, 'rowcount', 1)
    finally:
        con.close()
    forget()
    return '' if changed else '{} has not been imported.'.format(pid)


#: A problem that speaks of a figure (when it arrived with none at all).
_MENTIONS_FIGURE = re.compile(r'\b(?:as shown|shown below|shown above|shown in the|the figure|the diagram|'
                              r'pictured|figure below|diagram below)\b', re.I)
#: "Shown below" about an array already in the text is not a missing figure.
_IN_TEXT = re.compile(r'\\begin\{(?:array|tabular|matrix)', re.I)


def undrawn():
    """Problems whose figure is not drawn yet, contest by contest: [(problem, why)],
    why being 'asy' (Asymptote kept, not drawn), 'image' (a picture we do not have)
    or 'mentioned' (no figure came with it, but the text speaks of one)."""
    out = []
    for p in all_problems():
        d = p['diagram'] or ''
        if is_drawn(d):
            continue
        if d == 'image':
            out.append((p, 'image'))
        elif d:
            out.append((p, 'asy'))
        elif _MENTIONS_FIGURE.search(p['statement']) and not _IN_TEXT.search(p['statement']):
            out.append((p, 'mentioned'))
    return out


save = save_contest


def remove(contest_id):
    con = connect()
    try:
        with con:
            con.execute('DELETE FROM amc_official WHERE contest_id = ?', (contest_id,))
    finally:
        con.close()
    forget()
