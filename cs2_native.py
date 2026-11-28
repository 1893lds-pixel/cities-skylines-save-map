"""Read-only CS2 package reader; no input selection or filesystem writes on import."""
from pathlib import Path
import argparse,bisect,collections,ctypes,hashlib,json,os,struct,sys,zipfile
try:
    import zstandard
except ImportError:
    sys.path.insert(0,str(Path(__file__).resolve().parent/'vendor'))
    import zstandard
z=zstandard

def i32(b,p=0):return struct.unpack_from('<i',b,p)[0]

def read_save(path):
    raw=path.read_bytes()
    with zipfile.ZipFile(path) as q:
        info=next(x for x in q.infolist() if x.filename.endswith('.SaveGameData'))
        assert info.compress_type==0
        n,e=struct.unpack_from('<HH',raw,info.header_offset+26)
        p=info.header_offset+30+n+e
        b=raw[p:p+info.file_size]
    p=4+i32(b);frames=[]
    while p<len(b):
        u,c=struct.unpack_from('<II',b,p);frames.append((u,c,b[p+8:p+8+c]));p+=8+c
    assert p==len(b)
    def dec(i):
        u,c,d=frames[i]
        v=z.ZstdDecompressor().decompress(d) if c else b''
        assert len(v)==u
        return v
    ts=[];d=dec(0);p=4
    for _ in range(i32(d)):
        length=i32(d,p);p+=4;stype=d[p];n=i32(d,p+1);ts.append({'name':d[p+5:p+5+n].decode().split(',')[0],'stype':stype});p+=length
    assert p==len(d)
    systems=[];d=dec(1);p=4
    for _ in range(i32(d)):
        length=i32(d,p);p+=4;n=i32(d,p);systems.append(d[p+4:p+4+n].decode().split(',')[0]);p+=length
    assert p==len(d)
    arcs=[];d=dec(2);p=4
    for _ in range(i32(d)):
        length=i32(d,p);p+=4;count,n=struct.unpack_from('<ii',d,p);ids=list(struct.unpack_from('<'+'i'*n,d,p+8));arcs.append((count,ids));p+=length
    assert p==len(d)
    assert len(frames)==3+len(arcs)+len(systems)
    prefabs={}
    for a,(count,ids) in enumerate(arcs):
        if not any(ts[t]['name']=='Game.Prefabs.PrefabData' for t in ids):continue
        d=dec(a+3);p=0
        for t in ids:
            if ts[t]['stype']==1:continue
            n=i32(d,p);p+=4
            if ts[t]['name']=='Game.Prefabs.PrefabData':
                assert n==4*count
                names=tuple(sorted(ts[t]['name'] for t in ids))
                for index in struct.unpack_from('<'+'i'*count,d,p):
                    assert index not in prefabs
                    prefabs[index]=names
            p+=n
        assert p==len(d)
    sysrows=[]
    for i,name in enumerate(systems):
        d=dec(3+len(arcs)+i)
        sysrows.append({'name':name,'frame':3+len(arcs)+i,'size':len(d),'prefix':d[:20].hex()})
    return {'path':str(path),'frames':frames,'decode':dec,'types':ts,'arcs':arcs,'systems':sysrows,'prefabs':prefabs}

def parse_registry(d):
    assert i32(d)==len(d)-4
    count,obsolete=struct.unpack_from('<ii',d,4);p=12;out={}
    assert 0<=count<=100000 and 0<=obsolete<=100000
    for k in range(count+obsolete):
        pair=[]
        for _ in range(2):
            n=i32(d,p);p+=4;assert 0<=n<=len(d)-p
            pair.append(d[p:p+n].decode());p+=n
        out[k if k<count else -1-(k-count)]=pair
    assert p==len(d)
    return out

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
    return h.hexdigest()

def integrity(path):
    result={'zip_crc_pass':False,'errors':[]}
    with zipfile.ZipFile(path) as z:
        result['zip_bad_entry']=z.testzip();result['zip_crc_pass']=result['zip_bad_entry'] is None
        info=next(x for x in z.infolist() if x.filename.endswith('.SaveGameData'))
        raw=z.read(info)
        for n in z.namelist():
            if n.endswith('.SaveGameMetadata'):
                try:result['metadata']=json.loads(z.read(n).decode('utf-8-sig'))
                except Exception as ex:result['metadata_error']=str(ex)
    if len(raw)<4:raise ValueError('SaveGameData missing header')
    size=struct.unpack_from('<I',raw)[0];p=4+size
    if p>len(raw):raise ValueError('SaveGameData header extends beyond entry')
    total=normal=empty=0;dec=zstandard.ZstdDecompressor()
    while p<len(raw):
        if p+8>len(raw):result['errors'].append({'frame':total,'error':'incomplete frame header'});break
        u,c=struct.unpack_from('<II',raw,p);p+=8
        if p+c>len(raw):result['errors'].append({'frame':total,'error':'compressed frame extends beyond entry'});break
        try:
            d=dec.decompress(raw[p:p+c]) if c else b''
            if len(d)!=u:raise ValueError(f'decoded size {len(d)} != declared {u}')
            if c:normal+=1
            else:empty+=1
        except Exception as ex:result['errors'].append({'frame':total,'error':str(ex)})
        p+=c;total+=1
    result.update(frame_count=total,normal_frames=normal,empty_frames=empty,boundary_exact=p==len(raw))
    return result

def blocks(s,arc,tids):
    data=s['decode'](arc+3);p=0
    for t in tids:
        ty=s['types'][t]
        if ty['stype']==1:continue
        n=i32(data,p);p+=4
        assert n>=0 and p+n<=len(data),(arc,ty,n)
        yield ty,data[p:p+n]
        p+=n
    assert p==len(data),(arc,p,len(data))

def current_ids(s):
    d=s['decode'](next(r['frame'] for r in s['systems'] if r['name']=='Game.Prefabs.PrefabSystem'))
    outer,normal,obsolete=struct.unpack_from('<iii',d);assert outer==len(d)-4
    off=12;ids={};hashes={}
    for k in range(normal+obsolete):
        pair=[]
        for _ in range(2):
            n=struct.unpack_from('<i',d,off)[0];off+=4;assert 0<=n<=len(d)-off
            pair.append(d[off:off+n].decode('utf-8'));off+=n
        index=k if k<normal else -1-(k-normal);ids[index]=pair
        hashes[index]=d[off:off+16].hex();off+=16
    assert off==len(d),(off,len(d));assert set(ids)==set(s['prefabs'])
    return ids,{'normal':normal,'obsolete':obsolete,'prefab_entities':len(s['prefabs']),'nonzero_hashes':sum(h!='0'*32 for h in hashes.values())}

def entity_map(s):
 out={};start=0
 for a,(count,tids) in enumerate(s['arcs']):
  if any(s['types'][t]['name']=='Game.Prefabs.PrefabData' for t in tids):
   d=s['decode'](a+3);p=0
   for t in tids:
    ty=s['types'][t]
    if ty['stype']==1:continue
    n=i32(d,p);p+=4
    if ty['name']=='Game.Prefabs.PrefabData':
     for j,i in enumerate(struct.unpack_from('<'+'i'*count,d,p)):out[i]=start+j
    p+=n
  start+=count
 return out

def read_name(d,p):
    units=i32(d,p);p+=4
    if units<0:return None,p
    start=p;used=0
    while used<units:
        c=d[p];n=1 if c<128 else 2 if c<224 else 3 if c<240 else 4
        char=d[p:p+n].decode('utf-8');used+=2 if ord(char)>65535 else 1;p+=n
    assert used==units
    return d[start:p].decode('utf-8'),p

class SaveReader:
    """Fixed columns and identity lookup for a schema-validated CS2 snapshot."""
    def __init__(self, path, native_dll=None, allow_missing_registry=False):
        self.source = Path(path).resolve()
        self.s = read_save(self.source)
        self.i32 = i32
        self.read_name = read_name
        self.starts = []
        self.count = 0
        for n, types in self.s['arcs']:
            self.starts.append(self.count)
            self.count += n
        self._columns = {}
        self._fixed = {}
        self._native = None
        if native_dll:
            dll = Path(native_dll).resolve(strict=True)
            self._dll_dir = os.add_dll_directory(str(dll.parent))
            self._native = ctypes.CDLL(str(dll))
            self._unfilter = self._native.unfilter_strided_data
            self._unfilter.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int32]
            self._unfilter.restype = None
        try:
            self.ids, self.registry_summary = current_ids(self.s)
        except (AssertionError, struct.error, UnicodeDecodeError):
            raw = self.s['decode'](next(r['frame'] for r in self.s['systems'] if r['name']=='Game.Prefabs.PrefabSystem'))
            if raw == b'\0\0\0\0' and allow_missing_registry:
                self.ids = {}
                self.registry_summary = {'format': 'missing', 'warning': 'Prefab identity names unavailable; geometry-only extraction allowed explicitly'}
            else:
                self.ids = parse_registry(raw)
                assert set(self.ids) == set(self.s['prefabs'])
                self.registry_summary = {'format': 'legacy-without-hashes'}
        self.prefmap = {v:k for k,v in entity_map(self.s).items()}
        nf = next(r['frame'] for r in self.s['systems'] if r['name']=='Game.UI.NameSystem')
        b = self.s['decode'](nf)
        assert i32(b) == len(b)-4
        pos = 8
        self.names = {}
        for _ in range(i32(b,4)):
            e=i32(b,pos);pos+=4
            nm,pos=read_name(b,pos)
            self.names[e]=nm
        assert pos==len(b)

    def unfilter(self, body, stride):
        if not body:
            return b''
        if self._native is None:
            raise ValueError('Filtered component requires the installed game PipelinePlugin.dll')
        if stride <= 0 or len(body)%stride:
            raise ValueError('Invalid filtered column stride')
        src=ctypes.create_string_buffer(body,len(body))
        dst=ctypes.create_string_buffer(len(body))
        self._unfilter(src,dst,len(body),stride)
        return dst.raw

    def loc(self,e):
        if not 0<=e<self.count:
            raise IndexError(e)
        arc=bisect.bisect_right(self.starts,e)-1
        return arc,e-self.starts[arc]

    def cols(self,arc):
        if arc not in self._columns:
            self._columns[arc]={t['name']:(t,b) for t,b in blocks(self.s,arc,self.s['arcs'][arc][1])}
        return self._columns[arc]

    def fixed(self,arc,name):
        key=(arc,name)
        if key not in self._fixed:
            ty,b=self.cols(arc)[name]
            n=self.s['arcs'][arc][0]
            if ty['stype'] not in (2,34) or not n or len(b)%n:
                raise ValueError('Not a fixed column: '+name)
            stride=len(b)//n
            self._fixed[key]=(self.unfilter(b,12 if name=='Game.Net.Curve' else stride) if ty['stype']==34 else b,stride)
        return self._fixed[key]

    def row(self,e,name):
        arc,j=self.loc(e)
        if name not in self.cols(arc):return None
        b,stride=self.fixed(arc,name)
        return b[j*stride:(j+1)*stride]

    def types(self,e):
        arc,_=self.loc(e)
        return [self.s['types'][t]['name'] for t in self.s['arcs'][arc][1]]

    def prefab(self,e):
        r=self.row(e,'Game.Prefabs.PrefabRef')
        return self.ids.get(self.prefmap.get(i32(r))) if r else None

    def owner(self,e):
        r=self.row(e,'Game.Common.Owner')
        return i32(r) if r else -1

    def position(self,e):
        for key in ('Game.Objects.Transform','Game.Net.Node','Game.Routes.Position'):
            r=self.row(e,key)
            if r:return list(struct.unpack_from('<3f',r))
        return None

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('save',type=Path)
    p.add_argument('--report',type=Path,required=True)
    args=p.parse_args()
    if args.report.exists():raise FileExistsError(args.report)
    report=integrity(args.save)
    report.update(source=str(args.save.resolve()),sha256=sha(args.save))
    args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('zip_crc_pass','frame_count','boundary_exact','errors','sha256')}))
    if not report['zip_crc_pass'] or not report['boundary_exact'] or report['errors']:sys.exit(1)
