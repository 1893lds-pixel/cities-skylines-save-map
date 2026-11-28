"""Round-trip the five-script, self-contained Cities Skylines map HTML."""
import argparse
import json
from pathlib import Path
import re

MARKERS = [('DATA', 'map-data.json'), ('ROUTE', 'route-core.js'),
           ('TRANSIT', 'transit-core.js'), ('DRIVE', 'drive-core.js'), ('APP', 'app.js')]

def unpack(source, dest):
    source, dest = Path(source), Path(dest)
    text = source.read_text(encoding='utf-8')
    matches = list(re.finditer(r'<script>(.*?)</script>', text, re.S))
    if len(matches) != 5 or not matches[0][1].startswith('const D='):
        raise ValueError('Expected exactly five inline scripts beginning with const D=')
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError('Destination must be empty')
    payload = matches[0][1][len('const D='):].removesuffix(';')
    data = json.loads(payload)
    if not all(k in data for k in ('roads', 'nodes', 'stations', 'transit')):
        raise ValueError('Missing map data fields')
    dest.mkdir(parents=True, exist_ok=True)
    template = text
    for m, (key, filename) in reversed(list(zip(matches, MARKERS))):
        body = m[1]
        if key == 'DATA':
            content = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
            replacement = 'const D=/*__DATA__*/;'
        else:
            content = body
            replacement = '/*__'+key+'__*/'
        (dest / filename).write_text(content, encoding='utf-8')
        template = template[:m.start(1)] + replacement + template[m.end(1):]
    (dest / 'template.html').write_text(template, encoding='utf-8')
    return data

def pack(source, output):
    source, output = Path(source), Path(output)
    if output.exists():
        raise FileExistsError(output)
    text = (source / 'template.html').read_text(encoding='utf-8')
    for key, filename in MARKERS:
        content = (source / filename).read_text(encoding='utf-8')
        if key == 'DATA':
            content = json.dumps(json.loads(content), ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
        elif re.search(r'</script', content, re.I):
            raise ValueError('Unescaped closing script tag in '+filename)
        marker = '/*__'+key+'__*/'
        if text.count(marker) != 1:
            raise ValueError('Expected exactly one '+marker)
        text = text.replace(marker, content)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8', newline='') as f:
        f.write(text)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=['unpack', 'pack'])
    p.add_argument('source', type=Path)
    p.add_argument('destination', type=Path)
    args = p.parse_args()
    if args.mode == 'unpack':
        d = unpack(args.source, args.destination)
        print('Unpacked', len(d['roads']), 'roads and', len(d['stations']), 'stations')
    else:
        pack(args.source, args.destination)
        print('Built', args.destination)
