import odm_sparse_dem_experiment as study


def test_synthetic_fixtures_are_fixed_sparse_and_isolate_controls():
    sampled = {(int((x+.5)*study.W/5), int((y+.5)*study.H/6)) for y in range(6) for x in range(5)}
    for case, expected in [('isolated', 1), ('clustered', 1), ('two_anchors', 2)]:
        values = study.fixture(case)
        assert len(values) == study.W*study.H
        assert sum(v != study.NODATA for v in values) == 46
        assert sum(values[y*study.W+x] != study.NODATA for x,y in sampled) == expected
        assert values == study.fixture(case)
        assert len({v for v in values if v != study.NODATA}) == 46
