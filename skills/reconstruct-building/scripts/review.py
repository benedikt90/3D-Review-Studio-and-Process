"""Make an offline review from local PNG/JPEG/WebP assets and a JSON array."""
import base64, json, sys
from pathlib import Path
from urllib.parse import urlparse

def build(manifest, dest):
    src=Path(manifest).resolve()
    data=json.loads(src.read_text(encoding='utf-8'))
    if not data: raise ValueError('Add review views')
    files={}
    for v in data:
        for key in ('title','source','credit','date','notes','limits','photo','after'):
            if not v.get(key): raise ValueError('Missing '+key)
        if urlparse(v['source']).scheme not in {'http','https',''}:raise ValueError('Invalid source')
        if not v.get('registered') and v.get('paths'):raise ValueError("Only trace registered views")
        for key in ('photo','crop','before','after'):
            if not v.get(key):continue
            name=v[key]
            if name in files: continue
            path=(src.parent/name).resolve()
            kind={'.png':'png','.jpg':'jpeg','.jpeg':'jpeg','.webp':'webp'}[path.suffix.lower()]
            files[name]='data:image/'+kind+';base64,'+base64.b64encode(path.read_bytes()).decode()
    payload=json.dumps([data,files],ensure_ascii=True).replace('<',r'\u003c')
    Path(dest).write_text(HTML.replace('PAYLOAD',payload),encoding='utf-8')
    print(len(data),'views',len(files),'images')

HTML="""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Building review</title>
<style>
body{max-width:1640px;margin:auto;background:#f5f3ec;color:#173c38;font:16px/1.5 system-ui;padding:2vw}
h1{font:normal 34px Georgia;margin:10px 0}button,select{padding:8px 12px;font:inherit;color:inherit;background:white;border:1px solid #b0bbb6;border-radius:6px;max-width:100%}
a{color:inherit} main{display:grid;grid-template-columns:1fr 1fr;gap:18px}section{min-width:0}
.box{position:relative;background:#192329;overflow:hidden}img,svg{width:100%;display:block}
.layer{position:absolute;inset:0;height:100%}#bar{position:absolute;border-right:2px solid white;top:0;bottom:0}
#ref{object-fit:contain}#line{stroke:#36ffd4;stroke-width:2;fill:none}
input{vertical-align:middle;accent-color:#186d62} [hidden]{display:none!important}
small{display:block;margin:7px 0}#warn{color:#ae411d}h2{font-size:15px;letter-spacing:.03em}
@media(max-width:740px){main{grid-template-columns:1fr}main section:first-child{position:sticky;top:0;background:#f5f3ec;z-index:2}#ref{max-height:30vh}}
</style><select id="views" aria-label="View"></select><h1 id="title"></h1>
<main><section><h2>Photographic reference</h2><div class="box"><img id="ref" alt="Photograph"></div>
<small id="credit"></small><button id="context">Full photograph</button> <a target="_blank" rel="noopener" id="source">Source</a></section>
<section><h2 id="label"></h2><div class="box"><img id="now" alt="Current model"><img class="layer" id="old" alt="Earlier model">
<img id="ghost" class="layer" alt=""><svg class="layer" viewBox="0 0 1 1" preserveAspectRatio="none"><path vector-effect="non-scaling-stroke" id="line"/></svg><div id="bar"></div></div>
<div id="compare">Before <input id="split" type="range" value="35" aria-label="Previous model percentage"> After <button id="current">Current only</button></div>
<div id="tools">Photo opacity <input id="opacity" type="range" value="0" aria-label="Photo opacity"><label><input type="checkbox" id="trace">Trace</label></div>
<div id="warn"></div></section></main>
<p id="notes"></p><strong>What remains uncertain</strong><p id="limits"></p>
<script>
const [rows,files]=PAYLOAD, $=id=>document.getElementById(id)
let row,full
function update(){
 const n=row.before?Number($('split').value):0
 $('old').style.clipPath='inset(0 '+(100-n)+'% 0 0)'
 $('bar').style.left=n+'%';$('bar').hidden=n===0||n===100
 $('ghost').style.opacity=row.registered?Number($('opacity').value)/100:0
 $('line').setAttribute('d',$('trace').checked?(row.paths||[]).map(p=>'M'+p.map(t=>t.join(' ')).join(' L')).join(' '):'')
}
function context(){
 $('ref').src=files[full?row.photo:(row.crop||row.photo)]
 $('context').textContent=full?'Detail crop':'Full photograph'
}
function show(i){
 row=rows[i];full=false
 for(const k of ['title','notes','limits'])$(k).textContent=row[k]
 $('credit').textContent=row.credit+' · '+row.date+' · '+row.source
 $('source').hidden=!/^https?:/.test(row.source)
 if(!$('source').hidden)$('source').href=row.source
 $('context').hidden=!row.crop
 $('label').textContent=(row.registered?'Registered view':'Inspection angle')+(row.before?' · Previous on left, current on right':' · Current model')
 $('now').src=files[row.after];$('old').src=files[row.before||row.after]
 $('compare').hidden=$('old').hidden=!row.before
 $('ghost').src=files[row.crop||row.photo];$('tools').hidden=!row.registered
 $('trace').disabled=!row.paths?.length;$('trace').checked=false
 $('opacity').value=0;$('split').value=35
 context();update()
}
rows.forEach((x,i)=>$('views').add(new Option((i+1)+' / '+x.title,i)))
$('views').onchange=e=>show(e.target.value)
$('current').onclick=()=>{$('split').value=0;update()}
$('context').onclick=()=>{full=!full;context()}
for(const k of ['split','opacity','trace'])$(k).oninput=update
for(const k of ['now','old','ghost','ref'])$(k).onerror=()=>{$('warn').textContent='Image failed to load'}
show(0)
</script></html>"""
if __name__=="__main__":build(*sys.argv[1:])
