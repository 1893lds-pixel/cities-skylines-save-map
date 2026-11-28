"""Synthetic behavioral checks. No player saves, account access or external writes."""
import copy,json,tempfile
from pathlib import Path
from name_facilities import rename
from apply_naming_plan import apply
from map_bundle import unpack,pack
from render_city_html import render

def fixture():
    roads=[{'id':1,'a':10,'n':'长街','u':1,'v':2,'p':[[0,0],[1000,0]],'l':1000,'k':2,'carSpeed':[10,10]},
           {'id':2,'a':20,'n':'短街','u':3,'v':4,'p':[[0,50],[10,50]],'l':10,'k':1,'carSpeed':[5,0]}]
    return {'city':'合成测试城','population':10,'source':'synthetic','sha256':'synthetic-snapshot','roads':roads,'nodes':{'1':[0,0],'2':[1000,0],'3':[0,50],'4':[10,50]},'groups':[{'id':10,'name':'长街','edges':[0],'length':1000,'k':2,'p':[500,0],'district':'海港区','custom':False},{'id':20,'name':'短街','edges':[1],'length':10,'k':1,'p':[5,50],'district':'海港区','custom':False}],'pois':[{'id':11,'name':'旧默认一','p':[5,1],'cat':'公园','custom':False},{'id':12,'name':'旧默认二','p':[6,2],'cat':'公园','custom':False},{'id':13,'name':'海港纪念园','p':[8,1],'cat':'公园','custom':True}],'stations':[],'districts':[],'transit':[],'buildings':[],'railTracks':[],'railDisplayPaths':[],'notes':{},'exitTurnRules':{},'landscape':{}}

def main():
    d=fixture();before=copy.deepcopy(d);catalog={'11':{'unit':'公园'},'12':{'unit':'公园'}}
    result,changes=rename(d,catalog)
    assert d==before,'Input mutated'
    assert all(c['name'].startswith('长街·公园') for c in changes),'Must use polyline distance, not distant group centroid'
    assert len({p['name'] for p in result['pois']})==3,'Duplicate facility names'
    assert result['pois'][2]['name']=='海港纪念园','Protected landmark changed'
    assert result['roads']==d['roads']
    # Existing protected name collision still must not produce a duplicate.
    collision=fixture();collision['pois'][2]['name']='长街·公园（一）'
    r,_=rename(collision,catalog);assert len({p['name'] for p in r['pois']})==3
    try:apply(d,{'source_sha256':'wrong'})
    except ValueError:pass
    else:raise AssertionError('Stale plan accepted')
    plan={'source_sha256':d['sha256'],'road_corridors':[{'map_group_id':-1,'name':'S88 海港高速','edge_ids':[1,2]}]}
    r=apply(d,plan);assert len(r['groups'])==1 and r['groups'][0]['edges']==[0,1]
    assert [x['carSpeed'] for x in r['roads']]==[x['carSpeed'] for x in d['roads']]
    duplicate=copy.deepcopy(plan);duplicate['road_corridors'].append({'map_group_id':-2,'name':'另一路','edge_ids':[1]})
    try:apply(d,duplicate)
    except ValueError:pass
    else:raise AssertionError('Conflicting corridor accepted')
    with tempfile.TemporaryDirectory(prefix='city-skill-check-') as temp:
        p=Path(temp);data=p/'data.json';data.write_text(json.dumps(d,ensure_ascii=False),encoding='utf8')
        render(Path(__file__).parent/'map-template.html',data,p/'city.html')
        exported=unpack(p/'city.html',p/'unpacked');assert exported==d
        pack(p/'unpacked',p/'roundtrip.html');assert (p/'city.html').read_bytes()==(p/'roundtrip.html').read_bytes()
    print('PASS: nearest polyline, unique names, preserved landmarks, stale/conflicting plans rejected, naming-only fields, portable template round-trip.')
if __name__=='__main__':main()
