# Checks the translations: every line of LANG_SRC is complete, and every text in the game's tables has one. How they fit: tests/screens.py lang=all
# Usage: py -3 tests/lang.py
import asyncio, pathlib, re, sys
from playwright.async_api import async_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent;sys.stdout.reconfigure(encoding='utf8',errors='replace');bad=[]
def ok(c,t):
    print('ok  ' if c else 'FAIL',t)
    if not c: bad.append(t)
TEXTS="""()=>{const X=__api.txt,out=new Set(),add=v=>{if(typeof v==='string'&&/[A-Za-z]{2}/.test(v))out.add(v);};
 for(const [k,T] of Object.entries(X)){if(k==='MASTERY'){for(const m of Object.values(T))for(const w of ['p','a'])m[w].forEach(add);continue;}if(k==='COMBOS'){for(const c of Object.values(T)){add(c[2]);add(c[3]);}continue;}
  if(k==='HOW'){T.forEach(h=>{add(h[1]);add(h[2]);});continue;}if(k==='DECOR'){for(const d of Object.values(T)){add(d.name);add(d.none);d.items.forEach(i=>{add(i.name);add(i.desc);});}continue;}
  if(Array.isArray(T)&&typeof T[0]==='string'||k==='G_TAB'||k==='SLOT_NAME'){Object.values(T).forEach(add);continue;}
  for(const o of Object.values(T))for(const f of ['name','desc','perk','tip','pw','sn','an'].concat(/DAILY|MILE/.test(k)?['t']:[]))if(!(k==='MAPS'&&f==='name'))add(o[f]);}
 return [...out];}"""
async def main():
    src=(ROOT/'index.html').read_text(encoding='utf8');src=re.search(r'const LANG_SRC=`\n(.*?)\n`',src,re.S)[1].split('\n');keys=[l.split('|')[0] for l in src]
    ok(all(l.count('|')==4 and all(c.strip() for c in l.split('|')) for l in src),f'{len(src)} lines, all with five languages')
    ok(len(set(keys))==len(keys),'no text twice: '+', '.join({k for k in keys if keys.count(k)>1}))
    ph=lambda c:sorted(set(re.findall(r'\{\d\}',c)));w=[l.split('|')[0] for l in src if len({tuple(ph(c)) for c in l.split('|')})>1];ok(not w,'the same {0} parts in every language '+str(w[:5]))
    num=lambda c:set(re.findall(r'\d+',re.sub(r'(?<=\d)[.,\u202f ](?=\d)','',re.sub(r'\{\d\}|360°|(19)?[78]0(s|er|-ih|\b(?!%))','',c))));w=[l for l in src if any(num(c)!=num(l.split('|')[0]) for c in l.split('|'))];ok(not w,'the same numbers in every language');[print('    ',x[:230]) for x in w]
    ok(not re.search('[\u0400-\u04ff]','\n'.join(src)),'Serbian is in Latin letters')
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for loc,want in (('sr-RS','sr'),('de-AT','de'),('pt-BR','en')):
            c=await b.new_context(locale=loc);g=await c.new_page();errs=[];g.on('pageerror',lambda e:errs.append(str(e)));await g.add_init_script('window.__SJ_TEST=a=>window.__api=a')
            await g.goto((ROOT/'index.html').as_uri());await g.wait_for_timeout(400);got=await g.evaluate('document.documentElement.lang');ok(got[:2]==want and not errs,f'a {loc} phone starts in {want}')
            if want=='en': ok(await g.inner_text('#startBtn')=='Play','English stays as it is')
            if want=='sr':
                ok(await g.inner_text('#startBtn')=='Igraj','the title is Serbian')
                T=await g.evaluate(TEXTS);miss=await g.evaluate('T=>{const m=__api.trMiss;m.clear();T.forEach(__api.tr);return [...m];}',T);miss=[m for m in miss if not re.search(r'[A-Z]+-?\d',m) and m not in NAMES]
                ok(not miss,f'{len(T)} texts in the game tables, all translated');[print('    ',m) for m in miss]
                for a,x in (('Combo with Side SMGs: Meat Grinder','Kombo sa: Bočni automati. Mlin za meso'),('1200 silver','1200 srebra'),('The flag of the Netherlands.','Zastava: Holandija.'),('Destroyed in stage 2 of 4. You earned 50 silver plus 80 from quests.','Tenk uništen u etapi 2 od 4. Tvoja zarada: 50 srebra i još 80 od zadataka.')):
                    r=await g.evaluate('t=>__api.tr(t)',a);ok(r==x,f'{a} -> {r}')
                await g.click('#setBtn');await g.click('#setLang button:nth-child(5)');ok(await g.inner_text('#startBtn')=='Jouer','French at a tap');await g.click('#setLang button:nth-child(1)');ok(await g.inner_text('#startBtn')=='Play' and await g.inner_text('#settings h2')=='Settings','and back to English')
                await g.click('#setLang button:nth-child(4)');await g.reload();await g.wait_for_timeout(400);ok(await g.inner_text('#startBtn')=='Jugar','the choice is kept after a restart')
            await c.close()
        await b.close()
    print('all good' if not bad else f'{len(bad)} failed');sys.exit(1 if bad else 0)
# real vehicles and names that stay as they are
NAMES={'Greenvale','Ironfield','Frostmark','Sandreach','Ashlands','Karl-Gerät','Maus','Churchill Crocodile','Sherman Crab','Sturmtiger','Tortoise','Schwerer Gustav','Centurion','Kranvagn','Chieftain','Panhard EBR','Panzerwerfer 42','Leopard 1','Strv 103','Scrapjaw'}
asyncio.run(main())
