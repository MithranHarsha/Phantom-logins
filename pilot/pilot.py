import numpy as np
from concurrent.futures import ProcessPoolExecutor
r=np.random.default_rng(0)
def dec(c,m=.08):
    p=np.sort(r.beta(m*c,(1-m)*c,400000)); return np.quantile(p,.1),np.quantile(p,.9)
U=300_000;K=20;RATE=2.;P=.08;S=20
def job(a):
    conc,psi,rd,seed=a; r=np.random.default_rng(seed)
    p=np.full(U,P) if conc is None else r.beta(P*conc,(1-P)*conc,U)
    kn=(r.random(U)<.8).astype(float)
    def tr(d):
        n=r.poisson(RATE*d,U);f=r.binomial(n,p);l=n-f;at=np.zeros(U,int)
        if psi: at=r.poisson(psi*RATE*d/.8*kn); s=r.binomial(at,.001); l=l+s; at=at-s
        return f+at,l
    F0,L0=tr(rd);F,L=tr(1);o=np.lexsort((r.random(U),F0/np.maximum(L0,.5)))
    c=min(F[i].sum()/L[i].sum() for i in np.array_split(o,K))
    return (F.sum()-c*L.sum())/(L.sum()*(1+c))
if __name__=='__main__':
    print("published: mean .08, p10 ~.004, p90 ~.20")
    for c in (3,5,8,12,20): print("conc",c,"p10 %.4f p90 %.3f"%dec(c))
    with ProcessPoolExecutor(4) as ex:
        for conc in (None,5,8,12):
            for rd in (1,7):
                print("conc",conc,f"rank {rd}d",end=": ")
                for psi in (0,.01,.05,.25):
                    x=list(ex.map(job,[(conc,psi,rd,s) for s in range(S)]))
                    print(f"true {psi:.0%}->{np.mean(x):.1%} (sd {np.std(x,ddof=1):.2%})",end="  ")
                print()
