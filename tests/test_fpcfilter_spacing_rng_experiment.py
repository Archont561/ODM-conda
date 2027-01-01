import hashlib

import pytest

import fpcfilter_spacing_rng_experiment as experiment
from common import ScaffoldError


TEXT = '''#include <iostream>
            std::mt19937_64 gen(rd());
            std::uniform_int_distribution<size_t> randomDis(
                0, np - 1
            );
                    const size_t idx = randomDis(gen);
                if (it.second > max_val){
            double spacing = static_cast<double>(d) / 100.0;
'''


def test_transform_is_pinned_and_variants_are_separate(monkeypatch):
    with pytest.raises(ScaffoldError):
        experiment.transform(TEXT, 'fixed_shared')
    monkeypatch.setattr(experiment, 'PINNED', hashlib.sha256(TEXT.encode()).hexdigest())
    shared = experiment.transform(TEXT, 'fixed_shared')
    assert 'gen(123456789ULL)' in shared
    assert 'const size_t idx = randomDis(gen)' in shared
    assert 'trace_samples[i] = idx' in shared
    fixed = experiment.transform(TEXT, 'fixed_presampled')
    assert 'const size_t idx = trace_samples[i]' in fixed
    assert '++i) trace_samples[i] = randomDis(gen)' in fixed
    assert 'it.second > max_val){' in fixed
    tie = experiment.transform(TEXT, 'fixed_presampled_tiebreak')
    assert 'it.second == max_val && it.first < static_cast<uint64_t>(d)' in tie
    assert 'SPACING_RNG_TRACE' in tie
    random_tie = experiment.transform(TEXT, 'unseeded_presampled_tiebreak')
    assert 'gen(rd())' in random_tie
    assert 'trace_samples[i] = randomDis(gen)' in random_tie
    assert 'it.second == max_val' in random_tie
    with pytest.raises(ScaffoldError):
        experiment.transform(TEXT, 'unknown')
    missing = TEXT.replace('            double spacing = static_cast<double>(d) / 100.0;', '')
    monkeypatch.setattr(experiment, 'PINNED', hashlib.sha256(missing.encode()).hexdigest())
    with pytest.raises(ScaffoldError):
        experiment.transform(missing, 'fixed_shared')


def test_trace_parser_accepts_only_single_fixed_format_record():
    line = 'SPACING_RNG_TRACE samples=16 bins=2 modes=2 max_frequency=8 sample_hash=123 bag_hash=456'
    assert experiment.parse_trace(line)['modes'] == 2
    assert experiment.parse_trace(line)['bag_hash'] == 456
    with pytest.raises(ValueError):
        experiment.parse_trace(line+'\n'+line)
    with pytest.raises(ValueError):
        experiment.parse_trace('SPACING_RNG_TRACE samples=not-a-number')
