"""From repository root, check local Markdown targets and scientific assets."""
import csv, json, re
from pathlib import Path
from xml.etree import ElementTree as ET

def require(ok, message):
    if not ok:
        raise ValueError(message)

atlas=Path('docs/experiment-index.md').read_text()
for d in Path().glob('EXP[0-9]*'):
    if d.is_dir():
        require('../'+d.name+'/README.md' in atlas,d)
count=0
for doc in [Path('README.md'),Path('CONTRIBUTING.md'),Path('CHANGELOG.md'),*Path('docs').rglob('*.md'),*Path().glob('EXP*/**/*.md')]:
    body=doc.read_text()
    for link in re.findall(r'\]\(([^)]+)\)',body):
        if ':' in link or link.startswith('#'):
            continue
        require((doc.parent/link.split('#')[0]).exists(),(doc,link))
        count+=1
for p in Path('assets').rglob('*.svg'):
    require(ET.parse(p).getroot().tag.endswith('svg'),p)
manifest=json.loads(Path('assets/figures/manifest.json').read_text())
for row in manifest:
    for key in ('script','source','output'):
        require(Path(row[key]).is_file(),row[key])
    require(row['source'] in Path(row['output']).read_text(),row['id'])
require({r['output'] for r in manifest}==set(map(str,Path('assets/figures').glob('*.svg'))),'manifest')
rows=list(csv.DictReader(Path('EXP029/reference/summary.csv').read_text().splitlines()))
require([(r['mode'],r['runs'],r['finish'],r['timeout'],r['contact'],r['inputs'],r['motor']) for r in rows if r['noise_cm']=='all']==[
('rule','60','27','33','0','0','0'),('baseline','60','36','24','0','102435','5605'),('gated','60','36','24','0','73941','5605')],'EXP029 headline mismatch')
for value in ('102,435','73,941','28,494','27.82%','5,605'):
    require(value in Path('README.md').read_text(),value)
print(count,'relative targets and',len(manifest),'chart records checked')
