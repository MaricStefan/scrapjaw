# Saving to Google Play Games: two phones, a new phone, conflicts, another account, no internet. Google and the app's Cloud.java
# are replaced by a stand-in with the same rules (never overwrite a copy the game hasn't seen). Run: py -3 tests/cloud.py
import asyncio, functools, http.server, json, pathlib, sys, threading
from playwright.async_api import async_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
bad=[];sys.stdout.reconfigure(encoding='utf8',errors='replace')
def ok(c,t): print('ok  ' if c else 'FAIL',t); c or bad.append(t)
APP="""{const H={who:%s,seen:null};const tell=(state,data='',other='')=>window.scrapCloud&&scrapCloud(JSON.stringify({state,who:H.who,data,other}));
const take=async()=>{const g=JSON.parse(await srv('get',H.who,''));H.seen=g.data;tell('in',g.data,g.other);};window.__n=0;window.__H=H;
window.ScrapjawApp={version:()=>5,exit(){},buzz(){},moveSave(){},takeSave:()=>'',
 async cloudStart(){if(H.none)return tell('none');if(!H.who)return tell('out');if(H.off)return;await take();},
 async cloudSignIn(){H.who=H.next||'anna';await take();},
 async cloudSave(t){if(H.off||H.seen===null)return;const r=await srv('put',H.who,JSON.stringify([H.seen,t]));if(r==='ok'){H.seen=t;window.__n++;tell('saved',t);}else await take();}};
window.__SJ_TEST=a=>window.__api=a;}"""
async def main():
    web=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)));threading.Thread(target=web.serve_forever,daemon=True).start()
    url=f'http://localhost:{web.server_address[1]}/';G={};errs=[]
    def srv(op,who,arg):
        g=G.setdefault(who,dict(data='',other=''))
        if op=='get': return json.dumps(g)
        seen,t=json.loads(arg)
        if g['data']!=seen: return 'no'
        G[who]=dict(data=t,other='');return 'ok'
    cloud=lambda w='anna':json.loads(G[w]['data'])['save']
    async with async_playwright() as p:
        b=await p.chromium.launch()
        async def phone(who='anna',save=None,last=None):
            c=await b.new_context(viewport={'width':844,'height':390},has_touch=True,is_mobile=True,service_workers='block');await c.expose_function('srv',srv);await c.add_init_script(APP%json.dumps(who));await c.route('**/three.min.js',lambda r:r.abort())  # the simple 2D view is enough here
            if save is not None: await c.add_init_script("if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('scrapjaw-v1',%s);}"%json.dumps(json.dumps(save)))
            if last: await c.add_init_script("if(!sessionStorage.y){sessionStorage.y=1;localStorage.setItem('scrapjaw-cloud',%s);}"%json.dumps(json.dumps(last)))
            g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)));await start(g);return g
        async def start(g): await g.goto(url);await g.wait_for_timeout(700)
        S=lambda g:g.evaluate("JSON.parse(localStorage.getItem('scrapjaw-v1')||'{}')")
        earn=lambda g,n,mod='':g.evaluate("([n,m])=>{const a=__api;a.startRun();a.G.p.totalXp=0;a.SAVE.silver+=n;if(m&&!a.SAVE.mods.includes(m))a.SAVE.mods.push(m);a.endRun('quit');a.endCine&&a.endCine();}",[n,mod])
        flush=lambda g:g.wait_for_timeout(4500)
        # first phone
        a=await phone('');ok(not await a.is_visible('#cloudBtn'),'the title has no Google button');await a.tap('#setBtn');ok(await a.inner_text('#cloudBtn')=='Connect' and await a.is_visible('#cloudBtn'),'signed out: Settings offers to connect');await a.tap('#setBack');await earn(a,500,'plow');await flush(a);ok('anna' not in G,'nothing is sent before signing in')
        await start(a);await a.tap('#setBtn');await a.tap('#cloudBtn');await a.wait_for_timeout(500);ok(cloud()['silver']==500 and cloud()['mods']==['plow'],'signing in saves the progress')
        ok(await a.inner_text('#cloudBtn')=='Turn off' and 'On.' in await a.inner_text('#setGt'),'and Settings says so');await a.evaluate("__H.next='anna'")
        A=await phone('anna',await S(a));await A.wait_for_timeout(200);n=await A.evaluate('__n');ok(n==0,'same progress: nothing to send')
        await earn(A,100);await flush(A);ok(cloud()['silver']==600 and await A.evaluate('__n')==1,'a finished run is saved, once')
        # a new phone
        B=await phone('anna');s=await S(B);ok(s['silver']==600 and s['mods']==['plow'] and s['runs']==cloud()['runs'],'new phone or reinstall: everything is back')
        # B spends silver, A was not played: A follows, silver goes DOWN on A
        await B.evaluate("()=>{__api.SAVE.silver-=400;__api.SAVE.mods.push('saws');}");await earn(B,0);await flush(B);ok(cloud()['silver']==200,'spending is saved')
        await start(A);s=await S(A);ok(s['silver']==200 and 'saws' in s['mods'],'the other phone takes the newer progress')
        # both played without seeing each other
        await A.evaluate("__H.off=1");await earn(A,1000,'tesla');await earn(B,50,'flamer');await flush(B)
        await start(A);await A.wait_for_timeout(400);s=await S(A);ok(s['silver']==1200 and {'plow','saws','tesla','flamer'}<=set(s['mods']),'both played: combined, nothing lost');ok(cloud()['silver']==1200 and 'tesla' in cloud()['mods'],'and Google has it')
        # Google changed while A is in a run: A's save is refused, then combined after the run
        await start(B);await A.evaluate("__api.startRun()");await earn(B,300,'light');await flush(B);await A.evaluate("()=>{__api.SAVE.silver+=10;__api.endRun('quit');__api.endCine&&__api.endCine();}");await flush(A)
        ok('light' in cloud()['mods'],'a copy the phone has not seen is never overwritten');await A.evaluate("document.querySelector('#menuBtn').click()");await A.wait_for_timeout(500);s=await S(A)
        ok('light' in s['mods'] and s['silver']>=1500 and cloud()['mods'].count('light')==1,'back on the map it is combined');await flush(A)
        # two copies at Google
        x=json.loads(G['anna']['data']);y=json.loads(G['anna']['data']);x['save']['silver']=5000;y['save']['mods'].append('drone');G['anna']=dict(data=json.dumps(x),other=json.dumps(y));await start(A);await A.wait_for_timeout(500);s=await S(A)
        ok(s['silver']==5000 and 'drone' in s['mods'] and G['anna']['other']=='' and cloud()['silver']==5000 and 'drone' in cloud()['mods'],'two copies at Google are settled')
        # two quick saves: only what Google confirmed counts as stored
        await A.evaluate("()=>{const a=ScrapjawApp,f=a.cloudSave;let n=0;a.cloudSave=t=>{if(++n===1)return f(t);};a.__f=f;}");await earn(A,7);await A.evaluate("()=>{Object.defineProperty(document,'hidden',{get:()=>true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));}")
        await earn(A,9);await A.evaluate("document.dispatchEvent(new Event('visibilitychange'))");await A.wait_for_timeout(300);await start(A);s=await S(A);ok(s['silver']==5016 and cloud()['silver']==5016,'a lost second save is sent again, not forgotten')
        # another account
        G['bob']=dict(data=json.dumps(dict(v=1,save=dict(silver=77,runs=3,level=9,mods=['napalm'],ms={},daily={},best={},cleared={},decor={},settings={}))),other='')
        await a.context.close();await B.context.close();C=await phone('bob',await S(A),dict(who='anna',base='x'));t=await C.inner_text('#mvM');ok('77 silver' in t and '5016 silver' in t,'another account: asks first');ok(cloud('bob')['silver']==77 and (await S(C))['silver']==5016,'and changes nothing until then')
        await C.tap('#mvYes');await C.wait_for_timeout(300);s=await S(C);ok(s['silver']==77 and s['mods']==['napalm'],"Use Google's");ok(json.loads(await C.evaluate("localStorage.getItem('scrapjaw-v1-before')"))['silver']==5016,'the replaced progress is kept aside')
        # damaged copy, no service, offline
        G['cara']=dict(data='{broken',other='');D=await phone('cara',await S(A));await earn(D,5);await flush(D);ok(G['cara']['data']=='{broken' and (await S(D))['silver']==5021,'an unreadable copy is left alone, and so is the phone')
        E=await phone('');await E.evaluate("()=>{__H.none=1;ScrapjawApp.cloudStart();}");await E.tap('#setBtn');ok(not await E.is_visible('#cloudBtn'),'no Google services: no button')
        # the player's choice: off means nothing goes to Google or comes from it, also after a restart
        T=await phone('anna');await T.tap('#setBtn');await T.tap('#cloudBtn');ok(await T.inner_text('#cloudBtn')=='Connect','it can be turned off');n0=await T.evaluate('__n');g0=G['anna']['data'];await T.tap('#setBack');await earn(T,31);await flush(T);ok(G['anna']['data']==g0,'off: nothing is sent')
        await start(T);s=await S(T);ok(s['settings']['cloud'] is False and s['silver']==5047,'still off after a restart, progress stays on the phone');await T.evaluate('ScrapjawApp.cloudStart()');await T.wait_for_timeout(300);ok((await S(T))['silver']==5047 and G['anna']['data']==g0,'off: what Google sends is ignored')
        await T.tap('#setBtn');ok(await T.is_visible('#cloudBtn'),'off: it can be turned on again');await T.tap('#cloudBtn');await T.wait_for_timeout(600);ok(cloud()['silver']==5047 and await T.inner_text('#cloudBtn')=='Turn off','on again: the progress is saved')
        await T.tap('#cloudBtn');await T.evaluate("ScrapjawApp.cloudSignIn=()=>scrapCloud({state:'out'})");await T.tap('#cloudBtn');ok('Not connected' in await T.inner_text('#setGt') and await T.is_enabled('#cloudBtn'),'a failed sign-in says so and can be tried again');await T.evaluate('scrapBack()');ok(not await T.is_visible('#settings'),'the back button closes Settings');await T.context.close()
        G['anna']['data']=g0
        # name and avatar: the newest choice wins, a random one never replaces a chosen one
        who=lambda g:g.evaluate('__api.SAVE.who');G.pop('dora',None);P=await phone('dora',dict(silver=10,runs=1));w0=await who(P);ok(w0['at']==0 and len(w0['name'])<=16,'a random name: '+w0['name']);await flush(P)
        await P.tap('#meBtn');await P.fill('#pfName','Žika <b>Đ</b> 7!');await P.tap('#pfList button:nth-child(4)');await P.tap('#pfBack');w=await who(P);ok(w['name']=='Žika bĐb 7' and w['av']=='welder' and await P.inner_text('#meBtn')=='Žika bĐb 7','name and avatar are chosen: '+w['name']);await flush(P);ok(cloud('dora')['who']==w,'and saved at Google')
        Q=await phone('dora');ok(await who(Q)==w and await Q.inner_text('#meBtn')=='Žika bĐb 7','a new phone gets them back');await Q.tap('#meBtn');await Q.tap('#pfRnd');await Q.tap('#pfBack');w2=await who(Q);ok(w2['name']!=w['name'] and w2['av']=='welder','the button makes another random name');await flush(Q)
        await P.evaluate('__H.off=1');await earn(P,3);await start(P);await P.wait_for_timeout(400);ok(await who(P)==w2,'both played: the newest name wins');await P.context.close();await Q.context.close()
        R=await phone('');await R.tap('#meBtn');await R.fill('#pfName','New Me');await R.tap('#pfBack');w=await who(R);await R.evaluate("__H.next='dora'");await R.tap('#setBtn');await R.tap('#cloudBtn');await R.wait_for_timeout(600);ok(await who(R)==w and cloud('dora')['who']==w,'a name chosen before signing in is kept and sent')
        await R.evaluate("()=>{scrapBack();document.querySelector('#meBtn').click();}");await R.fill('#pfName','   ');await R.evaluate('scrapBack()');ok(await who(R)==w and not await R.is_visible('#profile'),'an empty name changes nothing, and back closes the panel');await R.tap('#meBtn');await R.fill('#pfName','');await R.type('#pfName','A b c');ok(await R.input_value('#pfName')=='A b c','spaces can be typed');await R.evaluate("__api.setLang('sr')");await R.fill('#pfName','Rusty Gold');await R.tap('#pfBack');ok(await R.inner_text('#meBtn')=='Rusty Gold','names are not translated');await R.context.close()
        # leaderboards and achievements: worked out from the save, sent once, sent again if Google did not confirm, never for another player
        G.pop('eve',None);V=await phone('',dict(silver=10,runs=9,level=31,wins=3,cleared=dict(dust=True,iron=True),best=dict(time=700,gold=900,bosses=4),ms=dict(prog=dict(m_scrap=120,m_kills=6000,m_level=31),done=dict(m_dust=True,m_level=True))))
        BR="()=>{const A=ScrapjawApp;window.__a=[];window.__open=[];window.__ok=1;A.version=()=>6;A.playShow=i=>__open.push(i);A.playAward=t=>{const m=JSON.parse(t);__a.push(m);if(!__ok)return;const y=(kind,id,v)=>scrapCloud(JSON.stringify({state:'got',who:m.who,kind,id,v}));m.boards.forEach(q=>y('board',...q));m.steps.forEach(q=>y('step',...q));m.unlock.forEach(i=>y('step',i,1));};}"
        await V.context.add_init_script("("+BR+")();if(sessionStorage.eve)__H.who='eve';const __o=window.__SJ_TEST;window.__SJ_TEST=a=>{__o(a);for(const k in a.PLAY_IDS.boards)a.PLAY_IDS.boards[k]='board_'+k;a.AWARDS.forEach(w=>a.PLAY_IDS.ach[w.id]='award_'+w.id);};")
        await start(V);ok(await V.evaluate('__a.length')==0,'signed out: no scores are sent');await V.tap('#startBtn');await V.tap('#mRanks');t=await V.inner_text('#ranks');ok('900' in t and '11:40' in t and '31' in t and '6000' in t and await V.inner_text('#rkBtn')=='Connect','the records show without Google, with a way to connect');ok(await V.is_disabled('#rkList button'),'and open nothing')
        await V.evaluate("()=>{__H.next='eve';sessionStorage.eve=1;}");await V.tap('#rkBtn');await V.wait_for_timeout(600);m=await V.evaluate('__a');bd=dict(map(tuple,m[0]['boards'])) if m else {};st=dict(map(tuple,m[0]['steps'])) if m else {}
        ok(len(m)==1 and bd=={'board_gold':900,'board_time':700000,'board_level':31,'board_kills':6000},f'connecting sends the records once: {len(m)} {bd}')
        ok(st.get('award_m_scrap')==120 and st.get('award_m_kills')==2500 and st.get('award_x_wins')==3 and st.get('award_x_plots')==2 and {'award_m_dust','award_m_iron','award_m_level','award_x_boss','award_x_level30'}==set(m[0]['unlock']),f'and the achievements earned so far: {st} {m[0]["unlock"]}')
        await V.tap('#rkList button:nth-child(2)');await V.tap('#rkBtn');ok(await V.evaluate('__open')==['board_time',''],'a record opens its leaderboard, the button the achievements');await V.evaluate("scrapCloud({state:'noshow'})");ok('did not open' in await V.inner_text('#rkN'),'a failed screen says so');await V.evaluate('scrapBack()');ok(not await V.is_visible('#ranks'),'back closes the records')
        await start(V);ok(await V.evaluate('__a.length')==0,'nothing new: nothing is sent again')
        run="g=>{const a=__api;a.startRun();a.G.p.totalXp=g;a.G.t=60;a.endRun('quit');a.endCine&&a.endCine();}";await V.evaluate(run,100);m=await V.evaluate('__a');ok(len(m)==1 and ['board_gold',100] in m[0]['boards'] and ['board_time',60000] in m[0]['boards'],'a weaker run still counts for the daily and weekly boards')
        await V.evaluate('__ok=0');await V.evaluate(run,1500);await start(V);m=await V.evaluate('__a');ok(m and m[0]['boards']==[['board_gold',1500]],'a record Google did not get is sent again')
        await V.tap('#setBtn');await V.tap('#cloudBtn');await V.tap('#setBack');await V.evaluate('__a.length=0');await V.evaluate(run,9000);ok(await V.evaluate('__a.length')==0,'Google turned off: no scores are sent');await V.context.close()
        # settings stay with the phone
        F=await phone('anna',dict(settings=dict(sound=False,music=False,haptic=False,autoAb=False)));s=await S(F);ok(s['silver']==5016 and s['settings']['sound'] is False,'sound settings stay with the phone')
        n=len(G['anna']['data']);ok(n<20000,f'a save is small: {n} characters')
        ok(not errs,'no page errors '+' '.join(errs)[:300]);await b.close()
    web.shutdown();raise SystemExit(1 if bad else 0)
asyncio.run(main())
