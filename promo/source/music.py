"""Original warm cafe bossa + sound effects, synthesised from scratch (no samples, no licence needed)."""
import numpy as np, sys, wave
from scipy.signal import butter,lfilter,fftconvolve
SR=44100; DUR=float(sys.argv[1]); T=dict(kv.split('=') for kv in sys.argv[2:]); T={k:float(v) for k,v in T.items()}  # shot start times
rng=np.random.default_rng(7); N=int((DUR+3)*SR); bus={k:np.zeros((N,2)) for k in('ep','gtr','bass','dr','mel','fx')}
f=lambda m:440*2**((m-69)/12)
def put(b,x,t,g=1,pan=0):
    i=int(t*SR); 
    if i<0 or i>=N: return
    x=x[:N-i]; a=(pan+1)*np.pi/4; bus[b][i:i+len(x)]+=g*np.stack([x*np.cos(a),x*np.sin(a)],1)*1.2
def lp(x,c,o=2): b,a=butter(o,min(c,SR*.45)/(SR/2)); return lfilter(b,a,x)
def bp(x,l,h): b,a=butter(2,[l/(SR/2),h/(SR/2)],'band'); return lfilter(b,a,x)
def ep(m,d,v=1):
    t=np.arange(int((d+.5)*SR))/SR; w=2*np.pi*f(m)*t; x=np.sin(w+1.3*v*np.exp(-t*3)*np.sin(w))+.18*np.exp(-t*9)*np.sin(w*7); e=np.minimum(1,t/.006)*np.exp(-t*1.1)*np.clip((d+.4-t)/.4,0,1); return x*e*(1+.12*np.sin(2*np.pi*4.6*t))*v
def pluck(m,d,v=1):
    n=int(d*SR); p=int(SR/f(m)); b=lp(rng.uniform(-1,1,p),3200); a=np.zeros(p+1); a[0]=1; a[p-1]=-.5*.995; a[p]=-.5*.995; x=np.zeros(n); x[:p]=b; y=lfilter([1],np.r_[1,np.zeros(p-2),-.4975,-.4975],x); return y*np.clip((d-np.arange(n)/SR)/.08,0,1)*v
def bass(m,d,v=1):
    t=np.arange(int(d*SR))/SR; w=2*np.pi*f(m)*t; return (np.sin(w)+.35*np.sin(2*w)*np.exp(-t*4)+.12*np.sin(3*w)*np.exp(-t*8))*np.minimum(1,t/.008)*np.exp(-t*1.6)*np.clip((d-t)/.06,0,1)*v
def bell(m,d,v=1):
    t=np.arange(int(d*SR))/SR; w=2*np.pi*f(m)*t; return (np.sin(w)+.4*np.sin(w*2.76)*np.exp(-t*5)+.2*np.sin(w*5.4)*np.exp(-t*9))*np.exp(-t*3.2)*np.minimum(1,t/.002)*v
def shaker(v): n=int(.07*SR); return bp(rng.normal(size=n),5500,11000)*np.sin(np.pi*np.arange(n)/n)**2*v
def rim(v): t=np.arange(int(.06*SR))/SR; return (np.sin(2*np.pi*1750*t)+.6*np.sin(2*np.pi*820*t))*np.exp(-t*85)*v
def kick(v): t=np.arange(int(.2*SR))/SR; return np.sin(2*np.pi*(48*t+16*(1-np.exp(-t*30))/10))*np.exp(-t*16)*v
bpm=116; q=60/bpm; bar=4*q
prog=[([53,57,60,64],41),([52,55,59,62],40),([50,53,57,60],38),([55,58,62,65],43),([53,57,60,64],41),([58,62,65,69],46),([55,58,62,65],43),([48,52,58,62],36)]  # Fmaj7 Em7 Dm7 Gm7 | F Bbmaj7 Gm7 C9
mel=[[(0,76,1.5),(1.5,72,.5),(2,69,2)],[(0,71,1.5),(1.5,74,.5),(2,67,2)],[(0,69,1),(1,72,1),(2,77,1.5),(3.5,76,.5)],[(0,74,3)],[(.5,72,.5),(1,76,1),(2,81,2)],[(0,79,1.5),(1.5,77,.5),(2,74,2)],[(0,77,1),(1,74,1),(2,70,1),(3,72,1)],[(0,76,1.5),(2,79,2)]]
nb=int((DUR-2.6)//bar)
for b in range(nb+1):
    t0=b*bar; last=b==nb; ch,rt=([53,57,60,64,67],41) if last else prog[b%8]
    if last:
        for i,m in enumerate(ch): put('ep',ep(m,3.4,.55),t0+i*.05,.16,-.25+.12*i); put('gtr',pluck(m+12,3,.8),t0+.1+i*.09,.14,.35)
        put('bass',bass(rt,3,1),t0,.42); put('mel',bell(84,2.6),t0+.55,.09,.1); break
    for i,m in enumerate(ch): put('ep',ep(m,bar*.95,.5),t0+rng.uniform(0,.012),.115,-.3+.15*i)
    if b>=1:
        for s in(0,1.5,3,): [put('gtr',pluck(m+12 if m<56 else m,.42 if s!=3 else .6,.8),t0+s*q+i*.011,.12,.4) for i,m in enumerate(ch[1:])]
        for s,m,d in((0,rt,1.4),(1.5,rt+7 if rt<42 else rt-5,.5),(2,rt+7 if rt<42 else rt-5,1.4),(3.5,rt,.5)): put('bass',bass(m,d*q),t0+s*q,.40)
    if b>=2:
        for s in range(8): put('dr',shaker(1 if s%2==0 else .55),t0+s*q/2+rng.uniform(0,.005),.085,-.35)
        for s in((0,1.5,3) if b%2==0 else(1,2.5)): put('dr',rim(1),t0+s*q,.085,.2)
        for s in(0,2): put('dr',kick(1),t0+s*q,.26)
        for s,m,d in mel[(b-2)%8]: put('mel',bell(m,max(.6,d*q*1.6)),t0+s*q+rng.uniform(0,.01),.085,.1); put('mel',ep(m,d*q,.6),t0+s*q,.09,.05)
# effects
for i,m in enumerate((88,93,91,96)): put('fx',bell(m,1.6),T['s1']+3.05+i*.11,.09,-.4)
n=int(3.9*SR); t=np.arange(n)/SR; pour=bp(rng.normal(size=n),500,2600)*(1+.5*lp(rng.normal(size=n),9)*18)*np.minimum(1,t/.3)*np.clip((3.9-t)/.4,0,1); put('fx',pour/np.abs(pour).max(),T['s3']+.85,.075)
for _ in range(26): # beans tapping the table
    d=int(.05*SR); tt=np.arange(d)/SR; put('fx',np.sin(2*np.pi*rng.uniform(1100,2300)*tt)*np.exp(-tt*140),T['s4']+.75+rng.uniform(0,2.6),rng.uniform(.03,.075),rng.uniform(-.6,.6))
for i,m in enumerate((100,105,103)): put('fx',bell(m,1.0),T['s6']+1.9+i*.13,.05,.3)
for m in(98,103.4): put('fx',bell(m,1.1),T['s7']+.72,.085,0)
def verb(x,d,w):
    n=int(d*SR); ir=np.stack([lp(rng.normal(size=n),5200)*np.exp(-np.arange(n)/SR*6.9/d) for _ in(0,1)],1); ir/=np.sqrt((ir**2).sum(0)); return x+w*np.stack([fftconvolve(x[:,i],ir[:,i])[:N] for i in(0,1)],1)
mix=verb(bus['ep'],1.3,.3)+verb(bus['gtr']*1.3,1.1,.25)+bus['bass']+verb(bus['dr'],.5,.12)+verb(bus['mel'],1.8,.45)+verb(bus['fx'],1.4,.3)
mix=mix[:int(DUR*SR)]; b,a=butter(2,35/(SR/2),'high'); mix=lfilter(b,a,mix,axis=0); mix=np.tanh(mix/np.percentile(np.abs(mix),99.9)*.95)*.82
k=int(1.3*SR); mix[-k:]*=np.linspace(1,0,k)[:,None]**1.3; print('peak',np.abs(mix).max(),'rms',np.sqrt((mix**2).mean()),'bars',nb)
w=wave.open('out/music.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype('<i2').tobytes())
