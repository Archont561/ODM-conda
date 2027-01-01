import struct

import pytest

from odm_boruszyn_fpc_replay import fixture, ply_count
from odm_fpc_real_subset import subset


def test_subset_deterministic_valid_input(tmp_path):
    source, output = tmp_path/'in.ply', tmp_path/'out.ply'
    fixture(source, 17)
    assert subset(source, output, 3) == 17
    assert ply_count(output) == 3
    body = output.read_bytes().split(b'end_header\n', 1)[1]
    assert [row[0] for row in struct.iter_unpack('<3f3B3fB', body)] == [0, 8, 16]
    subset(source, output, 1)
    assert ply_count(output) == 1
    with pytest.raises(ValueError):
        subset(source, output, 18)


def test_subset_rejects_bad_input_and_nonfinite(tmp_path):
    source, output = tmp_path/'in.ply', tmp_path/'out.ply'
    fixture(source, 3)
    raw = source.read_bytes()
    source.write_bytes(raw[:-1])
    with pytest.raises(ValueError, match='body length'):
        subset(source, output, 3)
    source.write_bytes(raw.replace(b'property uint8 red', b'property uint8 xyz'))
    with pytest.raises(ValueError, match='layout'):
        subset(source, output, 3)
    body_start = raw.index(b'end_header\n') + len(b'end_header\n')
    source.write_bytes(raw[:body_start]+struct.pack('<f', float('nan'))+raw[body_start+4:])
    with pytest.raises(ValueError, match='Nonfinite'):
        subset(source, output, 1)
