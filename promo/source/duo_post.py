"""Cut the duo reel: captions inside the Reels safe area, 1080x1920."""
import cv2,numpy as np,subprocess,sys
from PIL import Image,ImageDraw,ImageFont
FPS=24; W,H=1080,1920; X=10; L=dict(d1=2.6,d2=4.6,d3=3.4,d4=3.4,d5=5.4); ks=list(L); n={k:round(v*FPS) for k,v in L.items()}; st={}; t=0
for k in ks:
    if k=='d5': t-=X
    st[k]=t; t+=n[k]
TOTAL=t
if '--times' in sys.argv: print(TOTAL/FPS,f"twinkle={st['d3']/FPS+2.4:.3f}"); sys.exit()
ez=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1))
B='GowunBatang-Bold.ttf'; DD='GowunDodum-Regular.ttf'; wh=(255,250,242,255); am=(255,218,160,255)
def layer(lines,y):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); sh=Image.new('L',(W,H),0); d=ImageDraw.Draw(im); ds=ImageDraw.Draw(sh)
    for tx,f,s,c,gap,tr in lines:
        ft=ImageFont.truetype('fonts/'+f,s); x=(W-(sum(d.textlength(ch,font=ft)+tr for ch in tx)-tr))/2
        for ch in tx: d.text((x,y),ch,font=ft,fill=c); ds.text((x,y+2),ch,font=ft,fill=255); x+=d.textlength(ch,font=ft)+tr
        y+=s+gap
    a=np.asarray(im).astype('f4')/255; s=np.clip(cv2.GaussianBlur(np.asarray(sh).astype('f4')/255,(0,0),16)*1.6,0,.65); al=a[...,3:]; return np.dstack([a[...,2::-1]*al,al+(1-al)*s[...,None]])
cap=[('d1',-1,2.45,layer([('커피 한잔 할까요?',B,96,wh,0,1)],1425)),('d2',.9,4.4,layer([('함께라서 더 맛있는 커피',B,84,wh,0,1)],1435)),
 ('d3',.4,3.2,layer([('따뜻하게 한 모금,',B,84,wh,0,1)],1435)),('d4',.4,3.1,layer([('마음까지 포근하게',B,84,wh,0,1)],1435))]
end=layer([('로스터리 카페',DD,46,am,14,10),('내안의 커피',B,128,wh,38,6),('SINCE 2020',DD,36,am,0,6)],1275)
Y=np.arange(H); gc=np.exp(-((Y-1500)/230.)**2)[:,None,None]; ge=np.clip((Y-H*.60)/(H*.14),0,1)[:,None,None]
yy,xx=np.mgrid[0:H,0:W]; vig=(1-.16*np.clip((((xx-W/2)/(W/2))**2+((yy-H/2)/(H/2))**2)-.55,0,1.2))[...,None].astype('f4')
def raw(k,i):
    im=cv2.resize(cv2.imread(f'out/duo/{k}_{min(i,n[k]-1):04d}.jpg'),(W,H),interpolation=cv2.INTER_LANCZOS4).astype('f4'); im+=.45*(im-cv2.GaussianBlur(im,(0,0),1.6))
    x=np.clip(im/255,0,1)**.92; x=x+.10*(x-.5)*(1-np.abs(2*x-1)); l=x.mean(2,keepdims=True); return np.clip(l+(x-l)*1.14,0,1)*255
def comp(im,l,a): return im*(1-l[...,3:]*a)+l[...,:3]*255*a
rng=np.random.default_rng(1); grain=[rng.normal(0,1.2,(H,W,1)).astype('f4') for _ in range(5)]
def frame(f):
    act=[k for k in ks if st[k]<=f<st[k]+n[k]]; im=raw(act[0],f-st[act[0]])
    if len(act)>1: u=(f-st[act[1]]+1)/(X+1); im=im*(1-u)+raw(act[1],f-st[act[1]])*u
    im=im*vig
    for k,a,b,l in cap:
        t=(f-st[k])/FPS; al=ez(a,a+.4,t)*(1-ez(b-.35,b,t)) if t>=0 else 0
        if al>0: im=comp(im*(1-.55*gc*al),l,al)
    e=ez(1.9,2.9,(f-st['d5'])/FPS)
    if e>0: im=comp(im*(1-.66*ge*e),end,e)
    return np.clip(im*(1-ez(TOTAL/FPS-.45,TOTAL/FPS-.04,f/FPS))+grain[f%5],0,255).astype('uint8')
if __name__=='__main__':
    a,b,o=int(sys.argv[1]),min(int(sys.argv[2]),TOTAL),sys.argv[3]; cv2.setNumThreads(1)
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-threads','1','-preset','medium','-crf','18','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',o],stdin=subprocess.PIPE)
    for f in range(a,b): p.stdin.write(frame(f).tobytes())
    p.stdin.close(); sys.exit(p.wait())
