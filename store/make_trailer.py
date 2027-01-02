# Records the gameplay trailer from the real game (1920x1080, 60 fps, 30 s) and writes store/video/scrapjaw-trailer.mp4
# Usage: py -3 store/make_trailer.py                 everything (about ten minutes)
#        py -3 store/make_trailer.py sheet [scene..] quick contact sheets of the scenes, to judge them before recording
#        py -3 store/make_trailer.py rec scene..     record only these scenes again, then cut
#        py -3 store/make_trailer.py cut             only cut again (captions, music, mix)
# Needs: Playwright, Pillow and an installed Chrome (it does the H.264 and AAC encoding, so no ffmpeg).
# How: every scene is its own page. Its clock is ours (requestAnimationFrame, timers, performance.now, CSS animations), one step per picture, and
# random numbers are seeded, so a scene is the same every time. The game's own sounds play into an offline audio context on that same clock.
import asyncio,base64,json,pathlib,shutil,struct,sys
from playwright.async_api import async_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
TMP=ROOT/'shots'/'trailer';OUT=ROOT/'store'/'video'
THREE=(ROOT/'node_modules/three/build/three.min.js').read_text(encoding='utf8')
ARGS=['--use-angle=d3d11','--ignore-gpu-blocklist','--enable-gpu']
FPS=60
# the cuts sit on the bars of music/boss-1.mp3 (140 bpm): bar k starts at 1.06+k*1.7143 s
BAR=60/140*4
def bar(k): return 1.06+k*BAR
CUT=[('eat',0,bar(1)),('grow',bar(1),bar(3)),('build',bar(3),bar(5)),('looks',bar(5),bar(6)),('arrive',bar(6),bar(8)),('snow',bar(8),bar(9)),
     ('train',bar(9),bar(10)),('desert',bar(10),bar(11)),('map',bar(11),bar(12)),('night',bar(12),bar(13)),('ram',bar(13),bar(15)),('end',bar(15),30.4)]
CAPS=[(.25,bar(1)-.1,'Eat everything'),(bar(1)+.1,bar(3)-.1,'Grow huge'),(bar(3)+.1,bar(5)-.1,'Build a rolling fortress'),(bar(5)+.08,bar(6)-.08,'Make it yours'),
      (bar(7)-.2,bar(8)-.1,'Face historic bosses'),(bar(11)+.08,bar(12)-.08,'Conquer 15 battlefields'),(bar(12)+.08,bar(13)-.08,'Survive the night'),(bar(14)+.1,bar(15)-.1,'Crush them all')]

INIT="""{let s=SEED;Math.random=()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};window.__seed=n=>{s=n;};
 const real=window.setTimeout.bind(window);let now=0,id=1,T=[],R=[];window.__clock=()=>now;performance.now=()=>now;const d0=1.8e12;Date.now=()=>d0+now;
 window.requestAnimationFrame=f=>{R.push(f);return id++;};window.cancelAnimationFrame=()=>{};
 window.setTimeout=(f,ms,...a)=>{T.push({id:id,t:now+(ms||0),f,a});return id++;};window.setInterval=(f,ms,...a)=>{T.push({id:id,t:now+(ms||0),f,a,ev:Math.max(1,ms||0)});return id++;};
 window.clearTimeout=window.clearInterval=i=>{T=T.filter(q=>q.id!==i);};
 window.__tick=ms=>{now+=ms;for(const q of T.filter(q=>q.t<=now)){if(!T.includes(q))continue;if(q.ev)q.t+=q.ev;else T=T.filter(z=>z!==q);q.f(...q.a);}const L=R;R=[];for(const f of L)f(now);
  for(const a of document.getAnimations()){if(!a.__m){a.__m=1;a.pause();continue;}const e=a.effect.getComputedTiming().endTime;if(a.currentTime+ms>=e)a.finish();else a.currentTime+=ms;}};
 window.__SJ_TEST=a=>window.__api=a;
 localStorage.setItem('scrapjaw-v1',JSON.stringify({silver:64200,runs:30,wins:9,maps:MAPS_,cleared:{dust:true,iron:true,ash:true,ridge:true,frost:true,dune:true},caps:['sarge'],settings:{sound:true,music:false,haptic:false,autoAb:false,lang:'en'}}));}"""
MAPS_=json.dumps(['dust','ridge','farms','iron','works','slag','ash','cinder','crown','frost','pines','white','dune','canyon','oasis'])

# the tools every scene uses
LIB=r"""()=>{const a=__api,css=document.createElement('style');css.textContent='#hint,#coach,#toast,#banner{display:none!important}#hud *{visibility:hidden!important}.showboss #bossbar,.showboss #bossbar *{visibility:visible!important}';document.head.appendChild(css);
 const S=window.__S={a,i:0,
  // a clean run on a map: no cards, chests, carts, orders or weather get in the way
  run(map,o){o=o||{};a.SAVE.selMap=map;a.SAVE.selChassis=o.ch||'standard';a.SAVE.chassis=['standard','scout','bulwark'];a.SAVE.decor=Object.assign({},a.SAVE.decor,o.dec||{});a.SAVE.selCrew=o.crew||'';a.startRun();a.endCine();const G=a.G,P=G.p;
   P.rank=o.rank||0;P.tier=o.tier||0;P.tline=o.line||'';P.bulk=o.bulk||0;P.wdm=o.wdm||1;for(const k in P.modules)P.modules[k]=null;for(const id of o.mods||[]){const m=a.mkMod(id);P.modules[a.MODS[id].slot]=m;m.lvl=o.lvl||4;m.extra=(m.extra||1)+(o.extra||0);}
   G.orderQ=[];G.wxAt=G.barT=1e9;G.ev={st:1};this.calm();P.hp=P.maxHp=5000;P.spdMult=o.spd||1;this.zoom=o.zoom||1;return G;},
  calm(){const G=a.G;G.pickT=1e9;G.chestT=G.helperT=G.crateT=G.qT=1e9;if(!this.wave)G.spawnT=1e9;G.p.hp=G.p.maxHp;G.p.iframes=1;if(!G.cine)G.zoom=this.zoom||1;if(G.pendingBoss)G.pendingBoss=1e9;G.lvQ.length=0;if(!G.boss&&!this.time)G.stageT=5;G.wxAt=1e9;},
  put(t,x,y,r,o){const P=a.G.p,e=a.addEnt(t,P.x+x,P.y+y);e.x=P.x+x;e.y=P.y+y;if(r!==undefined){e.a=r;e.ta=r;}return Object.assign(e,o||{});},
  // drive the game without drawing, before the camera starts
  skip(n,f){const snd=a.SAVE.settings.sound;a.SAVE.settings.sound=false;for(let i=0;i<n;i++){if(a.mode!=='play'){a.endCine();a.setMode('play');}this.calm();if(f)f(i);a.update(1/60);}a.endCine();a.SAVE.settings.sound=snd;},
  steer(ang,m){a.joy.dx=Math.cos(ang)*(m===undefined?1:m);a.joy.dy=Math.sin(ang)*(m===undefined?1:m);},
  to(x,y){const P=a.G.p;this.steer(Math.atan2(y-P.y,x-P.x));},
  // head for the best thing to eat ahead
  hunt(){const G=a.G,P=G.p;let b=null,q=1e9;for(const e of G.ents){if(e.dead||!(e.d.edible>=0&&P.rank>=e.d.edible))continue;const dx=e.x-P.x,dy=e.y-P.y,d=Math.hypot(dx,dy),s=d*(1+1.3*Math.abs(a.angDiff(P.a,Math.atan2(dy,dx))))/(1+(e.d.xp||1)*.05);if(s<q){q=s;b=e;}}if(b)this.to(b.x,b.y);},
  // circle something at distance R
  orbit(e,R,dir){const P=a.G.p,A=Math.atan2(P.y-e.y,P.x-e.x)+dir*.55;this.to(e.x+Math.cos(A)*R,e.y+Math.sin(A)*R);},
  boss(type,x,y,o){const G=a.G,b=this.put(type,x,y,Math.atan2(-y,-x),o);G.boss=b;G.bossSpawned=true;G.bossT=3;b.tu=b.a;return b;},
  cam(){const G=a.G,P=G.p;G.cam.x=P.x+Math.cos(P.a)*P.v*.35;G.cam.y=P.y+Math.sin(P.a)*P.v*.35;}};}"""
SC={}
exec((pathlib.Path(__file__).with_name('trailer_scenes.py')).read_text(encoding='utf8'),{'SC':SC})

async def page(b,name):
    sc=SC[name];pg=await b.new_page(viewport={'width':960,'height':540},device_scale_factor=2,is_mobile=True,has_touch=True);pg.errs=[];pg.on('pageerror',lambda e:pg.errs.append(str(e)))
    await pg.add_init_script(INIT.replace('SEED',str(sc.get('seed',7))).replace('MAPS_',MAPS_))
    async def three(r): await r.fulfill(body=THREE,content_type='application/javascript')
    await pg.route('**/three.min.js',three);await pg.goto((ROOT/'index.html').as_uri());await pg.evaluate('document.fonts.ready.then(()=>1)');await pg.evaluate(LIB);return pg,sc
AUDIO="""len=>{const A=__api.audio;for(const k in A.LAB)A.labMake(k);const ac=new OfflineAudioContext(2,Math.ceil(len*48000),48000);window.__t0=__clock();
 Object.defineProperty(ac,'currentTime',{get:()=>.07+(__clock()-__t0)/1000});Object.defineProperty(ac,'state',{get:()=>'running'});A.audioBuild(ac);window.__ac=ac;}"""
WAV="""async()=>{const b=await __ac.startRendering(),n=b.length,o=new Int16Array(n*2),l=b.getChannelData(0),r=b.getChannelData(1);for(let i=0;i<n;i++){o[i*2]=Math.max(-1,Math.min(1,l[i]))*32767;o[i*2+1]=Math.max(-1,Math.min(1,r[i]))*32767;}
 const u=new Uint8Array(o.buffer);let s='';for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(s);}"""
STEP="()=>{const S=__S;S.calm();S.drive&&S.drive(S.i);S.i++;__tick(1000/60);}"
def frames(name):
    _,a,z=next(c for c in CUT if c[0]==name);return round(z*FPS)-round(a*FPS)
async def record(b,name,every=1):
    pg,sc=await page(b,name);n=frames(name);D=TMP/name;shutil.rmtree(D,ignore_errors=True);D.mkdir(parents=True)
    await pg.evaluate(sc['setup'])
    await pg.evaluate('w=>{__S.i=-w;}',sc.get('warm',45))
    for i in range(sc.get('warm',45)): await pg.evaluate(STEP) # units have grown in and the camera has settled
    await pg.evaluate('()=>{__S.i=0;__S.start&&__S.start();}')
    if every==1: await pg.evaluate(AUDIO,n/FPS+1.6)
    cdp=await pg.context.new_cdp_session(pg);tail=90 if every==1 else 0
    for i in range(n+tail): # the sound rings on for a moment after the last picture
        await pg.evaluate(STEP)
        if i<n and i%every==0:
            q=await cdp.send('Page.captureScreenshot',{'format':'jpeg','quality':96 if every==1 else 80});(D/f'{i:04d}.jpg').write_bytes(base64.b64decode(q['data']))
    if every==1: (TMP/f'{name}.pcm').write_bytes(base64.b64decode(await pg.evaluate(WAV)))
    k=await pg.evaluate('()=>__S.killed');print(name,n,'frames',f'boss dies at picture {k}, bar at {round(BAR*FPS)}' if k else '','errors:' if pg.errs else '',pg.errs[:2],flush=True);await pg.close()
async def sheet(b,names):
    from PIL import Image
    for name in names:
        await record(b,name,12);L=sorted((TMP/name).glob('*.jpg'));W=4;im=Image.new('RGB',(W*480,-(-len(L)//W)*270))
        for i,f in enumerate(L): im.paste(Image.open(f).resize((480,270)),(i%W*480,i//W*270))
        im.save(TMP/f'sheet_{name}.jpg',quality=88);shutil.rmtree(TMP/name)

async def main():
    what=sys.argv[1] if len(sys.argv)>1 else 'all';names=sys.argv[2:] or [c[0] for c in CUT];TMP.mkdir(parents=True,exist_ok=True)
    async with async_playwright() as p:
        b=await p.chromium.launch(channel='chrome',args=ARGS)
        if what=='sheet': await sheet(b,names)
        if what in('all','rec'):
            for n in names: await record(b,n)
        if what!='sheet':
            from trailer_cut import cut
            await cut(b,ROOT,TMP,OUT,CUT,CAPS,FPS)
        await b.close()
if __name__=='__main__': asyncio.run(main())
