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
    # Remove the evenly spaced cars baked into both main roads. Preserve lane
    # markings and road edges by restricting the inpainting to each car.
    mask=np.zeros(bgr.shape[:2],np.uint8)
    for base,first,count in [(18,250,13),(488,72,14)]:
        for i in range(count):
            x=first+i*140.65
            y=base+.343*x
            cv2.ellipse(mask,(round((x+1)*2400/2004),round((y+1)*1456/1216)),(16,9),19,0,360,255,-1)
    bgr=cv2.inpaint(bgr,mask,4,cv2.INPAINT_TELEA)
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
    weight=(.27+.54*flat)
    light=lum.astype(np.float32)*(1-weight)+den.astype(np.float32)*weight
    # Subtle edge-only definition, never sharpen the remaining texture noise.
    broad=cv2.GaussianBlur(light,(0,0),.9)
    light=np.clip(light+.35*protect*(light-broad),0,255)
    lab[:,:,0]=np.rint(light).astype(np.uint8)
    for channel in (1,2):
        c=lab[:,:,channel]
        med=cv2.medianBlur(c,5)
        den=cv2.bilateralFilter(med,7,15,3.0)
        weight=.40+.48*flat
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
    path=Path('site')/f'uppsala-{name}-v52.webp'
    path.write_bytes(clean_station(raw,name=='night'))
    assets[name]='./'+path.name
# Keep large static images separately cacheable. Other assets remain untouched.
s=s[:assets_match.start(1)]+json.dumps(assets,separators=(',',':'))+s[assets_match.end(1):]
replace("filter:saturate(.96) contrast(.96) brightness(1.025);image-rendering:auto","filter:none;image-rendering:auto")
# The GPU sprite colors now match the unfiltered scene.
replace("c=mix(c,clamp((c-0.5)*0.96+0.5125,0.0,1.0),1.0-uNight);","")
replace("version:'0.4.1'","version:'0.4.2'")


# Phase 5: slightly restore clean structural detail and remove baked road cars
# before denoising; the animated traffic uses those same lanes.
replace("version:'0.4.2'","version:'0.5.3'")
replace("phase:3,version:","phase:5,version:")
replace("Phase 4 · Sollfahrplan","Phase 5 · Sollfahrplan")
replace("</style></head>", """
.scene .ambient{z-index:1;pointer-events:none}
.scene canvas:not(.ambient):not(.doors){z-index:2}
.scene .doors{z-index:3;pointer-events:none}
.scene .backdrop,.scene canvas{inset:-12%;width:124%;height:124%;max-width:none;max-height:none;object-fit:cover;object-position:50% 50%}
.scene .tag,.scene .orientation{z-index:4}
#loading{z-index:5}
#ambientToggle[aria-pressed=false]{opacity:.60}
</style></head>""")
replace('<div class="controls"><select id="mode"', '<div class="controls"><button id="ambientToggle" aria-pressed="true" title="Straßenverkehr und Fußgänger ein- oder ausschalten">✦ Stadtleben</button><select id="mode"')
ambient_source=r"""

// Phase 5.1: every actor shares the station's orthographic world projection.
const ambient=document.createElement('canvas'),doorLayer=document.createElement('canvas');
ambient.className='ambient';doorLayer.className='doors';
for(const c of [ambient,doorLayer]){c.width=W;c.height=H;c.setAttribute('aria-hidden','true');view.insertBefore(c,canvas)}
const ag=ambient.getContext('2d',{alpha:true}),dg=doorLayer.getContext('2d',{alpha:true});
let life=true,ambientLast=-1,ambientRects=[],doorRects=[],ambientEpoch=performance.now(),ambientCost=0,ambientDepth=null;
function depthAt(px,py){const x=Math.round(px),y=Math.round(py);if(x<0||x>=W||y<0||y>=H)return -Infinity;const i=y*W+x;if(staticDepth)return staticDepth[i];if(!ambientDepth)ambientDepth=pixels(images.depth);return (ambientDepth[i*4]*256+ambientDepth[i*4+1])/64-400}
function visiblePoint(x,y,z,margin=.6){const [px,py,d]=project(x,y,z);return px>=-35&&px<W+35&&py>=-35&&py<H+35&&depthAt(px,py)<=d+margin}
function groundVisible(x,z,len){return visiblePoint(x,0.12,z,1.0)&&visiblePoint(x-len*.38,.12,z,1.1)&&visiblePoint(x+len*.38,.12,z,1.1)}
function hash(s){let h=2166136261;for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),16777619);return h>>>0}
function rng(h){return ()=>{h=(Math.imul(h,1664525)+1013904223)>>>0;return h/4294967296}}
const rnd=rng(4721),AX=W/2004,AY=H/1216;
const bodyColors=['#8c979b','#526b78','#ddd9cc','#b26845','#334b57','#78806b','#bfc4c1','#6b5052'];
const coatColors=['#33494e','#6d7277','#ad744b','#3e4e67','#64765c','#a3a29b','#695b70','#c3a78a','#3e5555'];
function shade(hex,f){const n=parseInt(hex.slice(1),16);return 'rgb('+[n>>16,(n>>8)&255,n&255].map(v=>Math.max(0,Math.min(255,Math.round(v*f)))).join(',')+')'}
function poly(g,pts,color){g.fillStyle=color;g.beginPath();g.moveTo(pts[0][0],pts[0][1]);for(let i=1;i<pts.length;i++)g.lineTo(pts[i][0],pts[i][1]);g.closePath();g.fill()}
function roadZ(intercept){const p=project(0,0,0),q=project(1,0,0),r=project(0,0,1),m=(q[1]-p[1])/(q[0]-p[0]);return (intercept*AY-(p[1]-m*p[0]))/((r[1]-p[1])-m*(r[0]-p[0]))}
// Measured road centerlines in the original 2004x1216 image. Convert them
// into the same metric coordinate system as the railway.
const roadCenters=[-169,30,480,697].map(roadZ);
const traffic=[];
for(let road=0;road<roadCenters.length;road++)for(const dir of [-1,1]){
 const n=road===1||road===2?6:4,span=840,spacing=span/n,velocity=road===1||road===2?9:12;
 for(let i=0;i<n;i++){
  const k=rnd(),kind=(road===1||road===2)&&i===2&&dir===1?'bus':k>.88?'van':k<.10?'taxi':'car';
  traffic.push({road,z:roadCenters[road]+dir*2.15,dir,velocity:velocity+(dir>0?.5:0),span,offset:i*spacing+(rnd()-.5)*spacing*.25,kind,color:kind==='bus'?'#47755a':kind==='taxi'?'#d9b24c':bodyColors[Math.floor(rnd()*bodyColors.length)]});
 }
}
const vehicleCache=new Map();
function makeVehicle(v){
 const key=v.kind+':'+v.color+':'+v.dir+':'+night;if(vehicleCache.has(key))return vehicleCache.get(key);
 const c=document.createElement('canvas');c.width=100;c.height=64;const g=c.getContext('2d');
 const origin=project(0,0,0);
 const pt=(x,y,z)=>{const p=project(x*v.dir,y,z*v.dir);return [50+p[0]-origin[0],32+p[1]-origin[1]]};
 const bus=v.kind==='bus',van=v.kind==='van',L=bus?10.3:van?5.4:4.4,B=bus?2.45:van?2.05:1.82,h=bus?3.15:van?2.25:1.48;
 const f=L/2,b=-f,l=-B/2,r=B/2,lower=.35,shoulder=bus?h-.26:van?h-.18:.91,top=h;
 const col=(f)=>shade(v.color,f*(night?.60:1));
 const face=(pts,fill)=>poly(g,pts.map(p=>pt(...p)),fill);
 face([[b-.15,0,l-.12],[f+.20,0,l-.12],[f+.55,0,r+.60],[b+.25,0,r+.60]],night?'#0005':'#25342d40');
 // Tyres, lower body, visible side and end, then sloped glazing and roof.
 for(const x of [b+L*.20,f-L*.20])for(const z of [l,r])face([[x-.35,.05,z],[x+.35,.05,z],[x+.35,.58,z],[x-.35,.58,z]],'#263033');
 face([[b,lower,l],[f,lower,l],[f,shoulder,l],[b,shoulder,l]],col(.72));
 face([[b,lower,r],[f,lower,r],[f,shoulder,r],[b,shoulder,r]],col(.82));
 const end=v.dir===1?f:b;
 face([[end,lower,l],[end,lower,r],[end,shoulder,r],[end,shoulder,l]],col(.70));
 face([[b,shoulder,l],[f,shoulder,l],[f,shoulder,r],[b,shoulder,r]],col(1.02));
 const back=bus?b+.28:b+L*.19,front=bus?f-.35:f-L*.27,lr=l+.10,rr=r-.10;
 face([[back,shoulder,l],[front,shoulder,l],[front-.12,top,lr],[back+.10,top,lr]],'#53676e');
 face([[back,shoulder,r],[front,shoulder,r],[front-.12,top,rr],[back+.10,top,rr]],night?'#53605e':'#41565c');
 face([[front,shoulder,l],[front,shoulder,r],[front-.12,top,rr],[front-.12,top,lr]],'#53666b');
 face([[back,shoulder,l],[back,shoulder,r],[back+.10,top,rr],[back+.10,top,lr]],'#4e6066');
 face([[back+.10,top,lr],[front-.12,top,lr],[front-.12,top,rr],[back+.10,top,rr]],col(1.14));
 if(bus){for(let i=0;i<5;i++){const x=b+1+i*1.55;face([[x,shoulder-.7,r+.01],[x+1.2,shoulder-.7,r+.01],[x+1.2,shoulder-.1,r+.01],[x,shoulder-.1,r+.01]],night?'#b9a66d':'#526d75')}}
 if(v.kind==='taxi')face([[-.35,top+.1,-.3],[.35,top+.1,-.3],[.35,top+.1,.3],[-.35,top+.1,.3]],'#ebdb9e');
 for(const z of [l+.18,r-.38]){face([[f+.015,.45,z],[f+.015,.45,z+.2],[f+.015,.67,z+.2],[f+.015,.67,z]],night?'#fff3c9':'#e9e9d8');face([[b-.015,.45,z],[b-.015,.45,z+.2],[b-.015,.65,z+.2],[b-.015,.65,z]],'#b85a4b')}
 // Store opaque pixels and their relative ground depths once per sprite.
 const raw=g.getImageData(0,0,c.width,c.height),entries=[];
 const p0=project(0,0,0),px=project(1,0,0),pz=project(0,0,1);
 const aa=px[0]-p0[0],bb=pz[0]-p0[0],cc=px[1]-p0[1],dd=pz[1]-p0[1],det=aa*dd-bb*cc;
 for(let j=0;j<c.height;j++)for(let i=0;i<c.width;i++){const k=(j*c.width+i)*4;if(!raw.data[k+3])continue;const u=i-c.width/2,vv=j-c.height/2,wx=(u*dd-bb*vv)/det,wz=(aa*vv-cc*u)/det;const dep=wx*basis[0][2]+wz*basis[2][2];entries.push({i,j,k,dep})}
 const out={c,len:L,raw,entries,height:h};vehicleCache.set(key,out);return out;
}
function tile(g,c,px,py,rects){const x=px-c.width/2,y=py-c.height/2;g.drawImage(c,x,y);rects.push([Math.floor(x)-2,Math.floor(y)-2,c.width+4,c.height+4])}
// Occlude only the pixels behind geometry. The car itself never despawns
// because a tree, lamp, road edge or building intersects a single test point.
const vehicleScratch=document.createElement('canvas');vehicleScratch.width=100;vehicleScratch.height=64;
const vg=vehicleScratch.getContext('2d'),vehiclePixels=vg.createImageData(100,64);
function drawVehicle(v,x){
 const sp=makeVehicle(v),p=project(x,0,v.z),left=Math.round(p[0]-50),top=Math.round(p[1]-32);
 if(left>=W||top>=H||left+100<=0||top+64<=0)return;
 const dst=vehiclePixels.data,src=sp.raw.data;
 dst.fill(0);let visible=0,masked=0;
 for(const e of sp.entries){
  const px=left+e.i,py=top+e.j;
  if(px<0||py<0||px>=W||py>=H){masked++;continue}
  const obstacle=depthAt(px,py);
  // Upper depth envelope of a vehicle, with a soft transition at occluders.
  const clearance=p[2]+e.dep+sp.height*1.38+1.25-obstacle;
  const f=Math.max(0,Math.min(1,(clearance+.4)/1.15));
  if(f<.995)masked++;
  if(f<=0)continue;const k=e.k;dst[k]=src[k];dst[k+1]=src[k+1];dst[k+2]=src[k+2];dst[k+3]=Math.round(src[k+3]*f);visible++;
 }
 if(!visible)return;
 if(masked===0){tile(ag,sp.c,p[0],p[1],ambientRects);return}
 vg.putImageData(vehiclePixels,0,0);ag.drawImage(vehicleScratch,left,top);ambientRects.push([left-2,top-2,104,68])
}
function drawBike(x,z,dir,sec){if(!groundVisible(x,z,1.7))return;const p=project(x,0,z);ag.save();ag.translate(p[0],p[1]);const end=project(x+dir,0,z);ag.rotate(Math.atan2(end[1]-p[1],end[0]-p[0]));ag.strokeStyle=night?'#777d80':'#3e4d4d';ag.lineWidth=.85;for(const q of [-3.6,3.6]){ag.beginPath();ag.ellipse(q,0,1.8,1.25,0,0,Math.PI*2);ag.stroke()}ag.beginPath();ag.moveTo(-3.6,0);ag.lineTo(0,-2);ag.lineTo(3.6,0);ag.lineTo(-3.6,0);ag.stroke();ag.fillStyle=night?'#59716a':'#68887a';ag.fillRect(-1.3,-4.1,2.6,3.2);ag.fillStyle='#b9a18b';ag.beginPath();ag.arc(1,-5,.9,0,Math.PI*2);ag.fill();ag.restore();ambientRects.push([Math.floor(p[0])-12,Math.floor(p[1])-12,25,25])}
// Platform corridors and stairheads correspond to the existing model.
// z is across-track distance, not a screen-space approximation.
const platforms={1:{z:-29,side:-1},2:{z:-10,side:1},3:{z:-10,side:-1},4:{z:5,side:1},5:{z:-10,side:-1},6:{z:5,side:1},7:{z:15.4,side:1},8:{z:26,side:1}};
function doorWindow(e){const dwell=e.dep-e.arr;if(dwell<9)return null;return {open:e.arr+Math.min(2,dwell*.12),close:e.dep-Math.min(4,dwell*.17)}}
function doorFraction(e,t){const w=doorWindow(e);if(!w||t<=w.open||t>=w.close)return 0;return Math.max(0,Math.min(1,(t-w.open)/1.1,(w.close-t)/1.1))}
function doorsFor(e){if(!e.track)return [];const m=models[e.kind],r=routes[e.track-1],p=platforms[e.track],stop=stationStop(e),out=[];
 for(let i=0;i<m.cars;i++){
  if(e.kind==='X2'&&(i===0||i===m.cars-1))continue;
  const x=stop+(i-(m.cars-1)/2)*(m.length+m.gap);
  const offsets=e.kind==='X2'?[-m.length*.37,m.length*.37]:[-m.length*.33,m.length*.33];
  for(const dx of offsets){const xx=x+dx;if(xx<-202||xx>202)continue;const zz=trackZ(r,xx);out.push({x:xx,z:zz+p.side*1.48,trackZ:zz,side:p.side,platform:p.z,kind:e.kind})}
 }return out}
function paintDoor(d,f){
 if(d.side<0)return; // far-side doors are physically hidden by the train body.
 if(!visiblePoint(d.x,1.75,d.z,.12))return;
 const w=(d.kind==='X60'?.84:d.kind==='ER1'?.79:.54)*f,lo=.72,hi=d.kind==='ER1'?2.78:2.70;
 const pts=[project(d.x-w,lo,d.z),project(d.x+w,lo,d.z),project(d.x+w,hi,d.z),project(d.x-w,hi,d.z)];
 poly(dg,pts,night?'#443e31':'#26363a');
 if(f>.48){poly(dg,[project(d.x-w,lo,d.z),project(d.x+w,lo,d.z),project(d.x+w,lo+.18,d.z),project(d.x-w,lo+.18,d.z)],night?'#d5bb78':'#c7c1af')}
 const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]),x=Math.floor(Math.min(...xs))-2,y=Math.floor(Math.min(...ys))-2;doorRects.push([x,y,Math.ceil(Math.max(...xs))-x+3,Math.ceil(Math.max(...ys))-y+3])
}
const personCache=new WeakMap();
function appearance(random){return {coat:coatColors[Math.floor(random()*coatColors.length)],skin:random()<.3?'#a57d60':'#d0b095',bag:random()<.35,step:random()*6.28}}
// Pedestrian sprites are cached by appearance and walking phase. Like vehicles,
// each opaque pixel is tested against the scene depth instead of toggling
// the whole figure based on a single point.
const PW=24,PH=26,PCX=12,PCY=19,personSprites=new Map();
const personScratch=document.createElement('canvas');personScratch.width=PW;personScratch.height=PH;
const pg=personScratch.getContext('2d'),personPixels=pg.createImageData(PW,PH);
function personSprite(p,walking,t){
 const phase=walking?Math.floor(mod(t*8+p.step,Math.PI*2)/(Math.PI*2)*8):8;
 const key=[p.coat,p.skin,p.bag,phase,night].join(':');
 if(personSprites.has(key))return personSprites.get(key);
 const c=document.createElement('canvas');c.width=PW;c.height=PH;
 const g=c.getContext('2d');g.translate(PCX,PCY);g.scale(1.13,1.13);
 const sway=phase===8?0:Math.sin(phase*Math.PI/4)*.65;
 g.fillStyle=night?'#0005':'#25382d38';g.beginPath();g.ellipse(1.4,1.2,2.1,.85,0,0,Math.PI*2);g.fill();
 g.strokeStyle=night?'#333a3f':'#303c43';g.lineWidth=1;g.beginPath();g.moveTo(-.65,-2.8);g.lineTo(-.9-sway,0);g.moveTo(.65,-2.8);g.lineTo(.9+sway,0);g.stroke();
 g.fillStyle=shade(p.coat,night?.68:1);g.beginPath();g.roundRect(-1.5,-6.2,3,4.1,.8);g.fill();
 g.fillStyle=shade(p.skin,night?.75:1);g.beginPath();g.arc(0,-7.2,1.05,0,Math.PI*2);g.fill();
 if(p.bag){g.fillStyle=night?'#4c4540':'#6d5847';g.fillRect(1.6,-2.8,1.5,2.3)}
 const raw=g.getImageData(0,0,PW,PH),entries=[];
 const o=project(0,0,0),px=project(1,0,0),pz=project(0,0,1),py=project(0,1,0);
 const aa=px[0]-o[0],bb=pz[0]-o[0],cc=px[1]-o[1],dd=pz[1]-o[1],dy=py[1]-o[1],det=aa*dd-bb*cc;
 for(let j=0;j<PH;j++)for(let i=0;i<PW;i++){
  const k=(j*PW+i)*4;if(!raw.data[k+3])continue;
  const h=Math.max(0,Math.min(1.86,(PCY-j)/9.3*1.86)),u=i-PCX,v=j-PCY-dy*h;
  const wx=(u*dd-bb*v)/det,wz=(aa*v-cc*u)/det;
  entries.push({i,j,k,dep:wx*basis[0][2]+h*basis[1][2]+wz*basis[2][2]});
 }
 const out={c,raw,entries};personSprites.set(key,out);
 if(personSprites.size>512)personSprites.delete(personSprites.keys().next().value);
 return out
}
function personWorld(pos,p,walking,t){
 if(pos.alpha<=0)return;
 const [px,py,dep]=project(pos.x,pos.y,pos.z),left=Math.round(px-PCX),top=Math.round(py-PCY);
 if(left>=W||top>=H||left+PW<=0||top+PH<=0)return;
 const sp=personSprite(p,walking,t),dst=personPixels.data,src=sp.raw.data;
 dst.fill(0);let visible=0,masked=0;
 for(const e of sp.entries){
  const x=left+e.i,y=top+e.j;
  if(x<0||y<0||x>=W||y>=H){masked++;continue}
  // Blend over a narrow depth band so shelter edges do not cause popping.
  const clearance=dep+e.dep+.38-depthAt(x,y);
  const f=Math.max(0,Math.min(1,(clearance+.35)/.8));
  if(f<.995)masked++;
  if(f<=0)continue;
  const k=e.k;dst[k]=src[k];dst[k+1]=src[k+1];dst[k+2]=src[k+2];dst[k+3]=Math.round(src[k+3]*f);visible++;
 }
 if(!visible)return;
 ag.globalAlpha=pos.alpha;
 if(masked===0)ag.drawImage(sp.c,px-PCX,py-PCY);
 else{pg.putImageData(personPixels,0,0);ag.drawImage(personScratch,left,top)}
 ag.globalAlpha=1;
 ambientRects.push([left-2,top-2,PW+4,PH+4]);
}
const P=(t,x,z,y=.65,alpha=1)=>({t,x,z,y,alpha});
function samplePath(path,t){if(t<path[0].t||t>=path[path.length-1].t)return null;for(let i=1;i<path.length;i++){const a=path[i-1],b=path[i];if(t>b.t)continue;const u=Math.max(0,Math.min(1,(t-a.t)/Math.max(.001,b.t-a.t))),mix=k=>a[k]+(b[k]-a[k])*u;return {x:mix('x'),z:mix('z'),y:mix('y'),alpha:mix('alpha'),walking:Math.abs(a.x-b.x)+Math.abs(a.z-b.z)+Math.abs(a.y-b.y)>.05}}return null}
function makePassengers(e){
 const w=doorWindow(e),doors=doorsFor(e);if(!w||!doors.length)return [];
 const random=rng(hash(String(e.uid||e.id)+':'+e.arr+':'+e.track)),p=platforms[e.track],out=[],hour=mod(e.arr,86400)/3600;
 const rush=(hour>=7&&hour<9)||(hour>=16&&hour<19),quiet=hour<5||hour>=23;
 const n=quiet?12:rush?52:34,span=w.close-w.open,parallel=Math.max(1,Math.floor(doors.length/2)),capacity=Math.max(1,Math.floor(span/2)*parallel),alightN=e.departureOnly?0:Math.min(n,capacity),boardN=e.arrivalOnly?0:Math.min(n+10,capacity);
 const stairsX=p.z>=14?-12:-7,stairZ=p.z;
 const shift=Math.floor(random()*doors.length);function chosen(i){return doors[(i+shift)%doors.length]}
 for(let i=0;i<alightN;i++){
  const d=chosen(i),start=w.open+1.1+Math.min(span*.26,Math.floor(i/parallel)*1.5),edge=start+Math.min(2.2,span*.16),lane=d.x+(random()-.5)*3.2,walk=Math.abs(lane-stairsX)/(1.15+random()*.35),end=edge+2+walk;
  if(edge>=w.close)continue;
  const path=[P(start,d.x,d.z,.75,0),P(edge,d.x,d.trackZ+d.side*2.45,.65,1),P(edge+2,lane,p.z),P(end,stairsX,stairZ),P(end+3,stairsX-3,stairZ,-.65,0)];
  out.push({look:appearance(random),path,kind:'out',doorEnd:edge})
 }
 for(let i=0;i<boardN;i++){
  const d=chosen(i),waitX=d.x+(random()-.5)*9,waitZ=p.z+(random()-.5)*2.1;
  const boardStart=w.open+Math.max(1.4,span*.42)+Math.min(span*.27,Math.floor(i/parallel)*1.15),finish=Math.min(w.close-.15,boardStart+Math.min(4,span*.22));if(finish-boardStart<.5)continue;
  const reach=Math.min(e.arr-(55+random()*220),boardStart-6),walk=Math.abs(waitX-stairsX)/(1.05+random()*.4),spawn=reach-walk-4;
  const path=[P(spawn,stairsX-3,stairZ,-.65,0),P(spawn+4,stairsX,stairZ),P(reach,waitX,waitZ),P(boardStart,waitX,waitZ),P(boardStart+(finish-boardStart)*.55,d.x,d.trackZ+d.side*2.45),P(finish,d.x,d.z,.75,0)];
  out.push({look:appearance(random),path,kind:'in',doorStart:boardStart})
 }
 return out;
}
// Decide once per scheduled stop, not every frame, whether it can be
// represented on its assigned track. This keeps passenger paths continuous.
function getPassengers(e){
 if(!personCache.has(e)){
  const w=doorWindow(e);let served=false;
  if(w){
   const t=(w.open+w.close)/2,all=eventsAt(t).map(ev=>state(ev,t)).filter(Boolean).sort((a,b)=>a.e.arr-b.e.arr||a.e.track-b.e.track||String(a.e.uid||a.e.id).localeCompare(String(b.e.uid||b.e.id)));
   const accepted=[];for(const st of all){if(!accepted.some(a=>conflict(a,st)))accepted.push(st)}
   served=accepted.some(st=>st.e===e);
  }
  personCache.set(e,served?makePassengers(e):[]);
 }
 return personCache.get(e)
}
const forecourt=[];
for(let i=0;i<42;i++){
 const rr=rng(8811+i*113),side=i%2?1:-1,z=side>0?34+rr()*3.5:-35-rr()*2.2;
 const outer=(i%4<2?-1:1)*(120+rr()*120),inner=-6+rr()*18,into=i%3!==0,from=into?outer:inner,to=into?inner:outer;
 const duration=Math.abs(to-from)/(1.1+rr()*.4),period=duration+35+rr()*65;
 forecourt.push({from,to,z,duration,period,offset:rr()*period,rank:rr(),look:appearance(rr)})
}
let nearMemo=null;
function nearbyEvents(t){const all=eventsAt(t),bucket=Math.floor(t/10);if(!nearMemo||nearMemo.all!==all||nearMemo.bucket!==bucket){const lo=bucket*10;nearMemo={all,bucket,events:all.filter(e=>e.track&&e.dep>=lo-500&&e.arr<=lo+900)}}return nearMemo.events}
function clearAmbient(){for(const r of ambientRects)ag.clearRect(...r);ambientRects=[];for(const r of doorRects)dg.clearRect(...r);doorRects=[]}
function drawAmbient(now,t,a){
 if(document.hidden)return;
 if(ambientLast>=0&&now-ambientLast<Math.max(gpu?32:48,ambientCost*5))return;
 ambientLast=now;const started=performance.now();clearAmbient();
 // Doors remain visible even if the optional street life is disabled.
 const stopped=new Set();
 for(const st of a){if(st.v>0||t<st.e.arr||t>=st.e.dep)continue;stopped.add(st.e);const f=doorFraction(st.e,t);if(f>0)for(const d of doorsFor(st.e))paintDoor(d,f)}
 if(life){
  const sec=(now-ambientEpoch)/1000,hour=mod(t,86400)/3600,quiet=hour<5||hour>=23,peak=(hour>=7&&hour<9)||(hour>=16&&hour<19);
  for(let i=0;i<traffic.length;i++){const v=traffic[i];if((quiet&&i%3!==0)||(!peak&&!quiet&&i%5===0))continue;const u=mod(v.offset+sec*v.velocity,v.span),x=v.dir>0?u-420:420-u;drawVehicle(v,x)}
  if(!quiet)for(let i=0;i<2;i++){const dir=i? -1:1,z=roadCenters[i?3:0]+dir*3, x=dir*(mod(sec*4.2+i*197,840)-420);drawBike(x,z,dir,sec)}
  const people=[];
  for(const e of nearbyEvents(t))for(const p of getPassengers(e)){
   const pos=samplePath(p.path,t);if(pos){const d=project(pos.x,pos.y,pos.z)[2];people.push({p,pos,d})}
  }
  // Additional one-way public forecourt traffic: arrivals walk toward the
  // station, departures away from it. They enter and leave at path endpoints.
  for(const p of forecourt){
   const u=mod(sec+p.offset,p.period),duration=p.duration;if(u>=duration)continue;
   if(quiet&&p.rank>.27)continue;
   const f=u/duration,xx=p.from+(p.to-p.from)*f,alpha=Math.min(1,u/2,(duration-u)/2);
   const pos={x:xx,z:p.z,y:.08,alpha,walking:true};people.push({p,pos,d:project(xx,.08,p.z)[2]})
  }
  people.sort((x,y)=>x.d-y.d);for(const q of people)personWorld(q.pos,q.p.look,q.pos.walking,t)
 }
 ambientCost=.87*ambientCost+.13*(performance.now()-started);
}
$('#ambientToggle').onclick=()=>{life=!life;$('#ambientToggle').setAttribute('aria-pressed',String(life));clearAmbient();ambientLast=-1};

"""
replace("let previousCars=[],previousSignature='';",ambient_source+"\nlet previousCars=[],previousSignature='';")
replace("render(t,a);if(Math.floor(t)!==lastBoard)", "render(t,a);drawAmbient(now,t,a);if(Math.floor(t)!==lastBoard)")


# Phase 5.4: inspect actual scheduled journeys without changing the simulation.
replace("version:'0.5.3'","version:'0.5.5'")
replace("arr:r.arr+d*86400,dep:r.dep+d*86400","arr:r.arr+d*86400,dep:r.dep+d*86400,serviceDay:d*86400")
replace("estimatedTurn:true}","estimatedTurn:true,nextJourney:b.journey,nextJourneyIndex:b.journeyIndex}")
# The optional local GTFS import supports the same complete stop sequence.
replace("records.push({service:t.service_id,uid:id+':'+c.seq", """const journey=seq.map(q=>{const stop=stops.get(q.stop),parent=stops.get(stop?.parent_station);let ar=null,de=null;try{ar=parseTime(q.arr||q.dep);de=parseTime(q.dep||q.arr);if(de<ar)de+=86400}catch{}const coord=k=>{const value=parent?.[k]||stop?.[k];return value&&Number.isFinite(+value)?+value:null};return {name:parent?.stop_name||stop?.stop_name||'–',arr:ar,dep:de,lat:coord('stop_lat'),lon:coord('stop_lon')}});records.push({journey,journeyIndex:i,service:t.service_id,uid:id+':'+c.seq""")
replace("</style></head>", """

#journeyPanel{position:fixed;z-index:100;right:294px;top:82px;width:520px;max-width:calc(100vw - 24px);max-height:calc(100dvh - 100px);display:flex;flex-direction:column;background:#172122f5;color:var(--ink);border:1px solid #ffffff26;border-radius:12px;box-shadow:0 12px 40px #0007;padding:15px;backdrop-filter:blur(10px)}
#journeyPanel[hidden]{display:none}
.journey-head{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}
.journey-kicker{font-size:10px;letter-spacing:.13em;text-transform:uppercase;color:var(--amber)}
#journeyTitle{font-size:16px;margin:5px 0;font-weight:600;overflow-wrap:anywhere}
#journeyClose{padding:3px 9px;font-size:19px;line-height:1.3}
#journeySummary{font-size:12px;color:#c9d2cd;line-height:1.4;margin:4px 0 8px}
#journeyStatus{font-size:11px;color:#a6cfad;margin:0 0 10px}
#journeyMap{height:min(440px,54dvh);min-height:145px;flex-shrink:1;width:100%;border-radius:8px;overflow:hidden;background:#dce4df;color:#1b2926;isolation:isolate}
#journeyMap .leaflet-control-attribution{font-size:9px}
#journeyMap .leaflet-tooltip{font-size:10px;padding:3px 5px}
.mapLegend{display:flex;gap:12px;flex-wrap:wrap;font-size:10px;margin-top:11px;color:#d0d9d4}
.mapLegend span{display:flex;align-items:center;gap:5px}
.mapLegend i{display:inline-block;width:19px;border-top:4px solid #249366;border-radius:2px}
.mapLegend .mapFuture{border-top:3px dashed #91a8bd}
.mapLegend .mapTrain{width:9px;height:9px;background:#d49b29;border:1px solid white;border-radius:50%}
.journey-foot{font-size:10px;color:#9daaa6;line-height:1.5;border-top:1px solid #ffffff18;padding-top:9px;margin-top:8px}
.active-row.journey-click{cursor:pointer;border-radius:4px}.active-row.journey-click:hover,.active-row.journey-click:focus-visible{background:#ffffff12;outline:1px solid #e2c18a}
@media(max-width:850px){#journeyPanel{right:12px;max-width:calc(100vw - 24px)}}
@media(max-width:600px){#journeyPanel{right:12px;top:auto;bottom:12px;max-height:78dvh}#journeyMap{height:48dvh}}
</style></head>""")
journey_source=r"""
let journeyVisible=[],journeySelection=null,journeyAtlas=null,journeyMap=null,journeyLayer=null,journeyTrain=null,journeyStops=[],journeySegments=[],journeyMarkers=[],journeyToken=0,leafletPromise=null,railCache=new Map(),routeQuality='';
const journeyPanel=document.createElement('section');
journeyPanel.id='journeyPanel';journeyPanel.hidden=true;journeyPanel.setAttribute('role','dialog');journeyPanel.setAttribute('aria-labelledby','journeyTitle');
journeyPanel.innerHTML='<div class="journey-head"><div><div class="journey-kicker">Zuglauf · Sollfahrplan</div><h2 id="journeyTitle"></h2></div><button id="journeyClose" aria-label="Karte schließen">×</button></div><div id="journeySummary"></div><div id="journeyStatus"></div><div id="journeyMap" aria-label="Geografische Karte des Zuglaufs"></div><div class="mapLegend"><span><i class="mapDone"></i>Zurückgelegt</span><span><i class="mapFuture"></i>Bevorstehend</span><span><i class="mapTrain"></i>Zug</span></div><div id="journeyQuality" class="journey-foot"></div>';
document.body.append(journeyPanel);
function closeJourney(){journeyPanel.hidden=true;journeySelection=null;journeyToken++;if(journeyMap)journeyMap.closePopup()}
$('#journeyClose').onclick=closeJourney;
document.addEventListener('keydown',ev=>{if(ev.key==='Escape'&&!journeyPanel.hidden)closeJourney()});
function loadLeaflet(){
 if(window.L)return Promise.resolve(window.L);
 if(leafletPromise)return leafletPromise;
 leafletPromise=new Promise((resolve,reject)=>{
  const css=document.createElement('link');css.rel='stylesheet';css.href='https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';css.crossOrigin='anonymous';document.head.append(css);
  const script=document.createElement('script');script.src='https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';script.crossOrigin='anonymous';script.onload=()=>window.L?resolve(window.L):reject(Error('Karte nicht verfügbar'));script.onerror=()=>reject(Error('Karte nicht verfügbar'));document.head.append(script);
 }).catch(e=>{leafletPromise=null;throw e});
 return leafletPromise
}
function fullJourney(e){
 const first=Array.isArray(e.journey)?e.journey.map(s=>({...s})):[];
 if(!e.nextJourney?.length)return first;
 const i=e.journeyIndex,j=e.nextJourneyIndex;
 if(!Number.isInteger(i)||!Number.isInteger(j)||!first[i]||!e.nextJourney[j])return first;
 const next=e.nextJourney.map(s=>({...s})),at=first[i],departure=next[j];
 return [...first.slice(0,i),{...at,dep:departure.dep,lat:at.lat??departure.lat,lon:at.lon??departure.lon},...next.slice(j+1)];
}
function journeyTime(n){return Number.isFinite(n)?format(n)+(n>=86400?' +'+Math.floor(n/86400):''):'–'}
function hasCoords(s){return Number.isFinite(s.lat)&&Number.isFinite(s.lon)&&Math.abs(s.lat)<=90&&Math.abs(s.lon)<=180}
const coords=s=>[s.lat,s.lon];
const distance=(a,b)=>{const k=Math.PI/180,dy=(b[0]-a[0])*k,dx=(b[1]-a[1])*k,h=Math.sin(dy/2)**2+Math.cos(a[0]*k)*Math.cos(b[0]*k)*Math.sin(dx/2)**2;return 12742000*Math.asin(Math.sqrt(Math.min(1,h)))};
function geometryInfo(points,exact){
 const cumulative=[0];for(let i=1;i<points.length;i++)cumulative.push(cumulative[i-1]+distance(points[i-1],points[i]));
 return {points,cumulative,length:cumulative.at(-1),exact,done:null,future:null}
}
function splitGeometry(g,f){
 const points=g.points;
 if(f<=0)return {done:[],future:points,pos:points[0]};
 if(f>=1)return {done:points,future:[],pos:points.at(-1)};
 const target=g.length*f;let i=1;while(i<g.cumulative.length-1&&g.cumulative[i]<target)i++;
 const q=(target-g.cumulative[i-1])/Math.max(1e-8,g.cumulative[i]-g.cumulative[i-1]),a=points[i-1],b=points[i],p=[a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q];
 return {done:[...points.slice(0,i),p],future:[p,...points.slice(i)],pos:p}
}
async function railGeometry(stops){
 // Request one railway-only route through all scheduled stops. Each leg
 // is kept separately so time interpolation also works on return journeys.
 const key=stops.map(s=>[s.lon.toFixed(5),s.lat.toFixed(5)].join(',')).join(';');
 if(railCache.has(key))return railCache.get(key);
 const promise=(async()=>{
  const url='https://signal.eu.org/osm/eu/route/v1/train/'+key+'?overview=false&steps=true&geometries=geojson&alternatives=false';
  const response=await fetch(url,{signal:AbortSignal.timeout(14000)});
  if(!response.ok)throw Error('Rail routing unavailable');
  const data=await response.json(),route=data.routes?.[0];
  if(data.code!=='Ok'||route?.legs?.length!==stops.length-1)throw Error('Incomplete rail route');
  return route.legs.map((leg,i)=>{
   const a=coords(stops[i]),b=coords(stops[i+1]),p=leg.steps.flatMap(step=>(step.geometry?.coordinates||[]).map(c=>[c[1],c[0]]));
   if(!p.length||p.some(c=>!c.every(Number.isFinite))||distance(a,p[0])>1500||distance(b,p.at(-1))>1500)throw Error('Rail geometry does not match stations');
   return geometryInfo([a,...p,b],true)
  })
 })();
 railCache.set(key,promise);
 if(railCache.size>24)railCache.delete(railCache.keys().next().value);
 try{return await promise}catch(e){railCache.delete(key);throw e}
}
function setupMap(L){
 if(journeyMap)return;
 journeyMap=L.map('journeyMap',{zoomControl:true,attributionControl:true,scrollWheelZoom:true}).setView([59.858,17.645],9);
 L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(journeyMap);
 journeyLayer=L.layerGroup().addTo(journeyMap);
}
function showJourney(e,t){
 journeySelection=e;journeyToken++;const token=journeyToken;journeyStops=fullJourney(e);journeySegments=[];journeyMarkers=[];journeyTrain=null;
 journeyPanel.hidden=false;$('#journeyTitle').textContent=e.id+(e.nextJourney&&e.depId&&e.depId!==e.id?' / '+e.depId:'');
 $('#journeySummary').textContent=journeyStops.length?journeyStops[0].name+' → '+journeyStops.at(-1).name+' · '+journeyStops.length+' Halte':[e.from,e.to].filter(n=>n&&n!=='–').join(' → ');
 $('#journeyStatus').textContent='Karte wird geladen …';$('#journeyQuality').textContent='Sollfahrplan · keine GPS-Position. '+(e.estimatedTurn?'Weiterfahrt in Uppsala ist eine angenommene Fahrzeugwende.':'');
 if(journeyLayer)journeyLayer.clearLayers();
 loadLeaflet().then(L=>{
  if(token!==journeyToken)return;setupMap(L);journeyMap.invalidateSize();
  if(journeyStops.length<2||!journeyStops.every(hasCoords)){
   $('#journeyStatus').textContent='Vollständige Stationskoordinaten fehlen in diesem Fahrplan.';
   return
  }
  journeySegments=journeyStops.slice(1).map((s,i)=>geometryInfo([coords(journeyStops[i]),coords(s)],false));
  routeQuality='Schienenverlauf wird geladen …';drawJourneyMap(true);refreshJourney(timeNow());
  railGeometry(journeyStops).then(segments=>{
   if(token!==journeyToken)return;journeySegments=segments;routeQuality='Schienenverlauf: OSM-Routing (angenommener Fahrweg).';drawJourneyMap(false);refreshJourney(timeNow())
  }).catch(()=>{
   if(token!==journeyToken)return;routeQuality='Schienenrouting nicht verfügbar: gestrichelte Luftlinien zwischen Stationen.';refreshJourney(timeNow())
  })
 }).catch(()=>{if(token===journeyToken)$('#journeyStatus').textContent='Karte konnte nicht geladen werden.'});
 $('#journeyClose').focus({preventScroll:true})
}
function drawJourneyMap(fit){
 const L=window.L;journeyLayer.clearLayers();journeyMarkers=[];
 for(const g of journeySegments){
  // Green line is wider; future dashes remain visible on overlapping return tracks.
  g.done=L.polyline([],{color:'#249366',weight:7,opacity:.94,dashArray:g.exact?null:'8 7',interactive:false}).addTo(journeyLayer);
  g.future=L.polyline([],{color:'#627b92',weight:4,opacity:.9,dashArray:'7 7',interactive:false}).addTo(journeyLayer);
 }
 for(const [i,s] of journeyStops.entries()){
  const m=L.circleMarker(coords(s),{radius:i===0||i===journeyStops.length-1?6:4,weight:2,fillOpacity:1}).addTo(journeyLayer);
  const label=line('span',s.name);m.bindTooltip(label,{permanent:i===0||i===journeyStops.length-1||/uppsala/i.test(s.name),direction:'auto',opacity:.93});
  const popup=document.createElement('div');popup.append(line('strong',s.name),line('div','Ankunft '+journeyTime(s.arr)+' · Abfahrt '+journeyTime(s.dep)));m.bindPopup(popup);journeyMarkers.push(m)
 }
 journeyTrain=L.circleMarker(coords(journeyStops[0]),{radius:8,color:'#fff',weight:3,fillColor:'#d49b29',fillOpacity:1}).addTo(journeyLayer);
 journeyTrain.bindTooltip('Zug · simulierte Position',{direction:'top'});
 if(fit)journeyMap.fitBounds(L.latLngBounds(journeyStops.map(coords)).pad(.12),{maxZoom:13,animate:false})
}
function refreshJourney(t){
 if(!journeySelection||journeyPanel.hidden||!journeySegments.length||!journeyTrain)return;
 const e=journeySelection,stops=journeyStops,local=t-e.serviceDay;
 if(!Number.isFinite(local))return;
 let position=coords(stops[0]),activeLeg=-1;
 for(let i=0;i<journeySegments.length;i++){
  const g=journeySegments[i],a=stops[i],b=stops[i+1];
  const dep=Number.isFinite(a.dep)?a.dep:a.arr,arr=Number.isFinite(b.arr)?b.arr:b.dep;
  const f=!Number.isFinite(dep)||!Number.isFinite(arr)?0:local<=dep?0:local>=arr?1:Math.max(0,Math.min(1,(local-dep)/Math.max(1,arr-dep)));
  // Avoid redrawing already completed or untouched geometry every second.
  if(g.lastFraction!==f){const split=splitGeometry(g,f);g.done.setLatLngs(split.done);g.future.setLatLngs(split.future);g.lastFraction=f;g.pos=split.pos}
  if(f>0){position=g.pos;if(f<1)activeLeg=i}
 }
 // Ensure future segments render above completed segments when the same track is reused.
 for(const g of journeySegments)g.future.bringToFront();
 const current=stops.findIndex(s=>Number.isFinite(s.arr)&&Number.isFinite(s.dep)&&local>=s.arr&&local<=s.dep);
 const next=stops.findIndex(s=>Number.isFinite(s.arr)&&s.arr>local);
 if(current>=0)position=coords(stops[current]);
 journeyTrain.setLatLng(position).bringToFront();
 for(const [i,m] of journeyMarkers.entries()){const done=Number.isFinite(stops[i].dep)&&local>stops[i].dep;const here=i===current;m.setStyle({color:here?'#b67e15':done?'#19744d':'#526a80',fillColor:here?'#e7b743':done?'#249366':'#f1f3f5'});m.bringToFront()}
 journeyTrain.bringToFront();
 $('#journeyStatus').textContent=current>=0?'Planmäßig in '+stops[current].name:next>=0?'Nächster Halt: '+stops[next].name:local>=(stops.at(-1).arr??Infinity)?'Ziel planmäßig erreicht':'Position laut Fahrplan';
 $('#journeyQuality').textContent=routeQuality+' · Position aus Sollfahrplan, kein GPS.'+(e.estimatedTurn?' Fahrzeugwende in Uppsala geschätzt.':'');
}
// Match the actual cover crop and test only opaque, non-occluded sprite pixels.
// Atlas pixels are loaded lazily, so no additional frame-loop cost.
function trainAtPointer(ev){
 if(!ready||!journeyVisible.length)return null;
 const rect=backdrop.getBoundingClientRect(),scaleToScreen=Math.max(rect.width/W,rect.height/H);
 if(!scaleToScreen)return null;
 const x=(ev.clientX-rect.left+(W*scaleToScreen-rect.width)/2)/scaleToScreen,y=(ev.clientY-rect.top+(H*scaleToScreen-rect.height)/2)/scaleToScreen;
 if(x<0||y<0||x>=W||y>=H)return null;
 const cars=journeyVisible.flatMap(st=>carsOf(st).map(car=>({car,e:st.e}))).sort((a,b)=>b.car.depth-a.car.depth);
 for(const {car,e} of cars){
  const [px,py,dep]=project(car.x,0,car.z),left=gpu?px-cx:Math.round(px-cx),top=gpu?py-cy:Math.round(py-cy),sx=Math.floor(x-left),sy=Math.floor(y-top),m=meta[car.key];
  if(!m||sx<0||sy<0||sx>=SW||sy>=SH)continue;
  if(!journeyAtlas)journeyAtlas=pixels(images.atlasDepth);
  const p=((m[1]+sy)*images.atlasDepth.width+m[0]+sx)*4;
  if(journeyAtlas[p+3]<25)continue;
  const depth=(journeyAtlas[p]*256+journeyAtlas[p+1])/512-32;
  if(dep+depth<depthAt(x,y)-.035)continue;
  return e
 }
 return null
}
view.addEventListener('click',ev=>{const e=trainAtPointer(ev);if(e)showJourney(e,timeNow())});
"""
replace("let previousCars=[],previousSignature='';",journey_source+"\nlet previousCars=[],previousSignature='';")
replace("render(t,a);drawAmbient(now,t,a);","journeyVisible=a;render(t,a);drawAmbient(now,t,a);")
replace("updateBoard(t,a)}}requestAnimationFrame(loop)","updateBoard(t,a);refreshJourney(t)}}requestAnimationFrame(loop)")
replace("row.className='active-row';row.append", """row.className='active-row journey-click';row.tabIndex=0;row.setAttribute('role','button');row.setAttribute('aria-label','Zuglauf '+s.e.id+' anzeigen');row.onclick=()=>showJourney(s.e,timeNow());row.onkeydown=ev=>{if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();showJourney(s.e,timeNow())}};row.append""")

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
