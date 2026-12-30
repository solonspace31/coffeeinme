"""Reels short: two guests by a sunny window share a coffee (stylised 3D characters)."""
import sys,os,math,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, cafe as C
from cafe import V,M,Person,Steam,mat,box,bb,ball,tube,empty,cyl,lathe,smoothprof,obj,glassmat
FPS=24; pi=math.pi; DUR=dict(d1=2.6,d2=4.6,d3=3.4,d4=3.4,d5=5.4)
def ss(a,b,x): t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
def blink(t,o=0): return max(0,1-abs(((t+o)%2.7)-1.3)/.09)
def bump(m,kind,scale,strength,dist=.002):
    nt=m.node_tree; N=nt.nodes
    if 'bmp' in N: return m
    b=next(n for n in N if n.type=='BSDF_PRINCIPLED'); c=N.new('ShaderNodeTexCoord'); t=N.new('ShaderNodeTexWave' if kind=='wave' else 'ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; k=N.new('ShaderNodeBump'); k.name='bmp'; k.inputs['Strength'].default_value=strength; k.inputs['Distance'].default_value=dist
    if kind=='wave': t.bands_direction='X'; t.inputs['Distortion'].default_value=1.2; t.inputs['Detail Scale'].default_value=3
    nt.links.new(c.outputs['Object'],t.inputs['Vector']); nt.links.new(t.outputs[0],k.inputs['Height']); nt.links.new(k.outputs[0],b.inputs['Normal']); return m
class Guest(Person):
    def _hair(s,style,hr,hc,R):
        bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=96,v_segments=64,radius=1); w=style=='pony'
        for v in bm.verts:
            d=v.co.normalized(); az=math.atan2(d.x,-d.y); el=math.asin(max(-1,min(1,d.z))); f=abs(az)
            if w: # centre-left parting, swept back, ears showing
                q=abs(az+.12); line=.86-.62*ss(.0,.75,q)-.42*ss(.75,1.15,f)-.62*ss(1.5,2.1,f); vol=.225
            else: # short, side-parted fringe
                line=.50+.26*math.exp(-((az-.22)/.17)**2)-.05*math.cos(az*9)*(f<.8)-.50*ss(.78,1.12,f)-.62*ss(1.6,2.1,f); vol=.255
            r=R*(.86+vol*ss(line-.09,line+.07,el)); 
            if not w: r+=R*.07*ss(.3,1.2,el)*(1+.35*math.sin(az*5+el*4))
            v.co=hc+V((d.x*.99,d.y*.97,d.z))*r
        obj('hair',bm,hr,True,parent=s.head)
        if w:
            ball(.034,hc+V((.02,.185,-.03)),hr,(1.2,.9,1),s.head); tube([hc+V((.02,.19,-.03)),hc+V((.10,.20,-.09)),hc+V((.165,.12,-.19)),hc+V((.155,.02,-.31))],.040,hr,parent=s.head,radii=[.8,1.25,1.0,.25])
            for q in(-1,1):
                tube([s.hp(q*.105,.135,.004),s.hp(q*.166,.035,.024),hc+V((q*.192,-.075,-.075)),hc+V((q*.168,-.105,-.165))],.013,hr,parent=s.head,radii=[.3,1.0,.85,.25])
def dress(p,kind):
    T=p.torso; hc,R,hp=p.hc,p.R,p.hp; p.pz=[-.9,-.9]
    for q in(-1,1): ball(.047,(q*.148,0,.375),C.MATS['top#a9c6e4' if kind=='shirt' else 'top#eadcc4'],parent=T)
    for e in p.shoe: e.children[1].hide_render=True
    # teeth for the open smile
    bm=bmesh.new(); n=10; A=[]; B=[]
    for i in range(n+1):
        u=-1+2*i/n; A.append(bm.verts.new(hp(.034*u,-.0665,.0042))); B.append(bm.verts.new(hp(.031*u,-.0665-.0125*(1-.55*u*u),.0042)))
    for i in range(n): bm.faces.new((A[i],A[i+1],B[i+1],B[i]))
    p.teeth=obj('teeth',bm,mat('teeth','#fffaf2',.25),True,parent=p.head)
    if kind=='shirt':
        m=mat('collar','#bcd3ea',.75)
        for q in(-1,1):
            bm=bmesh.new(); a=[];b=[]; k=14
            for i in range(k+1):
                u=i/k; th=pi/2-u*pi*.93; cx=math.cos(th)*q; sy=math.sin(th); tip=ss(.72,1,u)
                a.append(bm.verts.new((.070*cx,.064*sy-.004,.492-.012*u))); b.append(bm.verts.new((.112*cx+q*.022*tip,.100*sy-.004-.016*tip,.437-.052*tip)))
            for i in range(k): bm.faces.new((a[i],a[i+1],b[i+1],b[i]))
            o=obj('col',bm,m,True,parent=T); md=o.modifiers.new('s','SOLIDIFY'); md.thickness=.006
        tube([(0,-.086,.415),(.0,-.113,.36),(0,-.1235,.25),(0,-.127,.10)],.0035,m,parent=T)
        for z,y in((.365,-.114),(.285,-.1235),(.205,-.126),(.125,-.128)): ball(.0075,(.012,y,z),mat('button','#f2efe6',.3),(1,.5,1),T,u=14,v=10)
        bump(C.MATS['top#a9c6e4'],'noise',90,.25)
    else:
        next(o for o in T.children if o.type=='CURVE').hide_render=True; lathe([(.082,.436),(.062,.455),(.056,.48),(.055,.56)],C.MATS['skin'+HE['skin']],parent=T)
        rib=bump(mat('rib','#e6d7bd',.95,sheen=.5),'wave',60,.5); tube([(.088*math.cos(i*pi/4),.075*math.sin(i*pi/4)-.004,.434) for i in range(8)],.0155,rib,parent=T,cyclic=True)
        bump(C.MATS['top#eadcc4'],'wave',34,.6,.004)
def face(p,eyes,mouth,bl=0): p.face(eyes,mouth,bl); p.teeth.hide_render=mouth!='laugh'
SHE=dict(name='she',skin='#f1c4a6',hair='#33201a',top='#a9c6e4',pants='#5b6b86',style='pony',shoe='#f1ece2')
HE=dict(name='he',skin='#ecb994',hair='#211815',top='#eadcc4',pants='#4a4f5e',style='fringe',shoe='#7a4a2c')
XS,XH=-.335,.345
def hold(p,cup,pos,s,side,x,hy=0,hp=0,ht=0,lean=.09,both=1,tilt=.62,roll=0):
    """side=+1: handle at the guest's right hand; -1 mirrored. s: 0 held at pos .. 1 at the lips"""
    r,h=.051,.11; k=dict(pel=.52,lean=lean,hy=hy*(1-.7*s),hp=hp-.15*ss(.7,1,s),ht=ht*(1-s)); p.pose((x,0),0,**k)
    up=min(1,s/.75); up=up*up*(3-2*up); tl=max(0,(s-.6)/.4)*tilt; mo=M.Translation(p.mouth())@M.Rotation(-tl,4,'X')@M.Translation((0,-r,-h+.004))
    loc=V(pos).lerp(mo.translation,up)+V((0,-.05,0))*math.sin(pi*up); m=M.Translation(loc)@M.Rotation(-tl if s>.6 else 0,4,'X')@M.Rotation(roll,4,'Y'); cup.matrix_world=m@M.Rotation(0 if side>0 else pi,4,'Z')
    g=m@V((-side*(r+.043),0,h*.52)); rest=V((x+side*.06,-.27,.775)); fr=1 if side>0 else 0; p.pz=[-.9,-.9]; p.pz[fr]=-.05-.85*both; o=rest.lerp(m@V((side*(r+.022),-.018,.030)),both); p.pose((x,0),0,hands=(g,o) if side>0 else (o,g),**k)
def room(sc):
    wall=mat('wall','#e8dcc8',.9); oak=mat('oakt',img='oak.png',scale=1.2,rough=.42,coat=.2); wood=mat('woodw',img='walnut.png',scale=1.1,rough=.5); bk=mat('blackm','#1b1b1d',.4); lea=mat('leather','#5a2f22',.4,coat=.25); fl=mat('floor',img='floor.png',scale=.55,rough=.4,coat=.2)
    X=-1.12; Y=3.3; H=3.1
    bb(X-.2,3.2,-3.4,Y,-.05,0,fl,bev=0); bb(X-.2,3.2,Y,Y+.1,0,H,wall,bev=0); bb(3.1,3.2,-1.5,Y,0,H,wall,bev=0); bb(X-.2,3.2,-3.4,Y,H,H+.1,mat('ceil','#efe6d6',.9),bev=0)
    bb(X-.2,X,-3.4,Y,0,.80,wall,bev=0); bb(X-.2,X,-3.4,Y,2.72,H,wall,bev=0); bb(X-.24,X+.10,-3.4,Y,.78,.835,wood,bev=.008)
    for y0,y1 in((-1.75,.95),(1.35,2.95)): # black grid windows in timber frames
        for y in(y0-.09,y1): bb(X-.2,X+.03,y,y+.09,.83,2.72,wood)
        bb(X-.2,X+.03,y0-.09,y1+.09,2.64,2.74,wood); n=round((y1-y0)/.54)
        for i in range(n+1): y=y0+(y1-y0)*i/n; w=.03 if i%2==0 else .014; bb(X-.12,X-.07,y-w/2,y+w/2,.83,2.65,bk,bev=.003)
        for z in(.85,1.45,2.05,2.63): bb(X-.12,X-.07,y0,y1,z-.012,z+.012,bk,bev=.003)
    bb(X-.2,X,-3.4,-1.84,.8,2.74,wall,bev=0); bb(X-.2,X,1.04,1.26,.8,2.74,wall,bev=0); bb(X-.2,X,3.04,Y,.8,2.74,wall,bev=0)
    # street outside
    sky=mat('sky','#eaf2fa',.9,emit=1.5); bb(-14,-13.9,-14,22,-1,12,sky,bev=0).visible_shadow=False
    for i,(c,h) in enumerate((('#d9cbb4',4.2),('#b98067',3.3),('#e6dfd0',5.0),('#a9b3a6',3.5),('#cfa98b',4.4),('#dcd3c4',3.8))):
        y=-7+i*3.6; m=mat('ob%d'%i,c,.9,emit=.45); bb(-9,-8,y,y+3.5,-.2,h,m,bev=0)
        for k in(0,1): bb(-8.02,-7.98,y+.5+k*1.5,y+1.4+k*1.5,.9,2.2,mat('ow','#6f7f8c',.3,emit=.3),bev=0)
    bb(-8,X-.2,-12,20,-.2,-.05,mat('pave2','#b8b0a4',.9),bev=0)
    for i,y in enumerate((1.0,3.6,6.4)): C.plant('tree',(-3.6,y,-.05),i+1)
    # our table + chairs
    bb(-.74,.74,-.665,-.115,.70,.74,mat('tabw',img='walnut.png',scale=.9,rough=.36,coat=.3),bev=.012); 
    cyl(.034,.70,(0,-.39,0),bk); cyl(.23,.02,(0,-.39,0),bk)
    def bent(x,y,yaw):
        e=empty('ch',(x,y,0),yaw); cyl(.21,.035,(0,0,.43),wood,parent=e)
        tube([(-.19,.16,.02),(-.19,.18,.45),(-.19,.23,.80),(0,.26,.93),(.19,.23,.80),(.19,.18,.45),(.19,.16,.02)],.016,wood,parent=e); tube([(-.18,.235,.70),(0,.262,.72),(.18,.235,.70)],.022,wood,parent=e)
        for q in(-1,1): tube([(q*.15,-.14,.43),(q*.18,-.18,.02)],.015,wood,parent=e)
    for x in(XS,XH): bent(x,.10,0)
    # back of the room: banquette, tables, bentwood chairs, logo board, shelf, plants
    bb(-.95,3.1,Y-.55,Y-.05,.0,.46,lea,bev=.04); 
    for k in range(9): bb(-.95+k*.45,-.95+k*.45+.44,Y-.16,Y-.02,.46,1.06,lea,bev=.04)
    for x in(.0,1.55): bb(x-.35,x+.35,1.75,2.45,.70,.74,oak,bev=.01); cyl(.035,.70,(x,2.1,0),bk); cyl(.22,.02,(x,2.1,0),bk); bent(x-.02,1.55,pi); bent(x+.62,2.1,pi/2)
    bb(-.42,.42,Y-.045,Y-.005,1.62,2.60,mat('gold','#c08a35',.4,.4)); C.logo(.62,mat('logow','#fffaf0',.4,emit=.5),(0,Y-.055,2.11),depth=.012)
    bb(.95,2.5,Y-.22,Y,1.72,1.76,wood)
    for k in range(9): cyl(.038,.095,(1.05+k*.165,Y-.11,1.76),[mat('ceramic','#f7f6f2',.2,coat=.5),mat('yb','#e9a90c',.3)][k%3==1],r2=.043,seg=20)
    C.plant('big',(-.86,2.55,0),3); C.plant('bush',(2.75,1.0,0),2); C.plant('big',(2.35,Y-.11,1.76),4)
    for x,y in((.0,.55),(1.35,1.9)): # warm pendants
        tube([(x,y,H),(x,y,2.52)],.004,bk); lathe([(.02,.16),(.045,.15),(.13,.0),(.125,.0),(.04,.14)],bk,(x,y,2.36)); ball(.045,(x,y,2.40),mat('bulb','#ffdca0',.5,emit=9))
    e=empty('plate',(.0,-.555,.74)); C.lathe([(0,0),(.06,0),(.095,.012),(.093,.015),(.06,.005),(0,.005)],mat('ceramic'),parent=e)
    for k in range(5): box((.075,.06,.008),(0,0,.012+k*.0125),mat('honey','#b8712e',.6),.002,parent=e); box((.073,.058,.0045),(0,0,.0183+k*.0125),mat('creamc','#f6e3bd',.6),.001,parent=e)
    ball(.01,(0,0,.077),mat('hred','#d8473a',.4,coat=.5),parent=e)
    # light: low winter sun through the window
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=C.srgb('#fff0de'); bg.inputs[1].default_value=.85
    l=bpy.data.lights.new('sun','SUN'); l.energy=5.5; l.angle=.02; l.color=C.srgb('#ffe0b4')[:3]; o=bpy.data.objects.new('sun',l); sc.collection.objects.link(o); o.rotation_euler=V((.74,.34,-.52)).to_track_quat('-Z','Y').to_euler()
    C.area('win',(X+.05,-.4,1.75),(.4,-.1,1.0),2.4,42,'#fff2e2',1.7); C.area('key',(-.6,-2.8,2.4),(0,0,1.0),1.8,62,'#fff0dc'); C.area('ceil',(.9,1.6,H-.08),(.9,1.6,0),2.6,46,'#ffdcae',2.4); C.area('rim',(1.6,1.5,2.5),(0,0,1.1),.9,16,'#ffd9a6')
def cam(sc,a,b,u,lens,focus,f=2.8):
    k=max(0,min(1,u)); k=k*.6+.4*k*k*(3-2*k); p=V(a[0]).lerp(V(b[0]),k); t=V(a[1]).lerp(V(b[1]),k); o=sc.camera; o.location=p; o.rotation_euler=(t-p).to_track_quat('-Z','Y').to_euler(); o.data.lens=lens; o.data.dof.use_dof=True; o.data.dof.focus_distance=(V(focus)-p).length; o.data.dof.aperture_fstop=f; return p
HS,HH=(XS+.035,-.335,.845),(XH-.035,-.335,.845)   # mugs held in front of the chest
TS,TH=(-.20,-.41,.74),(.19,-.40,.74)            # mugs on the table
def build(k,sc):
    room(sc); a=Guest(**SHE); b=Guest(**HE); dress(a,'shirt'); dress(b,'knit'); ca,cb=C.cup_mug(),C.cup_mug(); st=[Steam(.12,.22,1),Steam(.12,.22,4)]
    def steam(c,t,x=1,y=1): 
        for s,cup,am in((st[0],ca,x),(st[1],cb,y)): s.set(cup.matrix_world.translation+V((0,0,.10)),c,t+(s is st[1])*2,am)
    def sway(t,o): return dict(hp=.03*math.sin(t*1.9+o),ht=.05*math.sin(t*1.3+o),lean=.09+.015*math.sin(t*1.6+o))
    def up(t):
        if k=='d1': # steaming mugs, hands reach in
            g=ss(1.2,2.1,t); 
            for p,cup,pos,sd,x,hy,o in((a,ca,TS,1,XS,.35,0),(b,cb,TH,-1,XH,-.35,2)):
                hold(p,cup,pos,0,sd,x,hy=hy,**sway(t,o)); gr=pos[0]-sd*.094,pos[1],pos[2]+.057; q=V((x-sd*.17,-.30,.775)).lerp(V(gr),g); r=V((x+sd*.06,-.27,.775)); p.pz=[-.05,-.05]; p.pose((x,0),0,pel=.52,hy=hy,hands=(q,r) if sd>0 else (r,q),**sway(t,o))
            face(a,'open','smile',blink(t)); face(b,'open','laugh',blink(t,1)); c=cam(sc,((.12,-2.02,1.40),(.0,-.33,1.03)),((-.08,-1.88,1.34),(.0,-.35,1.01)),t/2.6,36,(-.02,-.44,.80),3.2); steam(c,t)
        elif k=='d2': # lift the mugs and chat, he tells a story, both laugh
            l=ss(.0,.9,t); g=ss(1.0,1.5,t)-ss(2.7,3.3,t); la=1.9<t<3.5
            for p,cup,T0,H0,sd,x,hy,o in((a,ca,TS,HS,1,XS,.42,0),(b,cb,TH,HH,-1,XH,-.42,2)):
                w=sway(t,o); w['hp']+=.05*math.sin(t*9)*(ss(1.9,2.2,t)-ss(3.1,3.5,t)); m=V(T0).lerp(V(H0),l); hold(p,cup,m,0,sd,x,hy=hy,both=ss(.5,1.1,t)*(1-(g if p is b else 0)),**w)
                if p is b and g>0: # free hand talks along
                    q=V((x-.10,-.27,.775)).lerp(V((x-.17+.02*math.sin(t*6),-.34,.93+.025*math.sin(t*7.5))),1); r=cup.matrix_world.translation; L=V((x+sd*-(-.0),0,0)); gr=V((r.x+.094,r.y,r.z+.057)); two=V((r.x-.073,r.y-.018,r.z+.03)); p.pz=[-.9,-.9]; p.pose((x,0),0,pel=.52,hy=hy,hands=(two.lerp(q,g),gr),**w)
            face(a,'happy' if la else 'open','laugh' if t>1.8 else 'smile',blink(t,.5)); face(b,'happy' if 2.3<t<3.3 else 'open','laugh' if .9<t<3.8 else 'smile',blink(t,1.4))
            c=cam(sc,((.14,-2.30,1.40),(0,-.1,1.12)),((-.10,-2.05,1.34),(0,-.1,1.12)),t/4.6,36,(0,-.25,1.1),4); steam(c,t)
        elif k in('d3','d4'): # one sip each
            s=ss(.15,1.05,t)-ss(1.75,2.5,t); me,ot=(a,b) if k=='d3' else (b,a); 
            hold(a,ca,HS,s if me is a else 0,1,XS,hy=.10 if me is a else .30,**sway(t,0)); hold(b,cb,HH,s if me is b else 0,-1,XH,hy=-.10 if me is b else -.30,**sway(t,2))
            face(me,'happy' if s>.8 or t>2.35 else 'open','sip' if s>.55 else('laugh' if t>2.45 else 'smile'),blink(t)); face(ot,'open','smile',blink(t,1))
            x=XS if me is a else XH; d=1 if me is a else -1; c=cam(sc,((x+d*.34,-1.72,1.22),(x+d*.03,-.05,1.00)),((x+d*.14,-1.50,1.19),(x+d*.02,-.05,1.01)),t/3.4,42,(x,-.17,1.17),3.2); steam(c,t,1-s if me is a else 1,1-s if me is b else 1)
        else: # both to camera, as in the photos
            for o in bpy.data.objects['plate'].children: o.hide_render=True  # room for the title
            w=ss(.6,1.3,t); hold(a,ca,HS,0,1,XS,hy=.40*(1-w)+.04,**sway(t,0)); hold(b,cb,HH,0,-1,XH,hy=-.40*(1-w)-.04,**sway(t,2)); 
            face(a,'happy' if 2.0<t<2.9 else 'open','laugh',blink(t,.9)); face(b,'happy' if 2.3<t<3.2 else 'open','laugh',blink(t,2.0))
            c=cam(sc,((-.05,-2.10,1.36),(0,-.1,1.12)),((.04,-2.60,1.42),(0,0,1.12)),t/5.4,37,(0,-.2,1.1),4.5); steam(c,t)
    return up
def main():
    import argparse; ap=argparse.ArgumentParser(); ap.add_argument('shot'); ap.add_argument('--times'); ap.add_argument('--h',type=int,default=1280); ap.add_argument('--out',default='out/duo'); ap.add_argument('--mod',type=int,default=1); ap.add_argument('--rem',type=int,default=0); ap.add_argument('--threads',type=int,default=0); a=ap.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True); import addon_utils; addon_utils.enable('cycles'); sc=C.sc=bpy.context.scene; C.MATS.clear(); C.GROUPS.clear()
    o=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(o); sc.camera=o; up=build(a.shot,sc)
    R=sc.render; R.engine='CYCLES'; c=sc.cycles; c.samples=6; c.use_adaptive_sampling=True; c.adaptive_threshold=.05; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_prefilter='FAST'; c.use_light_tree=True; c.max_bounces=5; c.diffuse_bounces=2; c.glossy_bounces=2; c.transmission_bounces=2; c.transparent_max_bounces=10; c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=3; c.seed=0
    c.use_fast_gi=True; c.fast_gi_method='REPLACE'; c.ao_bounces_render=1; sc.world.light_settings.distance=1.5; sc.world.light_settings.ao_factor=.9
    R.use_persistent_data=True; R.resolution_y=a.h; R.resolution_x=a.h*9//16; R.image_settings.file_format='JPEG'; R.image_settings.quality=96
    for m in bpy.data.materials: m.cycles.emission_sampling='NONE'
    if a.threads: R.threads_mode='FIXED'; R.threads=a.threads
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.28
    os.makedirs(a.out,exist_ok=True)
    for i in ([round(float(x)*FPS) for x in a.times.split(',')] if a.times else range(round(DUR[a.shot]*FPS))):
        p=os.path.join(os.path.abspath(a.out),f'{a.shot}_{i:04d}.jpg')
        if i%a.mod!=a.rem or (os.path.exists(p) and not a.times): continue
        t=time.time(); up(i/FPS); R.filepath=p+'.tmp.jpg'; bpy.context.view_layer.update(); bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.jpg',p); print('F',a.shot,i,round(time.time()-t,1),flush=True)
if __name__=='__main__': main()
