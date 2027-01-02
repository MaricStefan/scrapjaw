// Headless smoke test: runs full game runs with stubbed DOM/WebGL and real three.js math.
// Usage: npm install && npm test
// The suite runs as independent parts in parallel: npm test starts them all, SJ_PART=n runs one alone.
const PARTS=6,PART=+process.env.SJ_PART||0,IN=n=>PART===n;
if(!PART){const {spawn}=require('child_process');let left=PARTS,bad=0;
 for(let n=1;n<=PARTS;n++){let out='';const c=spawn(process.execPath,[__filename],{env:{...process.env,SJ_PART:n}});c.stdout.on('data',d=>out+=d);c.stderr.on('data',d=>out+=d);
  c.on('close',code=>{console.log('=== part '+n+(code?' FAILED':' ok')+'\n'+out.trimEnd());if(code)bad++;if(!--left){console.log(bad?bad+' part(s) FAILED':'all '+PARTS+' parts ok');process.exitCode=bad?1:0;}});}
 return;}
const fs=require('fs');const assert=require('assert');
const html=fs.readFileSync(require('path').join(__dirname,'..','index.html'),'utf8');
const src='(()=>{'+html.split(/<script>\r?\n\(\(\)=>\{/)[1].split('</script>')[0];
const mkStub=()=>{const f=function(){return mkStub();};return new Proxy(f,{get(t,k){
  if(k==='getBoundingClientRect')return()=>({width:390,height:800});
  if(k===Symbol.toPrimitive)return()=>0;
  if(k==='classList')return {add(){},remove(){},toggle(){},contains(){return false}};
  if(k==='style')return {setProperty(){}};
  if(k in t)return t[k];
  return mkStub();},set(t,k,v){t[k]=v;return true;}});};
const els={};
global.document={querySelector:s=>els[s]||(els[s]=mkStub()),createElement:()=>mkStub(),createTextNode:()=>mkStub(),addEventListener(){},hidden:false,documentElement:{}};
global.Path2D=function(){};
global.getComputedStyle=()=>({getPropertyValue:()=>'#888'});
global.matchMedia=()=>({addEventListener(){},matches:false});
global.localStorage={_d:{},getItem(k){return this._d[k]||null},setItem(k,v){this._d[k]=v}};
global.addEventListener=()=>{};global.performance={now:()=>Date.now()};
global.requestAnimationFrame=()=>{};global.setTimeout=f=>{f();return 0;};
let api;let T0=Date.now();
class FakeAC{constructor(){this.state='running';this.sampleRate=100;this.destination=mkStub();}get currentTime(){return (Date.now()-T0)/1000;}
 createGain(){return mkStub()}createOscillator(){return mkStub()}createBiquadFilter(){return mkStub()}createBufferSource(){return mkStub()}createDynamicsCompressor(){return mkStub()}createConvolver(){return mkStub()}createWaveShaper(){return mkStub()}
 createBuffer(){return {getChannelData:()=>new Float32Array(200)}}resume(){}}
let ivs=[];global.setInterval=f=>{ivs.push(f);return ivs.length};global.clearInterval=()=>{};
const THREE=require('three');class FakeRen{constructor(){this.domElement={style:{},remove(){}};this.shadowMap={};this.calls=0;}setPixelRatio(){}setSize(){}setRenderTarget(){}readRenderTargetPixels(){}render(s,c){this.calls++;s.updateMatrixWorld();c.updateMatrixWorld();}}
THREE.WebGLRenderer=FakeRen;global.screen={width:390,height:800};
global.window={__SJ_TEST:a=>api=a,AudioContext:FakeAC,THREE,devicePixelRatio:2};
eval(src);api.audioInit&&api.audioInit();
// --- old saves keep working (shape from before quests existed) ---
api.setDate('2026-10-14T12:00:00');
api.setSave({silver:500,mods:['plow'],caps:['sarge','greta'],maps:['dust','iron'],cleared:{dust:true},settings:{sound:false},selMap:'iron',selCap:'greta',runs:5,stage:4,level:18,wins:1});
{const S=api.SAVE;assert.strictEqual(S.selMap,'iron');assert.strictEqual(S.selCap,'greta');assert.strictEqual(S.settings.sound,false);assert.strictEqual(S.settings.music,true);
 assert.deepStrictEqual(S.best,{time:0,gold:0,bosses:0});assert.ok(S.daily&&S.ms&&S.ms.prog&&S.ms.done);
 api.openGarage();api.renderGarage();
 assert.strictEqual(S.daily.ids.length,3);assert.strictEqual(new Set(S.daily.ids).size,3);
 assert.ok(S.ms.done.m_dust,'Greenvale already cleared -> milestone done on garage open');assert.strictEqual(S.silver,800);assert.ok(!S.ms.done.m_iron);}
// --- dailies rotate by date and are stable within a day ---
{const a=api.SAVE.daily.ids.join();api.ensureDaily();assert.strictEqual(api.SAVE.daily.ids.join(),a);
 api.setDate('2026-10-15T08:00:00');assert.ok(api.ensureDaily());const b=api.SAVE.daily.ids.join();assert.strictEqual(api.SAVE.daily.date,'2026-10-15');
 let differs=false;for(let d=16;d<22;d++){api.setDate('2026-10-'+d+'T08:00:00');api.ensureDaily();if(api.SAVE.daily.ids.join()!==b)differs=true;}assert.ok(differs,'dailies rotate');
 api.setDate('2026-10-14T12:00:00');api.ensureDaily();}
// --- a killed app keeps quest progress from its last snapshot ---
{api.SAVE.selMap='dust';api.startRun();const G=api.G;G.rs.eat.scrap=40;G.p.kills=7;api.snapshotRun();
 const raw=JSON.parse(localStorage.getItem('scrapjaw-v1'));assert.ok(raw.pendingRun);const before=api.SAVE.ms.prog.m_scrap||0;
 api.setSave(raw);assert.strictEqual(api.SAVE.ms.prog.m_scrap,before+40);assert.ok(!api.SAVE.pendingRun);}
// fresh save for the gameplay runs
api.setSave({});api.setDate(null);
function run(map,cap,god){
  api.SAVE.selMap=map;api.SAVE.selCap=cap;api.openGarage();api.renderGarage();api.startRun();
  let t=0;
  for(let i=0;i<60*700;i++){
    const G=api.G;
    if(api.mode==='play'){api.joy.dx=Math.cos(t*0.3);api.joy.dy=Math.sin(t*0.5);api.update(1/60);t+=1/60;if(i%20===0){api.render();ivs.forEach(f=>f());}
      if(god){G.p.hp=Math.max(G.p.hp,G.p.maxHp*0.5);if(G.boss)G.boss.hp-=3;}}
    else if(api.mode==='level'||api.mode==='boss')api.pick(Math.floor(Math.random()*3));
    else break;
  }
  const G=api.G;const e=G.rs.eat,k=G.rs.kill;
  assert.ok(['over','title','garage'].includes(api.mode)||t>0);assert.ok(!G.rs.on||api.mode==='play','run stats closed at end');
  console.log('  eaten',JSON.stringify(e),'killed',JSON.stringify(k),'gold',Math.floor(G.p.totalXp),'quests',G.qDone.map(q=>q.id).join('/')||'-');
  console.log(map,cap,'t',t.toFixed(0),'stage',G.stage,'bosses',G.bossKills,'lvl',G.p.level,'silver',api.SAVE.silver,'maps',api.SAVE.maps.join('/'));
}
// natural difficulty (no god) on dustbowl, autopilot circles
if(IN(1))for(let k=0;k<6;k++)run('dust','sarge',false);
// god runs to test unlock flow
if(IN(2))run('dust','sarge',true);
api.SAVE.silver=5000;
for(const c of ['greta','rolf','sid','ida','lou'])api.SAVE.caps.push(c);
api.SAVE.mods.push('plow','flamer','drone','tesla','layer');
if(IN(2))run('iron','lou',true);if(IN(5))run('ash','ida',true);if(IN(1))run('ash','sid',false);if(IN(1))run('iron','greta',false);
if(!IN(1)&&!IN(2)&&!IN(5)){api.SAVE.maps=api.MAPS.map(m=>m.id);api.SAVE.runs=api.SAVE.runs||1;}
// the checks below set up exact situations, so they start on a calm field: no barrels, orders, weather or rampage unless a test asks for them
{const go=api.startRun;api.startRun=()=>{go();calm();};}
function calm(){const G=api.G;G.barrels=[];G.marks=[];G.orderQ=[];G.wxAt=G.barT=G.rageCd=1e9;}
// --- quests complete, pay out and unlock the Turret Layer ---
if(IN(3)){const S=api.SAVE;const silver0=S.silver;
 api.SAVE.selMap='dust';api.startRun();const G=api.G;
 S.ms.done.m_mines=false;S.ms.prog.m_mines=0;S.mods=S.mods.filter(m=>m!=='layer');G.p.modules.back={...G.p.modules.back,id:'mines',lvl:10}; // earlier random runs may have finished it already
 const got=api.checkQuests(true);assert.ok(got.some(q=>q.id==='m_mines'),'mine dropper milestone');assert.ok(S.mods.includes('layer'));
 api.endRun('quit');assert.ok(G.qDone.some(q=>q.id==='m_mines'));assert.ok(S.silver>=silver0);
 assert.ok(S.best.time>0||G.t===0);const runs=S.runs;
 // done quests never pay twice
 api.startRun();api.checkQuests(true);assert.ok(!api.G.qDone.some(q=>q.id==='m_mines'));api.endRun('quit');assert.strictEqual(S.runs,runs+1);}
// --- the Turret Layer plants sentries that shoot ---
if(IN(3)){api.SAVE.selMap='dust';api.startRun();const G=api.G;const P=G.p;
 P.modules.back={id:'layer',lvl:1,dmg:9,cd:5,range:300,radius:0,shots:1,extra:1,t:0,act:0,ab:{cd:14,t:0,pow:0}};
 let shots=0,maxS=0;for(let i=0;i<60*40;i++){if(api.mode==='play'){api.joy.dx=Math.cos(i/90);api.joy.dy=Math.sin(i/70);const n=G.pb.length;api.update(1/60);maxS=Math.max(maxS,G.sentries.length);if(G.pb.length>n)shots++;P.hp=P.maxHp;if(i%30===0)api.render();}else if(api.mode==='level'||api.mode==='boss')api.pick(0);}
 assert.ok(maxS>=2&&maxS<=P.modules.back.extra+1,'sentry cap '+maxS);assert.ok(shots>0);api.render();
 console.log('turret layer: max sentries',maxS,'fx',api.R3.fx.sentry.count);api.endRun('quit');}
// --- module abilities: every one fires, goes on cooldown, and its cards apply ---
if(IN(3)){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p;
 for(let i=0;i<60*25;i++){if(api.mode==='play'){api.joy.dx=1;api.joy.dy=0.3;api.update(1/60);P.hp=P.maxHp;}else api.pick(0);}
 const slotOf=Object.fromEntries(Object.entries(api.MODS).map(([k,d])=>[k,d.slot]));
 api.setMode('play');assert.ok(!api.useAbility('front')&&!api.upgradePool().some(c=>c.t==='Main Gun'&&/ability/.test(JSON.stringify(c.s(1)))),'Main Gun has no ability');
 for(const id in api.AB){if(api.AB[id].none)continue;
   G.arts=[]; // a chest opened along the way may shorten cooldowns
   api.setMode('play');const slot=slotOf[id];P.modules[slot]=api.mkMod(id,P.wdm);
   let foe=G.ents.find(e=>!e.d.neutral&&!e.d.boss&&!e.dead);
   if(!foe){foe={type:'tank',d:{hp:9999,r:16,spd:0,stat:1,contact:0},hp:9999,max:9999,r:16,a:0,ta:0,t:99,slow:0,hit:0,flash:0,dead:false,st:'walk',pt:2,spin:0,t2:0,t3:0};G.ents.push(foe);} // every ability needs something to hit
   foe.x=P.x+Math.cos(P.a)*90;foe.y=P.y+Math.sin(P.a)*90;
   if(id==='drone')for(let i=0;i<10;i++)api.update(1/60);
   while(api.mode!=='play'){api.pick(0);api.setMode('play');} // a level-up may have popped up meanwhile
   assert.ok(api.useAbility(slot),id+' ability fires');assert.strictEqual(P.modules[slot].ab.t,api.AB[id].cd,id+' on cooldown');
   assert.ok(!api.useAbility(slot),id+' cannot fire while cooling');
   for(let i=0;i<120;i++){if(api.mode!=='play')api.pick(0);api.setMode('play');api.update(1/60);P.hp=P.maxHp;}
   const m=P.modules[slot],pool=api.upgradePool().filter(c=>c.t===api.AB[id].name);assert.strictEqual(pool.length,2,id+' has cooldown + power cards');
   const cd0=m.ab.cd,pw0=m.ab.pow;pool[0].ap(1);pool[1].ap(1);assert.ok(m.ab.cd<cd0&&m.ab.pow===pw0+1,id+' cards apply'); // a level-up may have taken one already
   api.render();
 }
 console.log('abilities ok:',Object.keys(api.AB).join(' '));api.endRun('quit');}
// --- garrisons burst open when you drive close; the Swarm rushes weak enemies before the boss ---
if(IN(3)){api.SAVE.selMap='dust';api.startRun();for(let k=0;k<6&&!api.G.ents.some(e=>e.garrison);k++)api.startRun(); // about 1 run in 18 starts with no garrison
 const G=api.G,P=G.p;G.t=10;
 const hut=G.ents.find(e=>e.type==='hut');assert.ok(G.ents.some(e=>e.garrison),'some buildings are garrisoned');
 hut.garrison=5;hut.x=P.x+150;hut.y=P.y;const before=G.ents.filter(e=>!e.d.neutral).length;api.update(1/60);
 assert.strictEqual(hut.garrison,0,'garrison opens');assert.ok(G.ents.filter(e=>!e.d.neutral).length>=before+5,'soldiers pour out');api.render();
 G.ents=G.ents.filter(e=>e.d.neutral);G.stageT=54;let sawSwarm=false,spawned=0;const seen=new Set();
 for(let i=0;i<60*14;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}api.update(1/60);P.hp=P.maxHp;if(G.swarm)sawSwarm=true;
   for(const e of G.ents)if(!e.d.neutral&&!seen.has(e)){seen.add(e);if(G.swarm)spawned++;}}
 assert.ok(sawSwarm&&!G.swarm,'swarm starts and ends');assert.ok(spawned>=20,'swarm spawns lots of enemies: '+spawned);
 console.log('garrison + swarm ok: swarm spawned',spawned);api.endRun('quit');}
// --- health crates heal a flat amount that grows per boss killed ---
if(IN(3)){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p;const heal=()=>{P.hp=1;G.crates=[{x:P.x,y:P.y}];api.update(1/60);return Math.round(P.hp-1);};
 const h0=heal();G.bossKills=2;P.maxHp=500;const h2=heal();assert.strictEqual(h0,30);assert.strictEqual(h2,80,'crate heals 30 + 25 per boss');console.log('crates ok:',h0,h2);
 // nothing is used up while the hull is at 95% or more
 for(const [hp,taken] of [[1,0],[.96,0],[.95,0],[.94,1]]){P.hp=P.maxHp*hp;G.ents=[];G.crates=[{x:P.x,y:P.y}];G.drops=[{x:P.x,y:P.y,kind:'repair',life:9}];const h=P.hp;api.update(1/60);assert.strictEqual(G.crates.length,1-taken,'crate at '+hp);if(!taken){assert.strictEqual(G.drops.length,1,'repair drop at '+hp);assert.ok(P.hp<=h+.5);}else assert.ok(P.hp>h);}
 G.crates=[];G.drops=[{x:P.x,y:P.y,kind:'magnet',life:9}];P.hp=P.maxHp;api.update(1/60);assert.strictEqual(G.drops.length,0,'a magnet works at full hull');api.endRun('quit');}
// --- level-ups: at most one stop per gap, and a bundled card gives every upgrade on it ---
if(IN(3)){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p;G.spawnT=G.helperT=1e9;G.lvQ=[2];api.update(1/60);assert.strictEqual(api.mode,'play','the first card waits a little');
 G.pickT=0;G.lvQ=[2,3,4,5];api.update(1/60);assert.strictEqual(api.mode,'level');assert.deepStrictEqual([...G.lvQ],[2,4,5],'the module level goes first');api.pick(0);assert.strictEqual(api.mode,'play','one pick, then back to driving');
 api.update(1/60);assert.strictEqual(api.mode,'play');G.pickT=0;api.update(1/60);assert.strictEqual(G.lvQ.length,0,'three levels in one card');const b0=P.bulk,sum=()=>JSON.stringify([P.maxHp,P.spdMult,P.magnet,P.armor,P.ramDmg,P.nitroMax,Object.values(P.modules).map(m=>m&&[m.dmg,m.cd,m.lvl,m.extra,m.shots,m.ab])]);const s0=sum();api.pick(1);assert.notStrictEqual(sum(),s0);assert.strictEqual(api.mode,'play');
 console.log('level gaps ok');api.endRun('quit');}
// --- bulk: upgrades make the tank bigger and slower; engine sheds bulk ---
if(IN(3)){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p;api.update(1/60);const r0=P.r;
 for(let i=0;i<10;i++){G.lvQ.push(P.level+1+i);}let picks=0;for(let j=0;j<20&&G.lvQ.length;j++){G.pickT=0;api.setMode('play');api.update(1/60);while(api.mode==='level'&&picks<20){api.pick(0);picks++;}}
 assert.ok(picks<=7,'waiting levels are bundled: '+picks);
 api.setMode('play');api.update(1/60);assert.ok(P.bulk>0&&P.r>r0,'upgrades add bulk: '+P.bulk.toFixed(2)+' r '+P.r.toFixed(1));
 const b0=P.bulk;P.bulk=10;api.update(1/60);const rBig=P.r;P.bulk=b0;assert.ok(rBig>r0+5,'bulk grows the hull');
 console.log('bulk ok: bulk',P.bulk.toFixed(2),'radius',r0,'->',P.r.toFixed(1));api.endRun('quit');}
// --- garage: old Workshop perks are refunded once; modules are bought and picked in one list ---
if(IN(3)){const saved=JSON.parse(JSON.stringify(api.SAVE));
 api.setSave(Object.assign({},saved,{perks:['hardened','riveted','secondwind'],silver:100,refunded:0}));
 assert.ok(api.SAVE.silver===100+200+200+900&&api.SAVE.perks.length===0&&api.SAVE.refunded===1300,'perks refunded once: '+api.SAVE.silver);
 api.setSave(Object.assign({},api.SAVE));assert.strictEqual(api.SAVE.silver,1400,'no second refund');
 api.SAVE.mods=api.SAVE.mods.filter(m=>m!=='rockets');assert.ok(api.MOD_PRICE.rockets>0,'modules have a garage price');
 api.openGarage();api.SAVE.silver=5000;api.SAVE.mods.push('rockets');api.SAVE.selMod='rockets';api.renderGarage();api.SAVE.selMap='dust';api.startRun();
 assert.strictEqual(api.G.p.modules.side.id,'rockets','a bought module starts fitted');api.endRun('quit');
 api.setSave(saved);console.log('garage ok');}
// --- artifacts: a chest per stage, a choice of two, and each one works ---
if(IN(3)){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p;G.chestT=0.01;api.update(1/60);
 assert.strictEqual(G.chests.length,1,'a chest spawns');const c=G.chests[0];P.x=c.x;P.y=c.y;api.update(1/60);assert.strictEqual(api.mode,'play','a chest still in the air cannot be opened');
 G.spawnT=1e9;for(let i=0;i<60*6&&c.drop>0;i++){G.ents=[];G.pick=[];P.x=c.x;P.y=c.y;P.hp=P.maxHp;G.lvQ=[];P.xp=0;api.update(1/60);api.render();}assert.ok(!(c.drop>0),'the parachute lands');P.x=c.x;P.y=c.y;api.update(1/60);
 assert.strictEqual(api.mode,'level','chest offers a choice');api.pick(0);assert.strictEqual(G.arts.length,1,'artifact taken');api.setMode('play');
 G.arts=Object.keys(api.ARTIFACTS);for(const id of G.arts){const A=api.ARTIFACTS[id];if(A.ap)A.ap(P);}
 P.modules.side=api.mkMod('broadside',P.wdm);P.modules.back=api.mkMod('mines',P.wdm);
 const foe=api.addEnt('tank',P.x+150,P.y);foe.hp=foe.max=1e6;api.addEnt('tank',P.x+200,P.y+60).hp=1e6;
 P.nitroCd=0;let pb=0;api.joy.dx=1;api.joy.dy=0;api.update(0);
 for(let i=0;i<60*4;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}if(i===10){P.nitroCd=0;api.update(0);}api.update(1/60);P.hp=P.maxHp;if(i%30===0){api.render();api.R3.on=false;api.render();api.R3.on=true;}}
 assert.ok(G.ents.some(e=>e.burnDps>0),'incendiary sets things burning');
 console.log('artifacts ok:',G.arts.length);api.endRun('quit');}
// --- crew and chassis: perks apply, scout is small and fast, bulwark big and tough, mechanic repairs ---
if(IN(3)){const S=api.SAVE,saved={crew:S.crew.slice(),selCrew:S.selCrew,chassis:S.chassis.slice(),selChassis:S.selChassis,perks:S.perks.slice()};S.perks=[];
 S.selCap='sarge';S.selMap='dust';S.chassis=['standard','scout','bulwark'];S.crew=['mechanic','loader','spotter','cook','scrounger'];
 const run=(ch,crew)=>{S.selChassis=ch;S.selCrew=crew;api.startRun();api.update(1/60);return api.G.p;};
 const std=run('standard','');const r0=std.r,hp0=std.maxHp,cd0=std.modules.front.cd,rg0=std.modules.front.range;api.endRun('quit');
 const sc=run('scout','loader');assert.ok(sc.r<r0&&sc.maxHp<hp0&&sc.spdMult>1,'scout: smaller, less HP, faster');assert.ok(sc.modules.front.cd<cd0,'loader reloads faster');api.endRun('quit');
 const bw=run('bulwark','spotter');assert.ok(bw.r>r0&&bw.maxHp>hp0&&bw.spdMult<1,'bulwark: bigger, more HP, slower');assert.ok(bw.modules.front.range>rg0,'spotter adds range');api.render();api.R3.on=false;api.render();api.R3.on=true;api.endRun('quit');
 const me=run('standard','mechanic');const G=api.G;G.spawnT=G.helperT=1e9;G.ents=G.ents.filter(e=>e.d.neutral);me.hp=20;me.hitT=-10;api.update(1/60);for(let i=0;i<60;i++)api.update(1/60);
 assert.ok(me.hp>20,'mechanic repairs when not hit');api.endRun('quit');
 Object.assign(S,saved);console.log('crew + chassis ok');}
// --- tank lines: each boss pick moves the tank up its chassis's speed or armor line, and every model builds ---
if(IN(3)){const S=api.SAVE,saved={chassis:S.chassis.slice(),selChassis:S.selChassis,selMap:S.selMap};S.chassis=['standard','scout','bulwark'];S.selMap='dust';
 for(const ch of S.chassis){S.selChassis=ch;api.startRun();const G=api.G,P=G.p,L=api.LINES[ch];
   assert.ok(api.tankId(P)===L.base,ch+' starts as '+L.base);api.render();
   const boss=(card,stage)=>{G.stage=stage;api.openBossReward();assert.ok(api.mode==='boss','boss reward open');api.pick(card);};
   boss(0,1);assert.ok(P.tier===1&&P.tline==='a'&&api.tankId(P)===L.a[0],ch+' armor tier 1: '+api.tankId(P));api.render();
   boss(1,2);assert.ok(P.tier===2&&P.tline==='s'&&api.tankId(P)===L.s[1],ch+' speed tier 2: '+api.tankId(P));api.render();
   boss(0,3);assert.ok(api.tankId(P)===L.a[2],ch+' armor tier 3: '+api.tankId(P));api.render();api.endRun('quit');}
 const all=[...new Set(Object.values(api.LINES).flatMap(L=>[L.base,...L.s,...L.a]))];
 assert.ok(all.length===21&&all.every(id=>api.TANKS[id]),'21 tanks, all defined');
 const full={front:Object.assign(api.mkMod('cannon'),{shots:3}),side:api.mkMod('broadside'),back:api.mkMod('mines'),top:api.mkMod('turret')};
 const bare={front:api.mkMod('plow'),side:api.mkMod('flamer'),back:api.mkMod('drone'),top:api.mkMod('tesla')};
 for(const id of all)for(const M of [full,bare]){const m=api.tankMesh3D(api.TANKS[id],M);assert.ok(m.root.children.length>10&&m.hull&&m.stacks.length,id+' builds');}
 Object.assign(S,saved);console.log('tank lines ok:',all.length,'tanks');}
// --- captains: every one plays a short run, and each special effect works ---
if(IN(3)){const S=api.SAVE,saved={caps:S.caps.slice(),selCap:S.selCap,selMap:S.selMap};S.caps=api.CAPS.map(c=>c.id);S.selMap='dust';
 for(const c of api.CAPS){S.selCap=c.id;api.startRun();const G=api.G,P=G.p;
   for(let i=0;i<60*40;i++){if(api.mode==='play'){api.joy.dx=Math.cos(i/80);api.joy.dy=Math.sin(i/60);if(i%300===0)api.tryNitro();api.frame(1/60);P.hp=Math.max(P.hp,P.maxHp*0.5);if(i%120===0)api.render();}else api.pick(0);}
   assert.ok(isFinite(P.hp)&&isFinite(P.x)&&G.t>30,c.id+' plays a run');api.endRun('quit');}
 const run=id=>{S.selCap=id;api.startRun();const G=api.G;G.spawnT=G.helperT=1e9;G.ents=G.ents.filter(e=>e.d.neutral);api.joy.dx=api.joy.dy=0;api.update(1/60);return G;};
 const res={};let G;
 G=run('sarge');const cd0=G.p.modules.front.cd,ab0=api.mkMod('broadside').ab.cd;
 G.overtime=true;G.otT=0;G.otNext=0.001;api.update(1/60);const ot0=G.otSilver;api.endRun('quit');
 G=run('tess');assert.ok(G.p.modules.front.cd<cd0*0.75&&api.mkMod('broadside').ab.cd>ab0*1.3,'Tess: faster guns, slower abilities');api.endRun('quit');
 G=run('marta');G.crateT=0;api.update(1/60);assert.strictEqual(G.crates.length,0,'Marta: no health crates');
 G.p.hp=50;api.addEnt('grunt',G.p.x,G.p.y);for(let i=0;i<5;i++)api.update(1/60);assert.ok(G.p.hp>50,'Marta: eating a soldier heals');res.marta=G.p.hp;api.endRun('quit');
 G=run('hank');const hp0=G.p.maxHp;api.kill(api.addEnt('tank',G.p.x+300,G.p.y));api.kill(api.addEnt('grunt',G.p.x+300,G.p.y));assert.strictEqual(G.p.maxHp,hp0+1,'Hank: a vehicle adds max HP, a soldier does not');api.endRun('quit');
 G=run('rosa');api.tryNitro();assert.ok(G.p.nitro>2,'Rosa: longer Boost');api.endRun('quit');
 G=run('cass');api.tryNitro();for(let i=0;i<30;i++){api.joy.dx=1;api.update(1/60);}assert.ok(G.burns.length>0,'Cass: Boost leaves fire');api.endRun('quit');
 S.selCap='kat';api.startRun();assert.ok(api.G.helperT<20,'Kat: first cart comes sooner');api.endRun('quit');
 G=run('tomo');assert.strictEqual(G.p.rerolls,0,'Tomo: no rerolls');G.p.modules.side=null;G.lvQ=[3];api.openLevel();api.pick(0);
 assert.ok(Object.values(G.p.modules).some(m=>m&&m.id!=='cannon'&&m.lvl===2),'Tomo: new module starts at level 2');api.setMode('play');api.endRun('quit');
 G=run('nell');G.overtime=true;G.otT=0;G.otNext=0.001;api.update(1/60);assert.ok(G.otSilver>=ot0*1.9,'Nell: double Overtime pay '+G.otSilver+' vs '+ot0);api.endRun('quit');
 G=run('ozzy');const t0=G.t;for(let i=0;i<60;i++)api.frame(1/60);assert.ok(Math.abs(G.t-t0-1.4)<0.05,'Ozzy: the game runs 1.4x '+(G.t-t0));api.endRun('quit');
 G=run('lars');const P=G.p;P.nitroCd=5;let n=0;for(const tr of api.R3.trees){if(tr.flat||n>=8)continue;P.x=tr.x;P.y=tr.z;api.render();n++;}
 assert.ok(n===8&&P.nitroCd<=0,'Lars: 8 trees refill Boost');api.endRun('quit');
 Object.assign(S,saved);console.log('captains ok:',api.CAPS.length);}
// --- fighting crews: each one hurts a target on its own (no modules fitted), and Destroy 100 tanks unlocks the Radio Operator ---
if(IN(3)){const S=api.SAVE,saved={crew:S.crew.slice(),selCrew:S.selCrew,selMap:S.selMap,done:S.ms.done.m_tanks,prog:S.ms.prog.m_tanks};S.selMap='dust';
 const fight=api.CREW.filter(c=>c.fight).map(c=>c.id);assert.strictEqual(fight.length,5,'five fighting crews');S.crew=fight.slice();const res={};
 for(const id of fight){S.selCrew=id;api.startRun();const G=api.G,P=G.p;G.spawnT=G.helperT=1e9;G.ents=G.ents.filter(e=>e.d.neutral);
   for(const k in P.modules)P.modules[k]=null;
   const dummy=api.addEnt('tank',P.x+200,P.y);dummy.hp=dummy.max=1e6;dummy.d=Object.assign({},dummy.d,{spd:0,shoot:null,contact:0});
   for(let i=0;i<60*6;i++){api.joy.dx=api.joy.dy=0;P.v=0;api.update(1/60);P.hp=P.maxHp;if(api.mode!=='play'){api.pick(0);api.setMode('play');}if(i%60===0)api.render();}
   res[id]=Math.round(1e6-dummy.hp);assert.ok(dummy.hp<1e6,id+' hurts enemies on its own');api.endRun('quit');}
 S.crew=fight.filter(c=>c!=='radio');S.ms.done.m_tanks=false;S.ms.prog.m_tanks=0;api.startRun();const G=api.G;G.rs.on=true;G.rs.kill.tank=100;api.checkQuests(false);
 assert.ok(S.crew.includes('radio')&&S.ms.done.m_tanks,'Destroy 100 tanks unlocks the Radio Operator');api.endRun('quit');
 S.crew=saved.crew;S.selCrew=saved.selCrew;S.selMap=saved.selMap;S.ms.done.m_tanks=saved.done;S.ms.prog.m_tanks=saved.prog;
 console.log('fighting crews ok:',JSON.stringify(res));}
// --- harpoon, saws, junk catapult, searchlight and the module combos ---
if(IN(3)){api.SAVE.selMap='dust';api.SAVE.selCrew='';api.startRun();const G=api.G,P=G.p;G.spawnT=G.helperT=G.neutT=G.chestT=1e9;G.pickT=1e9;G.ents=[];G.barrels=[];for(const k in P.modules)P.modules[k]=null;
 const dummy=(x,y,k)=>{const e=api.addEnt(k||'tank',x,y);e.hp=e.max=1e6;e.d=Object.assign({},e.d,{shoot:null,contact:0,lob:null,edible:-1});return e;};
 const run=(s,f)=>{for(let i=0;i<60*s;i++){P.v=0;P.hp=P.maxHp;G.pickT=1e9;if(api.mode!=='play')api.setMode('play');api.update(1/60);if(i%4===0)api.render();if(f)f();}};
 P.modules.front=api.mkMod('harpoon');let e=dummy(P.x+300,P.y);let near=1e9;run(3,()=>{near=Math.min(near,Math.hypot(e.x-P.x,e.y-P.y));});
 assert.ok(near<P.r+e.r+40&&e.hp<1e6,'the harpoon reels a tank in: '+near);e.dead=true;run(1);assert.strictEqual(P.modules.front.hks.length,0,'the chain comes back');
 const hut=dummy(P.x+230,P.y,'tower'),hx=hut.x;run(1.5);assert.ok(hut.hp<1e6&&Math.abs(hut.x-hx)<1,'buildings are hit but stay put '+[hut.hp,hut.x-hx,hut.dead,G.ents.length]);hut.dead=true;
 e=dummy(P.x+150,P.y+60);const d0=Math.hypot(e.x-P.x,e.y-P.y);P.modules.front.t=1e9;assert.ok(api.useAbility('front'));assert.ok(Math.hypot(e.x-P.x,e.y-P.y)<d0-20&&e.hp<1e6,'Chain Sweep drags');run(.6);
 P.modules.front=null;P.modules.side=api.mkMod('saws');e.x=P.x;e.y=P.y+P.r+e.r+12;P.a=0;let h=e.hp;run(.5);assert.ok(e.hp<h,'blades cut beside the tank');
 e.x=P.x;e.y=P.y+240;e.d.spd=0;h=e.hp;run(.3);assert.strictEqual(e.hp,h);assert.ok(api.useAbility('side'));assert.ok(P.modules.side.fly);run(1.4);assert.ok(e.hp<h&&!P.modules.side.fly,'thrown blades reach far and come back');
 P.modules.side=null;const B=P.modules.back=api.mkMod('catapult');h=e.hp;run(.1);assert.ok(B.junk>0);run(2.5);assert.ok(e.hp<h,'junk hits');B.junk=0;P.eaten+=30;run(.05);assert.ok(B.junk>10,'eating loads junk '+B.junk);assert.ok(api.useAbility('back')&&G.shells.length>=9);run(2);
 P.modules.back=null;P.modules.top=api.mkMod('light');run(1);assert.ok(e.lit>G.t,'lit');h=e.hp;api.hurt(e,100);assert.ok(Math.abs(h-e.hp-130)<.01,'30% more damage in the beam: '+(h-e.hp));
 G.eb.push({x:P.x+90,y:P.y,vx:0,vy:0,dmg:1,r:5,life:2,col:'#fff'});assert.ok(api.useAbility('top'));assert.ok(e.stun>2);api.update(1/60);assert.strictEqual(G.eb.length,0,'the flash wipes out shots');
 for(const [k,c] of Object.entries(api.COMBOS)){for(const s in P.modules)P.modules[s]=null;assert.strictEqual(api.comboOf(c[0],{}),undefined);for(const id of c.slice(0,2)){assert.ok(api.MODS[id],k);P.modules[api.MODS[id].slot]=api.mkMod(id);}
  assert.strictEqual(Object.values(P.modules).filter(Boolean).length,2,k+' uses two slots');assert.ok(api.comboOf(c[0],P.modules));e.x=P.x+130;e.y=P.y+90;run(.5);assert.ok(api.hasCombo(k),k);for(const s of ['front','side','back','top'])if(P.modules[s])api.useAbility(s);run(.6);assert.ok(isFinite(P.hp)&&isFinite(e.x));}
 for(const id of ['harpoon','saws','catapult','light'])for(const w of ['p','a']){for(const s in P.modules)P.modules[s]=null;const m=P.modules[api.MODS[id].slot]=api.mkMod(id);m.lvl=8;m.mastery=w;m.extra=3;api.useAbility(api.MODS[id].slot);run(1.5);}
 console.log('new modules ok, combos '+Object.keys(api.COMBOS).length);api.endRun('quit');}
// --- aftermath: wrecks to eat, trees that burn ---
if(IN(3)){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p,R3=api.R3;G.spawnT=G.helperT=G.neutT=G.chestT=1e9;G.ents=[];for(const k in P.modules)P.modules[k]=null;const go=n=>{for(let i=0;i<n;i++){G.pickT=1e9;P.v=0;if(api.mode!=='play')api.setMode('play');api.update(1/60);api.render();}};
 api.kill(api.addEnt('tank',P.x+300,P.y));api.kill(api.addEnt('grunt',P.x+200,P.y));assert.strictEqual(G.hulks.length,1,'a tank leaves a wreck, a soldier does not');go(40);P.hp=50;const e0=P.eaten,x0=P.totalXp;P.x+=290;go(3);assert.ok(G.hulks.length===0&&P.eaten===e0+1&&P.hp>=53&&P.totalXp>x0,'the wreck is eaten');
 for(let i=0;i<14;i++)api.kill(api.addEnt('tank',P.x+400+i*9,P.y+300));assert.ok(G.hulks.length<=8);go(60*16);assert.strictEqual(G.hulks.length,0,'wrecks go away');
 const t=R3.trees.find(t=>!t.flat);G.burns.push({x:t.x+4,y:t.z,r:24,life:2,max:2,dps:1});go(30);assert.ok(t.lit,'fire lights a tree');go(60*5);assert.ok(t.flat,'and it falls');go(60*25);assert.ok(R3.trees.filter(t=>t.lit).length<25,'the fire dies out: '+R3.trees.filter(t=>t.lit).length);
 for(const k of [.9,.6,.4,.1,1]){P.hp=P.maxHp*k;go(3);}console.log('aftermath ok');api.endRun('quit');}
// --- round 2 modules: smoke eats shots, troops and escorts fight, missiles home in, the water jet pushes ---
if(IN(3)){api.SAVE.selMap='dust';api.SAVE.selCrew='';api.startRun();const G=api.G,P=G.p;G.spawnT=G.helperT=1e9;G.ents=G.ents.filter(e=>e.d.neutral);
 const dummy=(x,y)=>{const e=api.addEnt('tank',x,y);e.hp=e.max=1e6;e.d=Object.assign({},e.d,{spd:0,shoot:null,contact:0,lob:null});return e;};
 const volley=n=>{for(let i=0;i<n;i++){const a=i*TAU_/n;G.eb.push({x:P.x+Math.cos(a)*160,y:P.y+Math.sin(a)*160,vx:-Math.cos(a)*300,vy:-Math.sin(a)*300,dmg:1,r:5,life:2,col:'#fff'});}
   let lost=0;for(let i=0;i<60;i++){const h=P.hp;P.iframes=0;api.update(1/60);lost+=h-P.hp;P.hp=P.maxHp;}return Math.round(lost*10)/10;};
 const TAU_=Math.PI*2;for(const k in P.modules)P.modules[k]=null;api.update(1/60);
 const bare=volley(40);P.modules.side=api.mkMod('smoke');const thin=volley(40);api.useAbility('side');const screen=volley(40);
 assert.ok(bare>0&&thin<bare&&screen===0,'smoke: some shots fizzle, the screen eats all '+[bare,thin,screen]);
 P.modules.side=api.mkMod('troops');P.modules.side.t=0;const d1=dummy(P.x+180,P.y);
 for(let i=0;i<60*3;i++){P.v=0;api.update(1/60);P.hp=P.maxHp;}
 assert.ok(G.allies.filter(a=>a.kind==='troop').length===2&&d1.hp<1e6,'troops drop and shoot');
 P.modules.back=api.mkMod('escort');api.update(1/60);assert.strictEqual(G.allies.filter(a=>a.perm).length,1,'one escort follows');
 api.useAbility('back');assert.strictEqual(G.allies.filter(a=>a.kind==='escort').length,2,'Call Support adds one');
 for(let i=0;i<60;i++)api.update(1/60);api.render();
 G.allies=[];P.modules.side=null;P.modules.back=null;P.modules.top=api.mkMod('missiles');P.modules.top.t=0;d1.dead=true;
 G.ents=G.ents.filter(e=>e.d.neutral);for(const e of G.ents)e.garrison=false; // no garrison soldiers in the missile path
 const d2=dummy(P.x,P.y+260);for(let i=0;i<60*2;i++){P.v=0;api.update(1/60);P.hp=P.maxHp;}
 assert.ok(d2.hp<1e6,'missile reaches its target');
 P.modules.top=null;d2.dead=true;P.modules.front=api.mkMod('water');const d3=api.addEnt('grunt',P.x+150,P.y);d3.hp=d3.max=1e6;d3.d=Object.assign({},d3.d,{spd:0,shoot:null});
 const x0=d3.x;for(let i=0;i<60;i++){P.v=0;api.update(1/60);P.hp=P.maxHp;}
 assert.ok(d3.x>x0+8&&d3.hp<1e6,'water jet pushes and hurts '+(d3.x-x0).toFixed(0));
 api.render();api.endRun('quit');console.log('round 2 modules ok:',JSON.stringify({bare,thin,screen}));}
// --- loadout: Starting module and Starting kit apply at run start; a few new artifacts ---
if(IN(3)){const S=api.SAVE,saved={mods:S.mods.slice(),kit:(S.kit||[]).slice(),selKit:S.selKit,selMod:S.selMod};
 if(!S.mods.includes('rockets'))S.mods.push('rockets');S.selMod='rockets';S.kit=['heavy'];S.selKit='heavy';S.selMap='dust';api.startRun();let G=api.G,P=G.p;
 assert.ok(P.modules.side&&P.modules.side.id==='rockets'&&P.modules.front.id==='cannon','starting module fitted');
 assert.ok(G.arts.includes('heavy')&&Math.abs(P.wdm-1.25)<0.01,'starting kit applied');api.endRun('quit');
 S.selMod='plow';if(!S.mods.includes('plow'))S.mods.push('plow');api.startRun();assert.strictEqual(api.G.p.modules.front.id,'plow','a front pick replaces the Main Gun');api.endRun('quit');
 S.selMod='';S.selKit='';api.startRun();G=api.G;P=G.p;G.spawnT=G.helperT=1e9;G.ents=G.ents.filter(e=>e.d.neutral);
 G.arts=['firststrike'];const e=api.addEnt('tank',P.x+400,P.y);const h0=e.hp;api.hurt(e,10);const first=h0-e.hp;api.hurt(e,10);assert.ok(Math.abs(first-15)<0.01&&Math.abs(h0-e.hp-25)<0.01,'First Strike hits unhurt enemies harder');
 G.arts=['wrench'];G.lvQ=[2];api.openLevel();assert.strictEqual(api.mode,'level','a level-up opens with the wrench in the kit');
 api.setMode('play');api.endRun('quit');S.mods=saved.mods;S.kit=saved.kit;S.selKit=saved.selKit;S.selMod=saved.selMod;console.log('loadout ok');}
// --- world map: fifteen plots, branching unlocks, old saves; build screen: try before you buy, decorations ---
if(IN(3)){const saved=JSON.parse(JSON.stringify(api.SAVE));
 api.setSave({silver:5000});let S=api.SAVE;assert.strictEqual(api.MAPS.length,15,'fifteen plots');assert.ok(api.MAPS.every(m=>m.pal&&m.rank>=1&&m.reg>=0&&m.tier>=0&&(m.req===null||api.MAPS.some(x=>x.id===m.req))),'every plot is placed and reachable');
 api.openMap();assert.strictEqual(api.mode,'map');for(let i=0;i<30;i++){api.updateMap(1/60);api.render();}
 api.selectPlot('rift');assert.strictEqual(S.selMap,'dust','a locked plot cannot be selected');
 api.startRun();api.clearMap();assert.ok(S.maps.includes('ridge')&&S.maps.includes('iron')&&S.maps.includes('frost')&&!S.maps.includes('slag'),'the first plot opens its next plot and the next region');api.endRun('quit');
 api.openMap();api.selectPlot('iron');assert.strictEqual(S.selMap,'iron','an open plot can be selected');
 api.setSave({maps:['dust','iron'],cleared:{dust:true,iron:true}});assert.ok(['ridge','slag','ash'].every(id=>api.SAVE.maps.includes(id)),'old saves get the plots they earned');
 api.setSave({silver:1000});S=api.SAVE;api.openGarage();api.render();const k0=api.DEPOT.key;
 api.gTap('cap','rosa');assert.strictEqual(S.selCap,'sarge','tapping a locked captain only previews it');api.render();assert.notStrictEqual(api.DEPOT.key,k0,'the preview reaches the depot');
 assert.ok(api.gBuy('cap','rosa')&&S.selCap==='rosa'&&S.silver===500&&S.caps.includes('rosa'),'buying selects it');assert.ok(!api.gBuy('cap','ozzy'),'cannot overspend');assert.ok(!api.gBuy('crew','radio'),'quest items cannot be bought');
 S.silver=999999;for(const slot in api.DECOR)for(const it of api.DECOR[slot].items){assert.ok(api.gBuy(slot,it.id),'buy '+it.id);assert.strictEqual(S.decor[slot],it.id);api.render();
   const m=api.tankMesh3D(api.TANKS.t34,{front:api.mkMod('cannon'),side:null,back:null,top:null},'',{[slot]:it.id});assert.ok(m.root.children.length>10,it.id+' builds');}
 api.startRun();api.update(1/60);api.render();api.endRun('quit');
 const again=JSON.parse(JSON.stringify(api.SAVE));api.setSave(again);assert.strictEqual(api.SAVE.decor.pennant,'f_vu','decorations are saved');
 {const F=api.DECOR.pennant.items;assert.strictEqual(F.length,9+195,'9 colors and 195 countries');assert.strictEqual(new Set(F.map(f=>f.id)).size,F.length,'flag ids are unique');assert.ok(F.every(f=>f.name&&f.grp&&f.flag.split(' ').every(q=>/^[a-zA-Z+]:/.test(q)&&!/undefined|NaN|,,/.test(q))),'flag recipes are well formed');}
 for(const slot of ['style','paint','emblem']){const L=api.DECOR[slot].items;assert.strictEqual(new Set(L.map(i=>i.grp)).size,3,slot+' has three categories');for(const i of L)assert.ok(i.name&&i.desc&&i.cost>0&&i.grp,i.id+' is complete');}
 {const ids=Object.values(api.DECOR).flatMap(d=>d.items.map(i=>i.id));assert.strictEqual(new Set(ids).size,ids.length,'decoration ids never clash');for(const id of ['winter','tiger','night','shark','redstar','ace'])assert.ok(ids.includes(id),'old purchase '+id+' still exists');}
 // every 3D style fits every player tank with every module, with finite parts, and its moving parts move
 {const mods=[{},{front:'plow',side:'broadside',back:'mines',top:'turret'},{front:'water',side:'troops',back:'drone',top:'howitzer'},{front:'autocannon',side:'rockets',back:'booster',top:'tesla'}];let n=0;
  for(const st of api.DECOR.style.items)for(const id of Object.values(api.LINES).flatMap(l=>[l.base,...l.s,...l.a]))for(const [k,q] of mods.entries()){const M={front:api.mkMod('cannon'),side:null,back:null,top:null};for(const s_ in q)M[s_]=api.mkMod(q[s_]);
   const m=api.tankMesh3D(api.TANKS[id],M,k===1?'mortar':'',{style:st.id,paint:'',emblem:k?'ace':'',pennant:''});{const act={};for(let i=0;i<40;i++){Object.assign(act,{od:i*.1,sp:i%30/30,turn:Math.sin(i),fire:i===12?1:0,eat:i===18?1:0,hurt:i===24?.1:0,boost:i>30,low:i>34,kills:i>36?1:0,ab:i===10});api.styleLife(m.fx,api.tankState(m,act,3+i*.03),3+i*.03);}}
   m.root.updateMatrixWorld(true);m.root.traverse(o=>{assert.ok(o.matrixWorld.elements.every(isFinite),st.id+' on '+id+' has a broken part');if(o.isInstancedMesh)assert.ok(o.instanceMatrix.array.every(isFinite),st.id+' on '+id+' has a broken instance');});
   assert.ok(m.fx.length>8&&m.fx.every(f=>f.refs.length),st.id+' has working machinery');{let d=0;m.root.traverse(o=>{if(o.isMesh)d++;});assert.ok(d<140,st.id+' on '+id+' takes too many draw calls: '+d);}n++;}
  assert.strictEqual(api.LINES.standard.base,'t34');console.log('3D styles ok:',n,'builds');}
 api.setSave({silver:9000,decOwn:['s_nite','c_nato','winter'],decor:{style:'s_nite',paint:'winter'}});api.openGarage();api.gTap('paint','c_nato');assert.ok(api.SAVE.decor.style===''&&api.SAVE.decor.paint==='c_nato','picking a camouflage takes the style off');api.gTap('style','s_nite');assert.strictEqual(api.SAVE.decor.style,'s_nite');api.render();
 for(const c of api.DECOR.paint.items.concat(api.DECOR.style.items))for(let i=0;i<60;i++){const u=(i*.137)%1,v=(i*.311)%1,a=c.pat(api.CQ,u,v);assert.ok(a.length===3&&a.every(k=>k>=0&&k<=255),c.id+' gives a color');}
 api.setSave({silver:50,decOwn:['dog','goat','pred'],decor:{mascot:'goat',pennant:'pred'}});assert.ok(api.SAVE.silver===1450&&api.SAVE.refunded===1400&&api.SAVE.decOwn.join()==='pred'&&api.SAVE.decor.pennant==='pred'&&!('mascot' in api.SAVE.decor),'pets are refunded, old flags kept');
 api.setSave(JSON.parse(JSON.stringify(api.SAVE)));assert.strictEqual(api.SAVE.silver,1450,'and only once');
 api.setSave(Object.assign({},again,{decor:{paint:'nope',emblem:'',pennant:''}}));assert.strictEqual(api.SAVE.decor.paint,'','unknown decorations are dropped');
 for(const t of ['chassis','cap','crew','mod','kit','paint','emblem','pennant']){const L=api.gItems(t);assert.ok(L.length&&L.every(i=>i.name&&i.icon),t+' items are complete');}
 api.R3.on=false;api.openMap();api.render();api.openGarage();api.render();api.R3.on=true;
 api.setSave(saved);console.log('world map + build screen ok');}
// --- mines leave the rack in an arc, bounce, and only arm after they land ---
if(IN(3)){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p;G.spawnT=G.helperT=1e9;G.ents=G.ents.filter(e=>e.d.neutral);G.mines=[];P.x=P.y=1500;G.crew='';for(const k in P.modules)P.modules[k]=null;
 api.throwMine({arm:0,dmg:9,rad:40,life:9},P.x,P.y,P.x+150,P.y+60);const m=G.mines[0];let up=0;const near_=api.addEnt('tank',P.x+150,P.y+60);near_.hp=near_.max=1e6;near_.d=Object.assign({},near_.d,{spd:0,shoot:null,contact:0});
 let landed=false;for(let i=0;i<60*2&&G.mines.length;i++){api.update(1/60);P.hp=P.maxHp;if(m.fl<1){up=Math.max(up,m.h);assert.strictEqual(near_.hp,1e6,'a mine in the air does not go off');}else landed=true;api.render();}
 assert.ok(up>20&&landed,'the mine arcs and lands '+up);assert.ok(near_.hp<1e6,'it goes off once it has landed');
 const b=[];P.modules.back=api.mkMod('mines');G.mines=[];for(let i=0;i<8;i++){P.modules.back.t=0;P.v=120;api.update(1/60);P.hp=P.maxHp;if(G.mines.length)b.push(G.mines[G.mines.length-1].tx);G.mines=[];}
 assert.ok(new Set(b.map(x=>Math.round(x))).size>1,'drops land in different spots');api.endRun('quit');console.log('bouncing mines ok');}
// --- ranged and static enemies can't pile up (per-type caps) ---
if(IN(3)){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p;G.stage=2;let maxT=0,maxW=0;
 for(let i=0;i<60*120;i++){if(api.mode==='play'){api.joy.dx=0;api.joy.dy=0;api.update(1/60);P.hp=P.maxHp;if(G.boss)G.boss=null,G.bossSpawned=true;
   const c=r=>G.ents.filter(e=>!e.dead&&(e.d.base||e.type)===r).length;maxT=Math.max(maxT,c('tank'));maxW=Math.max(maxW,c('tower'));}else api.pick(0);}
 assert.ok(maxT<=4&&maxW<=2,'Greenvale caps: tanks '+maxT+' towers '+maxW);console.log('type caps ok: tanks',maxT,'towers',maxW);api.endRun('quit');}
// --- Main Gun turret tracks 360° and fires when it's on target ---
if(IN(3)){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p;P.modules.front=api.mkMod('cannon',1);
 const test=(deg,frames=90)=>{G.ents=G.ents.filter(e=>e.d.neutral);G.spawnT=G.helperT=1e9;G.pb.length=0;P.gunO=0;P.v=0;P.a=0;P.modules.front.t=0;
   api.joy.dx=api.joy.dy=0;
   api.update(0);api.G.ents.push(Object.assign(Object.create(null),{type:'tank',d:{hp:9999,r:16,spd:0,stat:1,contact:0},x:P.x+Math.cos(deg*Math.PI/180)*250,y:P.y+Math.sin(deg*Math.PI/180)*250,hp:9999,max:9999,r:16,a:0,ta:0,t:99,slow:0,hit:0,flash:0,dead:false,st:'walk',pt:2,spin:0,t2:0,t3:0}));
   let shots=0;for(let i=0;i<frames;i++){P.v=0;P.a=0;const n=G.pb.length;api.update(1/60);if(G.pb.length>n)shots++;P.hp=P.maxHp;}
   return {shots,gun:Math.round(P.gunO*180/Math.PI)};};
 const r35=test(35),r90=test(90),r180=test(180),rm35=test(-35);
 assert.ok(r35.shots>0&&Math.abs(r35.gun-35)<=3,'gun swings 35° and fires '+JSON.stringify(r35));
 assert.ok(rm35.shots>0&&Math.abs(rm35.gun+35)<=3,'and to the other side '+JSON.stringify(rm35));
 assert.ok(r90.shots>0&&Math.abs(r90.gun-90)<=4,'turret reaches 90° '+JSON.stringify(r90));
 assert.ok(r180.shots>0&&Math.abs(Math.abs(r180.gun)-180)<=4,'turret reaches 180° '+JSON.stringify(r180));
 console.log('gun traverse ok:',JSON.stringify({r35,rm35,r90,r180}));api.render();api.endRun('quit');}
// --- Greenvale bosses: each uses its real weapon, and they drive like vehicles (no spinning on the spot) ---
if(IN(4)){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p;
 const fight=(stage,secs,fn)=>{api.setMode('play');G.ents=G.ents.filter(e=>e.d.neutral);G.boss=null;G.stage=stage;G.stageT=74.99;G.bossSpawned=false;G.spawnT=G.helperT=1e9;G.strikes=[];
   const out={turn:0};let la=null;for(let i=0;i<60*secs;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}api.joy.dx=Math.cos(i/25);api.joy.dy=Math.sin(i/25);api.update(1/60);P.hp=P.maxHp;
     const b=G.boss;if(b){if(la!==null&&!b.hidden)out.turn=Math.max(out.turn,Math.abs(api.angDiff(la,b.a))*60);la=b.a;fn(b,out);}if(i%30===0)api.render();}
   return out;};
 const kv=fight(1,10,(b,o)=>{o.type=b.type;o.shell=o.shell||G.strikes.some(s_=>s_.flat&&!s_.rk);o.tu=o.tu||(b.tu!==undefined);});
 assert.ok(kv.type==='drillhog'&&kv.shell&&kv.tu,'KV-2 traverses its turret and fires HE '+JSON.stringify(kv));
 assert.ok(kv.turn<=1.0,'KV-2 hull turns no faster than its tracks allow: '+kv.turn.toFixed(2)+' rad/s');
 const pw=fight(2,12,(b,o)=>{o.type=b.type;o.rk=Math.max(o.rk||0,G.strikes.filter(s_=>s_.rk).length);});
 assert.ok(pw.type==='hoover'&&pw.rk>=4,'Panzerwerfer ripples off a rocket salvo '+JSON.stringify(pw));
 const ka=fight(3,10,(b,o)=>{o.type=b.type;o.big=o.big||G.strikes.some(s_=>s_.big);});
 assert.ok(ka.type==='mortar'&&ka.big&&ka.turn<=0.65,'Karl-Gerät lobs a 60 cm shell and barely turns '+JSON.stringify(ka));
 const ma=fight(4,6,(b,o)=>{o.type=b.type;o.armor=!!b.d.armorFront;});
 assert.ok(ma.type==='citadel'&&ma.armor&&ma.turn<=0.7,'Maus: thick front armor, slow hull '+JSON.stringify(ma));
 // an enemy tank can't spin on the spot either
 api.setMode('play');G.ents=G.ents.filter(e=>e.d.neutral);G.boss=null;G.bossSpawned=true;const tk=api.addEnt('tank',P.x+200,P.y);tk.a=0;let mt=0,la=0;
 for(let i=0;i<60*4;i++){api.joy.dx=Math.cos(i/20);api.joy.dy=Math.sin(i/20);api.update(1/60);P.hp=P.maxHp;if(tk.dead)break;mt=Math.max(mt,Math.abs(api.angDiff(la,tk.a))*60);la=tk.a;}
 assert.ok(mt<=3.3,'enemy tank turn rate capped: '+mt.toFixed(2));
 console.log('greenvale bosses ok:',JSON.stringify({kv,pw,ka,ma}),'tank turn',mt.toFixed(2));api.setMode('play');api.endRun('quit');}
// --- Side SMGs: Spray Fire sweeps both guns left and right ---
if(IN(4)){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p;G.spawnT=G.helperT=1e9;G.ents=G.ents.filter(e=>e.d.neutral);G.crew='';for(const k in P.modules)P.modules[k]=null;
 const m=P.modules.side=api.mkMod('broadside');assert.strictEqual(api.MODS.broadside.name,'Side SMGs');
 assert.ok(api.useAbility('side'),'Spray Fire casts with no target');let lo=0,hi=0,shots=0;
 for(let i=0;i<60*1.5;i++){const n=G.pb.length;api.update(1/60);shots+=Math.max(0,G.pb.length-n);P.hp=P.maxHp;lo=Math.min(lo,m.aim[1]);hi=Math.max(hi,m.aim[1]);}
 assert.ok(lo<-0.6&&hi>0.6&&shots>40,'guns sweep both ways and spray: '+JSON.stringify({lo,hi,shots}));
 api.render();api.endRun('quit');console.log('side SMGs ok',shots);}
// --- looks-only motion: guns kick, tracks roll, dead units fold away, trees topple, and pausing freezes it all ---
if(IN(4)){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p,R3=api.R3;G.spawnT=G.helperT=G.neutT=1e9;G.ents=[];
 const go=n=>{for(let i=0;i<n;i++){P.hp=P.maxHp;P.iframes=9;if(api.mode!=='play')api.setMode('play');api.update(1/60);api.render();}};
 const tk=api.addEnt('tank',P.x+150,P.y),gr=api.addEnt('grunt',P.x-120,P.y);tk.hp=tk.max=gr.hp=gr.max=1e6;tk.t=0.3;let kick=0;for(let i=0;i<40;i++){go(1);kick=Math.max(kick,tk.rc||0);}
 assert.ok(kick>0.5,'enemy gun kicks when it fires '+kick);assert.ok(Math.abs(tk.mo.od)>3&&gr.mo.od>3,'driving and walking distance drive the animation');
 assert.ok(R3.fx.pad.count>=10&&R3.fx.leg.count===2&&R3.fx.detB.count>5,'track pads, legs and details are drawn');
 const od=tk.mo.od;api.render();api.render();assert.strictEqual(tk.mo.od,od,'nothing moves while the game clock stands still');
 api.hurt(tk,1e9);api.hurt(gr,1e9);api.render();assert.ok(tk.dead&&G.hulks.some(h=>h.e===tk),'a dead tank stays as a wreck');assert.ok(gr.dead&&G.fold.length===1&&G.fold[0].e===gr,'a dead soldier folds');go(25);assert.strictEqual(G.fold.length,0,'and is gone after a moment');
 const t=R3.trees.find(q=>!q.flat);P.x=t.x;P.y=t.z;go(3);assert.ok(t.flat&&R3.fallT.includes(t)&&t.ft<1,'a tree starts to topple');go(40);assert.ok(t.ft>=1&&!R3.fallT.includes(t),'and comes to rest');
 // the crewman ducks when hit, wheels turn, a dead boss leaves a wreck whose turret flies off, and birds take off
 assert.ok(R3.player.cmd&&R3.player.whip,'the tank has a crewman and an antenna');P.hitT=G.t;go(20);assert.ok(R3.player.cmd.userData.d>0.5,'crewman ducks under fire');P.hitT=-9;
 const bo=api.addEnt('drillhog',P.x+320,P.y);G.boss=bo;G.bossSpawned=true;go(5);const obj=R3.bossObj;api.hurt(bo,1e9);G.pendingBoss=0;go(30);const w=(R3.wrecks||[]).find(q=>q.g===obj);
 assert.ok(w&&w.tu&&w.tu.position.y>w.p0.y,'the boss turret is thrown up');P.x=G.ents.length?P.x:P.x;go(60*10);assert.strictEqual(R3.wrecks.length,0,'the wreck sinks away');
 R3.peck=null;R3.peckT=0;P.x=2000;P.y=2000;G.cam.x=2000;G.cam.y=2000;go(2);if(R3.peck){P.x=R3.peck.x;P.y=R3.peck.z;go(3);assert.ok(R3.peck.up>0,'birds take off');}
 for(const k in R3.fx)assert.ok(R3.fx[k].count<=R3.fx[k].userData.cap,k+' within its cap');
 {const n=api.G.t;api.openMap();for(let i=0;i<40;i++){api.updateMap(1/60);api.render();}const L=R3.ms.live;assert.ok(L.box.count>10&&L.glow.count>0,'the world map moves');for(const k in L)assert.ok(L[k].count<=L[k].userData.cap,'map '+k+' within its cap');api.startRun();}
 api.setMode('play');api.endRun('quit');console.log('motion ok');}
// --- Ironfield: Foundry enemies spawn (with some Greenvale ones) and every boss mechanic works ---
if(IN(4)){api.SAVE.selMap='iron';api.startRun();const G=api.G,P=G.p;const seen={},want=['rivet','spark','crawler','shed','orecart'];
 for(let i=0;i<60*60||i<60*180&&want.some(t=>!seen[t]);i++){ // spawns are random: play on for up to 3 minutes until every type has shown up
 if(api.mode==='play'){api.joy.dx=Math.cos(i/90);api.joy.dy=Math.sin(i/70);api.update(1/60);P.hp=P.maxHp;for(const e of G.ents)seen[e.type]=1;if(i%30===0)api.render();}else api.pick(0);}
 for(const t of want)assert.ok(seen[t],'Ironfield spawns '+t);
 assert.ok(seen.grunt||seen.biker||seen.tank,'some Greenvale enemies still mix in');
 assert.ok(!seen.hut&&!seen.truck,'neutrals are always reskinned');
 const fight=(stage,secs,fn)=>{api.setMode('play');G.ents=G.ents.filter(e=>e.d.neutral);G.boss=null;G.stage=stage;G.stageT=74.9;G.bossSpawned=false;G.spawnT=G.helperT=1e9;
   const out={};for(let i=0;i<60*secs;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}api.joy.dx=Math.cos(i/50);api.joy.dy=Math.sin(i/40);api.update(1/60);P.hp=P.maxHp;if(i%20===0){api.render();api.R3.on=false;api.render();api.R3.on=true;}if(G.boss)fn(G.boss,out);}
   return out;};
 const ox=fight(1,12,(b,o)=>{o.type=b.type;o.fire=o.fire||b.st==='fire';o.pools=Math.max(o.pools||0,G.hazards.length);});
 assert.ok(ox.type==='ox'&&ox.fire&&ox.pools>3,'Furnace Ox breathes fire and leaves molten pools '+JSON.stringify(ox));
 const cr=fight(2,26,(b,o)=>{o.type=b.type;o.flail=o.flail||b.st==='flail';o.seen=o.seen||new Set();G.ents.forEach(e=>{if(!e.d.neutral&&!e.d.boss)o.seen.add(e);});o.adds=o.seen.size;}); // every add it dropped, even ones your guns killed at once
 assert.ok(cr.type==='crane'&&cr.flail&&cr.adds>=2,'Sherman Crab charges with its flail and brings support '+JSON.stringify(cr));
 const an=fight(3,16,(b,o)=>{o.type=b.type;o.waves=Math.max(o.waves||0,G.waves.length);o.rk=o.rk||G.strikes.some(s_=>s_.rk);o.reload=o.reload||b.st==='reload';});
 assert.ok(an.type==='anvil'&&an.rk&&an.reload&&an.waves>=1,'Sturmtiger fires its rocket (blast wave), then reloads '+JSON.stringify(an));
 {const w={x:P.x+300,y:P.y,r:300-1,spd:0,max:999,gaps:[Math.PI],gw:0.8,dmg:22,hit:false};G.waves=[w];P.iframes=0;api.update(1/60);assert.ok(!w.hit,'standing in a gap is safe');
  w.gaps=[0];api.update(1/60);assert.ok(w.hit,'outside a gap the ring hits');G.waves=[];}
 const du=fight(4,3,(b,o)=>{o.type=b.type;o.shielded=b.shielded;o.cars=(b.cars||[]).length;});
 assert.ok(du.type==='duke'&&du.shielded&&du.cars===4,'Iron Duke starts shielded with 4 cars '+JSON.stringify(du));
 const B=G.boss;G.arts=[];const hp0=B.hp;api.hurt(B,500);assert.strictEqual(B.hp,hp0,'shield blocks damage');
 api.hurt(B.cars[0],1e9);api.hurt(B.cars[1],1e9);api.update(1/60);assert.strictEqual(B.shield,0.5,'each car takes a quarter off');const h1=B.hp;api.hurt(B,400);assert.ok(Math.abs((h1-B.hp)-200)<1,'half shield halves damage');
 B.cars.forEach(c=>api.hurt(c,1e9));api.update(1/60);assert.ok(!B.shielded,'shield gone with the cars');const h2=B.hp;api.hurt(B,500);assert.ok(Math.abs((h2-B.hp)-500)<1,'full damage');
 api.hurt(B,1e9);for(let i=0;i<120&&api.mode==='play';i++)api.update(1/60);assert.ok(G.bossKills>=1);
 console.log('ironfield ok:',JSON.stringify({ox,cr,an,du}));api.setMode('play');api.endRun('quit');}
// --- Ashlands: the Cinder Clans spawn, and every boss mechanic works ---
if(IN(4)){api.SAVE.selMap='ash';api.startRun();const G=api.G,P=G.p;const seen={};
 for(let i=0;i<60*50;i++){if(api.mode==='play'){api.joy.dx=Math.cos(i/90);api.joy.dy=Math.sin(i/70);api.update(1/60);P.hp=P.maxHp;for(const e of G.ents)seen[e.type]=1;if(i%30===0)api.render();}else api.pick(0);}
 for(const t of ['ashwalker','cinderbike','ashhut','scrapwagon'])assert.ok(seen[t],'Ashlands spawns '+t);
 const reset=(stage)=>{api.setMode('play');G.ents=G.ents.filter(e=>e.d.neutral);G.boss=null;G.stage=stage;G.stageT=74.99;G.bossSpawned=false;G.spawnT=G.helperT=1e9;G.eb=[];G.strikes=[];G.waves=[];api.update(1/60);return G.boss;};
 const tick=(n,fn)=>{for(let i=0;i<n;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}api.update(1/60);P.hp=P.maxHp;if(fn)fn(i);if(i%20===0){api.render();api.R3.on=false;api.render();api.R3.on=true;}}};
 // Cinder Wyrm: burrows (untargetable), emerges, and its segments pass damage to the head
 let W=reset(1);assert.strictEqual(W.type,'wyrm');let hid=false,back=false;tick(60*9,()=>{if(W.hidden)hid=true;if(hid&&!W.hidden)back=true;});
 assert.ok(hid&&back,'wyrm burrows and resurfaces');assert.strictEqual(W.segs.length,6);
 W.hidden=false;const hw=W.hp;api.hurt(W.segs[2],100);assert.ok(Math.abs((hw-W.hp)-60)<1,'segment relays 60% to the head');
 W.hidden=true;const hh=W.hp;api.hurt(W,100);assert.strictEqual(W.hp,hh,'burrowed wyrm takes no damage');W.hidden=false;
 api.hurt(W,1e9);tick(90);assert.ok(W.segs.every(s=>s.dead),'segments go down with the head');
 // Tortoise: thick front armor, so shots into its nose do less than shots into its rear
 let Pr=reset(2);assert.strictEqual(Pr.type,'prophet');const mods_=Object.assign({},P.modules),crew_=G.crew;for(const k in P.modules)P.modules[k]=null;G.crew='';
 const hit=front=>{Pr.x=P.x+300;Pr.y=P.y;Pr.a=0;G.pb.length=0;const h0=Pr.hp;G.pb.push({x:Pr.x+(front?1:-1)*(Pr.r+2),y:Pr.y,vx:front?-300:300,vy:0,dmg:20,life:1,r:5,pierce:0,hits:[],col:'#fff'});api.update(1/60);return h0-Pr.hp;};
 const fr=hit(true),rr=hit(false);assert.ok(fr>0&&rr>0&&fr<rr*0.75,'front armor: nose '+fr+' rear '+rr);
 Object.assign(P.modules,mods_);G.crew=crew_;api.hurt(Pr,1e9);api.update(1/60);
 for(let i=0;i<120&&api.mode==='play';i++)api.update(1/60);if(api.mode!=='play')api.pick(0);
 // Twin Kilns: two at once; the first kill enrages the other, the second ends the fight
 let K=reset(3);assert.strictEqual(K.type,'kiln');const K2=K.twin;assert.ok(K2&&K2.type==='kiln'&&K2.twin===K,'two kilns');
 tick(60*3);const kills0=G.bossKills;api.hurt(K,1e9);api.update(1/60);
 assert.ok(K2.enraged&&G.boss===K2&&G.bossKills===kills0,'other kiln enraged, fight goes on');api.hurt(K2,1e9);
 for(let i=0;i<120&&api.mode==='play';i++)api.update(1/60);assert.strictEqual(G.bossKills,kills0+1,'both down ends the fight');if(api.mode!=='play')api.pick(0);
 // Schwerer Gustav: flak wagons shield it; its huge shells land with a blast wave
 let C=reset(4);assert.strictEqual(C.type,'caldera');let sawWave=false,sawStrike=false;tick(60*9,()=>{if(G.waves.length)sawWave=true;if(G.strikes.length)sawStrike=true;});
 assert.ok(C.vents.length===4&&sawWave&&sawStrike,'Gustav: 4 flak wagons, shells and blast waves');
 const alive=C.vents.filter(v=>!v.dead).length,ch=C.hp;api.hurt(C,400);assert.ok(alive>0&&Math.abs((ch-C.hp)-400*(1-alive/4*0.75))<1,'each living vent blocks 18.75% ('+alive+' alive)');C.vents.forEach(v=>api.hurt(v,1e9));api.update(1/60);
 const ch2=C.hp;api.hurt(C,400);assert.ok(Math.abs((ch2-C.hp)-400)<1,'no vents, full damage');
 // Obsidian Spire: warning line, then a sweeping beam that hurts
 api.setMode('play');G.ents=G.ents.filter(e=>e.d.neutral);G.boss=null;G.bossSpawned=true;api.joy.dx=api.joy.dy=0;P.v=0;
 const sp=api.addEnt('spire',P.x+200,P.y);sp.lt=0;let aimed=false,fired=false,dmg=0;
 for(let i=0;i<60*3;i++){P.v=0;P.iframes=0;const h=P.hp;api.update(1/60);dmg+=Math.max(0,h-P.hp);P.hp=P.maxHp;if(sp.las==='aim')aimed=true;if(sp.las==='fire')fired=true;if(i%20===0)api.render();}
 assert.ok(aimed&&fired&&dmg>0,'spire warns, then its beam hurts: '+dmg.toFixed(1));
 console.log('ashlands ok: wyrm, prophet, twin kilns, caldera');api.setMode('play');api.endRun('quit');}
// --- mastery: at level 8 every module offers a passive or ability capstone, and each one works ---
if(IN(4)){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p;
 const slotOf=Object.fromEntries(Object.entries(api.MODS).map(([k,d])=>[k,d.slot]));
 const dummy=(x,y)=>{const e={type:'tank',d:{hp:1e6,r:16,spd:0,stat:1,contact:0},hp:1e6,max:1e6,r:16,a:0,ta:0,t:99,slow:0,hit:0,flash:0,dead:false,st:'walk',pt:2,spin:0,t2:0,t3:0,x,y};G.ents.push(e);return e;};
 const res={};
 api.MODS_CD_TURRET=api.mkMod('turret',1).cd;
 for(const id in api.MASTERY)for(const pick of [0,1]){
   api.setMode('play');G.ents=G.ents.filter(e=>e.d.neutral);G.spawnT=G.helperT=1e9;G.burns=[];G.mines=[];G.sentries=[];G.drones=[];P.a=0;P.gunO=0;
   const slot=slotOf[id];const m=api.mkMod(id,1);m.lvl=8;P.modules[slot]=m;
   api.afterPick();assert.strictEqual(api.mode,'level',id+' offers mastery');api.pick(pick);
   assert.strictEqual(m.mastery,pick?'a':'p',id+' mastery applied');
   const front=dummy(P.x+120,P.y),back=dummy(P.x-120,P.y);
   while(api.mode!=='play'){api.pick(0);api.setMode('play');}
   const ex0=m.extra;assert.ok(api.AB[id].none?!api.useAbility(slot):api.useAbility(slot),id+'/'+m.mastery+' ability fires');
   const r={burns:G.burns.length,mines:G.mines.length,sentries:G.sentries.length,backHit:back.hp<1e6};
   for(let i=0;i<60*2;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}api.update(1/60);P.hp=P.maxHp;if(i%20===0){api.render();api.R3.on=false;api.render();api.R3.on=true;}}
   r.backHit2=back.hp<1e6;res[id+'/'+m.mastery]=r;
   if(m.mastery==='a'){
     if(id==='cannon')assert.ok(m.extra===3&&m.dmg>24*1.2,'Sabot Rounds pierce and hit harder');
     if(id==='plow')assert.ok(r.backHit,'Earthquake hits behind you');
     if(id==='flamer')assert.ok(r.burns>=12,'Inferno Ring');
     if(id==='mines')assert.ok(r.mines>=12,'Carpet doubles mines');
     if(id==='layer')assert.ok(r.sentries>=2,'Airdrop drops two');
   }else{
     if(id==='drone')assert.strictEqual(m.extra,3,'Swarm Bay adds drones');
     if(id==='turret')assert.ok(m.cd<api.MODS_CD_TURRET,'Twin Mount fires faster');
   }
 }
 // a module gets its mastery offer only once
 const m=P.modules.front;api.setMode('play');api.afterPick();assert.strictEqual(api.mode,'play','no second offer');
 console.log('mastery ok:',Object.keys(res).length,'capstones');api.endRun('quit');}
// --- Overtime is optional after the 4th boss, and the clear counts either way ---
function toChoice(){api.SAVE.selMap='dust';api.startRun();const G=api.G;G.stage=4;G.stageT=74;G.p.rank=3;
  for(let i=0;i<60*30&&(api.mode==='play'||api.mode==='level');i++){if(api.mode==='level'){api.pick(0);continue;}api.update(1/60);G.p.hp=G.p.maxHp;if(G.boss)api.hurt(G.boss,1e9);}
  assert.strictEqual(api.mode,'boss','choice after the last boss');assert.ok(G.cleared&&api.SAVE.cleared.dust);return G;}
if(IN(4)){const wins=api.SAVE.wins,runs=api.SAVE.runs;const G=toChoice();assert.strictEqual(api.SAVE.wins,wins+1,'clear counted before choosing');
 api.pick(0);assert.strictEqual(api.mode,'over');assert.ok(!G.overtime);assert.strictEqual(api.SAVE.runs,runs+1);}
if(IN(4)){const wins=api.SAVE.wins,silver0=api.SAVE.silver;const G=toChoice();api.pick(1);
 assert.strictEqual(api.mode,'play');assert.ok(G.overtime&&!G.boss);
 for(let i=0;i<60*65;i++){api.joy.dx=Math.cos(i/80);api.joy.dy=Math.sin(i/60);api.update(1/60);G.p.hp=G.p.maxHp;if(api.mode==='level')api.pick(0);}
 assert.ok(G.otSilver>0&&G.otT>=60,'overtime pays silver');assert.ok(!G.bossSpawned||!G.boss,'no boss in overtime');
 G.p.hp=1;G.p.iframes=0;api.endRun(false);assert.strictEqual(api.SAVE.wins,wins+1,'dying in overtime is still one win');assert.ok(api.SAVE.silver>=silver0+G.otSilver);
 console.log('overtime ok: lasted',Math.round(G.otT),'s, bonus',G.otSilver);}
// --- no screen shake: the camera stays put even after big explosions ---
if(IN(4)){api.SAVE.selMap='dust';api.startRun();const G=api.G;G.shake=18;api.render();const c1=api.R3.cam.position.clone();G.shake=18;api.render();const c2=api.R3.cam.position;
 assert.ok(c1.distanceTo(c2)<1e-6,'camera does not shake');console.log('no shake ok');api.endRun('quit');}
// --- battlefield: every order can be won and lost, barrels roll and chain, veterans pay, rampage and weather work ---
if(IN(6)){for(const map of ['dust','iron','ash']){api.SAVE.selMap=map;api.startRun();const G=api.G,P=G.p;G.spawnT=G.helperT=G.neutT=G.crateT=G.chestT=1e9;G.ents=[];G.stageT=5;
 const step=(n,fn)=>{for(let i=0;i<n;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}G.stageT=5;P.hp=P.maxHp;api.update(1/60);if(fn&&fn(i))return i;if(i%15===0){api.render();if(i%60===0){api.R3.on=false;api.render();api.R3.on=true;}}}return -1;};
 for(const k in api.ORDERS){ // won
  G.ents=[];P.x=P.y=2100;P.v=0;const done=G.rs.orders||0,sv=G.bonusSilver||0,al=G.allies.length;api.startOrder(k);const o=G.order;step(20);
  if(k==='radio'||k==='rescue'){P.x=o.x;P.y=o.y;}
  step(60*12,()=>{if(k==='convoy'||k==='battery')for(const e of G.ents)if(e.order===o&&!e.dead)api.hurt(e,60);return !G.order;});
  assert.ok(!G.order&&(G.rs.orders||0)===done+1&&G.bonusSilver>sv,map+' '+k+' can be completed');if(k==='rescue')assert.ok(G.allies.length>=al+4,'the squad joins');
  if(k==='radio'){assert.ok(G.air,'planes come');for(let i=0;i<6;i++)api.addEnt('grunt',P.x+150,P.y+i*20);}step(60*4);G.allies=[];}
 for(const k in api.ORDERS){G.ents=[];P.x=P.y=2100;const done=G.rs.orders;api.startOrder(k);const o=G.order;o.t=.5;if(k==='convoy'||k==='battery')step(5);step(90,()=>!G.order);assert.ok(!G.order&&G.rs.orders===done,map+' '+k+' can be missed');}
 step(120);
 // a pushed barrel tips over, rolls and blows up on an enemy; a stack goes off together
 G.ents=[];P.x=P.y=2100;P.a=0;P.v=150;P.modules={front:null,side:null,back:null,top:null};G.pb=[];G.barrels=[{x:2100+P.r+10,y:2100,vx:0,vy:0,a:0,od:0,lie:0,fuse:0,c:0}];const B=G.barrels[0],foe=api.addEnt('tank',2420,2100);foe.d=Object.assign({},foe.d,{spd:0,stat:1,shoot:null});foe.hp=foe.max=1e5;
 api.joy.dx=1;step(150,()=>foe.hp<foe.max);api.joy.dx=0;assert.ok(B.lie>.9&&B.od>60&&foe.hp<foe.max&&!G.barrels.includes(B),map+' barrel rolls into the enemy');
 G.ents=[];api.addBarrels(2500,2100);api.lightBarrel(G.barrels[0]);step(90);assert.strictEqual(G.barrels.length,0,'the whole stack goes');
 // veterans
 for(const v in api.VETS){const s0=G.bonusSilver,n0=G.rs.vets||0,e=api.addEnt('tank',P.x+300,P.y),h=e.hp;api.vetUp(e,v);assert.ok(e.hp>h);step(20);api.hurt(e,1e7);assert.ok(G.rs.vets===n0+1&&G.bonusSilver>s0,v+' veteran pays');}
 // rampage: fills, speeds you up, runs out, then rests
 G.rageCd=0;for(let i=0;i<30;i++)api.rageUp(1);assert.ok(G.rageT>0);step(60*7);assert.ok(G.rageT<=0&&G.rageCd>0&&G.rage===0);api.rageUp(50);assert.ok(G.rageT<=0,'no rampage while resting');
 // weather: lightning hurts enemies, dust shortens their reach, ash slows them; it always ends
 G.ents=[];api.startWeather({dust:'rain',iron:'dust',ash:'ash'}[map]);const t=api.addEnt('tank',P.x+200,P.y);t.hp=t.max=1e5;t.d=Object.assign({},t.d,{shoot:null});step(60*10);if(map==='dust')assert.ok(t.hp<t.max,'lightning strikes');assert.ok(api.R3.fx.rain.count>10,'weather is drawn');step(60*20);assert.ok(!G.wx,'weather passes');
 G.marks=[{k:['windmill','pump','vent'][['dust','iron','ash'].indexOf(map)],x:P.x+5,y:P.y,r:20,ph:0,fall:0}];const n=G.pick.length;step(2);assert.ok(G.marks[0].fall>0,'landmark falls');step(120);assert.strictEqual(G.marks.length,0);
 api.endRun('quit');}
 // driving far away doesn't delete an order's targets, and three trucks out of four are enough when time runs out
 {api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p;G.spawnT=G.helperT=1e9;G.stageT=5;P.x=P.y=600;api.startOrder('battery');P.x=P.y=3900;for(let i=0;i<30;i++){P.hp=P.maxHp;api.update(1/60);}assert.strictEqual(G.ents.filter(e=>e.order===G.order&&!e.dead).length,3,'guns stay');api.endOrder(false);
  api.startOrder('convoy');const n=G.rs.orders||0;G.order.down=3;G.order.t=.01;api.update(1/60);assert.ok(!G.order&&G.rs.orders===n+1);api.endRun('quit');}
 // left alone, a stage brings its own order, and the four orders of a run all differ
 {const g0=api.setMode;api.SAVE.selMap='dust';api.startRun();const G=api.G,seen=[];G.orderQ=Object.keys(api.ORDERS);for(let st=1;st<=4;st++){G.stage=st;G.stageT=14.9;G.bossSpawned=false;G.order=null;for(let i=0;i<30&&!G.order;i++){G.p.hp=G.p.maxHp;api.update(1/60);}assert.ok(G.order,'stage '+st+' order');seen.push(G.order.k);api.endOrder(false);}assert.strictEqual(new Set(seen).size,4);api.endRun('quit');}
 console.log('battlefield ok: orders, barrels, veterans, rampage, weather, landmarks');}
// --- scenery: every plot is dressed, keeps the start, roads and water clear, draws clean numbers, and falls over when driven through ---
if(IN(6)){const R3=api.R3,bad=[];for(const m of api.MAPS){api.SAVE.selMap=m.id;api.startRun();const G=api.G,P=G.p;G.ents=[];G.spawnT=G.helperT=G.neutT=1e9;G.stageT=5;
 assert.ok(R3.props.length>50&&R3.ponds.length>2,m.id+' has scenery');const kinds=new Set(R3.props.map(q=>q.k));
 for(const q of R3.props){if(q.k!=='pole'&&Math.hypot(q.x-2100,q.y-2100)<240)bad.push(m.id+' start');for(const w of R3.ponds)if(Math.hypot(q.x-w.x,q.y-w.y)<w.r)bad.push(m.id+' '+q.k+' in water');}
 for(const t of R3.trees)for(const w of R3.ponds)if(Math.hypot(t.x-w.x,t.z-w.y)<w.r-2)bad.push(m.id+' tree in water');
 const kills=P.kills,sc=G.score;for(const k of kinds){const q=R3.props.find(q=>q.k===k&&!q.fall);P.x=q.x-60;P.y=q.y;P.a=0;api.setMode('play');for(let i=0;i<4;i++){api.update(1/60);api.render();}P.x=q.x;P.y=q.y;for(let i=0;i<40;i++){P.hp=P.maxHp;G.stageT=5;if(api.mode!=='play')api.setMode('play');api.update(1/60);api.render();}assert.strictEqual(q.fall,1,m.id+' '+k+' falls');}
 if(R3.fields.length){const f=R3.fields[0];P.x=f.x;P.y=f.y;api.update(1/60);api.render();assert.ok(f.s.some(s=>s.flat)&&f.s.some(s=>!s.flat),'crops lie down only where you drive');}
 P.x=R3.ponds[0].x;P.y=R3.ponds[0].y;R3.driftT=0;for(let i=0;i<30;i++){P.v=90;api.update(1/60);api.render();}assert.ok(R3.drift,'something drifts by');assert.strictEqual(P.kills,kills);
 for(const im of [R3.fx.outB,R3.fx.outC,R3.fx.outK,R3.fx.detB])for(let i=0;i<im.count*16;i++)if(!isFinite(im.instanceMatrix.array[i])){bad.push(m.id+' NaN');break;}
 api.endRun('quit');}
 assert.deepStrictEqual([...new Set(bad)],[]);console.log('scenery ok: 9 plots');}
// --- menus: the title tank hunts scrap without touching the save, and every menu opens at any point of a run ---
if(IN(6)){const sv=JSON.stringify([api.SAVE.silver,api.SAVE.runs,api.SAVE.ms.prog]);api.showTitle();const G=api.G,x0=G.p.x;let ate=0;for(let i=0;i<60*30;i++){const n=G.ents.length;G.t+=1/60;api.titleLife(1/60);if(G.p.chomp===1)ate++;if(i%30===0)api.render();}
 assert.ok(ate>1&&G.p.x!==x0&&isFinite(G.p.x)&&G.p.x>150&&G.p.x<4050,'title tank eats '+ate);assert.ok(G.parts.length<200&&G.gulp.length<5);assert.strictEqual(JSON.stringify([api.SAVE.silver,api.SAVE.runs,api.SAVE.ms.prog]),sv);
 api.openMap();for(const m of api.MAPS)api.selectPlot(m.id);api.renderQuests();api.openGarage();for(const tab of ['chassis','cap','crew','mod','kit','style','paint','emblem','pennant'])for(const it of api.gItems(tab))if(it.own)api.gTap(tab,it.id);
 api.startRun();api.pauseGame();assert.strictEqual(api.mode,'pause');api.setMode('play');api.endRun(false);api.startRun();api.endRun('quit');console.log('menus ok: title tank ate',ate);}
// --- big moments: every scene runs to its end, puts everything back and never touches the save ---
if(IN(6)){for(const map of ['dust','iron','ash'])for(let st=1;st<=4;st++){api.SAVE.selMap=map;api.startRun();const G=api.G,P=G.p;G.ents.length=0;G.stage=st;G.stageT=74.99;G.spawnT=1e9;api.update(1/60);const B=G.boss;assert.ok(G.cine&&G.cine.b===B,'boss scene '+map+st);
  const x=G.cine.b.in.x,y=G.cine.b.in.y,hp=P.hp;for(let i=0;i<200&&G.cine;i++){api.updateCine(1/60);if(i%8===0)api.render();}
  assert.ok(!G.cine&&G.zoom===1&&B.x===x&&B.y===y&&!B.lift&&P.hp===hp,'the boss ends where it spawned '+B.type);for(let i=0;i<60;i++)api.update(1/60);api.render();}
 const G=api.G,P=G.p,sv=JSON.stringify(api.SAVE);P.rank=2;P.tier=2;P.tline='a';api.rankScene('x');assert.ok(G.cine);for(let i=0;i<200&&G.cine;i++){api.updateCine(1/60);if(i%6===0)api.render();}assert.ok(!G.cine&&api.R3.player.tg.position.y===0);
 for(const f of ['winScene','loseScene']){let d=0;api.setMode('over');api[f](()=>d++);for(let i=0;i<240&&G.cine;i++){api.updateCine(1/60);if(i%6===0)api.render();}assert.strictEqual(d,1,f+' ends once');api.setMode('play');}
 assert.strictEqual(JSON.stringify(api.SAVE),sv);api.render();assert.ok(!api.R3.player.dead,'the burnt tank is rebuilt');console.log('big moments ok');}
// --- the fence holds: enemies and bosses that back away stay inside the map ---
if(IN(6)){for(const [map,st] of [['dust',2],['dust',3],['iron',1],['ash',2]]){api.SAVE.selMap=map;api.startRun();const G=api.G,P=G.p;G.stage=st;G.stageT=74.99;P.x=60;P.y=60;G.spawnT=1e9;for(const k of ['grunt','tank','bomber','heavy'])api.addEnt(k,90,200);
  for(let i=0;i<60*25;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}P.x=60+Math.sin(i/200)*30;P.y=60;P.hp=P.maxHp;api.update(1/60);for(const e of G.ents)if(!e.d.neutral&&!e.hidden&&!e.dead)assert.ok(e.x>=40&&e.y>=40&&e.x<=4160&&e.y<=4160,e.type+' left the map');}}console.log('fence ok');}
// --- working modules: each ability has a pose that leaves the tank as it was; new modules are fitted ---
if(IN(6)){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p;G.spawnT=1e9;for(const id in api.AB){if(api.AB[id].none)continue;assert.ok(api.CASTS[id],'animation for '+id);const D={plow:'front',autocannon:'front',water:'front',broadside:'side',flamer:'side',rockets:'side',troops:'side',smoke:'side',turret:'top',tesla:'top',howitzer:'top',missiles:'top'}[id]||'back';
  for(const ma of ['','a']){P.modules={front:api.mkMod('cannon',1),side:null,back:null,top:null};const m=P.modules[D]=api.mkMod(id,1);if(ma){m.mastery='a';m.lvl=8;}G.stage=1;G.stageT=5;api.setMode('play');const e=api.addEnt('tank',P.x+150,P.y);e.hp=e.max=1e6;e.stun=1e9;
   for(let i=0;i<30;i++){api.update(1/60);api.render();}assert.ok(!G.fit,'fitted '+id);api.useAbility(D);assert.ok(P.casts.length===1,id+' plays');for(let i=0;i<60*24;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}P.hp=P.maxHp;G.stageT=5;api.update(1/60);if(i%3===0)api.render();}
   assert.ok(!P.casts.length&&api.R3.player.top.position.distanceTo(api.R3.player.top0[0])<1e-6&&Math.abs(api.R3.player.top.scale.x-(api.R3.player.topS||1))<1e-6,id+' ends clean');}}console.log('abilities ok');}
// --- livelier enemies: roofs come off, crews bail out and are never real enemies, soldiers panic ---
if(IN(6)){for(const map of ['dust','iron','ash','frost','dune']){api.SAVE.selMap=map;api.startRun();const G=api.G,P=G.p,F=G.mapDef.fam||{};G.ents.length=0;G.spawnT=1e9;P.modules.front=null;
  const h=api.addEnt(F.hut||'hut',P.x+120,P.y),t=api.addEnt(F.tank||'tank',P.x+140,P.y+60),g=api.addEnt(F.grunt||'grunt',P.x+P.r+60,P.y);api.hurt(h,h.max*.6);assert.ok(h.rf!==undefined&&!h.dead);api.hurt(t,1e6);assert.ok(G.bail.length>0&&!G.ents.some(e=>e.bail));
  api.joy.dx=1;api.joy.dy=0;let ran=0;for(let i=0;i<200;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}P.hp=P.maxHp;api.update(1/60);api.render();if(g.pn>0)ran=1;}api.joy.dx=0;assert.ok(ran||g.dead,'soldiers run');assert.ok(!G.bail.length);}console.log('enemies ok');}
// --- the ground remembers: bent grass stands up again, weather residue comes and goes, light turns to evening ---
if(IN(6)){for(const [map,k] of [['dust','rain'],['iron','dust'],['ash','ash'],['frost','snow'],['dune','sand']]){api.SAVE.selMap=map;api.startRun();const G=api.G,P=G.p,R=api.R3;G.spawnT=1e9;G.orderQ=[];const tu=R.tufts[0];P.x=tu.x;P.y=tu.z;G.wx={k,t:0,T:30};
  const run=n=>{for(let i=0;i<n;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}P.hp=P.maxHp;G.stageT=5;api.update(1/20);api.render();}};run(3);assert.ok(tu.t>0,'grass bends');run(300);assert.ok(R.res.k===k&&R.res.v>.3,'residue '+R.res.v);
  P.x=Math.min(3000,tu.x+400);G.wx=null;G.wxAt=1e9;run(1300);assert.ok(tu.t===0||Math.hypot(tu.x-P.x,tu.z-P.y)<90);assert.ok(R.res.v<.05,'residue fades');
  if(R.ponds.length){const q=R.ponds[0];P.x=q.x-20;P.y=q.y;P.v=150;api.render();assert.ok(R.inW,'in water');}G.stage=4;G.stageT=80;for(let i=0;i<300;i++)api.render();assert.ok(R.eve>.9);}console.log('ground ok');}
// --- encounters: the train runs its line and stops, mini-bosses do their trick and pay, the golden truck can be caught ---
if(IN(6)){const run=(n,f)=>{const G=api.G,P=G.p;for(let i=0;i<n;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}P.hp=P.maxHp;G.stageT=5;G.spawnT=G.helperT=1e9;api.update(1/30);if(i%4===0)api.render();if(f&&f(i))return i;}return n;};
  for(const id in api.RAIL){api.SAVE.selMap=id;api.startRun();const G=api.G,P=G.p,L=api.railOf(G.mapDef);assert.ok(L.s1-L.s0>2500,'rail '+id);calm();G.ev={st:1};P.modules.front=null;
    assert.ok(!G.ents.some(e=>e.d.stat&&!e.d.boss&&!e.d.train&&Math.abs((e.x-L.x0)*-L.uy+(e.y-L.y0)*L.ux)<e.r+20),'nothing on the rails '+id);
    G.stage=2;api.startTrain();const T=G.train;P.x=P.y=300;run(900,()=>!T.cars[0].hidden&&!T.cars[3].hidden);assert.ok(G.train&&!T.cars[3].hidden,'all wagons out');
    const s0=G.bonusSilver||0;api.hurt(T.cars[0],1e9);assert.ok(!T.on&&G.bonusSilver>s0&&G.rs.trains===1);run(150);assert.equal(T.v,0);const w=T.cars[2];P.x=w.x+30;P.y=w.y;run(5);assert.ok(w.dead,'wagon eaten');
    for(const e of T.cars)if(!e.dead)api.hurt(e,1e9);run(3);assert.ok(!G.train);
    {api.startTrain();const T=G.train;G.p.x=G.p.y=300;run(900,()=>T.cars.every(c=>!c.hidden));const [loco,w1,w2,w3]=T.cars,at=c=>c.x*L.ux+c.y*L.uy; // the second wagon goes: the last one stops, the engine and the first drive on
     api.hurt(w2,1e9);const l0=at(loco),a0=at(w1),z0=at(w3);run(30);assert.ok(T.on&&w3.ts!==undefined&&w1.ts===undefined&&w3.d.edible===0,'cut behind the hole');run(150,()=>w3.tv===0);const z1=at(w3);assert.ok(Math.abs(z1-z0)<140,'it brakes');run(20);assert.ok(w3.dead||Math.abs(at(w3)-z1)<.01,'it stands');
     assert.ok(loco.dead||Math.abs(at(loco)-l0)>200,'the engine drives on '+(at(loco)-l0));assert.ok(w1.dead||Math.abs(at(w1)-a0)>200);run(1800,()=>!T.on);assert.ok(loco.dead&&w1.dead&&!T.on&&!w3.dead&&G.train===T);assert.equal(G.rs.trains,1,'only a destroyed engine counts');
     api.startTrain();assert.ok(G.train!==T,'the next train may come');const N=G.train;run(1800,()=>w3.dead||!N.on);assert.ok(w3.dead,'the next train clears the line');for(const e of N.cars)if(!e.dead)api.hurt(e,1e9);run(3);assert.ok(!G.train);}
    api.startTrain();if(G.train){G.p.x=G.p.y=200;run(1800,()=>!G.train);assert.ok(!G.train,'train leaves');}}
  for(const k of ['rally','ramdozer','firecall','snowgun','duster']){api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p;calm();G.ev={st:1};P.modules.front=null;G.ents.length=0;const e=api.startMini(k);P.x=e.x+200;P.y=e.y;if(P.x>4100)P.x=e.x-200;let saw=0;
    const g=api.addEnt('tank',e.x+40,e.y+40);run(360,()=>{if(k==='rally'&&g.guard>G.t)saw=1;if(k==='ramdozer'&&e.ch==='go')saw=1;if(k==='firecall'&&G.waves.length)saw=1;if(k==='snowgun'&&G.clouds.length)saw=1;if(k==='duster'&&e.spT>0&&G.eb.length>5)saw=1;});assert.ok(saw,k+' trick');assert.ok(!e.dead);const s0=G.bonusSilver||0;api.hurt(e,1e9);if(!e.dead)api.hurt(e,1e9);assert.ok(e.dead&&G.bonusSilver>s0&&G.rs.minis===1);run(5);assert.ok(!G.mini);}
  {api.startRun();const G=api.G,P=G.p;calm();G.ev={st:1};const e=api.startGold();run(20);assert.ok(!e.dead);P.x=e.x+10;P.y=e.y;run(3);assert.ok(e.dead&&G.rs.golds===1);const f=api.startGold();P.x=P.y=100;if(Math.hypot(f.x-100,f.y-100)<900)P.x=P.y=4000;run(1300);assert.ok(!G.gold,'gold leaves');}
  console.log('encounters ok');}
// --- newly opened plots light up once on the map ---
if(IN(6)){api.setSave({silver:50,maps:['dust'],cleared:{}});const S=api.SAVE;assert.deepStrictEqual(S.seen,['dust']);S.maps.push('iron');api.openMap();assert.ok(S.seen.includes('iron'));for(let i=0;i<300;i++){api.updateMap(1/40);if(i%5===0)api.render();}api.openMap();for(let i=0;i<20;i++)api.updateMap(1/40);api.render();console.log('fresh plots ok');}
if(IN(6)){const want=[null,'aerosan','smk','tsar','obj279'];for(let st=1;st<=4;st++){api.SAVE.selMap='frost';api.startRun();const G=api.G,P=G.p;P.modules.front=null;P.xpNext=1e9;G.ents=[];G.stage=st;G.stageT=74.99;G.spawnT=G.helperT=G.neutT=G.chestT=1e9;let shots=0,cl=0,st_=new Set(),w=0,far=0;
 for(let i=0;i<60*40;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}if(G.cine)api.endCine();api.joy.dx=Math.cos(i/90);api.joy.dy=Math.sin(i/70);api.update(1/60);P.hp=P.maxHp;const b=G.boss;if(!b)continue;if(i===1500)b.hp=b.max*.45;if(i%40===0)api.render();shots=Math.max(shots,G.eb.length+G.strikes.length);cl=Math.max(cl,G.clouds.length);w=Math.max(w,G.waves.length);st_.add(b.st||'');assert.ok(isFinite(b.x+b.y+b.a)&&b.x>=40&&b.y>=40&&b.x<=4160&&b.y<=4160,want[st]+' stays on the map');}
 const b=G.boss;assert.strictEqual(b&&b.type,want[st],'winter boss of stage '+st);assert.ok(shots>2,want[st]+' shoots');
 if(st===1)assert.ok(cl>3,'the propeller throws up snow');if(st===2)assert.ok(b.tu2!==undefined&&b.tu!==undefined,'two turrets aim on their own');
 if(st===3){assert.ok(st_.has('roll')&&st_.has('stuck'),'Tsar Tank charges, then bogs down');b.shield=0;b.weak=G.t+9;let h=b.hp;api.hurt(b,100);const a=h-b.hp;b.weak=0;h=b.hp;api.hurt(b,100);assert.ok(Math.abs(a-(h-b.hp)*1.5)<.01,'stuck means extra damage');}
 if(st===4)assert.ok(st_.has('glide')&&st_.has('aim')&&w>0,'Object 279 glides and fires its big shell');
 api.hurt(b,1e7);assert.ok(b.dead,'winter boss dies');api.render();api.R3.on=false;api.render();api.R3.on=true;api.setMode('play');api.endRun('quit');if(api.endCine)api.endCine();}
 console.log('winter bosses ok');
 // the second set of bosses, each with its trick and its moment of weakness, and the mixed list on a region's third plot
 const need={ebr:['run','swap'],bc25:['burst','flee'],leo:['aim','walk'],strv:['dig','snipe','move'],obj268:['aim','load'],obj277:['shoot','load'],e100:['aim','load'],is7:['rev','ram','stall'],cent:['move','hold'],stb:['sneak','rise','run','drop'],krv:['wind','burst','load'],chief:['hull','move','stall','roll']};
 for(const [map,set] of [['ridge',['ebr','bc25','leo','strv']],['pines',['obj268','obj277','e100','is7']],['dune',['cent','stb','krv','chief']]])for(let st=1;st<=4;st++){const ty=set[st-1];api.SAVE.selMap=map;api.startRun();const G=api.G,P=G.p;P.modules.front=null;P.xpNext=1e9;G.ents=[];G.stage=st;G.stageT=74.99;G.spawnT=G.helperT=G.neutT=G.chestT=1e9;const seen=new Set();let shots=0,weak=0;
  for(let i=0;i<60*45;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}if(G.cine)api.endCine();api.joy.dx=Math.cos(i/90);api.joy.dy=Math.sin(i/70);api.update(1/60);P.hp=P.maxHp;const b=G.boss;if(!b)continue;if(i===1700)b.hp=b.max*.45;if(i%40===0)api.render();shots=Math.max(shots,G.eb.length+G.strikes.length);if(b.weak>G.t)weak++;seen.add(b.st||'walk');assert.ok(isFinite(b.x+b.y+b.a)&&b.x>=40&&b.y>=40&&b.x<=4160&&b.y<=4160,ty+' stays on the map');}
  const b=G.boss;assert.strictEqual(b&&b.type,ty,'boss of '+map+' stage '+st);assert.ok(shots>2,ty+' shoots');for(const s of need[ty])assert.ok(seen.has(s),ty+' never did '+s+': '+[...seen]);assert.ok(weak>60,ty+' shows a weak moment '+weak);
  api.hurt(b,1e7);assert.ok(b.dead,ty+' dies');api.render();api.R3.on=false;api.render();api.R3.on=true;api.setMode('play');api.endRun('quit');if(api.endCine)api.endCine();}
 for(const id of ['farms','white']){const got=new Set();for(let k=0;k<14;k++){api.SAVE.selMap=id;api.startRun();const G=api.G;G.ents=[];G.stage=1;G.stageT=74.99;for(let i=0;i<4&&!G.boss;i++)api.update(1/60);got.add(G.boss.type);if(api.endCine)api.endCine();api.setMode('play');api.endRun('quit');if(api.endCine)api.endCine();}assert.strictEqual(got.size,2,id+' mixes both sets');}
 console.log('second boss set ok');
 // the desert: tanks that dig in, a turret that stops shots, a low tank that is hard to hit, and wind that pushes
 api.SAVE.selMap='dune';api.startRun();const G=api.G,P=G.p;calm();G.ev={st:1};P.modules.front=null;P.xpNext=1e9;G.ents=[];G.spawnT=G.helperT=G.neutT=1e9;const run=n=>{for(let i=0;i<n;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}P.hp=P.maxHp;G.stageT=5;G.wxAt=1e9;api.update(1/60);if(i%9===0)api.render();}};
 const e=api.addEnt('digtank',P.x+290,P.y);run(240);assert.ok(e.dg===1,'the tank digs in '+e.dg);api.render();P.x=e.x-90;P.y=e.y;run(70);assert.ok(e.dead||e.dg<1,'and is driven out');
 const b=api.addEnt('stb',P.x+300,P.y);b.low=1;b.weak=0;let h=b.hp;api.hurt(b,100);const lo=h-b.hp;b.low=0;h=b.hp;api.hurt(b,100);assert.ok(lo<(h-b.hp)*.5,'low means less damage');b.dead=true;
 const top=a=>{G.ents=[];G.wx={k:'sand',t:9,T:30,a};P.x=P.y=2100;P.a=0;P.v=0;let v=0;for(let i=0;i<90;i++){api.joy.dx=1;api.joy.dy=0;run(1);v=Math.max(v,P.v);}api.joy.dx=0;return v;};const w1=top(0),w2=top(Math.PI);assert.ok(w1>w2*1.2,'wind helps '+w1+' '+w2);api.endRun('quit');if(api.endCine)api.endCine();console.log('desert ok');}
// --- solid world: nothing is driven through. Boulders stop the tank until something breaks them, buildings hold, units keep out of both ---
if(IN(4)){const X=api.solid,big=()=>api.R3.rk.filter(q=>q.big&&!q.dead);const worst={};const note=(k,v)=>worst[k]=Math.max(worst[k]||0,v);
 for(const md of api.MAPS){api.SAVE.selMap=md.id;api.startRun();const G=api.G,P=G.p;calm();G.ev={st:1};assert.ok(big().length>8,'boulders on '+md.id+' '+big().length);
  for(const e of G.ents)if(e.d.stat&&!e.d.train&&(e.d.base||e.type)!=='scrap')for(const q of big())assert.ok(Math.hypot(q.x-e.x,q.z-e.y)>q.R+e.r*.9,'boulder in a '+e.type+' on '+md.id+' '+[q.x-e.x,q.z-e.y,q.R,e.r,e.x,e.y]);
  let bad=0,inB=0,n=0;for(let i=0;i<60*40;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}P.hp=P.maxHp;P.rank=0;P.nitro=0;G.stageT=Math.min(G.stageT,40);
   if(i%240===0){const q=big().sort((a,b)=>Math.hypot(a.x-P.x,a.z-P.y)-Math.hypot(b.x-P.x,b.z-P.y))[1+(i/240)%3|0];const d=Math.atan2(q.z-P.y,q.x-P.x);api.joy.dx=Math.cos(d);api.joy.dy=Math.sin(d);}
   api.update(1/60);if(i%4)continue;
   for(const q of X.solCell(P.x,P.y)||[]){if(X.solGone(q)||q.k==='tree'||q.k==='prop')continue;const h=X.hullHit(P,q.x,q.z,q.R*.9);if(h){const v=Math.hypot(h[0],h[1]);if(v>6)bad++;note(q.k,v);}}
   for(const e of G.ents){if(e.dead||e.hidden||e.d.part||e.d.train)continue;if(e.d.stat&&!e.d.boss&&(e.d.base||e.type)!=='scrap'){const h=X.hullHit(P,e.x,e.y,e.r*.9);if(h){const v=Math.hypot(h[0],h[1]);note('house',v);if(v>8)bad++;}}
    else if(!e.d.stat&&!e.d.neutral&&Math.hypot(e.x-P.x,e.y-P.y)<500){n++;for(const o of G.ents)if(o.d.stat&&!o.dead&&!o.d.part&&(o.d.base||o.type)!=='scrap'&&Math.hypot(o.x-e.x,o.y-e.y)<o.r*.6)inB++;}}}
  assert.ok(bad<4,'the tank stays out of solid things on '+md.id+' '+bad);assert.ok(inB<=n*.01,'units stay out of buildings on '+md.id+' '+inB+'/'+n);api.joy.dx=api.joy.dy=0;api.render();api.endRun('quit');}
 api.SAVE.selMap='dust';api.startRun();const G=api.G,P=G.p,put=q=>{G.ents.length=0;P.rank=0;P.nitro=0;P.pin=0;P.a=0;P.v=120;P.x=q.x-q.R-P.r*1.1;P.y=q.z;P.hp=P.maxHp;},go=(q,n)=>{for(let i=0;i<n&&!q.dead;i++){if(api.mode!=='play'){api.pick(0);api.setMode('play');}G.stageT=5;G.spawnT=1e9;api.joy.dx=1;api.joy.dy=0;api.update(1/60);}};calm();
 const B=big().filter(q=>q.x>500&&q.x<3700);let q=B[0];put(q);go(q,30);assert.ok(!q.dead&&P.x<q.x,'a boulder stops the tank');go(q,400);assert.ok(q.dead||P.x>q.x,'nobody stays stuck on it');
 q=B[1];put(q);P.nitro=2;go(q,60);assert.ok(q.dead,'Boost breaks it');q=B[2];put(q);P.rank=2;go(q,60);assert.ok(q.dead,'a big tank breaks it');q=B[3];X.blastScenery(q.x,q.z,90);assert.ok(q.dead,'a blast breaks it');
 const s=api.R3.rk.find(q=>!q.big&&!q.dead&&q.i>=0&&q.x>500&&q.x<3700);put(s);go(s,60);assert.ok(s.dead,'small rocks are crushed');api.joy.dx=0;api.render();
 console.log('solid ok',JSON.stringify(worst));}
// --- hit pause: boosted rams, charges and big boss shells stop the tank (and what it hit) for a moment; normal fighting never does ---
if(IN(4)){api.SAVE.selMap='dust';api.startRun();calm();const G=api.G,P=G.p,dt=1/60;let e;
 const set=(type,v,nitro,gap)=>{G.ents.length=0;G.strikes.length=0;G.eb.length=0;G.spawnT=G.helperT=G.neutT=1e9;G.stageT=5;G.pauseT=0;G.hitstop=0;P.fz=0;P.iframes=0;P.ccd=0;P.rank=0;P.hp=P.maxHp=1e4;P.x=P.y=2000;P.a=0;P.v=v;P.nitro=nitro;for(const k in P.modules)P.modules[k]=null;api.R3.sol&&api.solid.blastScenery(2000,2000,400);
  e=null;if(type){e=api.addEnt(type,2000,2000);e.x=2000+P.r+e.r-4;e.y=2000;e.hp=e.max=1e5;e.hit=0;e.stun=0;}api.joy.dx=1;api.joy.dy=0;};
 set('heavy',290,1.5);api.update(dt);assert.ok(P.fz>0&&e.fz>0,'a boosted ram holds both');const x=P.x,ex=e.x,v=P.v,n=P.nitro;G.parts.push({x:0,y:0,vx:60,vy:0,life:1,max:1,col:'#fff',size:1});const q=G.parts[G.parts.length-1];
 api.update(dt);assert.ok(Math.abs(P.x-x)<.01&&Math.abs(e.x-ex)<2&&P.v===v&&P.nitro===n,'both stand still, speed and Boost are kept');assert.ok(q.x>0,'the rest keeps moving');
 let k=1;while(P.fz>0&&k<60){api.update(dt);k++;}assert.ok(k*dt<.12,'short: '+k);assert.ok(!(e.fz>dt),'both are let go together');const t0=G.t;let again=0;for(let i=0;i<30;i++){P.nitro=1;P.v=290;api.update(dt);if(P.fz>0)again++;}assert.ok(G.t-t0<.6&&!again,'not again right away');
 set('heavy',170,0);api.update(dt);assert.ok(!(P.fz>0)&&!(e.fz>0),'driving into it without Boost');set('grunt',290,1.5);P.rank=0;api.update(dt);assert.ok(!(P.fz>0),'small fry');
 const hit=o=>{set(null,0,0);api.joy.dx=0;G.strikes.push(Object.assign({x:P.x,y:P.y,t:.001,max:1,r:100,dmg:20,ox:0,oy:0},o));api.update(dt);return P.fz>0;};
 assert.ok(hit({big:1}),'a big shell that lands');assert.ok(!hit({}),'a normal shell');assert.ok(!hit({big:1,x:P.x+600}),'a big shell that misses');
 for(const ty of ['is7','tsar']){set(ty,0,0);api.joy.dx=0;G.boss=e;e.st=ty==='is7'?'ram':'roll';e.pt=1;e.a=Math.PI;api.update(dt);assert.ok(P.fz>0&&e.fz>0,ty+' charge');G.boss=null;}
 api.joy.dx=api.joy.dy=0;P.fz=0;api.endRun('quit');console.log('hit pause ok');}
// --- audio: every sound is clean, every effect and every bar of every track plays something that exists ---
if(IN(4)){const A=api.audio;for(const k in A.LAB)for(const o of A.labMake(k)){let p=0,e=0;for(const x of o){assert.ok(isFinite(x),k+' is finite');p=Math.max(p,Math.abs(x));e+=x*x;}assert.ok(p>.05&&p<=1.01&&Math.sqrt(e/o.length)>.003,k+' level '+p);}
 let n=0;const ac={currentTime:0,sampleRate:32000,state:'running',createBuffer:()=>({getChannelData:()=>({set(){}})}),createGain:()=>node(),createBufferSource:()=>{n++;return node();},createBiquadFilter:()=>node(),createStereoPanner:()=>node(),createWaveShaper:()=>node(),createDynamicsCompressor:()=>node(),createConvolver:()=>node(),destination:{}};
 const par=()=>({value:0,setValueAtTime(v){assert.ok(isFinite(v)&&v>=0,'gain '+v);},linearRampToValueAtTime(v,t){assert.ok(isFinite(v)&&isFinite(t));},setTargetAtTime(){},cancelScheduledValues(){}});
 const node=()=>({gain:par(),playbackRate:par(),frequency:par(),pan:par(),threshold:par(),ratio:par(),attack:par(),release:par(),connect(){},start(t){assert.ok(isFinite(t));this.on=1;},stop(){assert.ok(this.on,'started before it stops');}});
 const old=A.AU.ctx;ac.createBuffer=(c,l)=>({getChannelData:()=>new Float32Array(l)});A.audioBuild(ac);
 for(const k in A.SFX)for(const z of [.6,1,2]){const b=n;A.SFX[k](1,z);assert.ok(n>b,'effect '+k);}
 for(const k in A.TRACKS){const T=A.TRACKS[k],sp=60/T.bpm/4;let most=0;for(const I of [0,1])for(let i=0;i<512;i++){const b=n;T.step(i>>4,i%16,i*sp,sp,A.AU.mus,I);most=Math.max(most,n-b);}assert.ok(most>2&&most<34,k+' plays '+most+' at once');}
 const names=new Set(Object.keys(A.SFX));for(const m of html.matchAll(/sfx\('([a-zA-Z]+)'/g))assert.ok(names.has(m[1]),'sound '+m[1]+' exists');A.audioBuild(old);for(const k in A.FILES){const F=A.FILES[k],z=fs.statSync(require('path').join(__dirname,'..','music',F.f+'.mp3')).size/16000;assert.ok(A.TRACKS[k]&&F.a>=F.x&&F.b-F.a>30&&F.b<z,'music file '+k+' loops inside its '+z+' s');}console.log('audio ok',Object.keys(A.LAB).length,'sounds');}
// inspect 3D state after a fresh run
api.SAVE.selMap='dust';api.startRun();for(let i=0;i<60*20;i++){if(api.mode==='play'){api.joy.dx=1;api.joy.dy=0;api.update(1/60);}else if(api.mode==='level')api.pick(0);}
api.render();
const R=api.R3;
console.log('R3 on',R.on,'d',Math.round(R.d),'trees',R.trees.length,'flattened',R.trees.filter(t=>t.flat).length);
const counts={};for(const t in R.parts)counts[t]=R.parts[t][0].im.count;console.log('visible',JSON.stringify(counts));
// only the scenery around the camera is drawn, and a change to a piece reaches the picture
{for(const v of R.views)v.o.instanceMatrix.needsUpdate=true;api.render();let all=0,seen=0;for(const v of R.views){all+=v.o.count;seen+=v.v.count;assert.ok(!v.o.visible,'the full list is never drawn');}assert.ok(seen>0&&seen<all*.4,'draws the scenery nearby: '+seen+' of '+all);
 const n=R.views.find(v=>v.o===R.dec.tuft),A=n.o.instanceMatrix.array;let i=0;while(Math.abs(A[i*16+12]-api.G.cam.x)>300||Math.abs(A[i*16+14]-api.G.cam.y)>200)i++;const X=A[i*16+12],Z=A[i*16+14],has=()=>{const B=n.v.instanceMatrix.array;for(let j=0;j<n.v.count;j++)if(B[j*16+12]===X&&B[j*16+14]===Z)return true;return false;};assert.ok(has(),'a piece near the camera is drawn');n.o.setMatrixAt(i,new R.T.Matrix4().makeScale(0,0,0));n.o.instanceMatrix.needsUpdate=true;api.render();assert.ok(!has(),'a removed piece disappears');}
// picture quality: steps down on a slow phone, stays when that doesn't help, tries again next run
{const Q=api.QS,feed=(ms,n)=>{for(let i=0;i<n;i++)api.watchSpeed(ms);};api.setQuality(0);Q.lock=false;Q.was=0;feed(12,500);assert.strictEqual(Q.q,0,'fast: full quality');feed(28,90);assert.strictEqual(Q.q,1,'slow: one step down');feed(17,900);assert.strictEqual(Q.q,1,'smooth again: stays');
 api.setQuality(0);Q.was=0;feed(33.3,900);assert.ok(Q.q===0&&Q.lock,'a phone fixed at 30 frames keeps the good picture');Q.lock=false;api.setQuality(3);api.render();api.render();api.startRun();assert.strictEqual(Q.q,2,'a new run tries one step better');api.setQuality(0);
 for(let i=0;i<60*20;i++){if(api.mode==='play'){api.joy.dx=1;api.joy.dy=0;api.update(1/60);}else if(api.mode==='level')api.pick(0);}api.render();}
console.log('fx',Object.entries(R.fx).map(([k,v])=>k+':'+v.count).join(' '));
const G=api.G;const ds=G.ents.filter(e=>!e.d.neutral).map(e=>Math.round(Math.hypot(e.x-G.p.x,e.y-G.p.y)));console.log('hostile dists min/median',Math.min(...ds),ds.sort((a,b)=>a-b)[ds.length>>1]);
