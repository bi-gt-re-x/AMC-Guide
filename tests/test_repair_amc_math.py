"""scripts/repair_amc_math.py: text restored to official problems cut short on import."""
import importlib.util
import os

import pytest

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts', 'repair_amc_math.py')
spec = importlib.util.spec_from_file_location('repair_amc_math', PATH)
repair = importlib.util.module_from_spec(spec)
spec.loader.exec_module(repair)


@pytest.mark.parametrize('pid', sorted(repair.RESTORE))
def test_a_restored_problem_is_whole_and_restored_once(pid):
    """Most restored texts still hold the words they were cut at, so a second run
    must see they are done rather than add the conditions again."""
    was = 'Before. ' + repair.RESTORE[pid][0]
    if was.count('$') % 2:
        was += '$'  # a piece that ends inside its formula
    assert repair.broken(pid, was)
    now = repair.mend(pid, was)
    assert now != was and not repair.broken(pid, now)
    assert repair.mend(pid, now) == now


def test_restored_choices_are_five_whole_ones():
    for old, new, stray in repair.CHOICES.values():
        assert len(old) == len(new) == len(set(new)) == 5 and isinstance(stray, str)
        assert not any(repair.steps(c) for c in new)


def test_a_dollar_sign_left_as_html_code_is_a_dollar_sign():
    was = 'Tickets cost a total of &#36;$48$, and socks &#36;4 a pair.'
    now = repair.mend('2010-amc-12b-3', was)
    assert now == 'Tickets cost a total of \\$$48$, and socks \\$4 a pair.'
    assert repair.broken('2010-amc-12b-3', was) and not repair.broken('2010-amc-12b-3', now)


def test_a_list_gets_its_commas_back():
    was = 'Let $a$ $b$ , and $c$ be digits with $a=1$ $b=2$ , and $c=3$ .'
    now = repair.mend('2010-amc-12b-3', was)
    assert now == 'Let $a$, $b$, and $c$ be digits with $a=1$, $b=2$, and $c=3$ .'
    assert repair.broken('2010-amc-12b-3', was) and not repair.broken('2010-amc-12b-3', now)
    # A formula split over two pieces is not a list.
    assert repair.commas('where $BC =$ $5$ , and $AC = 12$') == 'where $BC =$ $5$ , and $AC = 12$'
