# Leaving the game: the Leave button ends on a silent goodbye screen, also when the phone reopens the game by itself,
# and the sound stops whenever the game isn't on screen. Run: py -3 tests/leave.py
import asyncio, functools, http.server, pathlib, threading
from playwright.async_api import async_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
bad=[]
def ok(c,t): print('ok  ' if c else 'FAIL',t); c or bad.append(t)
async def main():
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)));threading.Thread(target=srv.serve_forever,daemon=True).start()
    url=f'http://localhost:{srv.server_address[1]}/'
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        c=await b.new_context(viewport={'width':844,'height':390},has_touch=True,is_mobile=True,service_workers='block')
        # catch the game's audio context, and stop the page from really closing itself (as on phones that refuse)
        await c.add_init_script("{const C=window.AudioContext;window.AudioContext=class extends C{constructor(...a){super(...a);window.__ac=this;}};window.close=()=>{window.__closed=(window.__closed||0)+1;};let h=false;Object.defineProperty(document,'hidden',{get:()=>h});window.__hide=v=>{h=v;document.dispatchEvent(new Event('visibilitychange'));};}")
        g=await c.new_page();errs=[];g.on('pageerror',lambda e:errs.append(str(e)))
        st=lambda:g.evaluate("window.__ac?window.__ac.state:'none'")
        shown=lambda q:g.evaluate("q=>document.querySelector(q).classList.contains('show')",q)
        await g.goto(url);await g.wait_for_timeout(1500);await g.mouse.click(400,20);await g.wait_for_timeout(300)
        ok(await st()=='running','sound runs in the menu')
        await g.evaluate("__hide(true)");await g.wait_for_timeout(400);ok(await st()=='suspended','sound stops when the game is hidden')
        await g.evaluate("__hide(false)");await g.wait_for_timeout(400);ok(await st()=='running','sound comes back with the game')
        await g.evaluate("window.dispatchEvent(new Event('pagehide'))");ok(True,'pagehide is handled')
        await g.click('#closeBtn');ok(await shown('#quitBox'),'Leave asks first');await g.click('#quitYes');await g.wait_for_timeout(700)
        ok(await g.evaluate("window.__closed")==1 and await shown('#bye') and await st()=='suspended','window stays open: goodbye screen, silent')
        await g.mouse.click(30,370);await g.wait_for_timeout(300);ok(await st()=='suspended' and await shown('#bye'),'a tap beside the button keeps it silent')
        await g.click('#byeBack');await g.wait_for_timeout(400);ok(not await shown('#bye') and await st()=='running','Play again brings everything back')
        # the phone closes the window and opens the game again at once
        await g.click('#closeBtn');await g.click('#quitYes');await g.goto(url);await g.wait_for_timeout(900)
        ok(await shown('#bye') and await st()!='running','reopened by the phone: goodbye screen instead of the game')
        await g.click('#byeBack');await g.wait_for_timeout(300);await g.click('#closeBtn');await g.click('#quitYes');await g.wait_for_timeout(300)
        ok(await shown('#bye') and not await g.evaluate("window.__closed"),'next time it goes straight to the goodbye screen')
        await g.goto(url);await g.wait_for_timeout(700);ok(not await shown('#bye'),'opening the game later starts it normally')
        # inside the Android app (version 3 on) Leave asks the app to close itself, every time
        cdp=await c.new_cdp_session(g);nav=[];await cdp.send('Page.enable')
        cdp.on('Page.frameRequestedNavigation',lambda e:nav.append(e['url']));cdp.on('Page.frameScheduledNavigation',lambda e:nav.append(e['url']))
        for n in (1,2):
            nav.clear();await g.evaluate("localStorage.removeItem('scrapjaw-left')");await g.goto(url+'?app=3');await g.wait_for_timeout(700);nav.clear()
            await g.click('#closeBtn');await g.click('#quitYes');await g.wait_for_timeout(1300)
            hit=[u for u in nav if u.startswith('intent://exit#Intent;scheme=scrapjaw;package=com.koderium.scrapjaw;')]
            ok(hit and 'browser_fallback_url=' in hit[0] and not await g.evaluate("window.__closed"),f'app version 3: Leave opens the app exit ({n})')
            ok(await shown('#bye') and await st()!='running','and the goodbye screen waits behind it, silent')
        await g.goto(url+'?app=3');await g.wait_for_timeout(700);ok(await shown('#bye'),'if the exit fails and the page reloads: goodbye screen')
        nav.clear();await g.goto(url+'?app=2');await g.wait_for_timeout(700)
        if await shown('#bye'): await g.click('#byeBack')
        await g.click('#closeBtn');await g.click('#quitYes');await g.wait_for_timeout(700);ok(not [u for u in nav if u.startswith('intent')],'older app versions never use it')
        # full screen is asked for in a browser tab only: in the app it is already full, and asking shows a browser message
        for full in (False,True):
            q=await c.new_page();q.on('pageerror',lambda e:errs.append(str(e)))
            await q.add_init_script("{const m=window.matchMedia.bind(window);window.matchMedia=x=>x==='(display-mode: fullscreen)'?{matches:%s,addEventListener(){}}:m(x);window.__fs=0;Element.prototype.requestFullscreen=function(){window.__fs++;return Promise.resolve();};}"%('true' if full else 'false'))
            await q.goto(url+('?app=3' if full else ''));await q.wait_for_timeout(700)
            if await q.evaluate("document.querySelector('#bye').classList.contains('show')"): await q.click('#byeBack');await q.evaluate("window.__fs=0")
            await q.tap('#startBtn');await q.wait_for_timeout(300);n=await q.evaluate("window.__fs")
            ok(n==(0 if full else 1),'Play in the app: no full screen request' if full else 'Play in a browser: goes full screen');await q.close()
        await g.screenshot(path=str(ROOT/'shots'/'leave.png'));ok(not errs,'no page errors '+' '.join(errs));await b.close()
    srv.shutdown();raise SystemExit(1 if bad else 0)
asyncio.run(main())
