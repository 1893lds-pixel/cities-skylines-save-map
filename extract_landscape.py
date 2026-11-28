"""Native water-depth shorelines, terrain contours and oriented building parcels."""
import json,struct,math,shutil,collections
import numpy as np
import contourpy
from shapely.geometry import Polygon,MultiPolygon
from shapely import union_all,make_valid
from pathlib import Path
import argparse
from cs2_native import SaveReader,sha
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--save',type=Path,required=True)
parser.add_argument('--map-data',type=Path,required=True)
parser.add_argument('--native-dll',type=Path,required=True)
args=parser.parse_args()
P=args.map_data.resolve().parent
D=json.loads(args.map_data.read_text(encoding='utf8'))
assert D['sha256']==sha(args.save), 'Map/save mismatch; re-extract the base map first'
backup=P/'landscape-before.json'
if backup.exists():raise FileExistsError(backup)
shutil.copy2(args.map_data,backup)
a=SaveReader(args.save,native_dll=args.native_dll,allow_missing_registry=True)
def system(name):return a.s['decode'](next(s['frame'] for s in a.s['systems'] if s['name']=='Game.Simulation.'+name))
terrain=system('TerrainSystem');images=[]
# Older snapshots include a 16-byte terrain asset GUID before the image arrays.
offset_candidates=[]
for start in (4,20):
    try:
        probe=start
        for _ in range(2):
            w,h=struct.unpack_from('<ii',terrain,probe)
            if not (0<w<=16384 and 0<h<=16384):raise ValueError('invalid dimensions')
            probe+=8+w*h*2
        if probe+48==len(terrain):offset_candidates.append(start)
    except (struct.error,ValueError):pass
assert len(offset_candidates)==1, 'Unknown TerrainSystem layout'
pos=offset_candidates[0]
for _ in range(2):
    width,height=struct.unpack_from('<ii',terrain,pos);pos+=8;length=width*height*2
    images.append(np.frombuffer(a.unfilter(terrain[pos:pos+length],2),'<u2').reshape(height,width));pos+=length
scale,offset,ox,oz,sx,sz,wx,wz,wsx,wsz,hmin,hmax=struct.unpack_from('<12f',terrain,pos)
assert pos+48==len(terrain)
heights=images[1].astype('float32')*(scale/65536)+offset
water=system('WaterSystem');width,height=struct.unpack_from('<ii',water,20);length=width*height*16
depth=np.frombuffer(a.unfilter(water[28:28+length],16),'<f4').reshape(height,width,4)[:,:,0]
assert np.isfinite(depth).all() and np.isfinite(heights).all()
# GPU texture samples occupy cell centres; grid origin and size come from TerrainSystem.
x=ox+(np.arange(width)+.5)*sx/width;z=oz+(np.arange(height)+.5)*sz/height

def parts(g):
    if g.geom_type=='Polygon':return [g]
    return [p for q in getattr(g,'geoms',[]) for p in parts(q)]
def encode(g,tolerance,minarea):
    out=[]
    for poly in parts(make_valid(g)):
        poly=poly.simplify(tolerance,preserve_topology=True)
        if poly.area<minarea:continue
        rings=[list(poly.exterior.coords),*[list(r.coords) for r in poly.interiors]]
        out.append({'rings':[[[round(v[0],2),round(v[1],2)] for v in r] for r in rings],'bounds':[round(v,2) for v in poly.bounds]})
    return out
def contour(grid,xx,zz,level,tolerance=3.5,minarea=100):
    cg=contourpy.contour_generator(x=xx,y=zz,z=grid,fill_type='OuterOffset')
    arrays,offsets=cg.filled(level,float(np.max(grid))+1);out=[]
    for coords,offs in zip(arrays,offsets):
        rings=[coords[offs[i]:offs[i+1]] for i in range(len(offs)-1)]
        if rings:out.extend(encode(Polygon(rings[0],rings[1:]),tolerance,minarea))
    return out
waters=contour(depth,x,z,.2)
# Subsample relief for a quiet land backdrop; water polygons are drawn over it.
step=8;hz=heights[::step,::step]
hx=ox+(np.arange(hz.shape[1])*step+.5)*sx/heights.shape[1]
hy=oz+(np.arange(hz.shape[0])*step+.5)*sz/heights.shape[0]
relief=[]
relief_base=math.floor(float(np.percentile(heights,40))/20)*20
for level in [relief_base+40,relief_base+80,relief_base+140,relief_base+220]:
    if hz.max()>level:relief.append({'height':level,'polygons':contour(hz,hx,hy,level,12,4000)})

parcels=[];shapes=[];skipped=collections.Counter()
for ai,(n,tt) in enumerate(a.s['arcs']):
    tn={a.s['types'][i]['name'] for i in tt}
    if not n or not {'Game.Buildings.Building','Game.Objects.Transform','Game.Prefabs.PrefabRef'}<=tn or 'Game.Common.Deleted' in tn or 'Game.Buildings.ServiceUpgrade' in tn:continue
    for j in range(n):
        e=a.starts[ai]+j;pref=a.i32(a.row(e,'Game.Prefabs.PrefabRef'));br=a.row(pref,'Game.Prefabs.BuildingData')
        if br is None:skipped['no_lot_dimensions']+=1;continue
        lx,lz=struct.unpack_from('<ii',br)
        if not (0<lx<=512 and 0<lz<=512):skipped['invalid_dimensions']+=1;continue
        tr=struct.unpack('<7f',a.row(e,'Game.Objects.Transform'));px,py,pz,qx,qy,qz,qw=tr
        if not (ox-100<px<ox+sx+100 and oz-100<pz<oz+sz+100):continue
        # Quaternion rotation applied to local parcel X/Z axes; cell size is 8m.
        xx=1-2*(qy*qy+qz*qz);xz=2*(qx*qz-qy*qw);zx=2*(qx*qz+qy*qw);zz=1-2*(qx*qx+qy*qy)
        ring=[[round(px+xx*vx+zx*vz,2),round(pz+xz*vx+zz*vz,2)] for vx,vz in [(-lx*4,-lz*4),(lx*4,-lz*4),(lx*4,lz*4),(-lx*4,lz*4)]]
        poly=Polygon(ring)
        if not poly.is_valid or poly.area<1:skipped['invalid_shape']+=1;continue
        kind='住宅' if 'Game.Buildings.ResidentialProperty' in tn else '商业' if 'Game.Buildings.CommercialProperty' in tn else '工业' if 'Game.Buildings.IndustrialProperty' in tn else '办公' if 'Game.Buildings.OfficeProperty' in tn else '公共设施'
        parcels.append({'id':e,'p':ring,'bounds':[round(v,2) for v in poly.bounds],'kind':kind})
        shapes.append(poly)
# The overview envelope is derived from occupied building parcels, not zoning allocations.
urban=union_all([p.buffer(4,quad_segs=1) for p in shapes]).buffer(-4,quad_segs=1)
blocks=encode(urban,4,150)
old_names=D.get('landscape',{}).get('waterNames',[])
water_shapes=[Polygon(w['rings'][0],w['rings'][1:]) for w in waters]
from shapely.geometry import Point
for name in old_names:
    indices=[next((i for i,w in enumerate(water_shapes) if w.contains(Point(p))),None) for p in name['anchors']]
    if None in indices:raise ValueError('Water name needs repositioning before updating: '+name['name'])
    name['waterPolygons']=indices
D['landscape']={'bounds':[ox,oz,ox+sx,oz+sz],'water':waters,'relief':relief,'buildingParcels':parcels,'buildingAreas':blocks,
 'source':'原生WaterSystem水深、TerrainSystem地形与BuildingData地块尺寸和Transform朝向',
 'waterGridMeters':sx/width,'waterDepthThresholdMeters':.2,'buildingOutlineKind':'建筑地块边界（非建筑屋顶网格）'}
if old_names:D['landscape']['waterNames']=old_names
D['notes']['landscape']='陆地与水面来自存档地形和7米水深网格；岸线采用0.2米水深阈值。建筑区由现有建筑地块合并，放大后显示各地块轮廓，不代表建筑屋顶精细外形。'
args.map_data.write_text(json.dumps(D,ensure_ascii=False,separators=(',',':')),encoding='utf8')
report={'source':D['source'],'waterPolygons':len(waters),'waterCellFraction':float((depth>.2).mean()),'gridMeters':sx/width,'buildingParcels':len(parcels),'buildingAreas':len(blocks),'buildingKinds':dict(collections.Counter(x['kind'] for x in parcels)),'skipped':dict(skipped),'bounds':D['landscape']['bounds']}
(P/'地形水体建筑轮廓核验.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(report,ensure_ascii=False))
