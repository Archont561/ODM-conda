"""Exercise offline annotation math and JPEG orientation without research images."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / 'research/checkpoint-annotator/annotator.js'
NODE = shutil.which('node')
pytestmark = pytest.mark.skipif(NODE is None, reason='Node is optional for offline UI tests')


def run_node(program):
    subprocess.run([NODE, '-e', program, str(JS)], check=True, capture_output=True, text=True)


def test_pixel_coordinates_manifest_and_replacement():
    run_node(r'''
const assert = require('node:assert/strict');
const a = require(process.argv[1]);
let m = {groups:{g1:[{name:'a.jpg',width:400,height:200}],g2:[{name:'a.jpg',width:400,height:200}]},
 targets:[{label:'check',role:'checkpoint',x:1,y:2,z:0.021,observations:[]}]};
assert.equal(a.validateManifest(m).size, 1);
assert.deepEqual(a.clickToPixel(30, 45, {left:10,top:20,width:100,height:50},{width:400,height:200}), {px:80,py:100});
assert.throws(() => a.clickToPixel(110,45,{left:10,top:20,width:100,height:50},{width:400,height:200}), /outside/);
a.setObservation(m.targets[0], 'a.jpg', 80, 100);
a.setObservation(m.targets[0], 'a.jpg', 81, 101);
assert.deepEqual(m.targets[0].observations, [{image:'a.jpg',px:81,py:101}]);
a.validateManifest(m);
m.targets[0].observations[0].px = 400;
assert.throws(() => a.validateManifest(m), /observation/);
m.targets[0].observations=[]; m.groups.g2[0].width=401;
assert.throws(() => a.validateManifest(m), /Conflicting/);
''')


def test_jpeg_exif_orientation_endian_malformed_and_absent():
    run_node(r'''
const assert = require('node:assert/strict');
const a = require(process.argv[1]);
function jpeg(little, orientation) {
  let tiff=Buffer.alloc(26); let e=little?'LE':'BE';
  tiff.write(little?'II':'MM',0); tiff['writeUInt16'+e](42,2); tiff['writeUInt32'+e](8,4);
  tiff['writeUInt16'+e](1,8); tiff['writeUInt16'+e](0x112,10); tiff['writeUInt16'+e](3,12);
  tiff['writeUInt32'+e](1,14); tiff['writeUInt16'+e](orientation,18); tiff['writeUInt32'+e](0,22);
  let body=Buffer.concat([Buffer.from('Exif\0\0','binary'),tiff]), len=Buffer.alloc(2);
  len.writeUInt16BE(body.length+2); return Buffer.concat([Buffer.from([255,216,255,225]),len,body,Buffer.from([255,218])]);
}
for (const endian of [true,false]) for (const orientation of [1,3,6,8]) assert.equal(a.jpegOrientation(jpeg(endian,orientation)),orientation);
assert.equal(a.jpegOrientation(Buffer.from([255,216,255,218])),1);
assert.throws(() => a.jpegOrientation(jpeg(true,9)), /orientation/);
assert.throws(() => a.jpegOrientation(jpeg(true,1).subarray(0,15)), /Malformed|Incomplete/);
assert.throws(() => a.jpegOrientation(Buffer.from('not jpeg')), /JPEG/);
''')


def test_html_limits_content_to_local_assets():
    html = (JS.parent / 'index.html').read_text()
    assert "default-src 'none'" in html
    assert 'img-src blob:' in html
    assert 'src="annotator.js"' in html
    assert 'http://' not in html and 'https://' not in html
    assert 'fetch(' not in JS.read_text()
