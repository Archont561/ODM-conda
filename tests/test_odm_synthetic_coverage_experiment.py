import math
import pytest
import odm_sparse_dem_experiment as base
import odm_synthetic_coverage_experiment as exp


def test_roi_and_supported_vs_inferred_are_distinct():
    observed = [base.NODATA]*(base.W*base.H)
    values = [base.NODATA]*(base.W*base.H)
    a = 5*base.W+5; b = 5*base.W+6
    observed[a] = exp.elevation(5,5); values[a] = observed[a]
    values[b] = exp.elevation(6,5)+2
    values[0] = 100  # Outside the declared ROI.
    result = exp.metrics(values,observed,roi=(5,5,7,6))
    assert (result['roi_pixels'],result['observed_support_pixels'],result['valid_output_pixels']) == (2,1,2)
    assert result['inferred_valid_pixels'] == 1 and result['synthetic_reference_mae_all_valid'] == 1
    masked = exp.metrics(values,observed,roi=(5,5,7,6),support_only=True)
    assert masked['valid_output_pixels'] == 1 and masked['synthetic_reference_mae_all_valid'] == 0


def test_empty_nonfinite_and_invalid_roi_are_not_coverage():
    observed = [base.NODATA]*(base.W*base.H)
    values = observed.copy(); values[5*base.W+5] = math.nan
    result = exp.metrics(values,observed,roi=(5,5,6,6))
    assert result['valid_output_pixels'] == 0 and result['synthetic_reference_mae_all_valid'] is None
    assert result['inferred_fraction_of_valid'] is None
    with pytest.raises(ValueError): exp.metrics(values,observed,roi=(0,0,base.W+1,1))
    with pytest.raises(ValueError): exp.metrics(values[:-1],observed)
