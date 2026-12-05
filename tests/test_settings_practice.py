"""The practice preference: whether a set shows the rating out of 12."""


def test_the_rating_shows_during_sets_until_it_is_turned_off(client):
    assert client.get('/api/settings').json()['settings']['show_set_rating'] is True
    reply = client.post('/api/settings', json={'values': {'show_set_rating': False}}).json()
    assert reply['success']
    assert client.get('/api/settings').json()['settings']['show_set_rating'] is False


def test_only_a_yes_or_no_is_kept(client):
    reply = client.post('/api/settings', json={'values': {'show_set_rating': 'sometimes'}}).json()
    assert not reply['success'] or client.get('/api/settings').json()['settings']['show_set_rating'] is True


# The quality-of-life preferences: each one kept, each one checked.
from datetime import date  # noqa: E402

from backend.amc import alerts, engine, plan_view  # noqa: E402

SWITCHES = ('keyboard_shortcuts', 'key_hints', 'show_stopwatch', 'ask_confidence', 'ask_miss_reason',
            'confirm_reveal', 'blind_practice')


def test_every_solving_switch_has_its_default_and_is_kept(client):
    shown = client.get('/api/settings').json()['settings']
    assert {k: shown[k] for k in SWITCHES} == {
        'keyboard_shortcuts': True, 'key_hints': True, 'show_stopwatch': True, 'ask_confidence': True,
        'ask_miss_reason': True, 'confirm_reveal': True, 'blind_practice': False}
    assert (shown['solution_steps'], shown['problem_text_size'], shown['problems_sort'], shown['review_set_size']) \
        == ('all', 'standard', 'source', engine.REVIEW_SET)
    flipped = {k: not shown[k] for k in SWITCHES}
    assert client.post('/api/settings', json={'values': flipped}).json()['success']
    after = client.get('/api/settings').json()['settings']
    assert {k: after[k] for k in SWITCHES} == flipped


def test_the_choices_keep_only_what_is_offered(client):
    good = {'solution_steps': 'one', 'problem_text_size': 'larger', 'problems_sort': 'hardest', 'review_set_size': 6}
    assert client.post('/api/settings', json={'values': good}).json()['success']
    for key, bad in (('solution_steps', 'some'), ('problem_text_size', 'huge'), ('problems_sort', 'random'),
                     ('review_set_size', 7), ('review_set_size', True)):
        client.post('/api/settings', json={'values': {key: bad}})
        assert client.get('/api/settings').json()['settings'][key] == good[key], key


def test_the_review_set_size_reaches_the_plan_and_the_bell(client):
    assert plan_view.review_set_size('tester') == engine.REVIEW_SET
    client.post('/api/settings', json={'values': {'review_set_size': 6}})
    assert plan_view.review_set_size('tester') == 6
    today = date(2026, 12, 4)
    items = engine.today_items({'target': 'AMC 10'}, [], 30, today, {}, set(), 0, review_set=6)
    review = next(i for i in items if i['key'] == 'review')
    assert review['goal'] == 6 and review['label'] == 'Review set: 6 problems you missed'
    due = [{'status': 'active', 'due': '2026-12-01'}] * 30
    assert alerts._review(due, [], today, 6)[0]['title'] == "Today's review set: 6 problems"
    # Fewer due than a set: the set is what is due.
    assert alerts._review(due[:4], [], today, 6)[0]['title'] == "Today's review set: 4 problems"
