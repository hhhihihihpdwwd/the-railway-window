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

# Phase 4: keep the original scene geometry/depth aligned, but composite moving
# stock on its own transparent layer and cache the schedule/clock calculations.
replace("</style></head>", """ 
.scene{isolation:isolate;min-height:0;background:#687762}
.scene .backdrop,.scene canvas{position:absolute;inset:0;width:100%;height:100%;max-width:none;max-height:none;object-fit:cover;object-position:50% 50%;pointer-events:none}
.scene .backdrop{z-index:0;filter:saturate(.90) contrast(1.09) brightness(.98)}
.scene canvas{z-index:1;filter:saturate(.90) contrast(1.09) brightness(.98)}
.scene .tag,.scene .orientation{z-index:2}
.scene .tag{background:#14201bb0;padding:9px 13px;border-radius:4px;box-shadow:0 2px 12px #0002}
.side{background:#182122}.board{background:#101819;border-color:#ffffff12}
</style></head>""")
replace("canvas.getContext('2d',{alpha:false})","canvas.getContext('2d',{alpha:true})")
replace("const images={}, sprites={};", "const images={}, sprites={};const backdrop=document.createElement('img');backdrop.className='backdrop';backdrop.alt='';backdrop.setAttribute('aria-hidden','true');view.prepend(backdrop);let shownNight=null;")
replace("for(const n of Object.keys(ASSETS))images[n]=await getImage(n);","await Promise.all(Object.keys(ASSETS).map(async n=>{images[n]=await getImage(n)}));backdrop.src=images.day.src;shownNight=false;")
replace("function timeStockholm(){const f=new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Stockholm',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}).format(new Date());return f.split(':').reduce((a,b)=>a*60+Number(b),0)}", """const clockFmt=new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Stockholm',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
let wallSecond=-1,wallTime=0,wallDay=0;
function refreshWall(){const ms=Date.now(),sec=Math.floor(ms/1000);if(sec!==wallSecond){const now=new Date(ms);wallTime=clockFmt.format(now).split(':').reduce((a,b)=>a*60+Number(b),0);wallDay=dayNum(dateKey(now));wallSecond=sec}return (ms%1000)/1000}
function timeStockholm(){const frac=refreshWall();return wallTime+frac}""")
replace("function absoluteClock(){return dayNum(dateKey())*86400+timeStockholm()}", "function absoluteClock(){const frac=refreshWall();return wallDay*86400+wallTime+frac}")
replace("function dynamics(e){let m=models[e.kind]", "const motionCache=new WeakMap();function dynamics(e){const cached=motionCache.get(e);if(cached)return cached;let m=models[e.kind]")
replace("return {stop,entry,out,t1,t2}}", "const result={stop,entry,out,t1,t2};motionCache.set(e,result);return result}")
replace("function eventsAt(t){let day=Math.floor(t/86400);if(official)return [day-2,day-1,day,day+1].flatMap(officialDay);const src=custom??[];return [day-1,day,day+1].flatMap(d=>src.map(e=>({...e,arr:e.arr+d*86400,dep:e.dep+d*86400})));}", """let eventMemo=null;
function eventsAt(t){let day=Math.floor(t/86400);if(eventMemo&&eventMemo.day===day&&eventMemo.official===official&&eventMemo.custom===custom)return eventMemo.events;let events;if(official)events=[day-2,day-1,day,day+1].flatMap(officialDay);else{const src=custom??[];events=[day-1,day,day+1].flatMap(d=>src.map(e=>({...e,arr:e.arr+d*86400,dep:e.dep+d*86400})))}eventMemo={day,official,custom,events};return events}""")
replace("function active(t){let seen=new Set();return eventsAt(t).map(e=>state(e,t)).filter(Boolean).sort((a,b)=>a.e.arr-b.e.arr).filter(s=>{if(seen.has(s.e.track))return false;seen.add(s.e.track);return true})}", """// Protect the physical track, not merely the platform number: 3/5 and
// 4/6 share a longitudinal axis; approach tracks can also converge.
function conflict(a,b){if(a.e.track===b.e.track)return true;const ra=routes[a.e.track-1],rb=routes[b.e.track-1],la=trainLength(a.e)/2+3,lb=trainLength(b.e)/2+3,lo=Math.max(a.x-la,b.x-lb),hi=Math.min(a.x+la,b.x+lb);if(lo>hi)return false;const steps=Math.max(1,Math.ceil((hi-lo)/2));for(let i=0;i<=steps;i++){const x=lo+(hi-lo)*i/steps;if(Math.abs(trackZ(ra,x)-trackZ(rb,x))<3.6)return true}return false}
let candidateMemo=null;
function active(t){const all=eventsAt(t),bucket=Math.floor(t/5);if(!candidateMemo||candidateMemo.all!==all||candidateMemo.bucket!==bucket){const lo=bucket*5,hi=lo+5;candidateMemo={all,bucket,events:all.filter(e=>{if(!e.track)return false;const d=dynamics(e);return e.arr-(e.departureOnly?0:d.t1)<=hi&&e.dep+(e.arrivalOnly?0:d.t2)>=lo})}}const states=candidateMemo.events.map(e=>state(e,t)).filter(Boolean).sort((a,b)=>a.e.arr-b.e.arr||a.e.track-b.e.track||String(a.e.uid||a.e.id).localeCompare(String(b.e.uid||b.e.id)));const accepted=[];for(const st of states){if(!accepted.some(a=>conflict(a,st)))accepted.push(st)}return accepted}""")
# Re-use depth-masked sprites for cars that have not moved on screen.
replace("function drawCar(c){const [px,py,dep]=project(c.x,0,c.z),x=Math.round(px-cx),y=Math.round(py-cy);", """const carCache=new Map();
function carPosition(c){const [px,py,dep]=project(c.x,0,c.z);return [Math.round(px-cx),Math.round(py-cy),dep]}
function carSignature(c){const [x,y,dep]=carPosition(c);return c.key+':'+x+':'+y+':'+Math.round(dep*20)}
function drawCar(c){const [x,y,dep]=carPosition(c);""")
replace("const sp=sprites[c.key];if(!sp)return;const a=image.data", "const sp=sprites[c.key];if(!sp)return;const key=(night?'n':'d')+carSignature(c);const cached=carCache.get(key);if(cached){ctx.drawImage(cached,x,y);return}const a=image.data")
replace("sg.putImageData(image,0,0);ctx.drawImage(scratch,x,y)}", """const tile=document.createElement('canvas');tile.width=SW;tile.height=SH;tile.getContext('2d').putImageData(image,0,0);carCache.set(key,tile);if(carCache.size>160)carCache.delete(carCache.keys().next().value);ctx.drawImage(tile,x,y)}""")
replace("function render(t,a){ctx.drawImage(images[night?'night':'day'],0,0);let cars=a.flatMap(carsOf).sort((a,b)=>a.depth-b.depth);for(let c of cars)drawCar(c);rendered++;}", """let previousCars=[],previousSignature='';
function render(t,a){if(shownNight!==night){backdrop.src=images[night?'night':'day'].src;shownNight=night;previousSignature=''}const cars=a.flatMap(carsOf).sort((a,b)=>a.depth-b.depth);const sig=(night?'n':'d')+cars.map(carSignature).join('|');if(sig===previousSignature)return;for(const car of previousCars){const [x,y]=carPosition(car);ctx.clearRect(x,y,SW,SH)}for(const car of cars)drawCar(car);previousCars=cars;previousSignature=sig;rendered++}""")
replace("function loop(now){if(!ready)return;frame++;const t=timeNow();if(now-lastTime>32||lastTime<0){lastTime=now;let a=active(t);render(t,a);if(Math.floor(t)!==lastBoard){lastBoard=Math.floor(t);updateBoard(t,a);}}requestAnimationFrame(loop)}", """function loop(now){if(!ready)return;frame++;if(!document.hidden&&(now-lastTime>=1000/30||lastTime<0)){lastTime=now;const t=timeNow(),a=active(t);render(t,a);if(Math.floor(t)!==lastBoard){lastBoard=Math.floor(t);updateBoard(t,a)}}requestAnimationFrame(loop)}""")
replace("version:'0.3.1'","version:'0.4.0'")
replace("renderer:'fixed-camera 3D-model sprites with depth compositing'","renderer:'static backdrop, cached depth-masked sprites, dirty-region rendering'")

# Phase 4.1: hardware compositing with fractional-pixel motion and antialiased
# depth-tested sprite edges. Keep the 2D renderer for unsupported hardware.
replace("filter:saturate(.90) contrast(1.09) brightness(.98)", "filter:none")
replace(".scene .backdrop{z-index:0;filter:none}", ".scene .backdrop{z-index:0;filter:saturate(.96) contrast(.96) brightness(1.025);image-rendering:auto}")
replace(".scene canvas{z-index:1;filter:none}", ".scene canvas{z-index:1;filter:none;image-rendering:auto}")
replace("Phase 3 · Sollfahrplan", "Phase 4 · Sollfahrplan")
replace("version:'0.4.0'", "version:'0.4.1'")
replace("renderer:'static backdrop, cached depth-masked sprites, dirty-region rendering'", "get renderer(){return gpu?'WebGL GPU · depth-tested sprites':'Canvas 2D fallback'}")
# Replace load() without touching the embedded image data.
start=s.index('async function load(){')
end=s.index('// All timetable times',start)
old_load=s[start:end]
prepare=old_load[old_load.index('const sd=pixels(images.depth);'):old_load.index("ready=true;")]
s=s[:start]+"""let gpu=null,fallbackPrepared=false;
function prepareFallback(){if(fallbackPrepared)return;"""+prepare+"""fallbackPrepared=true}
async function load(){
 await Promise.all(Object.keys(ASSETS).map(async n=>{images[n]=await getImage(n)}));
 backdrop.src=images.day.src;shownNight=false;
 try{gpu=createGpuRenderer()}catch(e){console.warn('WebGL renderer unavailable',e);gpu=null}
 if(!gpu)prepareFallback();
 ready=true;$('#loading').hidden=true;requestAnimationFrame(loop);
}
"""+s[end:]
gpu_source=r"""
function createGpuRenderer(){
 const surface=document.createElement('canvas');surface.width=W;surface.height=H;
 surface.setAttribute('aria-hidden','true');
 const gl=surface.getContext('webgl',{alpha:true,premultipliedAlpha:true,antialias:false,depth:false,stencil:false,preserveDrawingBuffer:false,powerPreference:'high-performance',failIfMajorPerformanceCaveat:true});
 if(!gl)return null;
 const vs='attribute vec2 aPos;attribute vec2 aAtlas;attribute float aDepth;uniform vec2 uSceneSize;varying vec2 vScene;varying vec2 vAtlas;varying float vDepth;void main(){vScene=aPos;vAtlas=aAtlas;vDepth=aDepth;gl_Position=vec4(aPos.x/uSceneSize.x*2.0-1.0,1.0-aPos.y/uSceneSize.y*2.0,0.0,1.0);}';
 const fs='precision highp float;uniform sampler2D uColor;uniform sampler2D uSpriteDepth;uniform sampler2D uSceneDepth;uniform vec2 uSceneSize;uniform vec2 uAtlasSize;uniform float uNight;varying vec2 vScene;varying vec2 vAtlas;varying float vDepth;float sceneDepth(vec2 p){vec4 d=texture2D(uSceneDepth,(floor(p)+0.5)/uSceneSize);return (d.r*255.0*256.0+d.g*255.0)/64.0-400.0;}vec4 sampleCar(vec2 p,float d){vec2 uv=(p+0.5)/uAtlasSize;vec4 z=texture2D(uSpriteDepth,uv);float depth=(z.r*255.0*256.0+z.g*255.0)/512.0-32.0;float a=z.a*step(d-0.035,vDepth+depth);vec3 c=texture2D(uColor,uv).rgb;c=mix(c,clamp((c-0.5)*0.96+0.5125,0.0,1.0),1.0-uNight);return vec4(c*a,a);}void main(){vec2 p=vAtlas-0.5;vec2 b=floor(p);vec2 f=fract(p);float d=sceneDepth(vScene);vec4 a=sampleCar(b,d);vec4 b1=sampleCar(b+vec2(1.0,0.0),d);vec4 c=sampleCar(b+vec2(0.0,1.0),d);vec4 e=sampleCar(b+vec2(1.0,1.0),d);gl_FragColor=mix(mix(a,b1,f.x),mix(c,e,f.x),f.y);}';
 function shader(type,source){const sh=gl.createShader(type);gl.shaderSource(sh,source);gl.compileShader(sh);if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));return sh}
 const prog=gl.createProgram();gl.attachShader(prog,shader(gl.VERTEX_SHADER,vs));gl.attachShader(prog,shader(gl.FRAGMENT_SHADER,fs));gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));gl.useProgram(prog);
 function texture(im){const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);if(gl.getError()!==gl.NO_ERROR)throw Error('WebGL texture upload failed');return t}
 const day=texture(images.atlasDay),dark=texture(images.atlasNight),sd=texture(images.atlasDepth),bg=texture(images.depth);
 const uniform=n=>gl.getUniformLocation(prog,n);
 gl.uniform2f(uniform('uSceneSize'),W,H);gl.uniform2f(uniform('uAtlasSize'),images.atlasDepth.width,images.atlasDepth.height);
 const nightUniform=uniform('uNight');
 function bind(unit,t,n){gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,t);gl.uniform1i(uniform(n),unit)}
 bind(0,day,'uColor');bind(1,sd,'uSpriteDepth');bind(2,bg,'uSceneDepth');
 const buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buffer);const data=new Float32Array(8*7*6*5);gl.bufferData(gl.ARRAY_BUFFER,data.byteLength,gl.DYNAMIC_DRAW);
 for(const [name,size,offset] of [['aPos',2,0],['aAtlas',2,8],['aDepth',1,16]]){const loc=gl.getAttribLocation(prog,name);gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,size,gl.FLOAT,false,20,offset)}
 gl.viewport(0,0,W,H);gl.clearColor(0,0,0,0);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
 surface.addEventListener('webglcontextlost',event=>{event.preventDefault();gpu=null;surface.remove();canvas.style.display='';prepareFallback();previousCars=[];previousSignature='';lastTime=-1});
 canvas.style.display='none';view.insertBefore(surface,canvas);
 let darkShown=false;
 return {draw(cars,isNight){
  if(darkShown!==isNight){gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,isNight?dark:day);darkShown=isNight}
  gl.uniform1f(nightUniform,isNight?1:0);
  let i=0;
  function vertex(x,y,u,v,d){data[i++]=x;data[i++]=y;data[i++]=u;data[i++]=v;data[i++]=d}
  for(const car of cars){const m=meta[car.key];if(!m)continue;const [px,py,d]=project(car.x,0,car.z),x=px-cx,y=py-cy,u=m[0],v=m[1];if(x+SW<0||x>=W||y+SH<0||y>=H)continue;
   vertex(x,y,u,v,d);vertex(x+SW,y,u+SW,v,d);vertex(x,y+SH,u,v+SH,d);
   vertex(x,y+SH,u,v+SH,d);vertex(x+SW,y,u+SW,v,d);vertex(x+SW,y+SH,u+SW,v+SH,d);
  }
  gl.clear(gl.COLOR_BUFFER_BIT);if(i){gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferSubData(gl.ARRAY_BUFFER,0,data.subarray(0,i));gl.drawArrays(gl.TRIANGLES,0,i/5)}
 }};
}
"""
replace("let previousCars=[],previousSignature='';",gpu_source+"\nlet previousCars=[],previousSignature='';")
replace("const sig=(night?'n':'d')+cars.map(carSignature).join('|');if(sig===previousSignature)return;", """const sig=(night?'n':'d')+cars.map(c=>gpu?c.key+':'+c.x.toFixed(3)+':'+c.z.toFixed(3):carSignature(c)).join('|');if(sig===previousSignature)return;if(gpu){gpu.draw(cars,night);previousSignature=sig;rendered++;return}""")
replace("now-lastTime>=1000/30", "now-lastTime>=(gpu?0:1000/30)")
# Avoid rebuilding the two full departure/arrival boards every second.
replace("function updateBoard(t,a){let es=eventsAt(t);makeBoard('#departures',es,'dep',t);makeBoard('#arrivals',es,'arr',t);", """let boardMemo=null;
function updateBoard(t,a){let es=eventsAt(t),bucket=Math.floor(t/10);if(!boardMemo||boardMemo.es!==es||boardMemo.bucket!==bucket){makeBoard('#departures',es,'dep',t);makeBoard('#arrivals',es,'arr',t);boardMemo={es,bucket}}""")
# Re-use the existing scratch canvas for moving cars in the fallback renderer.
replace("const tile=document.createElement('canvas');tile.width=SW;tile.height=SH;tile.getContext('2d').putImageData(image,0,0);carCache.set(key,tile);if(carCache.size>160)carCache.delete(carCache.keys().next().value);ctx.drawImage(tile,x,y)", "if(c.moving){sg.putImageData(image,0,0);ctx.drawImage(scratch,x,y)}else{const tile=document.createElement('canvas');tile.width=SW;tile.height=SH;tile.getContext('2d').putImageData(image,0,0);carCache.set(key,tile);if(carCache.size>160)carCache.delete(carCache.keys().next().value);ctx.drawImage(tile,x,y)}")
replace("cars.push({x,z,key:e.kind", "cars.push({x,z,moving:s.v>0,key:e.kind")


# Phase 4.2 — offline, edge-aware cleanup of the baked station images.
# Do not modify the projection, depth maps or sprite atlases.
import base64
import json
import sys
import subprocess
try:
    import cv2
    import numpy as np
except ImportError:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check',
                    'numpy==2.2.6', 'opencv-python-headless==4.12.0.88'], check=True)
    import cv2
    import numpy as np

def clean_station(raw, is_night):
    bgr=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
    assert bgr is not None and bgr.shape[:2]==(1456,2400), 'Unexpected scene dimensions'
    lab=cv2.cvtColor(bgr,cv2.COLOR_BGR2LAB)
    lum=lab[:,:,0].copy()
    # Detect coherent structure at a larger scale than the one-pixel texture noise.
    guide=cv2.GaussianBlur(lum.astype(np.float32),(0,0),1.25)
    gx=cv2.Sobel(guide,cv2.CV_32F,1,0,ksize=3)/8
    gy=cv2.Sobel(guide,cv2.CV_32F,0,1,ksize=3)/8
    edge=cv2.magnitude(gx,gy)
    protect=np.clip((edge-2.0)/13.0,0,1)
    flat=1-protect
    # Median filtering removes the colored pinholes and raster speckles.
    # Bilateral smoothing follows surfaces without blurring architectural edges.
    med=cv2.medianBlur(lum,3)
    den=cv2.bilateralFilter(med,7,13 if is_night else 17,3.0)
    weight=(.35+.55*flat)
    light=lum.astype(np.float32)*(1-weight)+den.astype(np.float32)*weight
    # Subtle edge-only definition, never sharpen the remaining texture noise.
    broad=cv2.GaussianBlur(light,(0,0),.9)
    light=np.clip(light+.20*protect*(light-broad),0,255)
    lab[:,:,0]=np.rint(light).astype(np.uint8)
    for channel in (1,2):
        c=lab[:,:,channel]
        med=cv2.medianBlur(c,5)
        den=cv2.bilateralFilter(med,7,15,3.0)
        weight=.45+.48*flat
        lab[:,:,channel]=np.rint(c*(1-weight)+den*weight).clip(0,255).astype(np.uint8)
    result=cv2.cvtColor(lab,cv2.COLOR_LAB2BGR)
    # Lossless WebP avoids introducing another generation of JPEG artifacts.
    ok,encoded=cv2.imencode('.webp',result,[cv2.IMWRITE_WEBP_QUALITY,101])
    assert ok
    before=np.abs(lum.astype(np.float32)-cv2.medianBlur(lum,3).astype(np.float32))
    after=np.abs(light-cv2.medianBlur(np.rint(light).astype(np.uint8),3).astype(np.float32))
    area=protect<.10
    print(f'Scene {"night" if is_night else "day"}: {bgr.shape[1]}x{bgr.shape[0]}, flat-area pixel residual {before[area].mean():.3f} -> {after[area].mean():.3f}; {len(encoded)} bytes')
    return encoded.tobytes()

assets_match=re.search(r'const ASSETS=(\{[^\n]*\});',s)
assert assets_match,'Missing scene assets'
assets=json.loads(assets_match.group(1))
Path('site').mkdir(exist_ok=True)
for name in ('day','night'):
    raw=base64.b64decode(assets[name].split(',',1)[1])
    path=Path('site')/f'uppsala-{name}-v42.webp'
    path.write_bytes(clean_station(raw,name=='night'))
    assets[name]='./'+path.name
# Keep large static images separately cacheable. Other assets remain untouched.
s=s[:assets_match.start(1)]+json.dumps(assets,separators=(',',':'))+s[assets_match.end(1):]
replace("filter:saturate(.96) contrast(.96) brightness(1.025);image-rendering:auto","filter:none;image-rendering:auto")
# The GPU sprite colors now match the unfiltered scene.
replace("c=mix(c,clamp((c-0.5)*0.96+0.5125,0.0,1.0),1.0-uNight);","")
replace("version:'0.4.1'","version:'0.4.2'")

# Ensure script parses before it can be published.
import subprocess
js=re.search(r'<script>(.*)</script>',s,re.S).group(1)
check=Path('site-js-check.js')
check.write_text(js,encoding='utf-8')
try:
    subprocess.run(['node','--check',str(check)],check=True)
finally:
    check.unlink(missing_ok=True)

Path('site').mkdir(exist_ok=True)
Path('site/index.html').write_text(s,encoding='utf-8')
Path('site/.nojekyll').touch()
