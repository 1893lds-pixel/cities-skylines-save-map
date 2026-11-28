"""Read verified facility categories from the matching save; does not modify it."""
from pathlib import Path
import argparse,json,re
from cs2_native import SaveReader,sha

KINDS={'Park':'公园','DeathcareFacility':'殡葬服务站','GarbageFacility':'垃圾处理站','ElectricityProducer':'供电设施','WaterPumpingStation':'供水站','SewageOutlet':'污水处理站'}
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--save',type=Path,required=True);ap.add_argument('--map-data',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--street-label-defaults',action='store_true',help='Explicitly treat street-only facility names as defaults; review the catalog before applying.');args=ap.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    d=json.loads(args.map_data.read_text(encoding='utf8'))
    if sha(args.save)!=d['sha256']:raise ValueError('Save/map hash mismatch')
    reader=SaveReader(args.save,allow_missing_registry=True);out={}
    for poi in d['pois']:
        if poi['cat'] not in ['公园','市政']:continue
        types=reader.types(poi['id']);unit=next((unit for key,unit in KINDS.items() if 'Game.Buildings.'+key in types),None)
        if not unit:raise ValueError('Unknown facility type: '+str(poi['id']))
        street=bool(args.street_label_defaults and re.fullmatch(r'.+(街|路|巷)',poi['name']))
        out[poi['id']]={'unit':unit,'is_default':not poi.get('custom',False) or street,'previous_name':poi['name'],'evidence':'native component; street-only name policy' if street else 'native component and map naming provenance'}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8');print('Cataloged',len(out),'facilities; review is_default before applying.')
