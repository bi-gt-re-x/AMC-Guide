"""The Techniques page's sheet (backend/amc/techniques.py) and its endpoint."""
import re

from backend.amc import catalog, techniques
from backend.amc import problems as pb


def _entries():
    return [e for s in techniques.SECTIONS for e in s['entries']]


def test_every_technique_in_the_bank_is_on_the_sheet():
    on_sheet = {e['technique'] for e in _entries() if e['technique']}
    assert set(catalog.TECHNIQUE_FAMILY) <= on_sheet
    assert on_sheet <= set(catalog.TECHNIQUE_FAMILY)


def test_each_subject_runs_from_the_basics_to_the_advanced():
    tiers = {t['tier'] for t in techniques.TIERS}
    for s in techniques.SECTIONS:
        order = [e['tier'] for e in s['entries']]
        assert order == sorted(order), s['id']
        assert set(order) <= tiers and 1 in order, s['id']
    assert len({s['id'] for s in techniques.SECTIONS}) == len(techniques.SECTIONS)
    names = [e['name'] for e in _entries()]
    assert len(names) == len(set(names))


def test_every_formula_s_math_is_closed():
    # An odd number of unescaped $ would leave the rest of the line as TeX.
    for e in _entries():
        for text in e['formulas'] + [e['tip']]:
            assert len(re.findall(r'(?<!\\)\$', text)) % 2 == 0, (e['name'], text)
        assert e['formulas'] and e['tip'], e['name']


def test_the_page_counts_each_technique_s_problems_and_the_ones_solved(client):
    body = client.get('/api/amc/techniques').json()
    assert body['success'] and [t['name'] for t in body['tiers']] == ['Basics', 'Core', 'Advanced']
    vieta = next(e for s in body['sections'] for e in s['entries'] if e['name'] == "Vieta's formulas")
    used = [p for p in pb.all_problems() if p['technique'] == 'vieta']
    assert vieta['technique'] == {'id': 'vieta', 'name': "Vieta's formulas", 'problems': len(used), 'solved': 0}
    plain = next(e for s in body['sections'] for e in s['entries'] if e['name'] == 'Special right triangles')
    assert plain['technique'] is None

    right = used[0]
    reply = client.post('/api/amc/problems/{}/attempt'.format(right['id']),
                        json={'answer': str(right['answer']), 'seconds': 60}).json()
    assert reply['success'] and reply['correct'], reply
    body = client.get('/api/amc/techniques').json()
    vieta = next(e for s in body['sections'] for e in s['entries'] if e['name'] == "Vieta's formulas")
    assert vieta['technique']['solved'] == 1


def test_the_page_is_a_signed_in_page(client, app):
    from fastapi.testclient import TestClient
    assert client.get('/techniques').status_code == 200
    stranger = TestClient(app).get('/techniques', follow_redirects=False)
    assert stranger.status_code in (302, 303, 307, 401)
