from odm_boruszyn_failure_phase import dsm_failure, orthophoto_failure


def test_failure_vocabulary_never_exports_error_details():
    assert orthophoto_failure(ValueError('Missing or non-finite raster statistics')) == 'missing_or_nonfinite_statistics'
    assert orthophoto_failure(ValueError('/sensitive/image.jpg')) == 'other'
    assert dsm_failure('ValueError: DSM is constant; no elevation variation /sensitive/file') == 'constant'
    assert dsm_failure('/sensitive/file') == 'other'
