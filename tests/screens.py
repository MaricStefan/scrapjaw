# Checks that the UI fits many screens: every menu and the busiest HUD on phones from 568x320 up to tablets and desktop, notches included.
# Usage: py -3 tests/screens.py [pics] [844x390 ...]   -> prints problems and exits 1 if there are any. It uses the quick 2D view;
# 'pics' draws the real 3D game instead and writes contact sheets to shots/screens/*.png (slower, best with a few sizes)
import asyncio, pathlib, sys, io, re
from playwright.async_api import async_playwright
try: from PIL import Image
except ImportError: Image=None
ROOT=pathlib.Path(__file__).resolve().parent.parent;OUT=ROOT/'shots'/'screens'
PICS='pics' in sys.argv;sys.stdout.reconfigure(encoding='utf8',errors='replace')
THREE=(ROOT/'node_modules/three/build/three.min.js').read_text()
# (width, height, notch): small, common and long phones, short browser windows, unfolded phones, tablets, desktop
SIZES=[(568,320,0),(640,360,0),(667,375,0),(740,360,0),(740,300,0),(800,360,32),(844,390,47),(844,330,0),(915,412,40),(932,430,59),(1004,412,40),(841,673,0),(673,841,0),(1024,600,0),(1180,820,0),(1280,720,0),(1920,1080,0)]
SAVE="{who:{name:'Grumpy Magnet 88',av:'chief',at:5},maps:['dust','ridge','iron'],mods:['plow','tesla','harpoon','saws','catapult','light'],caps:['sarge','greta'],silver:123450,runs:140,wins:12,level:27,stage:5,cleared:{dust:true},best:{time:300,gold:900,bosses:4},ms:{prog:{m_scrap:240},done:{m_dust:true}},settings:{autoAb:false}}"
RUN="""()=>{const a=__api;a.startRun();const G=a.G,P=G.p;G.spawnT=G.helperT=1e9;for(const s of ['front','side','back','top'])P.modules[s]=a.mkMod({front:'plow',side:'broadside',back:'mines',top:'turret'}[s],7);
 G.arts=Object.keys(a.ARTIFACTS).slice(0,4);for(let i=0;i<90;i++){P.hp=P.maxHp;a.update(1/60);}P.level=27;P.kills=1234;P.eaten=987;}"""
# lang=sr (or lang=all: every translation on a few telling sizes) also reports texts that have no translation
LANGS=next((a[5:] for a in sys.argv if a.startswith('lang=')),'en');LANGS=['sr','de','es','fr'] if LANGS=='all' else [LANGS]
NAMES=re.compile(r'^[\W\d]*$|Scrapjaw|^(English|Srpski|Deutsch|Español|Français|AUTO|HP|HUD|II)$|[A-Z]+-?\d|^\d+m?\d*h?')
# problems on the current screen
FIT="""([what,tl,tr])=>{for(const a of document.getAnimations())try{a.finish();}catch(e){}
 const W=innerWidth,H=innerHeight,out=[],top=document.elementFromPoint(W/2,H/2)?.closest('.overlay')||[...document.querySelectorAll('.overlay.show')].pop(),vis=e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);return r.width>1&&r.height>1&&c.visibility!=='hidden'&&+c.opacity>.05&&e.offsetParent!==null;},nm=e=>e.id?'#'+e.id:'.'+String(e.className).split(' ')[0]+(e.textContent?' "'+e.textContent.trim().slice(0,18)+'"':'');
 const roots=what==='hud'?[document.querySelector('#hud')]:[top],scr=e=>{for(let p=e.parentElement;p;p=p.parentElement){if(p.classList.contains('bgrid')||p.classList.contains('bdesc')||p.classList.contains('gbody'))return true;}return false;};
 for(const o of roots){if(what!=='hud'&&o.scrollHeight>o.clientHeight+2)out.push('needs scrolling: '+nm(o)+' '+o.scrollHeight+'>'+o.clientHeight);
  for(const e of o.querySelectorAll('button,b,p,small,h1,h2,h3,h4,.chip,.panel,.crate,.card,.gi,.rec,.frame,.timer,.stage,.order,.bossbar,.arts span,.xpcol')){if(!vis(e)||scr(e)||e.closest('.ticks,#banner'))continue;const r=e.getBoundingClientRect(),L=tl,R=W-tr;
   if(r.left<L-1||r.right>R+1||r.top<-1||r.bottom>H+1)out.push('off screen: '+nm(e)+' '+[r.left,r.top,r.right,r.bottom].map(Math.round));
   if(e.scrollWidth>e.clientWidth+2&&!e.classList.contains('slot')&&e.clientWidth&&/BUTTON|B|P|H1|H2|H3|H4/.test(e.tagName)&&getComputedStyle(e).display!=='inline')out.push('text too wide: '+nm(e)+' '+e.scrollWidth+'>'+e.clientWidth);
   if(e.tagName==='BUTTON'&&!e.disabled&&!e.classList.contains('card')&&what!=='hud'){const t=document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2);if(t&&t!==e&&!e.contains(t))out.push('covered: '+nm(e)+' by '+nm(t));}
   if(e.tagName==='BUTTON'&&Math.min(r.width,r.height)<24)out.push('too small to tap: '+nm(e)+' '+Math.round(r.width)+'x'+Math.round(r.height));}}
 const groups=what==='hud'?[['.meters','#pauseBtn','.timer','.stage','#order','#bossbar','#arts','.xpcol','#slots','#autoBtn','#nitro','#toast']]:[['#closeBtn','.titlewrap h1','.titlewrap .tag','.titlewrap .tr'],['#mBack','.mright','.mcard'],['.bleft','.bmid','.broll'],['.bleft>*'],['.bmid>*'],['.mcard>*'],['#how>li'],['#title .tr>*'],['#settings .panel>*'],['.seth>*'],['.pfn>*'],['#rkList>*'],['#ranks .panel>*'],['#pfList>*'],['.tl>*'],['#setList>*'],['#setG>*'],['#pause .panel>*'],['#over .panel>:not(.stampx)'],['#cards .wrap>*'],['.card'],['.ghead>*'],['.btabs>*'],['.bsum>*']];
 for(const g of groups){const E=g.flatMap(q=>[...document.querySelectorAll(q)]).filter(e=>vis(e)&&(what==='hud'||top.contains(e)));for(let i=0;i<E.length;i++)for(let j=i+1;j<E.length;j++){const a=E[i].getBoundingClientRect(),b=E[j].getBoundingClientRect(),x=Math.min(a.right,b.right)-Math.max(a.left,b.left),y=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);if(x>3&&y>3&&!E[i].contains(E[j]))out.push('overlap: '+nm(E[i])+' / '+nm(E[j])+' '+Math.round(x)+'x'+Math.round(y));}}
 return [...new Set(out)];}"""
async def one(b,sem,w,h,notch,lang='en'):
    async with sem:
        touch=w<1200;cx=await b.new_context(viewport={'width':w,'height':h},is_mobile=touch,has_touch=touch);pg=await cx.new_page();errs=[];pics=[];bad=[]
        pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
        if notch:
            cdp=await cx.new_cdp_session(pg);await cdp.send('Emulation.setSafeAreaInsetsOverride',{'insets':{'left':notch,'right':notch,'top':0,'bottom':20 if h<480 else 0}})
        await pg.add_init_script("window.__SJ_TEST=a=>window.__api=a;localStorage.setItem('scrapjaw-v1',JSON.stringify(%s))"%SAVE.replace('settings:{','settings:{lang:"'+lang+'",'))
        await pg.route('**/three.min.js',lambda r:r.fulfill(body=THREE,content_type='application/javascript'))
        await pg.goto((ROOT/'index.html').as_uri());await pg.wait_for_timeout(300)
        if not PICS: await pg.evaluate('()=>{__api.R3.on=false;}')
        # end states only: no waiting for entrance animations
        await pg.add_style_tag(content='*,*::before,*::after{animation-duration:.001s!important;animation-delay:0s!important;animation-iteration-count:1!important;transition:none!important}')
        async def tap(q): await pg.evaluate("q=>document.querySelector(q).click()",q)
        async def look(name,what='menu'):
            await pg.wait_for_timeout(160 if PICS else 60)
            for p in await pg.evaluate(FIT,[what,notch,notch]): bad.append(f'{name}: {p}')
            if Image and PICS: pics.append((name,Image.open(io.BytesIO(await pg.screenshot())).convert('RGB')))
        await look('title');await pg.evaluate("()=>{document.querySelector('#installBtn').hidden=false;}");await look('title install');await pg.evaluate("()=>{document.querySelector('#installBtn').hidden=true;document.querySelector('#moveBtn').hidden=false;}");await look('title move');await tap('#moveBtn');await look('move panel');await tap('#mvNo');await pg.evaluate("()=>{document.querySelector('#moveBtn').hidden=true;}");await tap('#meBtn');await look('profile');await tap('#pfBack');await tap('#setBtn');await look('settings');await pg.evaluate("()=>{document.querySelector('#setG').hidden=false;document.querySelector('#cloudBtn').textContent='Turn off';document.querySelector('#setGt').textContent='On. Your progress is saved to your Google account.';}");await look('settings google');await tap('#setBack')
        await tap('#startBtn');await look('map');await tap('#mQuests');await look('quests');await tap('#qBack');await tap('#mRanks');await look('records');await pg.evaluate("()=>{const a=__api;a.CLOUD.can=a.CLOUD.on=true;document.querySelectorAll('#rkList button').forEach(b=>{b.disabled=false;const i=document.createElement('i');i.textContent='\u203a';b.append(i);});document.querySelector('#rkG').hidden=false;document.querySelector('#rkT').textContent='Achievements: 24 / 24';document.querySelector('#rkBtn').textContent='Show';document.querySelector('#rkN').textContent='Google Play did not open. Check the internet and try again.';}");await look('records google');await pg.evaluate("()=>{const a=__api;a.CLOUD.can=a.CLOUD.on=false;}");await tap('#rkBack');await tap('#mapGo');await look('chassis')
        await tap('#bTabs button:nth-child(4)');await tap('#bGrid button:nth-child(4)');await look('module')
        await tap('#swDecor');await tap('#bTabs button:nth-child(4)');await look('flags')
        await pg.evaluate(RUN);await pg.evaluate("()=>{__api.startOrder('radio');__api.setMode('hold');document.querySelector('#hint').style.display='none';document.querySelector('#toast').style.opacity=1;document.querySelector('#toast b').textContent='Get Mine Dropper to level 10 in one run';document.querySelector('#toast small').textContent='Turret Layer unlocked';}");await look('hud order','hud')
        await pg.evaluate("()=>{const a=__api,G=a.G;document.querySelector('#toast').style.opacity='';a.endOrder(false);G.stageT=74.99;a.setMode('play');for(let i=0;i<20;i++){G.p.hp=G.p.maxHp;a.update(1/60);}a.setMode('hold');}");await look('hud boss','hud')
        await pg.evaluate("()=>{__api.setMode('play');__api.pauseGame();}");await look('pause');await tap('#resumeBtn')
        await pg.evaluate("()=>{__api.G.lvQ=[27];__api.openLevel();}");await look('level up');await pg.evaluate("()=>{__api.pick(0);__api.G.p.modules.top.lvl=1;for(let i=0;i<9&&__api.mode!=='play';i++)__api.pick(0);__api.G.lvQ=[28,29,30];__api.openLevel();}");await look('level up x3');await pg.evaluate("()=>{const a=__api,M=a.G.p.modules;a.pick(0);M.front=a.mkMod('harpoon');M.side=M.back=M.top=null;for(let i=0;i<60&&!document.querySelector('#cardList .cmb');i++){a.G.lvQ=[3];a.openLevel();}}");await look('module cards');await pg.evaluate("()=>{for(let i=0;i<9&&__api.mode!=='play';i++)__api.pick(0);}")
        await pg.evaluate("()=>{const G=__api.G;__api.setMode('play');G.rs.eat.scrap=300;G.p.totalXp=900;G.p.level=27;G.unlockMsg='New battlefields unlocked: Ironfield'+__api.tr(' and ')+'Millbrook Ridge.';G.cleared=true;__api.endRun(true);__api.endCine();}");await pg.wait_for_timeout(700);await look('results')
        miss=await pg.evaluate('()=>[...__api.trMiss]');places=await pg.evaluate('()=>__api.txt.MAPS.map(m=>m.name)')+['Greenvale','Ironfield','Ashlands','Frostmark','Sandreach'];bad+=['no translation: '+m for m in miss if not NAMES.search(m) and m not in places and not m.startswith('Ironfield') and not m in ('Brick','Greta')]
        await cx.close();bad+=['page error: '+e for e in errs]
        if Image and pics:
            n=4;rows=(len(pics)+n-1)//n;s=Image.new('RGB',(w*n,h*rows))
            for i,(k,im) in enumerate(pics): s.paste(im,((i%n)*w,(i//n)*h))
            k=min(1,2400/s.width);s.resize((int(s.width*k),int(s.height*k))).save(OUT/(f'{w}x{h}'+('' if lang=='en' else '-'+lang)+'.png'))
        return (w,h if lang=='en' else f'{h} {lang}',bad)
async def main():
    OUT.mkdir(parents=True,exist_ok=True);sz=[next((z for z in SIZES if a==f'{z[0]}x{z[1]}'),None) or tuple(map(int,a.split('x')))+(0,) for a in sys.argv[1:] if a!='pics' and '=' not in a] or (SIZES if LANGS==['en'] else [z for z in SIZES if z[:2] in ((568,320),(740,300),(844,390),(673,841),(1280,720))])
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']);sem=asyncio.Semaphore(6)
        R=await asyncio.gather(*[one(b,sem,*s,l) for s in sz for l in LANGS]);await b.close()
    n=0
    for w,h,bad in R:
        n+=len(bad);print(f'{w}x{h}:','ok' if not bad else f'{len(bad)} problems');[print('   ',x) for x in bad[:14]]
    print('all screens fit' if not n else f'{n} problems');sys.exit(1 if n else 0)
asyncio.run(main())
