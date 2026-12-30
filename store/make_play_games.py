# Achievements and leaderboards for Google Play Games: the import file for Play Console and the leaderboard icons.
# Steps come from the game itself (AWARDS), so they can't drift apart. Run: py -3 store/make_play_games.py  -> store/play-games/
# Google's rules: 512x512 icons with nothing in the corners, 5 to 200 points each in steps of 5, 2,000 in all, no commas in texts.
import asyncio, csv, io, json, pathlib, zipfile
from playwright.async_api import async_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent; OUT=ROOT/'store'/'play-games'
# id: name, description, points, icon, color
A=dict(
 x_boss=('First Fortress Down','Destroy a boss',10,'skull','#a8542f'),
 m_dust=('Greenvale Is Ours','Clear Greenvale',25,'tree','#5f8a3f'),
 m_scrap=('Scrap Diet','Eat 300 scrap',15,'tooth','#8a6a2e'),
 m_level=('Big Appetite','Reach level 20 in one run',25,'chev','#4f7f96'),
 m_soldiers=('Infantry Buffet','Eat 1000 soldiers',40,'troops','#7a5a34'),
 m_bosses=('Fortress Breaker','Destroy 10 bosses',30,'flag','#8a2f2a'),
 m_mines=('Minefield Manager','Get Mine Dropper to level 10 in one run',40,'mines','#4c5138'),
 m_flamer=('Hot Flanks','Get Side Flamers to level 10 in one run',40,'flamer','#b8452e'),
 m_broadside=('Lead Curtain','Get Side SMGs to level 10 in one run',40,'broadside','#5b7487'),
 m_turret=('Second Opinion','Get Auto Turret to level 10 in one run',40,'turret','#6d5a94'),
 m_iron=('Foundry Shut Down','Clear Ironfield',40,'gear','#6b6f63'),
 m_frost=('Cold Start','Clear Frostmark',40,'speed','#4f8fae'),
 m_dune=('Sand in the Gears','Clear Sandreach',50,'steer','#b98a3a'),
 m_ash=('Fireproof','Clear Ashlands',60,'nitro','#7a3324'),
 m_tanks=('Tank for Breakfast','Destroy 100 tanks in total',40,'escort','#5a6b3f'),
 m_kills=('Rolling Thunder','Destroy 2500 enemies',40,'tesla','#6a4a7a'),
 m_kills5k=('Nothing Left Standing','Destroy 5000 enemies',70,'ram','#8a2f4a'),
 m_orders=('Yes Commander','Complete 25 orders',50,'radio','#3f6f5f'),
 m_trains=('End of the Line','Stop 5 supply trains',40,'x','#35607d'),
 m_minis=('Pest Control','Destroy 12 mini-bosses',50,'scope','#8f5a2a'),
 m_golds=('Gold Rush','Catch 5 golden trucks',40,'coin','#a87a1e'),
 x_level30=('Heavyweight','Reach level 30 in one run',50,'armor','#46586b'),
 x_wins=('Road Veteran','Clear a map 10 times',60,'star','#6f8a2f'),
 x_plots=('Whole Map Eater','Clear all fifteen battlefields',100,'map','#2f6f7a'))
B=dict(gold=('Most Gold in One Run','coin','#a87a1e'),time=('Longest Run','clock','#4f7f96'),level=('Highest Level','chev','#5f8a3f'),kills=('Enemies Destroyed','skull','#8a2f2a'))
ART="""([ic,col,cup])=>{const s=__api.svgIcon(ic).replace(/^<svg[^>]*>/,'').replace(/<\\/svg>$/,''),teeth=[...Array(cup?0:16)].map((_,i)=>`<rect x="-20" y="-238" width="40" height="46" rx="8" transform="rotate(${i*22.5})"/>`).join('');
document.body.innerHTML=`<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="-256 -256 512 512" style="position:fixed;left:0;top:0;z-index:99999"><g fill="#e8ad2c" stroke="#15130e" stroke-width="12">${teeth}</g><circle r="206" fill="#e8ad2c" stroke="#15130e" stroke-width="14"/><circle r="172" fill="${col}" stroke="#15130e" stroke-width="12"/><path d="M-121 121A172 172 0 0 0 121-121z" fill="#000" opacity=".14"/>
<g transform="translate(-120 -120) scale(10)" fill="none" stroke="#15130e" stroke-width="3.4" stroke-linejoin="round" stroke-linecap="round">${s}</g><g transform="translate(-120 -120) scale(10)" fill="none" stroke="#f6ecd4" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round">${s}</g></svg>`;document.documentElement.style.background=document.body.style.background='transparent';}"""
async def main():
    OUT.mkdir(exist_ok=True)
    async with async_playwright() as p:
        b=await p.chromium.launch();g=await b.new_page(viewport=dict(width=512,height=512));await g.add_init_script('window.__SJ_TEST=a=>window.__api=a')
        await g.route('**/three.min.js',lambda r:r.abort());await g.goto((ROOT/'index.html').as_uri());await g.wait_for_timeout(500)
        W=await g.evaluate('__api.AWARDS.map(a=>[a.id,a.n,!!a.run])')
        assert {w[0] for w in W}==set(A),{w[0] for w in W}^set(A)
        assert all(v[2]%5==0 and 5<=v[2]<=200 for v in A.values()) and sum(v[2] for v in A.values())<=2000
        assert len({v[0] for v in A.values()})==len(A) and not any(',' in v[0]+v[1] for v in A.values())
        async def icon(name,ic,col,cup=False):
            await g.evaluate(ART,[ic,col,cup]);await g.wait_for_timeout(60);f=OUT/(name+'.png');await g.screenshot(path=str(f),omit_background=True);return f
        n={w[0]:(w[1],w[2]) for w in W};meta=io.StringIO();maps=io.StringIO();m=csv.writer(meta,lineterminator='\n');k=csv.writer(maps,lineterminator='\n')
        with zipfile.ZipFile(OUT/'achievements.zip','w',zipfile.ZIP_DEFLATED) as z:
            for i,(a,(name,desc,pts,ic,col)) in enumerate(A.items()):
                steps,run=n[a];inc=steps>1 and not run
                m.writerow([name,desc,inc,steps if inc else '','Revealed',pts,i+1]);k.writerow([name,a+'.png'])
                f=await icon(a,ic,col);z.write(f,f.name);f.unlink()
            z.writestr('AchievementsMetadata.csv',meta.getvalue());z.writestr('AchievementsIconsMappings.csv',maps.getvalue())
        for a,(name,ic,col) in B.items(): await icon('board_'+a,ic,col,True)
        await b.close()
    print(meta.getvalue(),sum(v[2] for v in A.values()),'points')
if __name__=='__main__': asyncio.run(main())
