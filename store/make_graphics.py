# Builds the Google Play graphics from the real game in headless Chromium (needs: pip install playwright && playwright install chromium)
# Usage: py -3 store/make_graphics.py
#   icons/icon-192.png, icons/icon-512.png, icons/maskable-512.png   PNG app icons (from store/icon-source.png, needs Pillow)
#   store/graphics/icon-512.png                                       Play listing icon
#   store/graphics/feature-1024x500.png                               Play feature graphic
#   store/graphics/screenshot-*.png                                   1920x1080 raw game screenshots (landscape, 16:9)
#   store/graphics/play-*.png                                         1920x1080 captioned store screenshots (upload these)
# Rerun it before release so the screenshots show the finished game.
import asyncio, base64, json, pathlib, urllib.parse
from playwright.async_api import async_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
OUT=ROOT/'store'/'graphics'
THREE=(ROOT/'node_modules/three/build/three.min.js').read_text()
ARGS=['--use-angle=d3d11','--ignore-gpu-blocklist','--enable-gpu'] # the real graphics card

async def icons(b):
    # App icons come from the artwork in store/icon-source.png (1024x1024)
    from PIL import Image
    src=Image.open(ROOT/'store'/'icon-source.png').convert('RGB')
    (ROOT/'icons').mkdir(exist_ok=True)
    for name,size in [('icon-192',192),('icon-512',512)]:
        src.resize((size,size),Image.LANCZOS).save(ROOT/'icons'/f'{name}.png')
    # maskable: fit the tank inside Android's safe circle (80% of the icon) on the background colour
    from PIL import ImageDraw, ImageFilter
    bg=Image.new('RGB',(1024,1024),(31,27,35)); s=int(1024*0.86)
    sm=src.resize((s,s),Image.LANCZOS)
    mask=Image.new('L',(s,s),0); ImageDraw.Draw(mask).rectangle([40,40,s-40,s-40],fill=255)
    bg.paste(sm,((1024-s)//2,(1024-s)//2),mask.filter(ImageFilter.GaussianBlur(30)))
    bg.resize((512,512),Image.LANCZOS).save(ROOT/'icons'/'maskable-512.png')
    (OUT/'icon-512.png').write_bytes((ROOT/'icons'/'icon-512.png').read_bytes())

async def game_page(b,w,h,dsf):
    pg=await b.new_page(viewport={'width':w,'height':h},device_scale_factor=dsf,is_mobile=True,has_touch=True)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.add_init_script("window.__SJ_TEST=a=>window.__api=a;localStorage.setItem('scrapjaw-v1',JSON.stringify({silver:4200,maps:['dust','iron','ash','ridge','frost','pines','dune','canyon','slag'],caps:['sarge','greta','rolf'],chassis:['standard','scout','bulwark'],crew:['riflemen','mortar'],mods:['broadside','drone','rockets','howitzer','booster','tesla','flamer','mines','turret','troops'],selMod:'rockets'}))")
    await pg.route('**/three.min.js',lambda r:r.fulfill(body=THREE,content_type='application/javascript'))
    await pg.goto((ROOT/'index.html').as_uri());await pg.wait_for_timeout(900)
    return pg,errs

# fast-forward helper: drive in loops, pick upgrade cards, never die
FF="""()=>{const a=__api;window.__ff=(secs,stop)=>{for(let i=0;i<secs*60;i++){if(a.mode==='play'){a.joy.dx=Math.cos(a.G.t*0.4);a.joy.dy=Math.sin(a.G.t*0.55);a.update(1/60);a.G.p.hp=Math.max(a.G.p.hp,a.G.p.maxHp*0.6);}
  else if(a.mode==='level'||a.mode==='boss'){if(stop)return a.mode;a.pick(Math.floor(Math.random()*2));}}return a.mode;};}"""
CLEAR="()=>{__api.endCine&&__api.endCine();__api.G.cine=null;for(let k=0;k<30&&__api.mode!=='play';k++)__api.pick(0);document.querySelectorAll('#banner,#hint').forEach(e=>e.style.visibility='hidden');__api.render();}"

async def screenshots(b):
    pg,errs=await game_page(b,960,540,2) # 1920x1080, inside the phone layout
    await pg.evaluate(FF)
    shots=[]
    async def snap(name):
        await pg.wait_for_timeout(450);p=OUT/f'screenshot-{name}.png';await pg.screenshot(path=str(p));shots.append(p.name)
    await pg.click('#startBtn');await pg.wait_for_timeout(900);await snap('6-world-map')
    await pg.click('#mapGo');await pg.wait_for_timeout(600)
    await pg.click('#bTabs button:has-text("Module")');await pg.wait_for_timeout(600);await snap('7-build')
    # Greenvale with fighting crew, drones and a full loadout
    await pg.evaluate("()=>{const a=__api;a.SAVE.selMap='dust';a.SAVE.selCrew='riflemen';a.startRun();const P=a.G.p;P.modules.side=a.mkMod('broadside');P.modules.back=a.mkMod('drone');P.modules.top=a.mkMod('turret');P.modules.back.extra=3;P.rank=1;__ff(40);}")
    # the picture people see first: clear weather and a proper fight
    await pg.evaluate('''()=>{const a=__api,G=a.G,P=G.p;for(let k=0;k<30&&a.mode!=='play';k++)a.pick(0);if(G.wx){G.wx.t=1e9;G.wx.k='none';}a.R3.eve=0;G.ents=G.ents.filter(e=>Math.hypot(e.x-P.x,e.y-P.y)>330);P.a=-.35;P.hp=P.maxHp;
      const put=(k,x,y,r)=>{const e=a.addEnt(k,P.x+x,P.y+y);e.x=P.x+x;e.y=P.y+y;e.a=r;e.ta=r;return e;};put('heavy',215,-75,2.8);put('tank',165,60,3.3);put('hut',-150,-70,.2);put('hut',-185,20,.5);put('depot',70,-150,0);
      for(const [x,y] of [[75,-30],[95,10],[80,45],[120,-55],[60,80],[-60,85],[-95,70]])put('grunt',x,y,Math.atan2(-y,-x));put('biker',-70,-95,.9);put('biker',20,115,-1.4);
      G.eb.length=0;a.explode(P.x+190,P.y+5,46,0,false,false);for(let i=0;i<9;i++){a.joy.dx=.9;a.joy.dy=-.3;a.update(1/60);a.render();}}''')
    await pg.evaluate(CLEAR);await snap('1-greenvale')
    await pg.evaluate("()=>{__api.setMode('play');__ff(60,true);}");await snap('5-upgrade-cards')
    # Frostmark boss fight
    await pg.evaluate("""()=>{const a=__api;a.SAVE.selMap='pines';a.SAVE.selChassis='bulwark';a.startRun();const G=a.G;__ff(20);for(let k=0;k<30&&a.mode!=='play';k++)a.pick(0);
      G.ents=G.ents.filter(e=>e.d.neutral);G.stage=3;G.stageT=74.9;G.bossSpawned=false;G.p.rank=1;G.p.tier=1;G.p.tline='a';
      for(let i=0;i<60*5;i++){if(a.mode!=='play'){a.pick(0);a.setMode('play');}a.joy.dx=Math.cos(i/50);a.joy.dy=Math.sin(i/40);a.update(1/60);G.p.hp=G.p.maxHp;}
      G.hazards&&(G.hazards.length=0);G.clouds&&(G.clouds.length=0);
      if(G.boss){G.boss.x=G.p.x+300;G.boss.y=G.p.y-40;G.boss.a=Math.PI;for(let i=0;i<40;i++){a.update(1/60);G.p.hp=G.p.maxHp;}G.wx&&(G.wx.t=1e9);const P=G.p;P.a=-.3;G.boss.x=P.x+190;G.boss.y=P.y-55;G.boss.a=G.boss.ta=2.85;G.cam.x=(G.boss.x+P.x)/2;G.cam.y=(G.boss.y+P.y)/2;}}""")
    await pg.evaluate(CLEAR);await pg.wait_for_timeout(300)
    await pg.evaluate('''()=>{const a=__api,G=a.G,P=G.p,b=G.boss;G.strikes.length=0;G.ents=G.ents.filter(e=>e===b||Math.hypot(e.x-P.x,e.y-P.y)>200);P.a=-.3;P.hp=P.maxHp;b.x=P.x+195;b.y=P.y-60;b.a=b.ta=b.tu=2.75;G.cam.x=P.x+80;G.cam.y=P.y-30;a.explode(P.x+70,P.y+95,40,0,false,false);b.flash=0;a.render();a.setMode('gal');}''')
    await snap('2-snow-boss')
    # Ashlands with troops, escort and rockets
    await pg.evaluate("""()=>{const a=__api;a.SAVE.selMap='ash';a.SAVE.selChassis='scout';a.startRun();const P=a.G.p;
      P.modules.side=a.mkMod('troops');P.modules.back=a.mkMod('escort');P.modules.top=a.mkMod('missiles');P.modules.side.t=0;__ff(35);}""")
    await pg.evaluate(CLEAR);await snap('3-ashlands')
    # Sandreach, a richer loadout
    await pg.evaluate("""()=>{const a=__api;a.SAVE.selMap='dune';a.SAVE.selChassis='standard';a.startRun();const P=a.G.p;
      P.modules.side=a.mkMod('saws');P.modules.back=a.mkMod('catapult');P.modules.top=a.mkMod('tesla');a.G.p.rank=1;__ff(38);}""")
    await pg.evaluate(CLEAR);await snap('8-desert')
    # Overtime at night
    await pg.evaluate("""()=>{const a=__api;a.SAVE.selMap='dust';a.SAVE.selChassis='standard';a.startRun();const G=a.G;__ff(25);for(let k=0;k<30&&a.mode!=='play';k++)a.pick(0);
      G.stage=4;G.overtime=true;G.otT=0;G.otNext=30;G.bossSpawned=true;G.p.rank=3;G.p.tier=3;G.p.tline='s';__ff(25);}""")
    await pg.evaluate(CLEAR);await pg.wait_for_timeout(1200);await snap('4-overtime')
    await pg.close();return errs,shots

CAPTIONS=[ # (raw screenshot, store file, headline, sub line) in upload order
  ('1-greenvale','1','Eat the battlefield','Swallow scrap, soldiers and huts to grow your tank'),
  ('2-snow-boss','2','Twenty-eight historic bosses','From the KV-2 to the Maus and the Schwerer Gustav'),
  ('3-ashlands','3','Build a rolling fortress','Bolt on rockets, drones, troops and missiles'),
  ('8-desert','4','Five regions to conquer','Farmland, foundry, ashlands, snow and desert'),
  ('7-build','5','Your tank, your way','Chassis, captain, crew, modules, camouflage and flags'),
  ('5-upgrade-cards','6','Upgrade at every level','A new choice of cards each time you level up'),
  ('4-overtime','7','Endless Overtime','Night falls, mortars rain, the silver keeps coming'),
  ('6-world-map','8','Fifteen battlefields','Each region has its own enemies and weather'),
]
async def captioned(b):
    pg=await b.new_page(viewport={'width':1920,'height':1080})
    made=[]
    for raw,num,head,sub in CAPTIONS:
        src='data:image/png;base64,'+base64.b64encode((OUT/f'screenshot-{raw}.png').read_bytes()).decode()
        await pg.set_content(f"""<html><head><link href="https://fonts.googleapis.com/css2?family=Black+Ops+One&family=Barlow+Condensed:wght@600&display=swap" rel="stylesheet">
<style>body{{margin:0;width:1920px;height:1080px;overflow:hidden;background:radial-gradient(ellipse at 50% 0%,#3b3326,#1e1922 70%);font-family:'Barlow Condensed',sans-serif}}
.st{{position:absolute;left:0;right:0;top:0;height:14px;background:repeating-linear-gradient(-45deg,#f0b429 0 22px,#1e1922 22px 44px)}}
h1{{position:absolute;top:34px;left:0;right:0;margin:0;text-align:center;font:84px 'Black Ops One',sans-serif;color:#f3ead7;text-shadow:0 5px 0 #0e0c10;letter-spacing:1px}}
p{{position:absolute;top:132px;left:0;right:0;margin:0;text-align:center;font-weight:600;font-size:40px;color:#f0b429}}
img{{position:absolute;left:{(1920-1540)//2}px;top:196px;width:1540px;height:866px;border-radius:26px;border:6px solid #0e0c10;box-shadow:0 18px 50px rgba(0,0,0,.6)}}</style></head>
<body><div class=st></div><h1>{head}</h1><p>{sub}</p><img src="{src}"></body></html>""",wait_until='networkidle')
        await pg.evaluate('document.fonts.ready');await pg.wait_for_timeout(200)
        name=f'play-{num}-{raw.split("-",1)[1]}.png';await pg.screenshot(path=str(OUT/name));made.append(name)
    await pg.close();return made

async def feature(b):
    pg,errs=await game_page(b,1024,500,1)
    await pg.evaluate("""()=>{const api=__api;api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p,R3=api.R3;G.ents=G.ents.filter(e=>e.d.neutral);G.spawnT=1e9;api.render();R3.player.root.visible=false;
      const M=(f,s,b,t)=>({front:api.mkMod(f),side:s&&api.mkMod(s),back:b&&api.mkMod(b),top:t&&api.mkMod(t)});
      [['amx13_105',M('autocannon','rockets','booster',null),-130,40],['t54',M('cannon','broadside','drone','turret'),0,0],['is3',M('cannon','smoke','escort','howitzer'),135,40]].forEach(([id,mods,dx,dz])=>{
        const m=api.tankMesh3D(api.TANKS[id],mods,'');m.root.position.set(P.x+dx+60,0,P.y+dz);m.root.rotation.y=-0.35;m.root.scale.set(34,34,34);R3.scene.add(m.root);});
      G.cam.x=P.x;G.cam.y=P.y+10;R3.d=300;api.render();R3.d=300;api.render();
      document.querySelectorAll('#hud,#banner,#hint').forEach(e=>e.style.display='none');
      const t=document.createElement('div');t.innerHTML='<div style="font:72px \\'Black Ops One\\',sans-serif;color:#f3ead7;text-shadow:0 5px 0 #1d1a12,0 0 24px rgba(0,0,0,.6);line-height:1">SCRAPJAW</div><div style="font:600 30px \\'Barlow Condensed\\',sans-serif;color:#f3ead7;text-shadow:0 2px 6px #000;margin-top:8px">Drive a tank that eats the battlefield.</div>';
      t.style.cssText='position:fixed;left:44px;top:46px;z-index:99;display:flex;align-items:center;gap:22px';document.body.appendChild(t);}""")
    # the app icon as a badge in front of the title
    logo='data:image/png;base64,'+base64.b64encode((ROOT/'icons'/'icon-512.png').read_bytes()).decode()
    await pg.evaluate("""src=>{const t=document.body.lastElementChild,w=document.createElement('div');while(t.firstChild)w.appendChild(t.firstChild);
      const i=new Image();i.src=src;i.style.cssText='width:132px;height:132px;border-radius:30px;border:5px solid #1d1a12;box-shadow:0 8px 22px rgba(0,0,0,.55)';t.append(i,w);}""",logo)
    await pg.wait_for_timeout(700);await pg.screenshot(path=str(OUT/'feature-1024x500.png'))
    await pg.close();return errs

async def main():
    OUT.mkdir(parents=True,exist_ok=True)
    async with async_playwright() as p:
        b=await p.chromium.launch(channel='chromium',args=ARGS)
        await icons(b)
        e1,shots=await screenshots(b)
        e2=await feature(b)
        play=await captioned(b)
        await b.close()
    print('icons, feature graphic and screenshots:',', '.join(shots))
    print('captioned store screenshots:',', '.join(play))
    print('page errors:',(e1+e2) or 'none')
asyncio.run(main())
