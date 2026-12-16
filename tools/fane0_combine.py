import json,math,cv2
L=json.load(open('/tmp/fane0_line.json'));D=json.load(open('/tmp/fane0_dark.json'))
cx,cy,r=483,1985,403
def near_circle(w): return all(math.hypot(x-cx,y-cy)<r+45 for x,y in ((w[0],w[1]),(w[2],w[3])))
ax,ay,ar=1650,2475,150
def in_apse(w): return all(math.hypot(x-ax,y-ay)<ar+30 and y>ay-10 for x,y in ((w[0],w[1]),(w[2],w[3])))
walls=[w for w in L['walls'] if not near_circle(w) and not in_apse(w)]
walls+=[w for w in D['walls'] if all(983<=x<=1330 and 1108<=y<=1609 for x,y in ((w[0],w[1]),(w[2],w[3])))]
# drop short isolated strays
def ends(w): return [(w[0],w[1]),(w[2],w[3])]
def isolated(w):
    for p in ends(w):
        for v in walls:
            if v is w: continue
            for q in ends(v):
                if math.hypot(p[0]-q[0],p[1]-q[1])<25: return False
            # endpoint touching a segment body
            x0,y0,x1,y1=v; dx,dy=x1-x0,y1-y0; Lq=dx*dx+dy*dy
            if Lq==0: continue
            t=max(0,min(1,((p[0]-x0)*dx+(p[1]-y0)*dy)/Lq))
            if math.hypot(x0+t*dx-p[0],y0+t*dy-p[1])<20: return False
    return True
walls=[w for w in walls if math.hypot(w[2]-w[0],w[3]-w[1])>=120 or not isolated(w)]
def arc(cx,cy,r,a0,a1,n,skip=lambda p,q:False):
    out=[];pts=[(round(cx+r*math.cos(a0+(a1-a0)*k/n)),round(cy+r*math.sin(a0+(a1-a0)*k/n))) for k in range(n+1)]
    for p,q in zip(pts,pts[1:]):
        if not skip(p,q): out.append([p[0],p[1],q[0],q[1]])
    return out
walls+=arc(cx,cy,r,0,2*math.pi,72,lambda p,q:p[0]>cx and q[0]>cx and 1720<=p[1]<=2170 and 1720<=q[1]<=2170)
walls+=arc(ax,ay,ar,0,math.pi,24)
def inr(w,r): return all(r[0]<=x<=r[2] and r[1]<=y<=r[3] for x,y in ((w[0],w[1]),(w[2],w[3])))
for r in [(1240,1540,1340,1600),(560,560,700,700),(1290,900,1430,1000),(1180,1740,1310,1860),(1740,2350,1880,2450)]:
    walls=[w for w in walls if not inr(w,r)]
for w in walls:
    if abs(w[1]-1575)<8 and abs(w[3]-1575)<8:
        if abs(min(w[0],w[2])-1272)<10:
            if w[0]<w[2]: w[0]=1310
            else: w[2]=1310
    if abs(w[0]-1272)<10 and abs(w[2]-1272)<10:
        if abs(min(w[1],w[3])-1575)<12:
            if w[1]<w[3]: w[1]=1610
            else: w[3]=1610
walls+=[[1250,1592,1272,1610],[1300,1555,1310,1575],[76,524,76,1380]]
L['doors']=[{"c":[1272,1610,1310,1575],"kind":"secret"},{"c":[686,670,686,1380],"kind":"bars"}]
L['walls']=walls
json.dump(L,open('walls/walls_fane0.json','w'))
im=cv2.imread('maps/fane0.jpg')
for s in walls: cv2.line(im,(s[0],s[1]),(s[2],s[3]),(0,255,255),6)
for d in L['doors']: c=d['c'];cv2.line(im,(c[0],c[1]),(c[2],c[3]),(255,0,255),12)
cv2.imwrite('/tmp/q0b.jpg',cv2.resize(im,(1050,1350)))
print(len(walls))
