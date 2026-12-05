"""Tag every official problem with the technique that solves it (and, without a
write-up, its topics), through the AI layer.

    .venv-fastapi/bin/python scripts/tag_techniques.py             # tag what is not tagged yet
    .venv-fastapi/bin/python scripts/tag_techniques.py --limit 40  # a trial run
    .venv-fastapi/bin/python scripts/tag_techniques.py --check     # report only

Writes backend/amc/technique_tags.json (backend/amc/tagging.py says what is in
it and why) after every batch, so a run stopped part way keeps what it did and
the next run picks up from there. Run it again after importing a new paper.
Needs an AI key in .env (GEMINI_API_KEY, XAI_API_KEY or GROQ_API_KEY) and the
database the papers were imported into.
"""
import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(ROOT, '.env'))

from backend.amc import ai, official, official_solutions, tagging  # noqa: E402

BATCH = 20
PAUSE = 2.0


def _steps(p):
    ours = official_solutions.SOLUTIONS.get(p['id'])
    return ours['steps'] if ours else None


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--limit', type=int, default=0, help='tag at most this many problems')
    parser.add_argument('--check', action='store_true', help='report what is tagged, change nothing')
    args = parser.parse_args()

    problems = official.all_problems()
    tags = tagging.load()
    todo = [p for p in problems if p['id'] not in tags]
    print('{} official problems, {} tagged, {} to go.'.format(len(problems), len(problems) - len(todo), len(todo)))
    if args.check or not todo:
        return
    if not ai.provider():
        sys.exit('No AI key is set: ' + ai.status()['setup'])
    if args.limit:
        todo = todo[:args.limit]

    needs_topics = lambda pid: pid not in official_solutions.SOLUTIONS
    done, failed = 0, 0
    for start in range(0, len(todo), BATCH):
        batch = todo[start:start + BATCH]
        for attempt in range(3):
            try:
                reply = ai.ask('', tagging.SYSTEM, tagging.brief_for(batch, _steps), tagging.schema(),
                               tagging.INSTRUCTION, max_tokens=4000)
                break
            except ai.AIUnavailable as exc:
                print('  batch at {} failed ({}), {}'.format(start, exc, 'retrying' if attempt < 2 else 'skipped'))
                reply = None
                time.sleep(PAUSE * (attempt + 2) * 5)
        got = tagging.read_reply(reply, batch, needs_topics)
        tags.update(got)
        tagging.save(tags)
        done += len(got)
        failed += len(batch) - len(got)
        print('  {}/{} tagged{}'.format(start + len(batch), len(todo),
                                        ', {} left for the next run'.format(failed) if failed else ''))
        time.sleep(PAUSE)
    print('Tagged {}. {} official problems untagged.'.format(done, sum(1 for p in problems if p['id'] not in tags)))


if __name__ == '__main__':
    main()
