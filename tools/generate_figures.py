"""Deterministic SVG bars. Run at repository root."""
from pathlib import Path
import csv,json,math
from html import escape

out=Path('assets/figures')
out.mkdir(parents=True,exist_ok=True)
manifest=[]
def chart(exp,field,label,n,unit='count',source='reference/summary',group='all',limit='Aggregate counts hide individual differences.'):
    path=f'EXP{exp}/{source}.csv'
    rows=list(csv.DictReader(Path(path).read_text().splitlines()))
    rows=[r for r in rows if group is None or list(r.values())[0]==group]
    if exp=='003': rows=[r for r in rows if float(r['sigma_m'])==0]
    if exp=='022': rows=[r for r in rows if r['axis']==r['value']=='all']
    if exp=='011':
        rows=[r for r in rows if r['noise_cm']=='all']
    assert rows
    values=[float(r[field]) for r in rows]
    assert all(math.isfinite(v) and v>=0 for v in values)
    scale=max(values) or 1
    key=exp+'-'+field
    dest=out/(key+'.svg')
    h=160+len(rows)*38
    title=f'EXP-{exp}  /  {field.replace("_"," ").capitalize()} ({unit})'
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {h}" font-family="sans-serif" font-size="18" fill="#14283F"><title>{title}</title><rect width="900" height="{h}" fill="#F8FAFC"/><text x="24" y="34" font-size="23" font-weight="bold">{title}</text><text x="24" y="66">{label}   /   bar length = {field} from zero   /   n = {n}</text>']
    for i,(row,v) in enumerate(zip(rows,values)):
        y=100+i*38
        w=510*v/scale
        parts.append(f'<text x="24" y="{y}">{escape(row[label])}</text><rect x="230" y="{y-16}" width="{w:.3f}" height="18" fill="#0D9488"/><text x="{242+w:.3f}" y="{y}">{v:,.7g}</text>')
    parts.append(f'<text x="24" y="{h-38}" font-size="16">{path}</text><text x="24" y="{h-14}" font-size="16">{limit}</text></svg>')
    dest.write_bytes(''.join(parts).encode())
    manifest.append(dict(id=key,experiment='EXP'+exp,source=path,commit='21fee112d4f858f1cd9aae4c25dff69f3c5f8e15',script='tools/generate_figures.py',parameters=dict(field=field,label=label,first_column=group,noise_cm='all' if exp=='011' else None),units=unit,n=n,limitations=limit,output=str(dest)))
for f in ['interval_rate_Hz','theory_Hz']:
    chart('001',f,'current_nA','6 currents','Hz','results/baseline',None)
chart('003','mae_cm','code','one zero-noise row per code','cm','reference/benchmark',None,'Zero noise only. Error depends on the coding window.')
chart('005','contacts','mode','120 runs per policy')
chart('007','inputs','mode','120 runs per policy')
chart('011','finished','mode','120 trials per policy')
chart('027','identical','group','120 pairs')
for e in ['016','017','018','019','020','021','024']:
    n={'016':948,'017':948,'018':2448,'019':2448,'020':2808,'021':2872,'024':350}[e]
    chart(e,'hits' if e>='020' else 'detected','method',str(n)+' sampled targets')
    chart(e,'false' if e>='020' else 'false_frames','method',str({'016':27450,'017':27450,'018':83682,'019':83682,'020':47608,'021':49160,'024':6006}[e])+' clear frames')
chart('022','lost','history','390 sampled approaches',group=None)
chart('023','lost_fixed','method','390 sampled approaches',group='gap_0')
chart('028','gated_inputs','phase','250 front frames',group='front')
for f in ['inputs','motor','finish','timeout']:
    chart('029',f,'mode','60 runs per policy',limit='Single room. The rule has no spike encoder. Counts do not measure energy.')
(out/'manifest.json').write_bytes((json.dumps(manifest,indent=2)+'\n').encode())
