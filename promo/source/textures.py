import cv2,numpy as np,json
L=cv2.INTER_LANCZOS4
def contours(mask,scale,minarea,eps):
    cs,_=cv2.findContours(mask,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
    out=[]
    for c in cs:
        if cv2.contourArea(c)<minarea: continue
        p=c[:,0].astype(float); n=len(p); k=np.ones(9)/9
        q=np.stack([np.convolve(np.r_[p[-4:,i],p[:,i],p[:4,i]],k,'valid') for i in(0,1)],1)
        q=cv2.approxPolyDP(q.astype(np.float32)[:,None],eps,True)[:,0]
        if len(q)>3: out.append((q*scale).tolist())
    return out
i5=cv2.imread('src/5.jpg'); s=cv2.resize(i5[45:315,840:1090],None,fx=6,fy=6,interpolation=L)
# deskew from the two horizontal rules of the sign (coords in crop px)
k=1/0.6
srcp=np.float32([[80,617],[812,633],[74,907],[824,920]])*k
dst=np.float32([[80,1040],[1320,1040],[70,1540],[1330,1540]])
H=cv2.getPerspectiveTransform(srcp,dst)
g=cv2.warpPerspective(s,H,(1400,1620),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)[...,1]
g=cv2.GaussianBlur(g,(0,0),3); T=np.full(g.shape,180); T[1060:1360]=192; T[1360:1500]=212; m=((g<T)*255).astype('uint8')
cv2.imwrite('tex/logo_m.png',m)
cv2.imwrite('tex/logo_soft.png',255-cv2.GaussianBlur(255-0*m+0,(0,0),1) if 0 else cv2.GaussianBlur(m,(0,0),1.5))
logo=contours(m,1/1400,60,1.0)
i3=cv2.imread('src/3.jpg'); a=cv2.resize(i3[100:300,190:690],None,fx=6,fy=6,interpolation=L)
ga=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY); bg=cv2.GaussianBlur(ga,(0,0),60)
ma=((cv2.GaussianBlur(ga,(0,0),2).astype(int)<bg.astype(int)*0.0+92)*255).astype('uint8')
cv2.imwrite('tex/art_m.png',ma)
art=contours(ma,1/3000,150,1.0)
json.dump(dict(logo=logo,logo_h=1620/1400,art=art,art_h=1200/3000),open('tex/shapes.json','w'))
print(len(logo),len(art),sum(map(len,logo)),sum(map(len,art)))
def warp(im,pts,w,h,name):
    M=cv2.getPerspectiveTransform(np.float32(pts),np.float32([[0,0],[w,0],[w,h],[0,h]])); r=cv2.warpPerspective(im,M,(w,h),flags=cv2.INTER_CUBIC); cv2.imwrite('tex/'+name,r); return r
i2=cv2.imread('src/2.jpg')
r=[warp(i2,[(1522,306),(1662,308),(1642,433),(1508,424)],440,400,'pic1.png'),
 warp(i3,[(1192,205),(1286,207),(1279,307),(1186,303)],440,400,'poster.png'),
 warp(i3,[(1465,400),(1531,404),(1511,516),(1444,507)],330,400,'menu1.png'),
 warp(i3,[(1537,406),(1610,411),(1590,523),(1516,517)],330,400,'menu2.png'),
 warp(i3,[(1301,513),(1357,520),(1353,615),(1300,602)],300,400,'cake.png')]
# coffee surfaces -> circles
def disc(f,c,ax,ang,name,shr=.97):
    im=cv2.imread(f); k=2000/1932; N=700; y,x=np.mgrid[0:N,0:N]; u=(x-N/2)/(N/2)*shr; v=(y-N/2)/(N/2)*shr
    t=np.radians(ang); X=c[0]+u*ax[0]*np.cos(t)-v*ax[1]*np.sin(t); Y=c[1]+u*ax[0]*np.sin(t)+v*ax[1]*np.cos(t)
    r=cv2.remap(im,(X*k).astype('f4'),(Y*k).astype('f4'),cv2.INTER_CUBIC); cv2.imwrite('tex/'+name,r); return cv2.resize(r,(400,400))
d1=disc('src/6.webp',(813,642),(432,190),2,'crema.png',.84); d2=disc('src/7.webp',(862,775),(508,222),1.5,'latte.png',.86)
row=np.hstack([cv2.resize(x,(int(x.shape[1]*400/x.shape[0]),400)) for x in r+[d1,d2]])
b=np.hstack([cv2.resize(m,(691,800)),cv2.resize(ma,(2000,800))]); b=cv2.cvtColor(b,cv2.COLOR_GRAY2BGR); W=b.shape[1]
row=cv2.copyMakeBorder(row,0,0,0,max(0,W-row.shape[1]),cv2.BORDER_CONSTANT)[:,:W]
cv2.imwrite('out/chk.png',cv2.resize(np.vstack([b,row]),None,fx=.6,fy=.6))
c=cv2.imread('tex/crema.png'); q=((c[...,2].astype(int)-c[...,0])<55).astype('uint8')*255; q=cv2.dilate(q,np.ones((25,25)))
c=cv2.inpaint(c,q,15,cv2.INPAINT_TELEA); cv2.imwrite('tex/crema.png',c)
# wood textures (tileable-ish), grain along x
rng=np.random.default_rng(3)
def noise(h,w,sx,sy): 
    n=rng.standard_normal((h,w)).astype('f4'); n=cv2.GaussianBlur(n,(0,0),sigmaX=sx,sigmaY=sy,borderType=cv2.BORDER_WRAP if 0 else cv2.BORDER_REFLECT); return (n-n.mean())/n.std()
def wood(base,amp,h=1024,w=1024):
    g=noise(h,w,90,2.2)*.55+noise(h,w,40,.8)*.35+noise(h,w,160,25)*.6
    return np.clip(np.array(base,'f4')[None,None]*(1+amp*g[...,None]),0,255)
cv2.imwrite('tex/walnut.png',wood((52,74,112),.13)); cv2.imwrite('tex/redwood.png',wood((58,86,146),.07)); cv2.imwrite('tex/oak.png',wood((104,160,208),.06)); 
F=wood((62,86,142),.15,2048,2048); ph=128
for r_ in range(16):
    off=rng.integers(0,2048); 
    for c in range(3):
        x0=(off+c*683)%2048; idx=np.arange(x0,x0+683)%2048
        F[r_*ph:(r_+1)*ph,idx]*=1+rng.uniform(-.2,.2)*np.array([1,.95,.9]); F[r_*ph:(r_+1)*ph,idx[:3]]*=.5
    F[r_*ph:r_*ph+3]*=.5
cv2.imwrite('tex/floor.png',np.clip(F,0,255))
G=np.full((1024,1024,3),(92,88,92),'f4')*(1+.10*noise(1024,1024,1.2,1.2)[...,None]+.05*noise(1024,1024,8,8)[...,None]); cv2.imwrite('tex/granite.png',np.clip(G,0,255))
