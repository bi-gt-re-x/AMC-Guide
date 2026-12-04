"""How sure the student was, against how often they were right (backend/amc/confidence.py)."""
import json

import pytest

from backend.amc import catalog, confidence, store
from backend.amc.bank import BY_ID
from backend.database import connection, pg
from tests.test_amc_scoreplan import _wrong

POOL = sorted(p for p in BY_ID if p.startswith('mock10-1-'))


def _a(pid, ok, sure, at='2026-11-01T00:00:00'):
    return {'problem_id': pid, 'correct': ok, 'confidence': sure, 'at': at}


def _many(sure, right, total):
    return [_a(POOL[i % len(POOL)], i < right, sure) for i in range(total)]


def _latest(client, pid):
    return [a for a in store.attempts('tester') if a['problem_id'] == pid][-1]


# -- Storing it ---------------------------------------------------------------
@pytest.mark.parametrize('sent, kept', [('certain', 'certain'), ('somewhat', 'somewhat'), ('guessed', 'guessed'),
                                        ('', ''), (None, ''), ('very', ''), ("x' OR 1=1", '')])
def test_an_answer_keeps_how_sure_they_were(client, sent, kept):
    reply = client.post('/api/amc/problems/{}/attempt'.format(POOL[0]), json={'answer': 'A', 'confidence': sent}).json()
    assert reply['success'] and _latest(client, POOL[0])['confidence'] == kept


def test_it_is_optional(client):
    client.post('/api/amc/problems/{}/attempt'.format(POOL[0]), json={'answer': 'A'})
    assert _latest(client, POOL[0])['confidence'] == ''


def test_a_mock_keeps_it_for_each_answer(client):
    paper = catalog.MOCK_BY_ID['mock-10-6']['problems']
    answers = {'1': str(BY_ID[paper[0]]['answer']), '2': _wrong(paper[1])}
    sure = {'1': 'certain', '2': 'guessed', '3': 'certain', '99': 'certain', 'x': 'certain', '4': 'nope'}
    saved = client.put('/api/amc/contests/mock-10-6/sitting',
                       json={'used': 60, 'answers': answers, 'flags': [], 'confidence': sure}).json()
    assert saved['sitting']['confidence'] == {'1': 'certain', '2': 'guessed', '3': 'certain'}
    # It comes back with the sitting, so a reload does not lose it.
    assert client.get('/api/amc/contests/mock-10-6').json()['sitting']['confidence']['2'] == 'guessed'
    reply = client.post('/api/amc/contests/mock-10-6/submit', json={'answers': answers, 'seconds': 60, 'confidence': sure}).json()
    assert reply['success']
    assert _latest(client, paper[0])['confidence'] == 'certain' and _latest(client, paper[1])['confidence'] == 'guessed'


# -- What it says ---------------------------------------------------------------
def test_too_few_marks_say_nothing():
    out = confidence.analysis(_many('certain', 0, confidence.MIN_TAGGED - 1))
    assert not out['ready'] and out['headline'] is None and out['topics'] == []


def test_certain_and_often_wrong_is_overconfident():
    out = confidence.analysis(_many('certain', 5, 12))
    assert out['kind'] == 'over' and '42%' in out['headline']


def test_unsure_and_nearly_always_right_is_underestimating():
    out = confidence.analysis(_many('certain', 10, 10) + _many('somewhat', 10, 10))
    assert out['kind'] == 'under' and 'underestimate' in out['headline']


def test_matching_marks_are_steady():
    out = confidence.analysis(_many('certain', 10, 10) + _many('somewhat', 6, 10) + _many('guessed', 2, 10))
    assert out['kind'] == 'steady'


def test_a_topic_where_they_part_is_named():
    topic = BY_ID[POOL[0]]['topic']
    mine = [p for p in BY_ID if BY_ID[p]['topic'] == topic][:6]
    out = confidence.analysis([_a(p, False, 'certain') for p in mine] + _many('guessed', 1, 10))
    row = next(t for t in out['topics'] if t['id'] == topic)
    assert row['kind'] == 'over' and row['right'] < row['claimed']


def test_certain_and_wrong_is_to_look_at_again_until_put_right():
    wrong = _a(POOL[0], False, 'certain')
    assert [r['id'] for r in confidence.analysis([wrong])['recheck']] == [POOL[0]]
    assert confidence.analysis([wrong, _a(POOL[0], True, '')])['recheck'] == []
    assert confidence.analysis([_a(POOL[0], False, 'guessed')])['recheck'] == []


def test_the_nudge_waits_for_a_pattern_and_never_names_the_topic():
    p = BY_ID[POOL[0]]
    mine = [q for q in BY_ID if BY_ID[q]['topic'] == p['topic']][:6]
    assert confidence.nudge([_a(q, False, 'certain') for q in mine[:2]], p) is None
    assert confidence.nudge([_a(q, True, 'certain') for q in mine], p) is None
    text = confidence.nudge([_a(q, False, 'certain') for q in mine], p)
    assert text and catalog.TOPIC_BY_ID[p['topic']]['name'] not in text


# -- Databases from before ---------------------------------------------------------
def test_an_old_database_gains_the_column_and_the_new_reason(tmp_path):
    import sqlite3
    path = str(tmp_path / 'old.db')
    connection._build(path)
    con = sqlite3.connect(path)
    con.execute('DROP TABLE amc_miss_reasons')
    con.execute("CREATE TABLE amc_miss_reasons (user_id TEXT NOT NULL, ref TEXT NOT NULL, problem_id TEXT NOT NULL, "
                "reason TEXT NOT NULL, source TEXT NOT NULL DEFAULT 'practice', number INTEGER NOT NULL DEFAULT 0, "
                "level TEXT DEFAULT '', at TEXT NOT NULL, PRIMARY KEY (user_id, ref, problem_id), "
                "CHECK (reason IN ('careless', 'method', 'misread', 'time', 'guess')))")
    con.execute("INSERT INTO amc_miss_reasons (user_id, ref, problem_id, reason, at) VALUES ('u', 'r', 'p', 'time', 'x')")
    con.execute('ALTER TABLE amc_attempts DROP COLUMN confidence')
    con.commit()
    con.close()
    for _ in range(2):
        connection._catch_up(path)
    con = sqlite3.connect(path)
    assert con.execute('SELECT reason FROM amc_miss_reasons').fetchall() == [('time',)]
    con.execute("INSERT INTO amc_miss_reasons (user_id, ref, problem_id, reason, at) VALUES ('u', 'r2', 'p', 'concept', 'x')")
    assert 'confidence' in [r[1] for r in con.execute('PRAGMA table_info(amc_attempts)')]
    con.close()


@pytest.mark.parametrize('stored, check, grown', [
    ("CHECK ((reason = ANY (ARRAY['a'::text, 'b'::text])))", "reason IN ('a', 'b', 'c')", True),
    ("CHECK ((reason = ANY (ARRAY['a'::text, 'b'::text]))) NOT VALID", "reason IN ('b', 'a')", False),
    # Never a narrowing, and never anything but a plain list.
    ("CHECK ((reason = ANY (ARRAY['a'::text, 'b'::text])))", "reason IN ('a')", False),
    ("CHECK ((reason = ANY (ARRAY['a'::text])))", "reason IN ('b', 'c')", False),
    ("CHECK ((n >= 0))", "n >= 0", False),
    ("", "reason IN ('a')", False),
])
def test_only_a_longer_list_replaces_a_postgres_check(stored, check, grown):
    assert pg._grown(stored, check) is grown


def test_a_postgres_database_takes_the_new_reason(client):
    if not connection.database_url():
        pytest.skip('Postgres only')
    import psycopg
    with psycopg.connect(connection.database_url(), autocommit=True) as raw:
        name = raw.execute("SELECT conname FROM pg_constraint WHERE conrelid = 'amc_miss_reasons'::regclass "
                           "AND contype = 'c' AND pg_get_constraintdef(oid) LIKE '%misread%'").fetchone()[0]
        raw.execute("ALTER TABLE amc_miss_reasons DROP CONSTRAINT {0}, ADD CONSTRAINT {0} CHECK "
                    "(reason IN ('careless', 'method', 'misread', 'time', 'guess')) NOT VALID".format(name))
    connection._ensure_postgres(connection.database_url())
    reply = client.post('/api/amc/problems/{}/attempt'.format(POOL[0]), json={'answer': _wrong(POOL[0])}).json()
    said = client.post('/api/amc/attempts/{}/reason'.format(reply['attempt_id']), json={'reason': 'concept'}).json()
    assert said['success'], json.dumps(said)
