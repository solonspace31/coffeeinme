"""Cut the shots together, add dissolves, Korean captions, end card and sound -> mp4 1920x1080"""
import cv2,json,numpy as np,subprocess,os,sys,glob
from PIL import Image,ImageDraw,ImageFont
PORT='--port' in sys.argv; sys.argv=[a for a in sys.argv if a!='--port']  # 9:16 for Reels
FPS=24; W,H=(1080,1920) if PORT else (1920,1080); FR='out/frv' if PORT else 'out/fr'; X=10  # dissolve frames
L=dict(s1=5.4,s2=4.4,s3=5.2,s4=5.0,s5=4.2,s6=4.0,s7=3.8,s8=5.0); HOLD=2.4
DIS={('s1','s2'),('s7','s8'),('s2','s3')}
n={k:round(v*FPS) for k,v in L.items()}; ks=list(L); st={}; t=0
for i,k in enumerate(ks):
    if i and (ks[i-1],k) in DIS: t-=X
    st[k]=t; t+=n[k]
TOTAL=t+round(HOLD*FPS)
if '--times' in sys.argv: print(TOTAL/FPS,*[f'{k}={v/FPS:.3f}' for k,v in st.items()]); sys.exit()
F=lambda f,s: ImageFont.truetype('fonts/'+f,s); ez=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1))
def layer(lines,align,y,shadow=True):
    """lines: (text,font,size,color,gap,tracking) -> premultiplied RGBA float"""
    im=Image.new('RGBA',(W,H),(0,0,0,0)); sh=Image.new('L',(W,H),0); d=ImageDraw.Draw(im); ds=ImageDraw.Draw(sh)
    for tx,f,s,c,gap,tr in lines:
        ft=F(f,s); w=sum(d.textlength(ch,font=ft)+tr for ch in tx)-tr; x={'c':(W-w)/2,'l':90 if PORT else 110,'r':W-110-w}[align]
        for ch in tx: d.text((x,y),ch,font=ft,fill=c); ds.text((x,y+2),ch,font=ft,fill=255); x+=d.textlength(ch,font=ft)+tr
        y+=s+gap
    a=np.asarray(im).astype('f4')/255; s=cv2.GaussianBlur(np.asarray(sh).astype('f4')/255,(0,0),16)*1.5; s=np.clip(s,0,.62)
    al=a[...,3:]; o=np.dstack([a[...,2::-1]*al, al+(1-al)*s[...,None]]); return o
B='GowunBatang-Bold.ttf'; DD='GowunDodum-Regular.ttf'; wh=(255,250,242,255); am=(255,214,150,255)
cap=[('s1',.5,3.6,layer([('목포 신흥로, 따뜻한 불이 켜진 곳',B,62,wh,0,2)],'c',900)),
 ('s2',.7,4.2,layer([('어서 오세요,',DD,42,am,18,2),('내안의 커피입니다',B,66,wh,0,2)],'l',860)),
 ('s3',.7,5.0,layer([('매주 토요일, 직접 볶은 원두로',DD,42,am,18,2),('한 잔씩 정성껏 내립니다',B,66,wh,0,2)],'l',860)),
 ('s4',.7,4.8,layer([('아메리카노 · 카페라떼 · 아이스 라떼',DD,42,am,18,2),('오늘은 어떤 커피 드실래요?',B,66,wh,0,2)],'l',860)),
 ('s5',.5,4.0,layer([('함께라서 더 맛있는 한 모금',B,62,wh,0,2)],'c',915)),
 ('s6',2.0,3.9,layer([('음~ 이 맛이야!',B,76,wh,0,3)],'c',900)),
 ('s7',.5,3.6,layer([('행복한 휴식이 필요할 때',B,62,wh,0,2)],'c',915))]
end=layer([('로스터리 카페',DD,44,am,14,10),('내안의 커피',B,118,wh,34,8),('전남 목포시 신흥로83번길  ·  SINCE 2020',DD,40,wh,0,2)],'c',735)
if PORT:  # keep text clear of the Reels buttons (right) and caption area (bottom)
    c=lambda k,a,b,big,small=None,s=74: (k,a,b,layer(([(small,DD,46,am,20,1)] if small else [])+[(x,B,s,wh,16,1) for x in big],'c',(1330 if small else 1370)-(s+16)*(len(big)-1)//2))
    cap=[c('s1',.5,3.6,('목포 신흥로,','따뜻한 불이 켜진 곳')), c('s2',.7,4.2,('내안의 커피입니다',),'어서 오세요,',82), c('s3',.7,5.0,('한 잔씩 정성껏 내립니다',),'매주 토요일, 직접 볶은 원두로'),
     c('s4',.7,4.8,('오늘은 어떤 커피','드실래요?'),'아메리카노 · 카페라떼 · 아이스 라떼'), c('s5',.5,4.0,('함께라서','더 맛있는 한 모금')), c('s6',2.0,3.9,('음~ 이 맛이야!',),None,96), c('s7',.5,3.6,('행복한 휴식이','필요할 때'))]
    end=layer([('로스터리 카페',DD,48,am,18,10),('내안의 커피',B,132,wh,40,6),('전남 목포시 신흥로83번길',DD,46,wh,14,1),('SINCE 2020',DD,38,am,0,6)],'c',1215)
g=np.clip((np.arange(H)-H*.42)/(H*.42),0,1)[:,None,None]
gc=np.clip((np.arange(H)-H*.62)/(H*.30),0,1)[:,None,None]**1.0; gc=(np.exp(-((np.arange(H)-1400)/260.)**2)[:,None,None] if PORT else gc); gc=gc*gc*(3-2*gc)
yy,xx=np.mgrid[0:H,0:W]; vig=(1-.17*np.clip((((xx-W/2)/(W/2))**2+((yy-H/2)/(H/2))**2)-.55,0,1.2))[...,None].astype('f4')
def grade(im,k):
    if k in('s1','s8'): return im
    x=np.clip(im/255,0,1)**.86; x=x+.10*(x-.5)*(1-np.abs(2*x-1)); l=x.mean(2,keepdims=True); return np.clip(l+(x-l)*1.13,0,1)*255
TR={k:json.load(open(p)) for k in ks for p in [f'out/track_{k}.json'] if os.path.exists(p)}
def patch(im,k,i):
    """complete the lower stroke of the E in SINCE on the sign (projected per frame)"""
    if PORT or k not in TR: return im
    q=np.array(TR[k][i]); p,s=q[:6],q[6]; x0,y0=(np.floor(p.min(0))-2).astype(int); w,h=(np.ceil(p.max(0))+2).astype(int)-(x0,y0)
    if min(x0,y0,s[0]-2,s[1]-2)<0 or x0+w>=im.shape[1] or y0+h>=im.shape[0]: return im
    m=np.zeros((h*16,w*16),'uint8'); cv2.fillPoly(m,[((p-(x0,y0))*16).round().astype('int32')],255); m=cv2.resize(m,(int(w),int(h)),interpolation=cv2.INTER_AREA)[...,None]/255.
    c=im[int(s[1])-1:int(s[1])+2,int(s[0])-1:int(s[0])+2].reshape(-1,3); c=c[np.argmin(c.sum(1)) if k!='s2' else np.argmax(c.sum(1))].astype('f4')
    r=im[y0:y0+h,x0:x0+w]; im[y0:y0+h,x0:x0+w]=(r*(1-m)+c*m).round().astype('uint8'); return im
def raw(k,i):
    i=min(i,n[k]-1); im=patch(cv2.imread(f'{FR}/{k}_{i:04d}.jpg'),k,i); im=cv2.resize(im,(W,H),interpolation=cv2.INTER_LANCZOS4).astype('f4'); im+= .45*(im-cv2.GaussianBlur(im,(0,0),1.6)); return grade(im,k)
def comp(im,l,a): a_=l[...,3:]*a; return im*(1-a_)+l[...,:3]*255*a
rng=np.random.default_rng(1); grain=[rng.normal(0,1.3,(H,W,1)).astype('f4') for _ in range(5)]
def frame(f):
    act=[k for k in ks if st[k]<=f<(st[k]+n[k] if k!='s8' else TOTAL)]; im=raw(act[0],f-st[act[0]])
    if len(act)>1: u=(f-st[act[1]]+1)/(X+1); im=im*(1-u)+raw(act[1],f-st[act[1]])*u
    im=im*vig
    for k,a,b,l in cap:
        t=(f-st[k])/FPS; al=ez(a,a+.5,t)*(1-ez(b-.4,b,t))
        if al>0: im=comp(im*(1-.62*gc*al),l,al)
    t=(f-st['s8'])/FPS; e=ez(3.3,4.6,t)
    if e>0: im=comp(im*(1-.80*g*e),end,e)
    tt=f/FPS; im=im*ez(0,.7,tt)*(1-ez(TOTAL/FPS-.7,TOTAL/FPS-.05,tt)) + grain[f%5]
    return np.clip(im,0,255).astype('uint8')
if __name__=='__main__':
    if '--still' in sys.argv:
        for x in sys.argv[sys.argv.index('--still')+1].split(','): cv2.imwrite(f'out/post_{x}.jpg',frame(int(float(x)*FPS)))
        sys.exit()
    a,b,o=int(sys.argv[1]),min(int(sys.argv[2]),TOTAL),sys.argv[3]; cv2.setNumThreads(1)
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-threads','1','-preset','medium','-crf','18','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',o],stdin=subprocess.PIPE)
    for f in range(a,b): p.stdin.write(frame(f).tobytes())
    p.stdin.close(); p.wait()
