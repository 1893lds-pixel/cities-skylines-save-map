"""Apply explicit naming decisions to a map without changing simulation/network data."""
from pathlib import Path
from collections import defaultdict,Counter
import argparse,copy,json

def apply(data,plan):
    if plan.get('source_sha256')!=data.get('sha256'):raise ValueError('Plan belongs to a different save snapshot')
    d=copy.deepcopy(data);byroad={r['id']:r for r in d['roads']};oldgroups={g['id']:g for g in d['groups']};picked=set();newgroups=[];used_ids=set(oldgroups)
    for corridor in plan.get('road_corridors',[]):
        gid=corridor['map_group_id'];name=corridor['name'];ids=corridor['edge_ids']
        if not name.strip() or not ids:raise ValueError('Corridor needs a nonempty name and exact edge IDs')
        if gid in used_ids:raise ValueError('New map group ID collides with an existing group')
        used_ids.add(gid)
        if len(set(ids))!=len(ids) or picked&set(ids):raise ValueError('Road assigned more than once')
        if not set(ids)<=set(byroad):raise ValueError('Unknown native road ID')
        picked.update(ids)
        for rid in ids:
            r=byroad[rid];r.setdefault('nativeAggregate',r['a']);r['a']=gid;r['n']=name
        edges=[i for i,r in enumerate(d['roads']) if r['id'] in set(ids)];rep=max(edges,key=lambda i:d['roads'][i]['l']);r=d['roads'][rep]
        g={'id':gid,'name':name,'edges':edges,'length':round(sum(d['roads'][i]['l'] for i in edges)),'k':max(d['roads'][i]['k'] for i in edges),'p':r['p'][len(r['p'])//2],'district':corridor.get('district','全城'),'custom':False}
        g['nativeAggregates']=sorted({byroad[rid]['nativeAggregate'] for rid in ids},key=str)
        g['namingStyle']=corridor.get('reason','explicit city naming plan');newgroups.append(g)
    for g in d['groups']:
        remaining=[i for i in g['edges'] if d['roads'][i]['id'] not in picked]
        if remaining:
            g['edges']=remaining;g['length']=round(sum(d['roads'][i]['l'] for i in remaining));newgroups.append(g)
    d['groups']=newgroups
    for field in ['pois','stations','districts','transit']:
        changes={str(k):v for k,v in plan.get(field,{}).items()};found=set()
        for item in d.get(field,[]):
            key=str(item['id'])
            if key in changes:
                if not changes[key].strip():raise ValueError('Empty name')
                item['name']=changes[key];found.add(key)
        if found!=set(changes):raise ValueError('Unknown '+field+' ID: '+str(set(changes)-found))
    station_names={s['id']:s['name'] for s in d.get('stations',[])}
    for poi in d.get('pois',[]):
        if poi['id'] in station_names:poi['name']=station_names[poi['id']]
    if 'water_names' in plan:d.setdefault('landscape',{})['waterNames']=plan['water_names']
    counts=Counter(e for g in d['groups'] for e in g['edges'])
    if set(counts)!=set(range(len(d['roads']))) or set(counts.values())!={1}:raise ValueError('Road group coverage invalid')
    for old,new in zip(data['roads'],d['roads']):
        if {k:v for k,v in old.items() if k not in ['a','n','nativeAggregate']}!={k:v for k,v in new.items() if k not in ['a','n','nativeAggregate']}:raise ValueError('Unexpected road mutation')
    d.setdefault('notes',{}).setdefault('namingPlans',[]).append({'source_sha256':plan['source_sha256'],'setting':plan.get('setting',{}),'roadCorridors':len(plan.get('road_corridors',[])),'scope':'map only; not a native save writer'})
    return d

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--map-data',type=Path,required=True);ap.add_argument('--plan',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    if a.output.exists():raise FileExistsError(a.output)
    result=apply(json.loads(a.map_data.read_text(encoding='utf8')),json.loads(a.plan.read_text(encoding='utf8')));a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf8')
