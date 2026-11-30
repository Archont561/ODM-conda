import io, json, math, struct, urllib.request, zipfile, zlib
from PIL import ImageFile, ExifTags
from pyproj import Transformer
base='https://coastal.er.usgs.gov/data-release/doi-P91TH157/data/'
image_url=base+'20170816_MadeiraBeachFL_UAS_Imagery.zip'
class RangeFile(io.RawIOBase):
 def __init__(self,url,size):self.url=url;self.size=size;self.pos=0;self.total=0
 def readable(self):return True
 def seekable(self):return True
 def tell(self):return self.pos
 def seek(self,offset,whence=0):
  pos=offset if whence==0 else (self.pos+offset if whence==1 else self.size+offset)
  if pos<0:raise ValueError('negative seek')
  self.pos=pos;return pos
 def read(self,size=-1):
  if size<0:size=self.size-self.pos
  size=min(size,self.size-self.pos)
  if size==0:return b''
  if size>20_000_000 or self.total+size>250_000_000:raise ValueError('range budget exceeded')
  end=self.pos+size-1
  req=urllib.request.Request(self.url,headers={'Range':f'bytes={self.pos}-{end}','User-Agent':'ODM-conda research inspection/1.0','Accept-Encoding':'identity'})
  with urllib.request.urlopen(req,timeout=60) as res:
   expected=f'bytes {self.pos}-{end}/{self.size}'
   if res.status!=206 or res.headers.get('Content-Range')!=expected:raise ValueError('invalid range response')
   payload=res.read(size+1)
  if len(payload)!=size:raise ValueError('truncated response')
  self.pos+=size;self.total+=size
  return payload
req=urllib.request.Request(base+'2017-2018_MadeiraBeachFL_GCPs.zip',headers={'User-Agent':'ODM-conda research'})
with urllib.request.urlopen(req,timeout=90) as r: data=r.read(2_000_001)
if len(data)>2_000_000: raise ValueError('oversized GCP archive')
print('::notice::ARCHIVE_RESPONSE '+json.dumps({'bytes':len(data),'magic':data[:4].hex()}),flush=True)
checks=[]; controls=[]; kind=None
with zipfile.ZipFile(io.BytesIO(data)) as z:
 for line in z.read('20170816_GCPs.txt').decode('utf-8-sig').splitlines():
  line=line.strip()
  if line.startswith('#'):
   if 'Check Points' in line:kind='check'
   elif 'Control Points' in line:kind='control'
   continue
  f=line.split()
  if len(f)<4:continue
  try:x,y,h=map(float,f[1:4])
  except ValueError:continue
  if kind=='check' and abs(h)<=.25:checks.append((x,y))
  if kind=='control':controls.append((x,y))
if len(checks)!=6 or len(controls)<3:raise ValueError('unexpected survey')
remote=RangeFile(image_url,7555083495)
transform=Transformer.from_crs('EPSG:4326','EPSG:26917',always_xy=True)
def degrees(v):return float(v[0])+float(v[1])/60+float(v[2])/3600
remote.seek(0,2); print('::notice::REMOTE_TAIL '+json.dumps({'size':remote.tell(),'tail':remote.read(0).hex()}),flush=True)
with zipfile.ZipFile(remote) as z:
 images=[i for i in z.infolist() if i.filename.lower().endswith(('.jpg','.jpeg')) and not i.is_dir()]
 # Read a capped prefix of each member, not full image or archive.
 positions=[]; missing=0
 for i in images:
  remote.seek(i.header_offset); blob=remote.read(min(i.compress_size+1024,262144))
  if blob[:4]!=b'PK\x03\x04':raise ValueError('bad local header')
  n,x=struct.unpack_from('<HH',blob,26); payload=blob[30+n+x:]
  if i.compress_type==zipfile.ZIP_DEFLATED:payload=zlib.decompressobj(-15).decompress(payload,524288)
  elif i.compress_type!=zipfile.ZIP_STORED:raise ValueError('unexpected compression')
  parser=ImageFile.Parser(); parser.feed(payload)
  if parser.image is None:missing+=1;continue
  gps=parser.image.getexif().get_ifd(ExifTags.IFD.GPSInfo)
  if not all(t in gps for t in (1,2,3,4)):missing+=1;continue
  lat=degrees(gps[2])*(-1 if gps[1]=='S' else 1); lon=degrees(gps[4])*(-1 if gps[3]=='W' else 1)
  positions.append(transform.transform(lon,lat))
counts=[]
for cx,cy in checks:
 counts.append({'within_30m':sum(math.hypot(x-cx,y-cy)<=30 for x,y in positions), 'within_60m':sum(math.hypot(x-cx,y-cy)<=60 for x,y in positions), 'controls_within_100m':sum(math.hypot(x-cx,y-cy)<=100 for x,y in controls)})
print('::notice::CANDIDATE_INDEX '+json.dumps({'images':len(images),'gps_headers':len(positions),'missing':missing,'range_bytes':remote.total,'anonymous_checks':counts,'warning':'Camera distance is not visibility or overlap; check points are not controls'},sort_keys=True),flush=True)
