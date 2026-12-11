"""Small sound effects made from code (no downloads, no licences). make(name) -> mono float32 at 48 kHz."""
import numpy as np
SR=48000
def _t(d): return np.arange(int(d*SR))/SR
def _noise(n,seed=1): return np.random.default_rng(seed).uniform(-1,1,n)
def _sweep_noise(d,f0,f1,q=0.6,seed=1):
    t=_t(d);x=_noise(len(t),seed);y=np.zeros_like(x);lp=bp=0.0
    f=f0*(f1/f0)**(t/d);k=2*np.sin(np.pi*np.minimum(f,SR/6)/SR)
    for i in range(len(x)):
        lp+=k[i]*bp;hp=x[i]-lp-q*bp;bp+=k[i]*hp;y[i]=bp
    return y/(np.abs(y).max()+1e-9)
def make(name):
    if name=='whoosh': d=0.42;t=_t(d);return _sweep_noise(d,300,4200)*np.sin(np.pi*t/d)**2*0.5
    if name=='swish': d=0.3;t=_t(d);return _sweep_noise(d,2500,600,seed=3)*np.sin(np.pi*t/d)**2*0.4
    if name=='riser': d=2.7;t=_t(d);return (_sweep_noise(d,200,6000,0.35,5)*0.5+np.sin(2*np.pi*np.cumsum(180+700*(t/d)**2)/SR)*0.18)*(t/d)**2*0.6
    if name=='pop': d=0.14;t=_t(d);return np.sin(2*np.pi*np.cumsum(900*np.exp(-t*22)+220)/SR)*np.exp(-t*28)*0.6
    if name=='boing': d=0.5;t=_t(d);return np.sin(2*np.pi*np.cumsum(260+120*np.sin(2*np.pi*13*t)*np.exp(-t*5))/SR)*np.exp(-t*6)*0.5
    if name=='ding': d=0.9;t=_t(d);return sum(np.sin(2*np.pi*f*t)*a for f,a in ((1319,1),(2637,.4),(3955,.18)))*np.exp(-t*5)*0.28
    if name=='boom': d=1.1;t=_t(d);return (np.sin(2*np.pi*np.cumsum(110*np.exp(-t*4)+38)/SR)*np.exp(-t*3.5)+_noise(len(t),7)*np.exp(-t*30)*0.5)*0.75
    if name=='shutter':
        d=0.22;t=_t(d);y=_noise(len(t),9)*(np.exp(-t*140)+np.exp(-np.abs(t-0.09)*160)*(t>0.09));return y*0.55
    if name=='sparkle':
        d=0.8;t=_t(d);y=np.zeros_like(t);r=np.random.default_rng(11)
        for k in range(9):
            s=k*0.06;m=t>=s;y[m]+=np.sin(2*np.pi*r.uniform(2400,5200)*(t[m]-s))*np.exp(-(t[m]-s)*16)
        return y*0.14
    if name=='tick': d=0.06;t=_t(d);return np.sin(2*np.pi*1800*t)*np.exp(-t*90)*0.5
    raise ValueError(name)
