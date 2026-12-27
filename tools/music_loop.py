# music_loop.py <in.mp3> <out.mp3> [end|bpm=N]: cuts the silent ending off a track (whole mp3 frames, nothing is re-encoded)
# and finds the pair of moments (a, b) that sound most alike, so playback can jump from b back to a. Prints the FILES entry for index.html.
# With bpm=N (measure it, the generator is a little off) only whole bars of 4 beats are accepted. With [end] in seconds it only cuts there, for a track that has no matching moments and simply plays to its ending.
import asyncio,base64,sys
from playwright.async_api import async_playwright
BR=[0,32,40,48,56,64,80,96,112,128,160,192,224,256,320,0];SRT=[44100,48000,32000,0]
def frames(d):
    i=0
    if d[:3]==b'ID3': i=10+((d[6]&127)<<21|(d[7]&127)<<14|(d[8]&127)<<7|(d[9]&127))
    while i+4<=len(d):
        if d[i]!=255 or d[i+1]&0xE0!=0xE0: i+=1;continue
        assert d[i+1]&0x1E==0x1A,'only MPEG-1 layer III';sr=SRT[d[i+2]>>2&3];n=144000*BR[d[i+2]>>4]//sr+(d[i+2]>>1&1);yield d[i:i+n],1152/sr;i+=n
JS="""async([s,bpm])=>{const u=Uint8Array.from(atob(s),c=>c.charCodeAt(0)),SR=22050,c=new OfflineAudioContext(2,SR,SR),b=await c.decodeAudioData(u.buffer),l=b.getChannelData(0),r=b.getChannelData(1),N=b.length,x=new Float32Array(N);for(let i=0;i<N;i++)x[i]=(l[i]+r[i])/2;
let end=N;while(end>0&&Math.abs(x[end-1])<.004)end--;
// spectrum every 23 ms in 36 log bands, plus how fast each band rises (the beat)
const n=2048,H=512,T=Math.floor((end-n)/H),B=36,F=new Float32Array(T*B*2),cs=[],sn=[];for(let i=0;i<n;i++){cs[i]=Math.cos(2*Math.PI*i/n);sn[i]=Math.sin(2*Math.PI*i/n);}
const band=k=>Math.floor(B*Math.log(k/4)/Math.log(n/2/4));
for(let t=0;t<T;t++){const re=new Float32Array(n),im=new Float32Array(n);for(let i=0;i<n;i++){let q=0;for(let b=1,y=i;b<n;b<<=1,y>>=1)q=q*2+(y&1);re[q]=x[t*H+i]*(.5-.5*cs[i]);}
 for(let z=2;z<=n;z<<=1)for(let i=0;i<n;i+=z)for(let j=0;j<z/2;j++){const k=j*n/z,a=i+j,b=a+z/2,p=re[b]*cs[k]+im[b]*sn[k],q=im[b]*cs[k]-re[b]*sn[k];re[b]=re[a]-p;im[b]=im[a]-q;re[a]+=p;im[a]+=q;}
 const E=new Float32Array(B);for(let k=4;k<n/2;k++)E[Math.min(B-1,band(k))]+=re[k]*re[k]+im[k]*im[k];for(let b=0;b<B;b++)F[t*B*2+b]=Math.log(E[b]+1e-3);}
for(let t=T-1;t>0;t--)for(let b=0;b<B;b++)F[t*B*2+B+b]=Math.max(0,F[t*B*2+b]-F[(t-1)*B*2+b])*1.5;
const D=B*2,f=t=>t*SR/H|0,W=f(2.2),mean=new Float32Array(D);for(let t=0;t<T;t++)for(let b=0;b<D;b++)mean[b]+=F[t*D+b]/T;for(let t=0;t<T;t++)for(let b=0;b<D;b++)F[t*D+b]-=mean[b];
const sim=(p,q,s)=>{let u=0,v=0,w=0;for(let t=-W;t<=W;t+=s){const P=(p+t)*D,Q=(q+t)*D;for(let b=0;b<D;b++){const y=F[P+b],z=F[Q+b];u+=y*z;v+=y*y;w+=z*z;}}return u/Math.sqrt(v*w+1e-9);};
// the music must not pause around the seam: every half second from 1 s before to 3 s after stays close to the track's level
const lv=new Float32Array(T);let al=0;for(let t=0;t<T;t++){let e=0;for(let i=0;i<H;i++)e+=x[t*H+n/2+i]**2;lv[t]=e/H;al+=e/H/T;}
const h=f(.5),full=(t,p,q)=>{for(let u=t+f(p);u+h<=Math.min(T,t+f(q));u+=h>>1){let e=0;for(let i=0;i<h;i++)e+=lv[u+i];if(e/h<al*.2)return false;}return true;};
const okA=[],okB=[];for(let t=f(2);t<T;t++){okA[t]=t+f(3)<T&&full(t,0,3);okB[t]=full(t,-1.5,0);}
let L=[];for(let q=T-W-2;q>f(50);q--)for(let p=W+1;p<f(28);p++){if(q-p<f(45)||!okA[p]||!okB[q])continue;if(bpm){const z=(q-p)*H/SR*bpm/240;if(Math.abs(z-Math.round(z))*240/bpm>.013)continue;}else if((p*7+q)%3)continue;L.push([0,p,q]);}
// coarse pass, then a careful one around the best
for(const e of L)e[0]=sim(e[1],e[2],16);L.sort((a,b)=>b[0]-a[0]);L=L.slice(0,1500);for(const e of L)e[0]=sim(e[1],e[2],2);L.sort((a,b)=>b[0]-a[0]);
let best=null;for(const e of L.slice(0,40))for(let i=bpm?0:-2;i<=(bpm?0:2);i++){const s=sim(e[1],e[2]+i,1);if(!best||s>best[0])best=[s,e[1],e[2]+i];}
// line the waveforms up to the sample
const A=best[1]*H+n/2,Q=best[2]*H+n/2,M=6000;let bo=0,bs=-1;const O=bpm?260:700;for(let o=-O;o<=O;o++){let u=0,v=0,w=0;for(let i=-M;i<M;i+=3){const y=x[A+i],z=x[Q+o+i];u+=y*z;v+=y*y;w+=z*z;}const s=u/Math.sqrt(v*w+1e-9);if(s>bs){bs=s;bo=o;}}
const db=(i,j)=>{let e=0;for(let k=i;k<j;k++)e+=x[k]*x[k];return (10*Math.log10(e/(j-i)+1e-12)).toFixed(1);};
return {len:b.duration,end:end/SR,a:+(A/SR).toFixed(4),b:+((Q+bo)/SR).toFixed(4),alike:+best[0].toFixed(3),wave:+bs.toFixed(2),beforeB:db(Q-SR,Q),afterA:db(A,A+SR),all:db(0,end)}}"""
async def main():
    raw=open(sys.argv[1],'rb').read();arg=sys.argv[3] if len(sys.argv)>3 else '';bpm=float(arg[4:]) if arg[:4]=='bpm=' else 0;L=list(frames(raw))
    if b'Info' in L[0][0][:64] or b'Xing' in L[0][0][:64]: L=L[1:] # its frame count would be wrong after the cut
    async with async_playwright() as p:
        b=await p.chromium.launch();g=await b.new_page();enc=lambda d:base64.b64encode(d).decode()
        r=await g.evaluate(JS,[enc(b''.join(f for f,_ in L)),bpm]);n=min(len(L),int((float(arg) if arg and not bpm else r['b']+.6)/L[0][1]));d=b''.join(f for f,_ in L[:n]);open(sys.argv[2],'wb').write(d);print(sys.argv[2],len(d)//1024,'KB',r);await b.close()
asyncio.run(main())
