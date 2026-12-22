"""Recalcula H1 e H2 da Fase 1 sem importar o código do projeto e compara pessoa a pessoa.
    python experimentos/testes/conferencia_fase1.py <CACHE>      (na raiz do repositório)
Escrito depois de ver os resultados, só como auditoria."""
import sys
import numpy as np, pandas as pd
from scipy.linalg import eigh, inv, sqrtm
from scipy.stats import wilcoxon
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA
Z=[np.load(f'{sys.argv[1]}/sujeito_{s:02d}.npz') for s in range(1,55)]
d={(i,e):(z[f'C_{e}_8_canais'],z[f'y_{e}']) for i,z in enumerate(Z) for e in 'TE'}
def al(C,R): A=np.real(inv(sqrtm(R))); return np.einsum('ij,njk,kl->nil',A,C,A)
W={k:al(C,C.mean(0)) for k,(C,_) in d.items()}
def fit(C,y):
    a,b=C[y==0].mean(0),C[y==1].mean(0); V=eigh(a,a+b)[1][:,[0,1,2,5,6,7]]
    f=lambda C:(lambda v:np.log(v/v.sum(1,keepdims=True)))(np.stack([np.einsum('i,nij,j->n',w,C,w) for w in V.T],1))
    m=LDA(solver='lsqr',shrinkage='auto').fit(f(C),y); return lambda C:m.predict(f(C))
r=[]
for i in range(54):
    ks=[(j,e) for j in range(54) if j!=i for e in 'TE']
    X=np.concatenate([W[k] for k in ks]); y=np.concatenate([d[k][1] for k in ks]); CE,yE=d[i,'E']; CT,yT=d[i,'T']
    R1=CT[:40].mean(0); R0=np.mean([d[k][0].mean(0) for k in ks],0)
    m1=fit(np.concatenate([X,np.repeat(al(CT[:40],R1),5,0)]),np.concatenate([y,np.repeat(yT[:40],5)])); m0=fit(X,y)
    l=[]
    for m,R,n0 in ((m1,R1,40),(m0,R0,10)):
        l+=[(m(al(CE,R))==yE).mean(), np.mean([m(al(CE[t:t+1],(n0*R+CE[:t+1].sum(0))/(n0+t+1)))[0]==yE[t] for t in range(100)])]
    r.append(l)
r=np.array(r); print(100*r.mean(0)); p=pd.read_csv('resultados/agente/fase1/por_pessoa.csv')
for k,(m,n) in enumerate([('fixo',40),('cumulativo',40),('zero_fixo',0),('zero_cumulativo',0)]):
    a=p[(p.metodo==m)&(p.canais==8)&(p.n_calib==n)].sort_values('sujeito').acc.values; print(m,'pessoas que diferem',(abs(a-r[:,k])>1e-9).sum())
for a,b in ((1,0),(3,2)): print('dif',100*(r[:,a]-r[:,b]).mean(),'p',wilcoxon(np.round(r[:,a]-r[:,b],9)).pvalue)
