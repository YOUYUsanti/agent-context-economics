"""Small rectangular Sokoban, reverse push distances vs exact-cell forward Dijkstra."""
from functools import lru_cache
from heapq import heappop, heappush
from fractions import Fraction
import re

def area(f,b,p,D):
    done={p}; q=[p]
    for v in q:
        for d in D:
            u=v+d
            if u in f and u not in b and u not in done:
                q.append(u);done.add(u)
    return done

@lru_cache(32)
def reverse(f,g,D):
    # The previous worker must be able to stand two squares behind the landing square.
    left=f-g; dist={};q=[]
    while left:
        a=area(f,g,min(left),D);left=left-a
        seed=(g,min(a));dist[seed]=0;q.append(seed)
    for key in q:
        b,p=key; reach=area(f,b,p,D)
        for v in sorted(b):
            for d in D:
                x,y=v-d,v-2*d
                if x in reach and y in reach:
                    c=b^{x,v}
                    prev=(c,min(area(f,c,y,D)))
                    if prev not in dist:
                        dist[prev]=dist[key]+1;q.append(prev)
    return dist

class Board:
    def __init__(self,rows):
        self.rows=rows; self.w=w=len(rows[0]);self.D=(-w,w,-1,1)
        assert w>2 and all(len(r)==w and r[0]==r[-1]=='#' for r in rows)
        s=''.join(rows)
        assert set(rows[0]+rows[-1])=={'#'} and set(s)<=set('#-.$*@+')
        pick=lambda chars:frozenset(i for i,c in enumerate(s) if c in chars)
        self.f,self.g,self.b=pick('-.$*@+'),pick('.*+'),pick('$*')
        self.p,=pick('@+')
        assert 0<len(self.g)==len(self.b)
        self.table=reverse(self.f,self.g,self.D)
        self.start=self.left(self.b,self.p)
    def left(self,b,p):
        return self.table.get((b,min(area(self.f,b,p,self.D))))
    def forward(self,b=None,p=None):
        # Deliberately separate transitions. Walk and push one cell, keeping exact coordinates.
        s=(tuple(sorted(self.b if b is None else b)),self.p if p is None else p)
        h=[(0,0,s)];best={s:(0,0)};hist={}
        while h:
            n,k,state=heappop(h)
            if (n,k)!=best[state]:continue
            boxes,x=state
            if frozenset(boxes)==self.g:
                path=[]
                while state!=s:
                    state,c=hist[state];path.append(c)
                return (n,k,''.join(path[::-1]))
            r,c=divmod(x,self.w)
            for dr,dc,ch in ((-1,0,'U'),(1,0,'D'),(0,-1,'L'),(0,1,'R')):
                if self.rows[r+dr][c+dc]=='#':continue
                u=(r+dr)*self.w+c+dc
                box=u in boxes
                if box:
                    v=(r+2*dr)*self.w+c+2*dc
                    if self.rows[r+2*dr][c+2*dc]=='#' or v in boxes:continue
                    child=(tuple(sorted((set(boxes)-{u})|{v})),u)
                else:child=boxes,u
                z=n+int(box),k+1
                if z<best.get(child,(10**8,10**8)):
                    hist[child]=state,ch;best[child]=z;heappush(h,(*z,child))
    def draw(self,b,p):
        s=''.join('+' if v in self.g and v==p else '@' if v==p else
            '*' if v in self.g and v in b else '$' if v in b else '.' if v in self.g else
            '-' if v in self.f else '#' for v in range(self.w*len(self.rows)))
        return [s[k:k+self.w] for k in range(0,len(s),self.w)]
    def play(self,path,opt,full=False):
        assert self.start==opt[0]>0 and re.fullmatch('[UDLR]*',path)
        p=self.p;b=self.b;pushes=0;bad=None;death=None
        low=left=self.start;when=0;frames=[]
        def snap(push):
            frames.append(dict(p=p,b=sorted(b),left=left,push=push,pushes=pushes,home=len(b&self.g)))
        snap(False)
        for i,c in enumerate(path,1):
            d=self.D['UDLR'.index(c)];x=p+d;y=x+d;push=x in b
            why='wall' if x not in self.f else 'box_wall' if push and y not in self.f else 'box_box' if push and y in b else None
            if why:
                bad={'step':i,'dir':c,'type':why};break
            p=x
            if push:
                b=b^{x,y};pushes+=1
                left=self.left(b,p)
                if left is None:
                    if death is None:death=i
                elif left<low:
                    low=left;when=i
            snap(push)
            if left==0:break
        k=len(frames)-1;won=left==0
        prog=90*Fraction(self.start-low,self.start)
        bonus=5*(Fraction(opt[0],pushes)+min(1,Fraction(opt[1],k))) if won else 0
        result=dict(route=path,steps=k,pushes=pushes,illegal=bad,dead=death,best=low,best_step=when,last=left,
            won=won,extra=len(path)-k if won else 0,progress=float(prog),efficiency=float(bonus),score=float(prog+bonus))
        if full:result['frames']=frames
        return result
    def certify(self):
        v=self.forward()
        assert v and v[0]==self.start
        r=self.play(v[2],v,True)
        assert r['won'] and r['score']==100 and r['steps']==v[1] and r['pushes']==v[0]
        assert all(t['left']==self.start-t['pushes'] for t in r['frames'])
        return v
