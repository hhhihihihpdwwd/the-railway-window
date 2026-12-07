from pathlib import Path
import re
s=''.join(p.read_text(encoding='utf-8') for p in sorted(Path('source').glob('part-*')))
assert len(s)>6900000 and s.endswith('</html>'), 'Incomplete source'
def replace(old,new):
    global s
    assert old in s, old
    s=s.replace(old,new)
replace("mode='demo',rate=1","mode='clock',rate=1")
replace("const src=custom??demo","const src=custom??[]")
replace("return (official?dayNum(dateKey())*86400:0)+timeStockholm()","return dayNum(dateKey())*86400+timeStockholm()")
replace("Testfahrplan · fiktive Zeiten","Warte auf offiziellen Sollfahrplan")
replace('<option value="demo">Testlauf</option><option value="clock">Ortszeit Uppsala</option>','<option value="clock" selected>Ortszeit Uppsala</option><option value="demo">Fahrplanvorschau</option>')
replace("Testlauf · 1×","Ortszeit Uppsala")
replace('<button id="import">','<button id="import" style="display:none">')
replace('<button id="archiveFetch">','<button id="archiveFetch" style="display:none">')
replace('<a class="archive"','<a class="archive" style="display:none"')
replace('<button id="reset">','<button id="reset" style="display:none">')
replace("version:'0.3.0'","version:'0.3.1'")
auto="""async function autoSchedule(){try{const r=await fetch('./schedule.json',{cache:'no-cache',signal:AbortSignal.timeout(15000)});if(!r.ok)throw Error('HTTP '+r.status);const data=await r.json();if(!data.records?.length||!data.cal||!data.exceptions)throw Error('Ungültiger Fahrplan');const today=dayNum(dateKey());if(today<dayNum(data.start)||today>dayNum(data.end))throw Error('Fahrplan deckt heute nicht ab');if(official?.name===data.name){msg('Sollfahrplan automatisch geprüft');return}const priorMode=mode, priorTime=timeNow();applyOfficial(data,false);if(priorMode==='demo'&&priorTime>dayNum(data.start)*86400&&priorTime<(dayNum(data.end)+1)*86400){$('#mode').value='demo';$('#mode').dispatchEvent(new Event('change'));setTime(priorTime)}msg('Offizieller Sollfahrplan · automatisch geladen');}catch(e){msg(official?'Aktualisierung fehlgeschlagen · letzter Fahrplan bleibt aktiv':'Offizieller Fahrplan noch nicht verfügbar · keine erfundenen Zugbewegungen');}}
$('#mode').dispatchEvent(new Event('change'));autoSchedule();setInterval(autoSchedule,15*60*1000);"""
s,n=re.subn(r"^try\{let saved=JSON\.parse\(localStorage\.getItem\('railwayGTFS3'\).*$",lambda m:auto,s,flags=re.M)
assert n==1
Path('site').mkdir(exist_ok=True)
Path('site/index.html').write_text(s,encoding='utf-8')
Path('site/.nojekyll').touch()
