"""Extract CS2 native networks and transit for the standalone map (read-only save)."""
from pathlib import Path
import argparse, collections, json, math, struct, zipfile
from cs2_native import SaveReader, sha, i32
from shapely.geometry import Polygon, Point

MODES={'Bus':'公交','Train':'铁路','Tram':'有轨电车','Ship':'轮渡','Airplane':'航空','Subway':'地铁'}
TRANSPORT={0:'公交',1:'铁路',3:'有轨电车',4:'轮渡',7:'航空',8:'地铁',11:'轮渡'}

def extract(source, native_dll):
    a=SaveReader(source,native_dll=native_dll,allow_missing_registry=True)
    source=Path(source)
    with zipfile.ZipFile(source) as z:
        meta=json.loads(z.read(next(n for n in z.namelist() if n.endswith('.SaveGameMetadata'))).decode('utf-8-sig'))
    city=meta.get('cityName',source.stem)
    D=dict(city=city,population=meta.get('population',0),source=source.name,sha256=sha(source),
           nodes={},roads=[],groups=[],districts=[],pois=[],buildings=[],stations=[],transit=[],railTracks=[],railDisplayPaths=[],notes={},exitTurnRules={})
    arcs=[]
    for ai,(n,tt) in enumerate(a.s['arcs']):
        tn={a.s['types'][t]['name'] for t in tt}
        if n and 'Game.Common.Deleted' not in tn:arcs.append((ai,n,tn))
    def entities(required):
        for ai,n,tn in arcs:
            if required<=tn:
                for j in range(n):yield a.starts[ai]+j,tn
    def pref(e):
        r=a.row(e,'Game.Prefabs.PrefabRef');return i32(r) if r else -1
    def pname(e):
        val=a.prefab(e);return val[1] if val else ''
    def pos(e):
        if not 0<=e<a.count:return None
        p=a.position(e);return [round(p[0],2),round(p[2],2)] if p else None
    def fixed(e,key):return a.row(e,key)
    def curve(e):
        r=fixed(e,'Game.Net.Curve')
        if not r:return None
        v=struct.unpack('<12f',r);assert all(math.isfinite(x) for x in v)
        return [[v[i],v[i+2]] for i in (0,3,6,9)]
    def sample(cp,t):
        u=1-t;return [u*u*u*cp[0][k]+3*u*u*t*cp[1][k]+3*u*t*t*cp[2][k]+t*t*t*cp[3][k] for k in (0,1)]
    def sampled(cp,start=0,end=1,steps=8):return [[round(x,2) for x in sample(cp,start+(end-start)*i/steps)] for i in range(steps+1)]
    def bounds(pp):return [min(p[0] for p in pp),min(p[1] for p in pp),max(p[0] for p in pp),max(p[1] for p in pp)]
    def length(pp):return sum(math.dist(x,y) for x,y in zip(pp,pp[1:]))
    # Variable buffers: ordinary records interleave row counts; filtered buffers
    # store the filtered count column separately from filtered element data.
    def buffers(ai,key,size):
        n=a.s['arcs'][ai][0];ty,b=a.cols(ai)[key];out=[]
        if ty['stype']==36:
            counts=struct.unpack('<'+'i'*n,a.unfilter(b[:n*4],4));assert all(c>=0 for c in counts)
            assert sum(counts)*size==len(b)-4*n
            raw=a.unfilter(b[n*4:],size);p=0
            for count in counts:out.append(raw[p:p+count*size]);p+=count*size
        else:
            assert ty['stype']==4;p=0
            for _ in range(n):
                count=i32(b,p);p+=4;assert 0<=count<100000
                out.append(b[p:p+count*size]);p+=count*size
            assert p==len(b)
        return out
    district_shapes=[]
    for ai,n,tn in arcs:
        if 'Game.Areas.District' not in tn:continue
        for j,body in enumerate(buffers(ai,'Game.Areas.Node',16)):
            e=a.starts[ai]+j;pp=[[x,z] for x,y,z,el in struct.iter_unpack('<4f',body)]
            if len(pp)<3:continue
            g=Polygon(pp)
            if not g.is_valid:g=g.buffer(0)
            c=g.representative_point();name=a.names.get(e) or f'片区{len(D["districts"])+1}'
            d=dict(id=e,name=name,p=[[round(x,2),round(z,2)] for x,z in pp],c=[round(c.x,2),round(c.y,2)])
            D['districts'].append(d);district_shapes.append((g,name,e))
    def district(p):return next((name for g,name,e in district_shapes if g.covers(Point(p))),'城郊')
    district_names={d['id']:d['name'] for d in D['districts']}
    edge_group={};group_names={}
    for ai,n,tn in arcs:
        if 'Game.Net.Aggregate' not in tn:continue
        for j,body in enumerate(buffers(ai,'Game.Net.AggregateElement',4)):
            e=a.starts[ai]+j;group_names[e]=a.names.get(e)
            for (edge,) in struct.iter_unpack('<i',body):edge_group[edge]=e
    for e,tn in entities({'Game.Net.Node'}):
        p=pos(e)
        if p:D['nodes'][e]=p
    road_by_id={};raw_curves={};road_meta={};unnamed_groups={}
    for e,tn in entities({'Game.Net.Edge','Game.Net.Curve','Game.Net.Road'}):
        u,v=struct.unpack('<ii',fixed(e,'Game.Net.Edge'))
        if u not in D['nodes'] or v not in D['nodes']:continue
        cp=curve(e);pp=sampled(cp);pr=pref(e);rd=fixed(pr,'Game.Prefabs.RoadData')
        sp,flags=struct.unpack('<fI',rd) if rd else (0,0)
        highway=bool(flags&16);geo=fixed(pr,'Game.Prefabs.NetGeometryData')
        width=struct.unpack_from('<f',geo,44)[0] if geo and len(geo)>=48 else 0
        k=4 if highway else 3 if width>=32 else 2 if width>=20 else 1
        group=edge_group.get(e,e);name=group_names.get(group) or a.names.get(e)
        if not name:
            if group not in unnamed_groups:unnamed_groups[group]=len(unnamed_groups)+1
            name=('高速公路' if highway else '城市道路')+' '+str(unnamed_groups[group])
        speed=120 if highway else 80 if '快速' in name else 60 if k>=2 else 30
        r=dict(id=e,u=u,v=v,p=pp,l=round(length(sampled(cp,steps=24)),2),n=name,a=group,k=k,
               carSpeed=[0,0],walkable=False,bikeDirs=[False,False],nativePrefab=pname(e),speedPolicyKmh=speed)
        road_by_id[e]=len(D['roads']);D['roads'].append(r);raw_curves[e]=cp;road_meta[e]=(flags,width)
    dir_checks=collections.Counter();road_car_counts=collections.Counter()
    rail_lanes=[]
    for ai,n,tn in arcs:
        if not {'Game.Common.Owner','Game.Net.Curve'}<=tn:continue
        if not tn&{'Game.Net.CarLane','Game.Net.PedestrianLane','Game.Net.TrackLane'}:continue
        for j in range(n):
            e=a.starts[ai]+j;owner=a.owner(e)
            if owner in road_by_id:
                r=D['roads'][road_by_id[owner]]
                if 'Game.Net.PedestrianLane' in tn and r['k']!=4:r['walkable']=True
                if {'Game.Net.CarLane','Game.Net.EdgeLane'}<=tn and 'Game.Net.MasterLane' not in tn:
                    br=fixed(e,'Game.Net.CarLane');flags=struct.unpack_from('<I',br,4)[0]
                    if flags&(32768|1073741824|512|8):continue
                    native_speed=struct.unpack_from('<f',br,12)[0]
                    if not math.isfinite(native_speed) or native_speed<=0:continue
                    direct=1 if flags&4 else 0;directions=[0,1] if flags&128 else [direct]
                    for di in directions:r['carSpeed'][di]=r['speedPolicyKmh']/3.6;r['bikeDirs'][di]=not (flags&16384) and r['k']!=4
                    road_car_counts[owner]+=1
                    cp=curve(e);base=raw_curves[owner];dot=sum((cp[3][k]-cp[0][k])*(base[3][k]-base[0][k]) for k in (0,1))
                    if abs(dot)>1:dir_checks['consistent' if (dot<0)==bool(direct) else 'curved_or_side_connection']+=1
            if 'Game.Net.TrackLane' in tn and 0<=owner<a.count:
                ot=set(a.types(owner));mode='铁路' if 'Game.Net.TrainTrack' in ot else '有轨电车' if 'Game.Net.TramTrack' in ot else None
                if mode and 'Game.Net.Lane' in tn:
                    lane=fixed(e,'Game.Net.Lane');cp=curve(e)
                    rail_lanes.append(dict(id=e,mode=mode,curve=cp,start=lane[:8].hex(),end=lane[16:24].hex()))
    for e,tn in entities({'Game.Net.Edge','Game.Net.Curve'}):
        mode='铁路' if 'Game.Net.TrainTrack' in tn else '有轨电车' if 'Game.Net.TramTrack' in tn else None
        if mode:
            pp=sampled(curve(e));D['railTracks'].append(dict(id=e,mode=mode,p=pp,bounds=bounds(pp)))
    # Exact native path-node identities connect track lanes; do not snap neighbors.
    outgoing=collections.defaultdict(list);incoming=collections.Counter()
    for lane in rail_lanes:outgoing[(lane['mode'],lane['start'])].append(lane);incoming[(lane['mode'],lane['end'])]+=1
    used=set()
    for seed in sorted(rail_lanes,key=lambda q:incoming[(q['mode'],q['start'])]==1):
        if seed['id'] in used:continue
        chain=[];q=seed
        while q['id'] not in used:
            used.add(q['id']);chain.append(q);nxt=outgoing.get((q['mode'],q['end']),[])
            if len(nxt)!=1 or incoming[(q['mode'],q['end'])]!=1 or math.dist(q['curve'][-1],nxt[0]['curve'][0])>.1:break
            q=nxt[0]
        cps=[[[round(v,3) for v in p] for p in x['curve']] for x in chain]
        D['railDisplayPaths'].append(dict(mode=seed['mode'],curves=cps,laneIds=[x['id'] for x in chain],bounds=bounds([p for cp in cps for p in cp])))
    for r in D['roads']:
        # Render endpoints at the native node; route length and direction remain original.
        r['mapP']=[D['nodes'][r['u']],*r['p'][1:-1],D['nodes'][r['v']]]
    groups=collections.defaultdict(list)
    for i,r in enumerate(D['roads']):groups[r['a']].append(i)
    for gid,ii in groups.items():
        r=max((D['roads'][i] for i in ii),key=lambda r:r['l']);pp=r['p'][4]
        D['groups'].append(dict(id=gid,name=r['n'],k=max(D['roads'][i]['k'] for i in ii),length=round(sum(D['roads'][i]['l'] for i in ii)),edges=ii,p=pp,district=district(pp),custom=bool(group_names.get(gid))))
    def stopmode(tn):return next((mode for key,mode in MODES.items() if 'Game.Routes.'+key+'Stop' in tn),None)
    def outside(e):
        for _ in range(5):
            if not 0<=e<a.count:return False
            if any('OutsideConnection' in t for t in a.types(e)):return True
            e=a.owner(e)
        return False
    buildings={};stop_records={}
    facility=[('School','教育','学','学校'),('Hospital','医疗','医','医疗中心'),('FireStation','消防','消','消防站'),('PoliceStation','警务','警','警察局'),('Prison','警务','警','监狱'),('Park','公园','园','公园'),('ParkingFacility','停车','P','停车场'),('TransportDepot','交通','铁','交通场站'),('PublicTransportStation','交通','站','交通车站'),('DeathcareFacility','市政','政','殡葬设施'),('GarbageFacility','市政','政','垃圾处理设施'),('ElectricityProducer','市政','电','供电设施'),('WaterPumpingStation','市政','水','供水设施'),('SewageOutlet','市政','水','污水处理设施')]
    for e,tn in entities({'Game.Buildings.Building','Game.Objects.Transform'}):
        if 'Game.Buildings.ServiceUpgrade' in tn:continue
        p=pos(e);D['buildings'].append(p);buildings[e]=(tn,p)
        cat=icon=kind=None
        for key,cat1,icon1,kind1 in facility:
            if 'Game.Buildings.'+key in tn:cat,icon,kind=cat1,icon1,kind1;break
        if cat is None and 'Game.Buildings.Signature' in tn:cat,icon,kind='地标','景','特色建筑'
        if cat is None and a.names.get(e):cat,icon,kind='地标','景','城市地标'
        if cat:
            r=fixed(e,'Game.Areas.CurrentDistrict');dn=district_names.get(i32(r)) if r else None;dn=dn or district(p)
            name=a.names.get(e) or f'{dn}·{kind}{e}'
            poi=dict(id=e,p=p,name=name,cat=cat,icon=icon,district=dn,custom=e in a.names,facilityKind=kind,nameOrigin='nativeName' if e in a.names else 'generated')
            school=fixed(pref(e),'Game.Prefabs.SchoolData')
            if school and len(school)>=9:poi['educationLevel']=school[8]
            D['pois'].append(poi)
    for e,tn in entities({'Game.Routes.TransportStop'}):
        mode=stopmode(tn);p=pos(e)
        if not mode or not p:continue
        parent=a.owner(e);seen=set()
        while 0<=parent<a.count and parent not in buildings and parent not in seen:
            seen.add(parent);parent=a.owner(parent)
        if parent not in buildings:parent=None
        dn=district(p);name=a.names.get(e) or (a.names.get(parent) if parent else None)
        stop_records[e]=dict(id=e,name=name or f'{dn}·{mode}站点{e}',p=p,mode=mode,parent=parent,building=False,lines=[],external=outside(e))
    # Native line owners and waypoint indexes define order even without resource names.
    line_records={};line_waypoints=collections.defaultdict(list);segment_records=collections.defaultdict(list)
    for e,tn in entities({'Game.Routes.Waypoint','Game.Common.Owner'}):
        owner=a.owner(e);r=fixed(e,'Game.Routes.Connected');stop=i32(r) if r else -1
        kind='stop' if stop in stop_records else 'unresolved' if r is not None and 'Game.Routes.VehicleTiming' in tn else 'via'
        line_waypoints[owner].append(dict(entity=e,index=i32(fixed(e,'Game.Routes.Waypoint')),stop=stop,p=pos(e),kind=kind))
    cargo_omitted=0
    for e,tn in entities({'Game.Routes.TransportLine'}):
        nm=pname(e);wps=sorted(line_waypoints[e],key=lambda x:x['index']);known=[stop_records[w['stop']]['mode'] for w in wps if w['stop'] in stop_records]
        vehicle=fixed(e,'Game.Routes.VehicleModel');ve=i32(vehicle) if vehicle else -1
        vd=fixed(ve,'Game.Prefabs.PublicTransportVehicleData') if 0<=ve<a.count else None
        cargo='Cargo' in nm or (0<=ve<a.count and 'Game.Prefabs.CargoTransportVehicleData' in a.types(ve) and not vd)
        if cargo:cargo_omitted+=1;continue
        mode=next((mode for key,mode in MODES.items() if key in nm),None) or (TRANSPORT.get(i32(vd)) if vd else None) or (collections.Counter(known).most_common(1)[0][0] if known else '其他')
        number=fixed(e,'Game.Routes.RouteNumber');number=i32(number) if number else e
        name=a.names.get(e) or f'{mode}{number}号线'
        col=fixed(e,'Game.Routes.Color');color='#'+col[:3].hex() if col else '#2876bd'
        interval=struct.unpack_from('<f',fixed(e,'Game.Routes.TransportLine'),4)[0]
        stops=[w['stop'] for w in wps if w['stop'] in stop_records]
        ext=any(stop_records[s]['external'] for s in stops)
        l=dict(id=e,name=name,mode=mode,color=color,waypoints=wps,stops=stops,segments=[],routingSegments=[],displayPaths=[],missing_stops=sum(w['kind']=='unresolved' for w in wps),via_points=sum(w['kind']=='via' for w in wps),waitSeconds=round(max(15,interval/2),2))
        if mode=='铁路':l['railScope']='external' if ext else 'local'
        line_records[e]=l
        for s in set(stops):stop_records[s]['lines'].append(e)
    # PathElement has variable-size packed 0/1/interior curve parameters.
    def path_buffers(ai):
        n=a.s['arcs'][ai][0];ty,b=a.cols(ai)['Game.Pathfind.PathElement'];assert ty['stype']==4;p=0;out=[]
        for _ in range(n):
            count=i32(b,p);p+=4;records=[]
            for _ in range(count):
                target=i32(b,p);code=b[p+4];p+=5;delta=[]
                for shift in (0,4):
                    val=(code>>shift)&15;assert val in (0,1,2)
                    if val==2:delta.append(struct.unpack_from('<f',b,p)[0]);p+=4
                    else:delta.append(val)
                flags=b[p];p+=1;records.append((target,*delta,flags))
            out.append(records)
        assert p==len(b)
        return out
    def path_geometry(records):
        paths=[];current=[]
        for target,t0,t1,flags in records:
            if not 0<=target<a.count:continue
            cp=curve(target)
            if cp is None:continue
            pp=sampled(cp,t0,t1)
            if current and math.dist(current[-1],pp[0])<1:current.extend(pp[1:])
            else:
                if len(current)>1:paths.append(current)
                current=pp
        if len(current)>1:paths.append(current)
        return paths
    alignment=collections.Counter()
    for ai,n,tn in arcs:
        if not {'Game.Routes.Segment','Game.Common.Owner','Game.Pathfind.PathElement'}<=tn:continue
        for j,records in enumerate(path_buffers(ai)):
            e=a.starts[ai]+j;lid=a.owner(e)
            if lid not in line_records:continue
            l=line_records[lid];wps=l['waypoints'];idx=i32(fixed(e,'Game.Routes.Segment'));paths=path_geometry(records)
            info=fixed(e,'Game.Routes.RouteInfo');duration,distance=struct.unpack_from('<2f',info) if info else (0,0)
            if paths:l['displayPaths'].append(dict(index=idx,paths=paths))
            if not wps:continue
            candidates=[]
            if paths:
                for wi,w in enumerate(wps):
                    nxt=wps[(wi+1)%len(wps)]
                    if w['p'] and nxt['p']:candidates.append((math.dist(paths[0][0],w['p'])+math.dist(paths[-1][-1],nxt['p']),wi))
            match=min(candidates) if candidates else (float('inf'),0)
            if match[0]<200:
                wi=match[1];alignment[(idx-wi)%len(wps)]+=1
                segment_records[lid].append(dict(start=wi,distance=distance,seconds=duration,verified=True))
            else:segment_records[lid].append(dict(start=None,index=idx,distance=distance,seconds=duration,verified=False))
    # Only establish index convention from endpoint-matched native paths.
    convention=alignment.most_common(1)[0][0] if alignment else None
    unresolved_segments=0
    for lid,l in line_records.items():
        wps=l['waypoints'];costs={}
        for seg in segment_records[lid]:
            wi=seg['start']
            if wi is None and convention is not None:wi=(seg['index']-convention)%len(wps)
            if wi is None or not (seg['distance']>0 and seg['seconds']>0):unresolved_segments+=1;continue
            costs[wi]=seg
        for wi,w in enumerate(wps):
            if w['kind']!='stop':continue
            distance=seconds=0;j=wi;seen=set()
            while j not in seen and j in costs:
                seen.add(j);distance+=costs[j]['distance'];seconds+=costs[j]['seconds'];j=(j+1)%len(wps);nxt=wps[j]
                if nxt['kind']=='unresolved':break
                if nxt['kind']=='stop':
                    if w['stop']!=nxt['stop']:
                        l['segments'].append([w['stop'],nxt['stop']]);l['routingSegments'].append(dict(from_=w['stop'],to=nxt['stop'],distance=round(distance,2),seconds=round(seconds+20,2)))
                    break
        for seg in l['routingSegments']:seg['from']=seg.pop('from_')
        l['unresolvedStops']=[dict(id=w['entity'],p=w['p'],name=l['name']+'·待核对停靠点',type='unresolved-stop',description='原生停靠关联未解析，该处未用于上下车导航') for w in wps if w['kind']=='unresolved' and w['p']]
        D['transit'].append(l)
    # Preserve every platform; display parent station once, with all served lines.
    parent_modes=collections.defaultdict(list)
    for s in stop_records.values():
        if s['parent'] is not None:parent_modes[s['parent']].append(s)
        if s['external']:s['mapHidden']=True
        D['stations'].append(s)
    for e,(tn,p) in buildings.items():
        if e not in parent_modes and 'Game.Buildings.PublicTransportStation' not in tn:continue
        children=parent_modes[e];modes=[s['mode'] for s in children];nm=pname(e)
        mode=collections.Counter(modes).most_common(1)[0][0] if modes else next((v for k,v in MODES.items() if k in nm),'铁路' if 'Train' in nm else '交通')
        name=a.names.get(e) or district(p)+'·'+mode+'车站'+str(e)
        D['stations'].append(dict(id=e,name=name,p=p,mode=mode,parent=None,building=True,lines=sorted({lid for s in children for lid in s['lines']})))
        for i,s in enumerate(children):
            if s['id'] not in a.names:s['name']=name+'·'+s['mode']+str(i+1)+'站台'
    # Human-facing fallback names use places and small ordinal numbers, never entity IDs.
    import re
    counters=collections.Counter()
    def place_name(p):
        name=district(p)
        return re.sub(r'(组团|片区)$','',name) if name!='城郊' else city+'城郊'
    for poi in D['pois']:
        if not poi['custom']:
            base=re.sub(r'\d+$','',poi['name']).replace('组团·','·').replace('片区·','·')
            counters[base]+=1;poi['name']=base+str(counters[base])
    station_by_id={s['id']:s for s in D['stations']};counters.clear()
    for s in D['stations']:
        s['custom']=s['id'] in a.names
        if s['building'] and not s['custom']:
            base=place_name(s['p'])+({'铁路':'火车','有轨电车':'电车'}.get(s['mode'],s['mode']))+'站'
            counters[base]+=1;s['name']=base+(str(counters[base]) if counters[base]>1 else '')
    counters.clear()
    for s in D['stations']:
        if s['building'] or s['custom']:continue
        parent=station_by_id.get(s['parent'])
        if parent:
            key=(parent['id'],s['mode']);counters[key]+=1;s['name']=parent['name']+'·'+s['mode']+str(counters[key])+'站台'
        else:
            base=place_name(s['p'])+s['mode']+'站';counters[base]+=1;s['name']=base+str(counters[base])
    # Preserve requested highway-exit restrictions as an explicit navigation policy.
    adj=collections.defaultdict(list)
    for r in D['roads']:adj[r['u']].append(r);adj[r['v']].append(r)
    def outward(r,node):
        pp=r['p'];v=[pp[1][k]-pp[0][k] for k in (0,1)] if node==r['u'] else [pp[-2][k]-pp[-1][k] for k in (0,1)]
        norm=math.hypot(*v) or 1;return [x/norm for x in v]
    for node,rr in adj.items():
        for incoming in rr:
            if incoming['k']!=4 or not incoming['carSpeed'][0 if incoming['v']==node else 1]:continue
            if not any(r['k']!=4 for r in rr):continue
            ov=outward(incoming,node);heading=[-ov[0],-ov[1]]
            for outgoing in rr:
                if not outgoing['carSpeed'][0 if outgoing['u']==node else 1]:continue
                v=outward(outgoing,node);angle=math.degrees(math.atan2(heading[0]*v[1]-heading[1]*v[0],sum(heading[k]*v[k] for k in (0,1))))
                if abs(angle)>150 or (outgoing['k']!=4 and angle>20):D['exitTurnRules'].setdefault(node,{}).setdefault(incoming['id'],[]).append(outgoing['id'])
    D['notes']=dict(source='来自当前指定存档的原生实体；仅导出地图，不回写游戏。',
        identity=a.registry_summary,speed='导航沿用四档地图估算限速：高速120、名称含快速的道路80、市内大路60、小路30 km/h；方向按原生车道。',
        transit='线路和轨道按原生路径提取；候车取半发车间隔、站停20秒。未解析停靠关联不补接，货运线路不参与乘客导航。',
        extraction=dict(cargoLinesOmitted=cargo_omitted,roadDirectionChecks=dict(dir_checks),unresolvedCostSegments=unresolved_segments,segmentAlignment={str(k):v for k,v in alignment.items()},segmentIndexConvention=convention))
    assert D['sha256']==sha(source),'Source changed during extraction'
    return D

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--save',type=Path,required=True);p.add_argument('--native-dll',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    data=extract(args.save,args.native_dll);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    print(json.dumps({k:len(data[k]) for k in ('roads','districts','pois','stations','transit','railTracks','railDisplayPaths')},ensure_ascii=False))
    print(json.dumps(data['notes']['extraction'],ensure_ascii=False))
