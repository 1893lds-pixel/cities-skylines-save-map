"""Apply extracted city data to a compatible standalone map HTML template."""
from pathlib import Path
import argparse,json,re,tempfile,html
from map_bundle import unpack,pack

def render(template_html,map_data,output):
    d=json.loads(Path(map_data).read_text(encoding='utf-8'));city=d['city']
    with tempfile.TemporaryDirectory(prefix='cs2-map-render-') as work:
        p=Path(work);old=unpack(template_html,p)
        template=(p/'template.html').read_text(encoding='utf-8')
        match=re.search(r'<h1>(.*?)地图</h1>',template)
        if not match:raise ValueError('Cannot identify template city heading')
        oldcity=match[1]
        template=template.replace(oldcity,html.escape(city))
        template=re.sub(r'<div class="mark">.*?</div>',f'<div class="mark">{html.escape(city[0])}</div>',template,count=1)
        template=re.sub(r'<div class="sub">.*?</div>','<div class="sub">CITY EXPLORER · 城市探索</div>',template,count=1)
        template=re.sub(r'<b>[\d.]+<span style="font-size:11px"> 万</span></b>',f'<b>{d["population"]/10000:.2f}<span style="font-size:11px"> 万</span></b>',template,count=1)
        template=re.sub(r'<b>\d+</b><small>(?:命名|城市)片区',f'<b>{len(d["districts"])}</b><small>城市片区',template,count=1)
        template=template.replace('rotate(-90deg)','rotate(0deg)').replace('逆时针90°','逆时针0°').replace('value="90"','value="0"')
        template=template.replace('设施原有自定义名称优先；其他名称采用“片区·设施类型编号”。','保留原有自定义名称；未命名道路与设施按片区和类型编号。')
        if d['notes'].get('identity',{}).get('format')=='missing':
            template=template.replace('放大可查看地块轮廓。','放大可查看地块轮廓。部分资源名称缺失，已按现有组件类型标注。')
        if not d.get('landscape',{}).get('waterNames'):
            template=template.replace('<label class="switch">显示河湖名称','<label class="switch" style="display:none">显示河湖名称')
        app=(p/'app.js').read_text(encoding='utf-8').replace(oldcity,json.dumps(city,ensure_ascii=False)[1:-1].replace("'", "\\'"))
        app=app.replace('let rotation=Math.PI/2,rotC=0,rotS=1','let rotation=0,rotC=1,rotS=0')
        app=app.replace('公交按四档限速重算车程，轨道交通沿用存档估计','乘车时间沿用存档区间估计')
        app=app.replace('彩色虚线仅示意站序。','有原生路径的线路以实线绘制，其余为站序示意。')
        app=app.replace('铁路、电车实线为存档路径，其他虚线为站序示意。','实线为存档线路路径，虚线仅为站序示意。')
        app=app.replace('。实线按存档轨道路径绘制。','。实线按存档线路路径绘制。')
        app=app.replace('全城可交互地图，可拖动缩放并点击道路与公共设施','全城可交互地图，可拖动缩放并点击道路与公共设施')
        template=template.replace('显示本类全部线路示意','显示本类全部线路')
        (p/'template.html').write_text(template,encoding='utf-8');(p/'app.js').write_text(app,encoding='utf-8')
        (p/'map-data.json').write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
        pack(p,output)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--template-html',type=Path,default=Path(__file__).resolve().parent/'map-template.html');ap.add_argument('--map-data',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    render(args.template_html,args.map_data,args.output);print('Built',args.output)
