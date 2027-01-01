import copy
import pytest
import odm_single_scene_preflight as p


def fixture():
    return {'horizontal_crs':'EPSG:6348','vertical_reference':'synthetic reference','coordinate_units':'metres',
            'images':[{'name':'a.jpg','width':100,'height':100},{'name':'b.jpg','width':100,'height':100}],
            'points':[{'label':f'c{i}','role':'control','x':i,'y':i,'z':i,
                       'observations':[{'image':'a.jpg','px':10,'py':20},{'image':'b.jpg','px':30,'py':40}]} for i in range(3)] +
                     [{'label':'withheld','role':'checkpoint','x':10,'y':10,'z':10}]}


def test_controls_only_checkpoint_does_not_require_image_observation():
    text, report=p.validate(fixture())
    assert text.startswith('EPSG:6348\n') and len(text.splitlines())==7
    assert 'withheld' not in text and report['checkpoints_withheld']==1 and report['checkpoint_rows_written']==0


def test_checkpoint_observations_never_written():
    data=fixture();data['points'][-1]['observations']=[{'image':'a.jpg','px':1,'py':1}]
    assert 'withheld' not in p.validate(data)[0]


def test_rejects_conflicts_missing_metadata_or_unobserved_controls():
    data=fixture();data['points'][-1]['x']=0;data['points'][-1]['y']=0
    with pytest.raises(ValueError,match='Duplicate point'):p.validate(data)
    data=fixture();data['points'][-1]['label']='c0'
    with pytest.raises(ValueError,match='Duplicate label'):p.validate(data)
    for field,value in [('vertical_reference',''),('horizontal_crs','EPSG:4326+5703'),('coordinate_units','feet')]:
        data=fixture();data[field]=value
        with pytest.raises(ValueError):p.validate(data)
    data=fixture();data['points'][0]['observations'].pop()
    with pytest.raises(ValueError,match='at least two'):p.validate(data)
    data=fixture();data['points'][0]['observations'][0]['px']=float('nan')
    with pytest.raises(ValueError):p.validate(data)
    data=fixture();data['points'][0]['observations'].append(copy.deepcopy(data['points'][0]['observations'][0]))
    with pytest.raises(ValueError,match='duplicate'):p.validate(data)


def test_cli_does_not_overwrite_and_reports_aggregate_only(tmp_path):
    import json
    import subprocess
    import sys
    from pathlib import Path
    manifest=tmp_path/'manifest.json';manifest.write_text(json.dumps(fixture()))
    output=tmp_path/'controls.txt';script=Path(p.__file__)
    result=subprocess.run([sys.executable,str(script),str(manifest),str(output)],capture_output=True,text=True,check=True)
    assert 'withheld' not in output.read_text()
    assert 'withheld' not in result.stdout.replace('checkpoints_withheld','')
    assert str(tmp_path) not in result.stdout
    before=output.read_bytes()
    failed=subprocess.run([sys.executable,str(script),str(manifest),str(output)],capture_output=True,text=True)
    assert failed.returncode != 0 and output.read_bytes()==before
