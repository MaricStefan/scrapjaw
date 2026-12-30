# The game inside its own Android app (window.ScrapjawApp): leaving, back button, vibration, no full screen request,
# and moving saved progress over from Chrome. The app itself is replaced by a stand-in here. Run: py -3 tests/app.py
import asyncio, functools, http.server, json, pathlib, threading, urllib.parse
from playwright.async_api import async_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
bad=[]
def ok(c,t): print('ok  ' if c else 'FAIL',t); c or bad.append(t)
APP="""window.__log=[];window.__save='';window.ScrapjawApp={version:()=>4,exit(){__log.push('exit');},buzz(s){__log.push('buzz '+s);},moveSave(){__log.push('move');},takeSave(){const s=window.__save;window.__save='';return s;}};
Element.prototype.requestFullscreen=function(){__log.push('full');return Promise.resolve();};window.__SJ_TEST=a=>window.__api=a;"""
OLD=dict(silver=4321,runs=37,level=22,wins=3,stage=5,mods=['plow','tesla'],caps=['sarge','greta'],maps=['dust','ridge'],cleared={'dust':True},best=dict(time=900,gold=500,bosses=4),decOwn=['p_red'],decor=dict(pennant=''),ms=dict(prog=dict(m_scrap=240),done=dict(m_dust=True)),settings=dict(sound=False,music=False,haptic=True,autoAb=True))
async def main():
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)));threading.Thread(target=srv.serve_forever,daemon=True).start()
    url=f'http://localhost:{srv.server_address[1]}/';code='0123456789abcdef'*2;errs=[]
    async with async_playwright() as p:
        b=await p.chromium.launch();ctx=dict(viewport={'width':844,'height':390},has_touch=True,is_mobile=True,service_workers='block')
        async def page(init,save=None):
            c=await b.new_context(**ctx);await c.add_init_script(init)
            if save is not None: await c.add_init_script("if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('scrapjaw-v1',%s);}"%json.dumps(save))
            g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)));return c,g
        c,g=await page("window.__SJ_TEST=a=>window.__api=a;");await g.goto(url);await g.wait_for_timeout(600)
        odd=await g.evaluate("()=>{const a=__api,r=/^[\\w-]{0,40}$/,L=[];const add=v=>Array.isArray(v)?v.forEach(add):v&&typeof v==='object'&&(typeof v.id==='string'?L.push(v.id):Object.values(v).forEach(add));add(a.DECOR);add(a.MAPS);L.push(...Object.keys(a.MODS),...Object.keys(a.CREW),...Object.keys(a.CHASSIS),...Object.keys(a.ARTIFACTS));return [L.length,L.filter(i=>!r.test(i))];}")
        ok(odd[0]>200 and not odd[1],f'every item id fits the filter: {odd[0]} ids {odd[1][:5]}');await c.close()
        # inside the app
        c,g=await page(APP);ev=g.evaluate;shown=lambda q:ev("q=>document.querySelector(q).classList.contains('show')",q);back=lambda:ev("scrapBack()")
        await g.goto(url);await g.wait_for_timeout(900)
        ok(not await ev("document.querySelector('#moveBtn').hidden"),'a new player is offered to move old progress')
        await ev("__api.SAVE.runs=1") # a brand-new player would skip the map
        await g.tap('#startBtn');await g.wait_for_timeout(300);ok('full' not in await ev("__log"),'no full screen request')
        await g.tap('#mapGo');await g.wait_for_timeout(200);ok(await shown('#garage'),'garage is open');await back();ok(await shown('#worldmap') and not await shown('#garage'),'back: garage to map')
        await g.tap('#mQuests');await back();ok(not await shown('#quests') and await shown('#worldmap'),'back: quests to map')
        await back();ok(await shown('#title'),'back: map to title');await back();ok(await shown('#quitBox'),'back on the title asks before leaving');await back();ok(not await shown('#quitBox'),'back again stays')
        await ev("__api.startRun()");await back();ok(await shown('#pause'),'back in a run pauses');await back();ok(not await shown('#pause') and await ev("__api.mode")=='play','and goes on')
        await ev("()=>{const G=__api.G;G.spawnT=1e9;__api.kill(__api.addEnt('tank',G.p.x+100,G.p.y));__api.endRun('quit');__api.endCine&&__api.endCine();}");await g.wait_for_timeout(200)
        await ev("()=>{const a=__api;a.startRun();a.G.lvQ=[2];a.openLevel();}");await back();ok(await ev("__api.mode")=='level','back never skips a level-up')
        ok(any(x.startswith('buzz ') and all(int(v)>=30 for v in x[5:].split(',')) for x in await ev("__log")),'vibration goes through the app')
        await g.reload();await g.wait_for_timeout(700);await g.tap('#closeBtn');await g.tap('#quitYes');ok('exit' in await ev("__log") ,'Leave closes the app');await c.close()
        # moving progress: the page in Chrome hands it over
        async def send(save,q):
            c,g=await page('',save);cdp=await c.new_cdp_session(g);nav=[];await cdp.send('Page.enable');cdp.on('Page.frameRequestedNavigation',lambda e:nav.append(e['url']));cdp.on('Page.frameScheduledNavigation',lambda e:nav.append(e['url']))
            await g.goto(url+q);await g.wait_for_timeout(700);nav.clear();t=await g.evaluate("document.querySelector('#move').classList.contains('show')?document.querySelector('#mvM').textContent:''")
            if t: await g.screenshot(path=str(ROOT/'shots'/'move.png'));await g.tap('#mvYes');await g.wait_for_timeout(300)
            await c.close();return t,next((u for u in nav if u.startswith('intent:')),'')
        t,u=await send(json.dumps(OLD),'?move='+code);ok('4321 silver' in t and '37 runs' in t,'Chrome shows what it found: '+t)
        ok(u.endswith('#Intent;scheme=scrapjaw;package=com.koderium.scrapjaw;end') and u.startswith('intent://save?n='+code+'&d='),'and sends it to our app only')
        d=urllib.parse.parse_qs(urllib.parse.urlsplit(u.split('#')[0]).query)['d'][0];ok(json.loads(d)['silver']==4321,'the progress survives the trip')
        t,u=await send(None,'?move='+code+'&dev=1');ok('no saved' in t and 'package=com.koderium.scrapjaw.dev;' in u,'nothing to move is said plainly; the test app gets its own answer')
        t,u=await send(json.dumps(OLD),'?move=abc');ok(not t and not u,'a wrong code does nothing')
        # and the app takes it
        async def take(data,own=None):
            c,g=await page(APP,own);await g.goto(url);await g.wait_for_timeout(700);await g.evaluate("d=>{window.__save=d;scrapSave();}",data);return c,g
        c,g=await take(d);ok('4321 silver' in await g.inner_text('#mvM'),'the app shows it first');ok(await g.evaluate("__api.SAVE.silver")==0,'nothing changes before you agree')
        await g.tap('#mvYes');await g.wait_for_timeout(200);s=await g.evaluate("JSON.parse(localStorage.getItem('scrapjaw-v1'))")
        ok(all(s[k]==OLD[k] for k in ('silver','runs','level','wins','mods','cleared')) and s['settings']==dict(OLD['settings'],cloud=True,lang='') and 'greta' in s['caps'] and 'ridge' in s['maps'] and s['best']['time']==900 and s['ms']['prog']['m_scrap']==240,'everything arrives')
        ok(await g.evaluate("document.querySelector('#moveBtn').hidden"),'and the offer goes away');await g.reload();await g.wait_for_timeout(600);ok(await g.evaluate("__api.SAVE.silver")==4321,'it is still there after a restart');await c.close()
        c,g=await take(d,json.dumps(dict(silver=50,runs=2)));ok('replaces' in await g.inner_text('#mvM'),'progress already in the app: warns first');await g.tap('#mvNo');ok(await g.evaluate("__api.SAVE.silver")==50,'Cancel keeps it');await c.close()
        for junk in ('','{','[]','null','{"silver":"<img src=x onerror=alert(1)>","mods":["<b>",{},"plow"],"caps":5,"maps":{},"cleared":[1],"daily":"x","ms":null,"best":{"time":"x"},"settings":{"sound":"no"}}'):
            c,g=await take(junk,json.dumps(dict(silver=50,runs=2)))
            if await g.evaluate("document.querySelector('#move').classList.contains('show')"): await g.tap('#mvYes')
            await g.evaluate("()=>{__api.openGarage();__api.startRun();}");await g.reload();await g.wait_for_timeout(500);s=await g.evaluate("__api.SAVE");ok(isinstance(s['silver'],int) and s['caps']==['sarge'] and all(m=='plow' for m in s['mods']),'odd data does no harm: '+junk[:24]);await c.close()
        ok(not errs,'no page errors '+' '.join(errs)[:300]);await b.close()
    srv.shutdown();raise SystemExit(1 if bad else 0)
asyncio.run(main())
