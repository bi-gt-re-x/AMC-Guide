"""Write solutions ahead of time for the official problems that have none.

    .venv-fastapi/bin/python scripts/write_solutions.py              # what is missing; writes nothing
    .venv-fastapi/bin/python scripts/write_solutions.py --write 50   # write up to 50, newest papers first
    .venv-fastapi/bin/python scripts/write_solutions.py --write 50 --level "AMC 10" --retry
    .venv-fastapi/bin/python scripts/write_solutions.py --save       # database -> a file beside backend/amc/writeups.py

Each one is two calls to the AI model set in .env (one writes it, one checks it),
more when it is turned down, on that key's bill.
They go into the database as they are written (backend/amc/writeups.py), so a
run can be stopped and started again: nothing written is asked for twice. A
problem that is on both that year's AMC 10 and AMC 12 is written once. Only the
main Gemini model is used, never the lighter ones the site falls back to.
`--retry` tries the ones again whose solutions were turned down. The run adds up
what it has spent at RATES and stops itself at `--stop-at` dollars.
"""
import argparse
import concurrent.futures
import json
import os
import re
import sys
import threading
import time

import httpx

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.config import settings     # noqa: E402

settings.load_dotenv()
os.environ['GEMINI_FALLBACK_MODELS'] = ''

from backend.amc import ai, official, writeups      # noqa: E402
from backend.tracking import planner      # noqa: E402

#: A long solution to a hard problem takes the model more than the site would wait.
planner.GEMINI_TIMEOUT = 240.0
planner.GEMINI_MAX_TOKENS = 32000
#: Tries at a problem while the model is busy, and the wait after each (seconds).
BUSY_TRIES = 6
BUSY_WAIT = 20
STOP = threading.Event()
#: Dollars for a million tokens in and out, gemini-3.8-flash until 2026-12-31 (double after).
RATES = (0.75, 3.75)


class Meter:
    """Counts the tokens of every answer by standing in for httpx.post."""
    def __init__(self):
        self.calls = self.sent = self.made = 0
        self.lock, self.post = threading.Lock(), httpx.post

    def __call__(self, *args, **kwargs):
        response = self.post(*args, **kwargs)
        try:
            used = response.json().get('usage') or {}
        except (ValueError, AttributeError):
            return response
        with self.lock:
            self.calls += 1
            self.sent += used.get('prompt_tokens') or 0
            # The total counts the model's thinking, which is billed as output.
            self.made += (used.get('total_tokens') or 0) - (used.get('prompt_tokens') or 0)
        return response

    def cost(self):
        return (self.sent * RATES[0] + self.made * RATES[1]) / 1e6

    def __str__(self):
        return '{} calls, {:,} tokens in, {:,} out, about ${:.2f}'.format(self.calls, self.sent, self.made, self.cost())


METER = Meter()
httpx.post = METER


def _text(p):
    """What makes two problems the same one: their words, choices and answer."""
    return re.sub(r'[\s$]', '', '|'.join([p['statement']] + (p['choices'] or []) + [str(p['answer'])]))


def _said(exc):
    """The whole chain of what went wrong: a spent day arrives wrapped in "busy"."""
    out = []
    while exc is not None:
        out.append(str(exc))
        exc = exc.__cause__
    return ' / '.join(out)


def _one(group):
    p = group[0]
    for tried in range(BUSY_TRIES):
        if STOP.is_set():
            return 'stopped', ''
        try:
            data = writeups.write('', p)
        except ai.AIUnavailable as exc:
            said = _said(exc)
            if 'held up' in said:
                return 'missed', ''
            if 'allowance for the day' in said or 'rejected the key' in said or 'out of inference credits' in said:
                if not STOP.is_set():
                    print('Stopping: ' + said, flush=True)
                STOP.set()
                return 'stopped', said
            if tried == BUSY_TRIES - 1:
                return 'failed', said
            time.sleep(BUSY_WAIT * (tried + 1))
            continue
        for twin in group[1:]:
            ai.remember(writeups.KIND, writeups._key(twin), '', data)
        return 'wrote', ''
    return 'failed', ''


def save():
    """Everything written so far, one problem a line, into the file the site reads first."""
    out = {}
    for p in official.all_problems():
        data = writeups.stored(p) if writeups.wanted(p) else None
        if data:
            out[p['id']] = {'answer': str(p['answer']), **{k: data[k] for k in ('insight', 'solution', 'trap')}}
    lines = ['{}: {}'.format(json.dumps(pid), json.dumps(out[pid], ensure_ascii=False)) for pid in sorted(out)]
    with open(writeups.FILE, 'w', encoding='utf-8') as f:
        f.write('{\n' + ',\n'.join(lines) + '\n}\n')
    print('{} saved to {}.'.format(len(out), os.path.relpath(writeups.FILE)))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--write', type=int, default=0, metavar='N', help='how many to write')
    parser.add_argument('--level', choices=['AMC 10', 'AMC 12', 'AIME'])
    parser.add_argument('--only', default='', metavar='IDS', help='just these problems, split by commas')
    parser.add_argument('--stop-at', type=float, default=100.0, metavar='DOLLARS', help='stop after spending this')
    parser.add_argument('--workers', type=int, default=8)
    parser.add_argument('--retry', action='store_true', help='also the ones turned down before')
    parser.add_argument('--save', action='store_true', help='write the solutions in the database to the file')
    args = parser.parse_args()
    only = set(filter(None, args.only.split(',')))
    groups = {}
    for p in official.all_problems():
        if (writeups.wanted(p) and (not args.level or p['level'] == args.level) and not writeups.stored(p)
                and (not only or p['id'] in only)
                and (args.retry or not ai.cached(writeups.MISSED, writeups._key(p)))):
            groups.setdefault(_text(p), []).append(p)
    todo = sorted(groups.values(), key=lambda g: (-int(g[0]['contest'][:4]), g[0]['contest'], g[0]['number']))
    print('{} without a solution, {} different ones.'.format(sum(map(len, todo)), len(todo)), flush=True)
    todo, counts = todo[:max(0, args.write)], {}
    with concurrent.futures.ThreadPoolExecutor(max(1, args.workers)) as pool:
        running = {pool.submit(_one, g): g[0]['id'] for g in todo}
        for n, done in enumerate(concurrent.futures.as_completed(running), 1):
            what, why = done.result()
            counts[what] = counts.get(what, 0) + 1
            print('{}/{} {} {} {}'.format(n, len(todo), what, running[done], why[:160]).rstrip(), flush=True)
            if n % 25 == 0:
                print('   ' + str(METER), flush=True)
            if METER.cost() >= args.stop_at and not STOP.is_set():
                print('Stopping: the spending limit is reached.', flush=True)
                STOP.set()
    if todo:
        print(', '.join('{} {}'.format(v, k) for k, v in sorted(counts.items())))
        print(METER)
    if args.save:
        save()


if __name__ == '__main__':
    main()
