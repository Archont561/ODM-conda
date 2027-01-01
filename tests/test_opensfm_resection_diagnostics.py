from opensfm_resection_diagnostics import summarize_report


def test_bootstrap_report_does_not_claim_failed_resections():
    report = {'num_candidate_image_pairs': 3, 'not_reconstructed_images': ['x'], 'reconstructions': [
        {'bootstrap': {'image_pair': ['x', 'y'], 'common_tracks': 11, 'two_view_reconstruction': {'decision': 'Could not find initial motion'}}},
        {'bootstrap': {'image_pair': ['a', 'b'], 'decision': 'Success'}}]}
    summary = summarize_report(report, 'x')
    assert summary['bootstrap_attempts'] == 2
    assert summary['bootstrap_decisions'] == {'Could not find initial motion': 1, 'Success': 1}
    assert summary['bootstrap_attempts_with_image'][0]['common_tracks'] == 11
    assert 'not recorded' in summary['note']
