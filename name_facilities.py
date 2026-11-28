"""Name default POIs by the nearest road and verified unit type; names are unique."""
from pathlib import Path
from collections import Counter,defaultdict
import argparse,copy,json,math,re

def chinese(n):
    digits='零一二三四五六七八九'
    if n<10:return digits[n]
    if n<20:return '十'+(digits[n%10] if n%10 else '')
    if n<100:return digits[n//10]+'十'+(digits[n%10] if n%10 else '')
    return str(n)

def segment_distance(p,a,b):
    vx,vy=b[0]-a[0],b[1]-a[1];den=vx*vx+vy*vy
    t=max(0,min(1,((p[0]-a[0])*vx+(p[1]-a[1])*vy)/den)) if den else 0
    return math.hypot(p[0]-a[0]-t*vx,p[1]-a[1]-t*vy)

def nearest_road(p,roads):
    if not roads:raise ValueError('No candidate road geometry')
    # Distance to the polyline, not the road/group centroid.
    scored=[(min(segment_distance(p,a,b) for a,b in zip(r['p'],r['p'][1:])),str(r['id']),r) for r in roads if len(r['p'])>1]
    if not scored:raise ValueError('No usable road polyline')
    distance,_,road=min(scored,key=lambda x:x[:2]);return road,distance

def rename(data,catalog,categories=('公园','市政'),all_roads=True):
    result=copy.deepcopy(data);targets=[]
    for poi in result['pois']:
        if poi['cat'] not in categories:continue
        item=catalog.get(str(poi['id']),{})
        is_default=item.get('is_default',not poi.get('custom',False))
        if not is_default:continue
        unit=item.get('unit') or poi.get('facilityKind')
        if not unit:raise ValueError(f'Verified unit type required for POI {poi["id"]}')
        targets.append((poi,unit))
    roads=[r for r in result['roads'] if r.get('n') and (all_roads or r.get('k')!=4)]
    ids={p['id'] for p,_ in targets};reserved={p['name'] for p in result['pois'] if p['id'] not in ids}
    batches=defaultdict(list)
    for poi,unit in targets:
        road,dist=nearest_road(poi.get('accessP',poi['p']),roads)
        batches[(road['n'],unit)].append((poi,road,dist))
    changes=[]
    for (street,unit),items in sorted(batches.items()):
        items.sort(key=lambda x:(-x[0]['p'][1],x[0]['p'][0],str(x[0]['id'])))
        duplicate=len(items)>1 or street+'·'+unit in reserved
        for index,(poi,road,dist) in enumerate(items,1):
            suffix=index;name=street+'·'+unit+('（'+chinese(suffix)+'）' if duplicate else '')
            while name in reserved:
                suffix+=1;name=street+'·'+unit+'（'+chinese(suffix)+'）'
            reserved.add(name);old=poi['name'];poi['name']=name
            poi['facilityKind']=unit;poi['namingSource']='nearest-road';poi['namingRoad']=road['id'];poi['namingDistance']=round(dist,2)
            changes.append({'id':poi['id'],'previous':old,'name':name,'road':road['id'],'distance':round(dist,2)})
    assert len({p['name'] for p,_ in targets})==len(targets)
    for change in changes:assert sum(p['name']==change['name'] for p in result['pois'])==1
    result.setdefault('notes',{})['facilityNaming']={'format':'道路·单位；同路同类单位用中文序号消歧','distance':'到道路折线的距离；若有入口使用入口，否则使用建筑中心','changes':changes}
    return result,changes

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--map-data',type=Path,required=True);ap.add_argument('--catalog',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--local-roads-only',action='store_true');a=ap.parse_args()
    if a.output.exists():raise FileExistsError(a.output)
    data=json.loads(a.map_data.read_text(encoding='utf8'));catalog=json.loads(a.catalog.read_text(encoding='utf8'))
    updated,changes=rename(data,catalog,all_roads=not a.local_roads_only)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(updated,ensure_ascii=False,separators=(',',':')),encoding='utf8');print(json.dumps({'renamed':len(changes),'unique':True},ensure_ascii=False))
if __name__=='__main__':main()
