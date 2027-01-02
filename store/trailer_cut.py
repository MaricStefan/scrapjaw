# Puts the recorded scenes of make_trailer.py together: pictures, captions, end card, music and sounds -> store/video/scrapjaw-trailer.mp4
# Chrome draws and encodes (H.264 + AAC through WebCodecs); the MP4 file itself is written here.
import base64,mimetypes,struct
RATE=48000
SPLICE=(25.06,7.16) # at this second of the trailer the music jumps to this second of the track, so it finishes with the track's own ending
START=13.40         # where in the track the trailer starts
PRIME=2112          # samples of silence the AAC encoder puts in front
HTML="""<html><head><link href="https://fonts.googleapis.com/css2?family=Black+Ops+One&family=Barlow+Condensed:wght@600&display=swap" rel="stylesheet"></head>
<body><p style="font-family:'Black Ops One'">A</p><p style="font:600 20px 'Barlow Condensed'">A</p></body></html>"""
VIDEO=r"""async o=>{await document.fonts.ready;await document.fonts.load("90px 'Black Ops One'");await document.fonts.load("600 50px 'Barlow Condensed'");
 const W=1920,H=1080,c=new OffscreenCanvas(W,H),x=c.getContext('2d',{alpha:false,willReadFrequently:true}),img=async u=>createImageBitmap(await (await fetch(u)).blob()),icon=await img('icon.png');
 const ease=k=>1-Math.pow(1-Math.max(0,Math.min(1,k)),3),clamp=k=>Math.max(0,Math.min(1,k));
 const text=(s,X,Y,px,col,al)=>{x.font=px+"px 'Black Ops One'";x.textAlign=al||'center';x.textBaseline='alphabetic';x.lineJoin='round';x.shadowColor='rgba(0,0,0,.55)';x.shadowBlur=26;x.lineWidth=px*.15;x.strokeStyle='#14110c';x.strokeText(s,X,Y);x.shadowBlur=0;x.fillStyle='#14110c';x.fillText(s,X,Y+px*.07);x.fillStyle=col;x.fillText(s,X,Y);};
 const stripe=(X,Y,w,h)=>{x.save();x.beginPath();x.rect(X,Y,w,h);x.clip();x.fillStyle='#14110c';x.fillRect(X,Y,w,h);x.fillStyle='#f0b429';for(let i=-h;i<w+h;i+=h*2.4){x.beginPath();x.moveTo(X+i,Y+h);x.lineTo(X+i+h*1.2,Y+h);x.lineTo(X+i+h*2.2,Y);x.lineTo(X+i+h,Y);x.fill();}x.restore();};
 const draw=async n=>{const t=n/o.fps,cut=o.cut.find(c=>n>=Math.round(c[1]*o.fps)&&n<Math.round(c[2]*o.fps))||o.cut[o.cut.length-1],k=n-Math.round(cut[1]*o.fps),q=k/o.fps;
  const im=await img('f/'+cut[0]+'/'+String(k).padStart(4,'0')+'.jpg'),z=1+(n>30&&cut[0]!=='end'?.045*Math.pow(1-clamp(q/.28),3):0);x.globalAlpha=1;x.drawImage(im,W/2-W*z/2,H/2-H*z/2,W*z,H*z);im.close();
  for(const [a,b,s] of o.caps)if(t>=a&&t<b){const i=ease((t-a)/.22),u=clamp((b-t)/.12);x.globalAlpha=Math.min(i,u);const Y=940+(1-i)*50;x.font="104px 'Black Ops One'";const w=x.measureText(s).width;text(s,W/2,Y,104,'#f3ead7');stripe(W/2-w/2*i,Y+32,w*i,15);x.globalAlpha=1;}
  if(cut[0]==='end'){const i=ease(q/.35),g=x.createLinearGradient(0,0,1250,0);g.addColorStop(0,'rgba(16,13,10,.88)');g.addColorStop(.6,'rgba(16,13,10,.6)');g.addColorStop(1,'rgba(16,13,10,0)');x.globalAlpha=i;x.fillStyle=g;x.fillRect(0,0,W,H);
   const X=110-(1-i)*80;x.save();x.beginPath();x.roundRect(X,250,210,210,46);x.clip();x.drawImage(icon,X,250,210,210);x.restore();text('SCRAPJAW',X,640,150,'#f3ead7','left');const w=x.measureText('SCRAPJAW').width;stripe(X,680,w*ease((q-.1)/.4),18);
   x.globalAlpha=ease((q-.35)/.35);x.textAlign='left';x.fillStyle='#f0b429';x.font="600 62px 'Barlow Condensed'";x.fillText('Drive a tank that eats the battlefield.',X,782);x.globalAlpha=ease((q-.7)/.35);x.fillStyle='#f3ead7';x.font="600 54px 'Barlow Condensed'";x.fillText('Plays offline. No ads.',X,856);
   x.globalAlpha=.55*Math.pow(1-clamp(q/.3),2);x.fillStyle='#fff6dc';x.fillRect(0,0,W,H);}
  const f=Math.max(1-t/.12,1-(o.len-t)/.55);if(f>0){x.globalAlpha=clamp(f);x.fillStyle='#000';x.fillRect(0,0,W,H);}x.globalAlpha=1;};
 if(o.still!==undefined){await draw(Math.round(o.still*o.fps));return btoa(Array.from(new Uint8Array(await (await c.convertToBlob({type:'image/jpeg',quality:.9})).arrayBuffer()),v=>String.fromCharCode(v)).join(''));}
 // normal video colors (BT.709, 16-235): left to itself Chrome writes full range, which some players show washed out
 const yuv=new Uint8Array(W*H*1.5),toYuv=()=>{const d=x.getImageData(0,0,W,H).data,U=W*H,V=U*1.25;for(let j=0,p=0,y=0;j<H;j++)for(let i=0;i<W;i++,p+=4)yuv[y++]=16.5+.18259*d[p]+.61423*d[p+1]+.06201*d[p+2];
  for(let j=0,q=0;j<H;j+=2)for(let i=0;i<W;i+=2,q++){const a=(j*W+i)*4,b=a+W*4,r=(d[a]+d[a+4]+d[b]+d[b+4])/4,g=(d[a+1]+d[a+5]+d[b+1]+d[b+5])/4,l=(d[a+2]+d[a+6]+d[b+2]+d[b+6])/4;yuv[U+q]=128.5-.10064*r-.33857*g+.43922*l;yuv[V+q]=128.5+.43922*r-.39894*g-.04027*l;}return yuv;};
 const out=[],S=window.__V={d:out,m:[]};let err=null;const E=new VideoEncoder({output:(k,m)=>{const u=new Uint8Array(k.byteLength);k.copyTo(u);out.push(u);S.m.push([u.length,k.type==='key'?1:0,k.timestamp]);if(m&&m.decoderConfig&&!S.avcc){S.avcc=Array.from(new Uint8Array(m.decoderConfig.description));S.col=m.decoderConfig.colorSpace;}},error:e=>err=String(e)});
 E.configure({codec:'avc1.64002a',width:W,height:H,bitrate:18e6,framerate:o.fps,avc:{format:'avc'},latencyMode:'quality'});
 const N=Math.round(o.len*o.fps);for(let n=0;n<N;n++){await draw(n);const f=new VideoFrame(toYuv(),{format:'I420',codedWidth:W,codedHeight:H,colorSpace:{primaries:'bt709',transfer:'bt709',matrix:'bt709',fullRange:false},timestamp:Math.round(n*1e6/o.fps),duration:Math.round(1e6/o.fps)});E.encode(f,{keyFrame:n%120===0});f.close();while(E.encodeQueueSize>6)await new Promise(r=>setTimeout(r,2));if(err)throw err;}
 await E.flush();if(err)throw err;return {avcc:S.avcc,col:S.col&&{p:S.col.primaries,t:S.col.transfer,m:S.col.matrix,f:S.col.fullRange},m:S.m};}"""
SOUND=r"""async o=>{const R=o.rate,N=Math.round(o.len*R),ac=new OfflineAudioContext(2,N,R),buf=async u=>ac.decodeAudioData(await (await fetch(u)).arrayBuffer()),mus=await buf('music.mp3');
 const play=(b,at,off,g,env)=>{const s=ac.createBufferSource(),v=ac.createGain();s.buffer=b;s.connect(v).connect(ac.destination);v.gain.setValueAtTime(g,0);if(env)env(v.gain);s.start(at,off);};
 const M=.62,[a,z]=o.splice;play(mus,0,o.start,M,g=>{g.setValueAtTime(M,a-.03);g.linearRampToValueAtTime(0,a);});play(mus,a-.03,z-.03,0,g=>{g.setValueAtTime(0,a-.03);g.linearRampToValueAtTime(M,a);});
 for(const [n,s,e] of o.cut){const i=new Int16Array(await (await fetch('p/'+n+'.pcm')).arrayBuffer()),b=ac.createBuffer(2,i.length/2,R);for(let c=0;c<2;c++){const d=b.getChannelData(c);for(let k=0;k<d.length;k++)d[k]=i[k*2+c]/32768;}
  const V=(o.vol[n]===undefined?1:o.vol[n])*.95;play(b,s,0,V,g=>{g.setValueAtTime(V,Math.max(0,e-.04));g.linearRampToValueAtTime(V*.4,e+.05);g.linearRampToValueAtTime(0,e+1.2);});}
 const b=await ac.startRendering(),L=b.getChannelData(0),Q=b.getChannelData(1);let sq=0;for(let i=0;i<N;i++)sq+=L[i]*L[i]+Q[i]*Q[i];const rms=Math.sqrt(sq/N/2),G=.17/rms,top=.84;
 // a limiter that sees 5 ms ahead
 const A=240,pk=new Float32Array(N);for(let i=0;i<N;i++)pk[i]=Math.min(1,top/Math.max(1e-6,G*Math.max(Math.abs(L[i]),Math.abs(Q[i]))));let g=1,low=1;const mn=new Float32Array(N),dq=[];let h=0;for(let i=N-1;i>=0;i--){while(dq.length>h&&pk[dq[dq.length-1]]>=pk[i])dq.pop();dq.push(i);while(dq[h]>i+A)h++;mn[i]=pk[dq[h]];}
 for(let i=0;i<N;i++){g=mn[i]<g?g+(mn[i]-g)*.03:g+(mn[i]-g)*.00012;low=Math.min(low,g);const q=Math.min(1,(N-i)/R/.35),f=Math.min(g,pk[i])*G*q;L[i]*=f;Q[i]*=f;}
 const out=[],S=window.__A={d:out,m:[]};const E=new AudioEncoder({output:(k,m)=>{const u=new Uint8Array(k.byteLength);k.copyTo(u);out.push(u);S.m.push(u.length);if(m&&m.decoderConfig&&m.decoderConfig.description&&!S.asc)S.asc=Array.from(new Uint8Array(m.decoderConfig.description));},error:e=>S.err=String(e)});
 E.configure({codec:'mp4a.40.2',sampleRate:R,numberOfChannels:2,bitrate:192000});for(let i=0;i<N;i+=4800){const n=Math.min(4800,N-i),p=new Float32Array(n*2);p.set(L.subarray(i,i+n),0);p.set(Q.subarray(i,i+n),n);const d=new AudioData({format:'f32-planar',sampleRate:R,numberOfFrames:n,numberOfChannels:2,timestamp:Math.round(i/R*1e6),data:p});E.encode(d);d.close();}
 await E.flush();if(S.err)throw S.err;return {asc:S.asc,m:S.m,rms,gain:G,limit:low};}"""
TAKE="""([w,a,z])=>{const L=window[w].d.slice(a,z);let n=0;for(const u of L)n+=u.length;const o=new Uint8Array(n);n=0;for(const u of L){o.set(u,n);n+=u.length;}let s='';for(let i=0;i<o.length;i+=32768)s+=String.fromCharCode.apply(null,o.subarray(i,i+32768));return btoa(s);}"""

def box(t,*p): d=b''.join(p);return struct.pack('>I4s',len(d)+8,t.encode())+d
def full(t,v,fl,*p): return box(t,struct.pack('>I',v<<24|fl),*p)
MAT=struct.pack('>9i',65536,0,0,0,65536,0,0,0,0x40000000)
def esds(asc,rate):
    def d(tag,b): return bytes([tag,0x80,0x80,0x80,len(b)])+b
    return full('esds',0,0,d(3,struct.pack('>HB',1,0)+d(4,struct.pack('>BBBHII',0x40,0x15,0,0x1800,rate,rate)+d(5,asc))+d(6,b'\x02')))
def track(i,kind,entry,scale,step,sizes,offs,per,keys,dur,media,skip):
    v=kind=='vide';n=len(sizes)
    runs=[(1,per)] if n%per==0 else [(1,per),(len(offs),n%per)]
    stbl=box('stbl',full('stsd',0,0,struct.pack('>I',1),entry),full('stts',0,0,struct.pack('>3I',1,n,step)),full('stss',0,0,struct.pack('>I',len(keys)),*[struct.pack('>I',k+1) for k in keys]) if v else b'',
      full('stsc',0,0,struct.pack('>I',len(runs)),*[struct.pack('>3I',f,c,1) for f,c in runs]),full('stsz',0,0,struct.pack('>2I',0,n),*[struct.pack('>I',s) for s in sizes]),full('stco',0,0,struct.pack('>I',len(offs)),*[struct.pack('>I',o) for o in offs]))
    return box('trak',full('tkhd',0,3,struct.pack('>5I8xhhhh',0,0,i,0,dur,0,0,0 if v else 256,0),MAT,struct.pack('>2I',1920<<16 if v else 0,1080<<16 if v else 0)),
      box('edts',full('elst',0,0,struct.pack('>IIiHH',1,dur,skip,1,0))),
      box('mdia',full('mdhd',0,0,struct.pack('>4IHH',0,0,scale,media,0x55c4,0)),full('hdlr',0,0,struct.pack('>I4s12x',0,kind.encode()),b'Scrapjaw\0'),
       box('minf',full('vmhd',0,1,bytes(8)) if v else full('smhd',0,0,bytes(4)),box('dinf',full('dref',0,0,struct.pack('>I',1),full('url ',0,1))),stbl)))
def mux(V,vd,A,ad,fps,length):
    P={'bt709':1,'smpte170m':6,'bt470bg':5};T={'bt709':1,'smpte170m':6,'iec61966-2-1':13};M={'bt709':1,'smpte170m':6,'bt470bg':5,'rgb':0};c=V['col'] or {}
    colr=box('colr',b'nclx',struct.pack('>3HB',P.get(c.get('p'),1),T.get(c.get('t'),1),M.get(c.get('m'),1),128 if c.get('f') else 0))
    ve=box('avc1',bytes(6),struct.pack('>H16xHHII4xH32xHh',1,1920,1080,0x480000,0x480000,1,24,-1),box('avcC',bytes(V['avcc'])),colr)
    ae=box('mp4a',bytes(6),struct.pack('>H8xHH4xI',1,2,16,RATE<<16),esds(bytes(A['asc']),192000))
    vs=[m[0] for m in V['m']];keys=[i for i,m in enumerate(V['m']) if m[1]];PV,PA=30,24;dur=round(length*1000)
    def lay(base): # half a second of pictures, then half a second of sound, and so on
        vo,ao,o,out=[],[],base,[];i=j=vp=ap=0
        while i<len(vs) or j<len(A['m']):
            if i<len(vs): s=sum(vs[i:i+PV]);vo.append(o);out.append(vd[vp:vp+s]);o+=s;vp+=s;i+=PV
            if j<len(A['m']): s=sum(A['m'][j:j+PA]);ao.append(o);out.append(ad[ap:ap+s]);o+=s;ap+=s;j+=PA
        return vo,ao,out
    def moov(vo,ao): return box('moov',full('mvhd',0,0,struct.pack('>4IiH10x',0,0,1000,dur,65536,256),MAT,bytes(24),struct.pack('>I',3)),
        track(1,'vide',ve,fps*256,256,vs,vo,PV,keys,dur,len(vs)*256,0),track(2,'soun',ae,RATE,1024,A['m'],ao,PA,[],dur,len(A['m'])*1024,PRIME))
    head=box('ftyp',b'isom',struct.pack('>I',512),b'isomiso2avc1mp41');vo,ao,_=lay(0);base=len(head)+len(moov(vo,ao))+8;vo,ao,out=lay(base);d=b''.join(out)
    return head+moov(vo,ao)+struct.pack('>I4s',len(d)+8,b'mdat')+d

async def stage(b,ROOT,TMP):
    pg=await b.new_page()
    async def serve(r):
        u=r.request.url.split('trailer.test/')[1]
        if u=='': return await r.fulfill(body=HTML,content_type='text/html')
        p=ROOT/'icons'/'icon-512.png' if u=='icon.png' else ROOT/'music'/'boss-1.mp3' if u=='music.mp3' else TMP/u[2:]
        await r.fulfill(body=p.read_bytes(),content_type=mimetypes.guess_type(p.name)[0] or 'application/octet-stream')
    await pg.route('https://trailer.test/**',serve);await pg.goto('https://trailer.test/');return pg
async def cut(b,ROOT,TMP,OUT,CUT,CAPS,FPS,still=None):
    pg=await stage(b,ROOT,TMP);o={'cut':CUT,'caps':CAPS,'fps':FPS,'len':CUT[-1][2],'rate':RATE,'start':START,'splice':SPLICE,'vol':{'end':.35}}
    if still is not None:
        for t in still: (TMP/f'still_{t:05.2f}.jpg').write_bytes(base64.b64decode(await pg.evaluate(VIDEO,{**o,'still':t})))
        return
    A=await pg.evaluate(SOUND,o);print('sound: level',round(A['rms'],3),'gain',round(A['gain'],2),'deepest limiting',round(A['limit'],2),flush=True)
    V=await pg.evaluate(VIDEO,o);print('pictures:',len(V['m']),V['col'],flush=True)
    async def take(w,n): return b''.join([base64.b64decode(await pg.evaluate(TAKE,[w,i,i+60])) for i in range(0,n,60)])
    vd=await take('__V',len(V['m']));ad=await take('__A',len(A['m']));OUT.mkdir(parents=True,exist_ok=True)
    f=OUT/'scrapjaw-trailer.mp4';f.write_bytes(mux(V,vd,A,ad,FPS,o['len']));print(f,round(f.stat().st_size/1e6,1),'MB');await pg.close()
