# Speed of a heavy fight: py -3 tests/speed.py [file.html] [map] . Real GPU, processor slowed 6x (about a phone). Same random numbers every run, so two versions can be compared.
import asyncio,pathlib,sys,json
from playwright.async_api import async_playwright
R=pathlib.Path(__file__).resolve().parent.parent;THREE=(R/'node_modules/three/build/three.min.js').read_text(encoding='utf8')
F=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else R/'index.html';MP=sys.argv[2] if len(sys.argv)>2 else 'white'
SEED="""{let s=12345;Math.random=()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};window.__seed=n=>{s=n;};}
const RAF=window.requestAnimationFrame.bind(window);window.__hold=false;window.requestAnimationFrame=f=>RAF(t=>{if(!window.__hold)f(t);});window.__raf=RAF;window.__SJ_TEST=a=>window.__api=a;"""
SETUP="""mp=>{window.__hold=true;__seed(777);const a=__api;a.SAVE.selMap=mp;a.startRun();a.endCine&&a.endCine();const G=a.G,P=G.p;G.stage=3;G.stageT=0;
 P.modules.front=P.modules.front||a.mkMod('cannon');for(const [s,m] of [['side','smg'],['back','missile'],['top','tesla'],['turret','tesla']])try{if(s in P.modules&&!P.modules[s]&&a.txt.MODS[m])P.modules[s]=a.mkMod(m);}catch(e){}
 window.__step=(boom,rend,dt)=>{if(a.mode!=='play'){a.mode==='level'?a.pick(0):a.setMode('play');a.endCine&&a.endCine();}
  a.joy.dx=Math.cos(G.t*.4);a.joy.dy=Math.sin(G.t*.55);P.hp=P.maxHp;const t0=performance.now();a.update(dt||1/60);
  if(boom&&Math.random()<boom)a.explode(P.x+(Math.random()-.5)*420,P.y+(Math.random()-.5)*300,60,0,false,false);const t1=performance.now();if(rend)a.render(1/60);return [t1-t0,performance.now()-t1];};
 for(let i=0;i<60*75;i++)__step(0,i%60===0);
 // a crowd around the tank
 const T=['skitroop','snowmobile','frostgun'];for(let i=0;i<46;i++){const k=i*2.4,r=130+i*5;a.addEnt(T[i%3],P.x+Math.cos(k)*r,P.y+Math.sin(k)*r);}
 return [Object.values(P.modules).map(m=>m&&m.id).join(),G.ents.length];}"""
RUN="""async()=>{const a=__api,g=a.R3.ren.getContext(),X=g.getExtension('EXT_disjoint_timer_query_webgl2'),u=[],r=[],gap=[],gpu=[],qs=[];let last=0,calls=0,tri=0;
 for(let i=0;i<300;i++){await new Promise(f=>__raf(f));const n=performance.now();if(last)gap.push(n-last);last=n;let q=null;if(X){q=g.createQuery();g.beginQuery(X.TIME_ELAPSED_EXT,q);}const t=__step(.25,true);if(q){g.endQuery(X.TIME_ELAPSED_EXT);qs.push(q);}
  u.push(t[0]);r.push(t[1]);calls+=a.R3.ren.info.render.calls;tri+=a.R3.ren.info.render.triangles;}
 await new Promise(f=>setTimeout(f,400));for(const q of qs)if(g.getQueryParameter(q,g.QUERY_RESULT_AVAILABLE))gpu.push(g.getQueryParameter(q,g.QUERY_RESULT)/1e6);
 const s=v=>{v.sort((x,y)=>x-y);const p=k=>+(v[Math.floor((v.length-1)*k)]||0).toFixed(2);return {mid:p(.5),p95:p(.95),max:p(1)};};
 const d=g.getExtension('WEBGL_debug_renderer_info');return {gpuName:d&&g.getParameter(d.UNMASKED_RENDERER_WEBGL),update:s(u),render:s(r),frame:s(gap),gpu:s(gpu),calls:Math.round(calls/300),tri:Math.round(tri/300),size:[a.R3.ren.domElement.width,a.R3.ren.domElement.height],ents:a.G.ents.length,parts:a.G.parts.length};}"""
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(channel='chromium',args=['--use-angle=d3d11','--ignore-gpu-blocklist','--enable-gpu'])
        pg=await b.new_page(viewport={'width':870,'height':400},device_scale_factor=3,is_mobile=True,has_touch=True);errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(SEED);await pg.route('**/three.min.js',lambda r:r.fulfill(body=THREE,content_type='application/javascript'))
        await pg.goto(F.as_uri());await pg.wait_for_timeout(600);print(await pg.evaluate(SETUP,MP))
        c=await pg.context.new_cdp_session(pg);await c.send('Emulation.setCPUThrottlingRate',{'rate':6})
        prof='prof' in sys.argv
        if prof: await c.send('Profiler.enable');await c.send('Profiler.start')
        r=await pg.evaluate(RUN)
        for k,v in r.items(): print(' ',k,v)
        if prof:
            q=(await c.send('Profiler.stop'))['profile'];self={};n={x['id']:x for x in q['nodes']}
            for s,dt in zip(q['samples'],q['timeDeltas']): f=n[s]['callFrame'];k=f"{f['functionName'] or '?'}:{f['lineNumber']+1}";self[k]=self.get(k,0)+dt
            for k,v in sorted(self.items(),key=lambda x:-x[1])[:28]: print(f'   {v/300000:.2f} ms  {k}')
        await c.send('Emulation.setCPUThrottlingRate',{'rate':1});await pg.screenshot(path=str(R/'shots'/('speed_'+F.stem+'.png')),timeout=120000)
        print('errors',errs[:3]);await b.close()
asyncio.run(main())
