"""The practice preference: whether a set shows the rating out of 12."""


def test_the_rating_shows_during_sets_until_it_is_turned_off(client):
    assert client.get('/api/settings').json()['settings']['show_set_rating'] is True
    reply = client.post('/api/settings', json={'values': {'show_set_rating': False}}).json()
    assert reply['success']
    assert client.get('/api/settings').json()['settings']['show_set_rating'] is False


def test_only_a_yes_or_no_is_kept(client):
    reply = client.post('/api/settings', json={'values': {'show_set_rating': 'sometimes'}}).json()
    assert not reply['success'] or client.get('/api/settings').json()['settings']['show_set_rating'] is True
