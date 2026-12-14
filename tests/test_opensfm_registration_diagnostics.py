import pytest
from opensfm_registration_diagnostics import analyze


def test_graph_and_disconnected_reconstructions():
    components = [{'shots': {'a': {}, 'b': {}}}, {'shots': {'c': {}, 'd': {}}}]
    result = analyze(['a', 'b', 'c', 'd', 'e'], components,
                     dict.fromkeys('abcde', 10), {('a', 'b'): 5, ('b', 'c'): 3, ('d', 'e'): 0})
    assert result['match_graph_components'] == [['a', 'b', 'c'], ['d'], ['e']]
    assert result['unregistered'] == ['e']
    assert result['unregistered_nonempty_pair_counts'] == {'e': 0}
    assert result['cross_reconstruction_nonempty_pairs'] == [['b', 'c', 3]]
    assert result['attempted_pairs'] == 3 and result['possible_pairs'] == 10
    with pytest.raises(ValueError):
        analyze(['a'], [{'shots': {'unknown': {}}}], {'a': 1}, {})
