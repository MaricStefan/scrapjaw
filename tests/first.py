# The first minutes of a brand-new player: Play goes straight into battle, tips come one by one, and the jaws between screens never get stuck.
# Usage: py -3 tests/first.py   (pictures go to shots/first_*.png)
import asyncio,pathlib,sys
from playwright.async_api import async_playwright
R=pathlib.Path(__file__).resolve().parent.parent;THREE=(R/'node_modules/three/build/three.min.js').read_text(encoding='utf8');bad=[]
def ok(c,t): print('ok  ' if c else 'FAIL',t);c or bad.append(t)
async def page(b,w,h,lang='en',save=None):
    pg=await b.new_page(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True);pg.errs=[];pg.on('pageerror',lambda e:pg.errs.append(str(e)))
    await pg.add_init_script("window.__SJ_JAWS=1;window.__SJ_TEST=a=>window.__api=a;"+("if(!localStorage.getItem('scrapjaw-v1'))localStorage.setItem('scrapjaw-v1',JSON.stringify(%s));"%save if save else ''))
    await pg.route('**/three.min.js',lambda r:r.fulfill(body=THREE,content_type='application/javascript'));await pg.goto((R/'index.html').as_uri());await pg.wait_for_timeout(600)
    if lang!='en': await pg.evaluate("l=>{__api.SAVE.settings.lang=l;}",lang)
    return pg
async def new(b,w,h,lang):
    pg=await page(b,w,h,'en',"{settings:{lang:'%s'}}"%lang if lang!='en' else None);tag=f'{w}{lang}'
    await pg.tap('#startBtn');await pg.wait_for_timeout(120);await pg.screenshot(path=str(R/f'shots/first_jaw1_{tag}.png'));await pg.wait_for_timeout(1000)
    ok(await pg.evaluate("__api.mode")=='play',f'{tag}: the first Play starts a battle');ok(not await pg.evaluate("document.querySelector('#shut').classList.contains('on')"),f'{tag}: the jaws are open again')
    await pg.screenshot(path=str(R/f'shots/first_start_{tag}.png'))
    # steer for real, then let the tank hunt
    cdp=await pg.context.new_cdp_session(pg);X,Y=w*.25,h*.6
    await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':X,'y':Y}]});await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':X+50,'y':Y}]})
    seen={}
    for i in range(230):
        k=await pg.evaluate("""()=>{const a=__api,G=a.G,p=G.p;if(a.mode==='level'){a.pick(0);return null;}if(a.mode!=='play')return null;p.hp=Math.max(p.hp,p.maxHp*.35);
          const c=G.co.cur;if(c&&c.k==='heal'&&!G.crates.length)return null;let b=null,d=1e9;for(const e of G.ents)if(!e.dead&&e.d.edible===0){const q=Math.hypot(e.x-p.x,e.y-p.y);if(q<d){d=q;b=e;}}
          if(c&&c.k==='heal'){b=G.crates[0];}if(b){const A=Math.atan2(b.y-p.y,b.x-p.x);a.joy.dx=Math.cos(A);a.joy.dy=Math.sin(A);}
          if(G.co.done.eat&&!window.__hurt){window.__hurt=1;p.hp=p.maxHp*.4;G.crates.push({x:p.x+160,y:p.y+40});}
          const el=document.querySelector('#coach');if(!c||!el.classList.contains('on')||G.co.t<.5)return null;const r=el.getBoundingClientRect(),hit=[...document.querySelectorAll('#pauseBtn,#nitro,#slots,#autoBtn,#hpBar,.xpcol,#order.on,#bossbar.on')].filter(x=>{const q=x.getBoundingClientRect();return q.width&&q.left<r.right&&q.right>r.left&&q.top<r.bottom&&q.bottom>r.top;}).map(x=>x.id||x.className);
          return {k:c.k,s:el.innerText.trim(),in:r.left>=0&&r.right<=innerWidth,hit,h:r.height};}""")
        if k and k['k'] not in seen:
            seen[k['k']]=k;await pg.screenshot(path=str(R/f'shots/first_{k["k"]}_{tag}.png'))
            ok(k['in'] and not k['hit'],f"{tag}: {k['k']}: {k['s']} {k['hit']}")
            if k['k']=='boost': await pg.wait_for_timeout(1500);await pg.evaluate("document.querySelector('#nitro').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true}))")
        await pg.wait_for_timeout(200)
        if len(seen)>=6: break
    ok({'eat','lvl','boost','heal'}<=set(seen),f'{tag}: tips seen: {", ".join(seen)}');ok(not pg.errs,f'{tag}: no page errors {pg.errs[:2]}');await pg.close()
async def old(b):
    pg=await page(b,844,390,'en',"{silver:900,runs:4}")
    for sel,md in [('#startBtn','map'),('#mapGo','garage'),('#gBack','map'),('#mBack','title'),('#startBtn','map'),('#mapGo','garage'),('#rollBtn','play')]:
        await pg.tap(sel);await pg.wait_for_timeout(1100);m=await pg.evaluate("__api.mode");ok(m==md and not await pg.evaluate("document.querySelector('#shut').classList.contains('on')"),f'{sel} opens {m}')
    ok(await pg.evaluate("!__api.G.co"),'no tips for players who know the game');ok(not pg.errs,'no page errors');await pg.close()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(channel='chromium',args=['--use-angle=d3d11','--ignore-gpu-blocklist','--enable-gpu']);await asyncio.gather(new(b,844,390,'en'),new(b,568,320,'de'),old(b));await b.close()
    print('all good' if not bad else f'{len(bad)} failed');sys.exit(bool(bad))
asyncio.run(main())
