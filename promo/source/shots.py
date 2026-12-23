import sys,os,math,random,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy, cafe as C
from cafe import V,M,Person,Steam,sip_cup,empty,mat
FPS=24; pi=math.pi
def ss(a,b,x): t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
PORT=None  # shot name when rendering 9:16
VCAM=dict( # portrait cameras: (keys, lens); lens covers the tall side
 s1=([(0,(1.25,-8.0,1.5),(1.72,0,2.55)),(5.4,(2.5,-6.1,1.55),(2.6,0,2.5))],26),
 s2=([(0,(4.9,.6,1.6),(1.6,4.4,1.22)),(4.9,(3.5,1.5,1.5),(3.3,5.6,1.38))],22),
 s3=([(0,(2.98,3.68,1.44),(2.60,5.30,1.32)),(5.2,(2.20,3.86,1.50),(2.60,5.36,1.34))],33),
 s4=None,
 s5=([(0,(3.72,1.10,1.40),(3.38,2.75,1.02)),(4.2,(3.12,1.05,1.34),(3.38,2.75,1.03))],24.5),
 s6=([(0,(3.36,1.35,1.18),(3.08,2.7,1.10)),(4.0,(3.18,1.52,1.18),(3.05,2.7,1.12))],34),
 s7=([(0,(5.65,.95,1.45),(5.97,3.3,1.02)),(3.8,(5.95,1.10,1.35),(5.96,3.3,1.04))],26),
 s8=([(0,(3.4,-3.7,1.55),(3.4,1,1.45)),(1.8,(3.45,-5.8,1.7),(3.5,0,2.1)),(5.0,(3.5,-9.6,2.05),(3.5,0,2.7))],26))
def cam(sc,keys,u,lens=35,focus=None,f=2.8):
    """keys: (u,pos,target); smooth interpolation across the whole move"""
    if PORT:
        if VCAM[PORT]: keys,lens=VCAM[PORT]
        else: lens=lens*.62
    u=max(keys[0][0],min(keys[-1][0],u))
    for a,b in zip(keys,keys[1:]):
        if u<=b[0]: k=(u-a[0])/(b[0]-a[0]); break
    k=k if len(keys)>2 else (k*.75+.25*k*k*(3-2*k)); p=V(a[1]).lerp(V(b[1]),k); t=V(a[2]).lerp(V(b[2]),k); o=sc.camera; o.location=p; o.rotation_euler=(t-p).to_track_quat('-Z','Y').to_euler(); o.data.lens=lens
    o.data.dof.use_dof=focus is not None
    if focus is not None: o.data.dof.focus_distance=(V(focus)-p).length; o.data.dof.aperture_fstop=f
    return p
def blink(t,off=0): return max(0,1-abs(((t+off)%2.7)-1.3)/.09)
MINA=dict(name='mina',hair='#5a3420',top='#e2a63a',pants='#5b6b86',style='long',shoe='#f1ece2')
JUN=dict(name='jun',skin='#e8b48e',hair='#1d1613',top='#2f4a6d',pants='#8b7a62',style='short',shoe='#7a4a2c')
SORA=dict(name='sora',skin='#f4cdb0',hair='#241915',top='#c9705a',pants='#3a3a44',style='bob',shoe='#efe9df',scarf='#f2e4c9')
HANA=dict(name='hana',skin='#f0c3a0',hair='#8d8782',top='#8fa58a',pants='#5a4a44',style='bun',shoe='#6a4a3a',glasses=True)
BARI=dict(name='bari',skin='#efc09c',hair='#2b1d17',top='#f3efe6',pants='#2c2f36',style='bob',sleeve='short',apron='#6b3420',shoe='#26262a')
def hide(*g):
    for k in g:
        for o in C.GROUPS.get(k,[]): o.hide_render=True
def walk(p,x,y,yaw,ph,amp=1,**k):
    f=[]
    for i,q in enumerate((-1,1)):
        a=ph+(pi if i else 0); f.append((q*.075,-.17*amp*math.sin(a),max(0,math.cos(a))*.075*amp,-.35*amp*math.sin(a) if math.cos(a)>0 else 0))
    B=M.Translation((x,y,.68))@M.Rotation(yaw,4,'Z'); h=[B@V((q*.235,-.03+.13*amp*math.sin(ph+(pi if i else 0)),.02)) for i,q in enumerate((-1,1))]
    p.pose((x,y),yaw,hands=k.pop('hands',h),feet=f,bob=.018*amp*abs(math.cos(ph))-.02*amp,lean=.05*amp,**k)
def friends(sc):
    """two friends at the window-side long table, facing each other across it (bench side / chair side)"""
    a=Person(**SORA); b=Person(**HANA); ca=C.cup_latte(); cb=C.cup_ice(); return a,b,ca,cb
def bench_pose(a,b,ca,cb,t,sa,sb,laugh=False,cheer=0):
    a.pose((6.52,3.35),pi*1.5,pel=.51,lean=.10+.03*math.sin(t*1.7),hy=.12*math.sin(t*1.1),hp=.05*math.sin(t*2.3)-.02,ht=.06*math.sin(t*1.3))
    b.pose((5.40,3.35),pi/2,pel=.52,lean=.10+.03*math.sin(t*1.5+1),hy=.1*math.sin(t*.9+2),hp=.05*math.sin(t*2+1),ht=.05*math.sin(t*1.2+2))
    la=V((6.05,3.47,.95)); lb=V((5.87,3.27,.93)); out=[]
    for p,c,tp,s,h,r,ch in((a,ca,(6.12,3.47,.74),sa,.075,.0595,la),(b,cb,(5.76,3.24,.74),sb,.135,.041,lb)):
        g=sip_cup(p,c,tp,s,h,r)
        if cheer>0: m=c.matrix_world.copy(); m.translation=m.translation.lerp(ch,cheer); c.matrix_world=m; g=m@V((-(r+(.018 if h==.135 else .045)),0,h*.5))
        out.append(g)
    st=lambda p:p.B@V((.10,-.36,.262))
    a.pose((6.52,3.35),pi*1.5,pel=.51,lean=.10+.03*math.sin(t*1.7),hy=.12*math.sin(t*1.1),hp=.05*math.sin(t*2.3)-.02-.12*ss(.7,1,sa),ht=.06*math.sin(t*1.3),hands=(out[0],st(a)))
    b.pose((5.40,3.35),pi/2,pel=.52,lean=.10+.03*math.sin(t*1.5+1),hy=.1*math.sin(t*.9+2),hp=.05*math.sin(t*2+1)-.12*ss(.7,1,sb),ht=.05*math.sin(t*1.2+2),hands=(out[1],st(b)))
def couple_pose(m,j,cm,cj,t,sm,sj,mh=0):
    def do(p,x,yaw,cup,tp,s,h,r,ph,tw):
        k=dict(pel=.52,lean=.10+.02*math.sin(t*1.6+ph),hy=tw+.08*math.sin(t*1.0+ph),hp=.03*math.sin(t*2+ph)-.16*ss(.7,1,s),ht=.05*math.sin(t*1.4+ph))
        p.pose((x,2.86 if yaw==0 else 1.84),yaw,**k); g=sip_cup(p,cup,tp,s,h,r); p.pose((x,2.86 if yaw==0 else 1.84),yaw,hands=(g,p.B@V((.10,-.36,.262))),**k)
    do(m,3.05,0,cm,(2.98,2.52,.74),sm,.075,.0595,0,.28); do(j,3.72,0,cj,(3.66,2.52,.74),sj,.11,.051,2,-.30)
def bari_idle(b,t,wave=0,x=2.55,y=5.85):
    yaw=.12; b.pose((x,y),yaw,pel=.80,lean=.04+.02*math.sin(t*2),hy=.05*math.sin(t),hp=.02,ht=.08*wave*math.sin(t*3))
    B=b.B; r=B@V((-.30,-.16,.46+.0)); r=r+B.to_3x3()@V((.07*math.sin(t*9),0,.02)); rest=B@V((-.2,-.24,.26)); b.pose((x,y),yaw,pel=.80,lean=.04+.02*math.sin(t*2),hy=.05*math.sin(t),hp=.02,ht=.08*wave*math.sin(t*3),hands=(rest.lerp(r,wave),B@V((.2,-.24,.26))))
# ================================================================ shots
def s1(sc):
    m=Person(**MINA); j=Person(**JUN); b=Person(**BARI); a,h,ca,cb=friends(sc); door=next(o for o in bpy.data.objects if o.name.startswith('door'))
    def path(d): # along the pavement, then turn into the door
        A=V((-3.0,-1.55)); B=V((.75,-1.45)); Cc=V((1.47,-.75)); E=V((1.47,1.6)); L=[(B-A).length,(Cc-B).length,(E-Cc).length]
        if d<L[0]: return A.lerp(B,d/L[0]),pi/2
        d-=L[0]
        if d<L[1]: k=d/L[1]; q=A.lerp(B,1).lerp(Cc,k); return q,pi/2+pi/2*ss(0,1,k)
        d-=L[1]; return Cc.lerp(E,min(1,d/L[2])),pi
    def up(t):
        v=1.22
        for p,off in((j,.55),(m,-.10)):
            d=2.2+off+t*v; q,yw=path(d); q=q+V((0,.0)); walk(p,q.x,q.y+(0 if p is j else -.12),yw,d*6.2,hy=(-.28 if p is j else .25)*(1-ss(2.4,3.2,t))); p.face('open','laugh' if p is m and t<2.2 else 'smile',blink(t,0 if p is m else 1))
        door.rotation_euler=(0,0,1.45*ss(2.3,3.2,t))
        bench_pose(a,h,ca,cb,t,0,0); bari_idle(b,t,wave=ss(3,3.5,t)); b.face('open','smile')
        cam(sc,[(0,(5.6,-9.2,1.5),(3.4,0,2.75)),(5.4,(3.0,-6.5,1.55),(2.85,0,2.42))],t,30)
    return up,5.4,True
def s2(sc):
    b=Person(**BARI); a,h,ca,cb=friends(sc); hide('ext','frontplants'); st=Steam(.12,.22,1)
    def up(t):
        bench_pose(a,h,ca,cb,t,0,ss(2,2.8,t)-ss(3.6,4.2,t)); a.face('happy' if 1<t<2.2 else 'open','laugh' if t<2.4 else 'smile',blink(t)); h.face('open','sip' if 2.6<t<3.8 else 'smile',blink(t,1))
        bari_idle(b,t,wave=ss(.6,1.1,t)-ss(3.2,3.8,t)); b.face('happy' if 1<t<2.6 else 'open','laugh' if 1<t<2.8 else 'smile',blink(t,.4))
        c=cam(sc,[(0,(5.3,.5,1.7),(1.15,3.9,1.3)),(4.9,(3.5,1.15,1.5),(2.55,5.2,1.35))],t,24); st.set((6.12,3.47,.8),c,t)
    return up,4.4,False
def s3(sc):
    b=Person(**BARI); hide('ext','frontplants'); X,Y,Z=2.62,5.18,1.03
    gl=C.glassmat('server',.12); cof=mat('coffee','#3a1a0a',.1,coat=1); w=mat('ceramic'); ch=mat('kettle','#d8a77c',.22,1)
    C.lathe(C.smoothprof([(0,.0),(.05,0),(.062,.02),(.06,.06),(.042,.10),(.044,.112)],5),gl,(X,Y,Z)); liq=C.lathe(C.smoothprof([(0,.003),(.047,.003),(.058,.02),(.057,.052),(0,.052)],4),cof,(X,Y,Z))
    C.lathe([(.022,.112),(.06,.114),(.06,.119),(.03,.121),(.062,.19),(.058,.19),(.024,.124)],w,(X,Y,Z)); C.tube([(X-.052,Y,Z+.175),(X-.088,Y,Z+.17),(X-.08,Y,Z+.135),(X-.04,Y,Z+.138)],.006,w); C.lathe([(0,0),(.045,.052),(0,.056)],mat('grounds','#4a2817',.9),(X,Y,Z+.125))
    k=empty('kettle'); C.lathe(C.smoothprof([(0,0),(.066,0),(.07,.01),(.062,.07),(.045,.105),(.047,.11),(.0,.122)],5),ch,parent=k); C.ball(.01,(0,0,.128),mat('blackm'),parent=k)
    C.tube([(.055,0,.03),(.10,0,.04),(.115,0,.09),(.14,0,.125),(.172,0,.118)],.008,ch,parent=k,radii=[1.3,1.1,.9,.75,.65]); C.tube([(-.045,0,.10),(-.105,0,.105),(-.115,0,.05),(-.10,0,.02)],.009,mat('blackm'),parent=k)
    wat=C.tube([(0,0,0)]*3,.0032,mat('water','#e9f2f6',.05,coat=1)); drip=C.tube([(X,Y,Z+.112),(X,Y,Z+.05)],.0018,cof)
    e=C.cup_mug(); e.location=(X+.30,Y-.02,Z); e.rotation_euler=(0,0,2.6)
    e=C.cup_latte(); e.location=(X-.36,Y-.0,Z); e.rotation_euler=(0,0,2.4); bag=C.box((.13,.08,.21),(X-.56,Y+.2,Z+.105),mat('pack'),.022); C.logo(.075,mat('decalb','#a35a2a',.6),(X-.56,Y+.157,Z+.11),depth=.002)
    st=[Steam(.16,.34,i) for i in(1,4)]; hs=[C.heart(.045,mat('hred','#d8473a',.4,coat=.5),(0,0,0)) for _ in range(3)]
    for o in list(bpy.data.objects): # clear menu stands & till out of the pouring line
        pass
    def up(t):
        a=t*3.0; tip=V((X+.018*math.cos(a),Y+.018*math.sin(a),Z+.255)); tilt=.42*ss(.2,.9,t); km=M.Rotation(tilt,4,'Y'); k.matrix_world=M.Translation(tip-km@V((.172,0,.118)))@km
        P=wat.data.splines[0].bezier_points; on=t>.8; wat.hide_render=drip.hide_render=not on; 
        for q,c in zip(P,(tip+V((.0,0,-.002)),tip+V((.008,0,-.03)),V((tip.x+.01,tip.y,Z+.178)))): q.co=c
        pos=(X-.02,Y+.56); kw=dict(pel=.80,lean=.20,hy=-.05+.03*math.sin(t),hp=.24+.03*math.sin(t*1.5),ht=.05*math.sin(t*.9)); b.pose(pos,0,**kw)
        b.pose(pos,0,hands=(k.matrix_world@V((-.112,0,.065)),V((X+.12,Y+.10,Z+.03))),elbow=(.5,.2),**kw); b.face('open' if t<3.2 else 'happy','smile',blink(t,.2))
        c=cam(sc,[(0,(X+.36,Y-1.38,1.42),(X,Y+.12,1.33)),(5.2,(X-.50,Y-1.22,1.50),(X-.02,Y+.18,1.36))],t,40,(X,Y+.1,1.25),4)
        for i,s in enumerate(st): s.set((X+(.0 if i else .01),Y+.02,Z+.17),c,t+i,1 if t>.9 else 0)
        for i,q in enumerate(hs):
            v=(t-2.6-i*.55)/1.7; q.hide_render=not 0<v<1; q.location=(X+.20+.05*i+.03*math.sin(v*6+i),Y+.1,Z+.28+.32*v); z=max(.01,math.sin(pi*max(0,min(1,v)))**.5); q.scale=(z,)*3
    return up,5.2,False
def s4(sc):
    hide('ext','frontplants'); z=.74; cx,cy=3.35,2.32
    a=C.cup_mug(); a.matrix_world=M.Translation((cx-.15,cy-.02,z+.012))@M.Rotation(pi+.12,4,'Z'); b=C.cup_latte(); b.matrix_world=M.Translation((cx+.03,cy-.11,z+.012))@M.Rotation(pi-.35,4,'Z'); i=C.cup_ice(); i.matrix_world=M.Translation((cx+.17,cy+.03,z+.010))
    ol=mat('oak'); lt=mat('coaster','#c58a66',.6); C.cyl(.062,.011,(cx+.17,cy+.03,z),lt); C.cyl(.075,.011,(cx-.15,cy-.02,z),ol); C.lathe([(0,0),(.05,0),(.082,.010),(.08,.012),(.05,.005),(0,.005)],mat('ceramic'),(cx+.03,cy-.11,z)); b.location.z=z+.006
    st=[Steam(.11,.24,2),Steam(.12,.24,5)]
    def up(t):
        c=cam(sc,[(0,(cx-.42,cy-.72,1.12),(cx-.09,cy-.03,.80)),(5.0,(cx+.30,cy-.66,1.00),(cx+.05,cy-.03,.805))],t,46,(cx+.0,cy-.07,.80),5.6)
        st[0].set((cx-.15,cy-.01,z+.11),c,t); st[1].set((cx+.03,cy-.1,z+.075),c,t+3)
    return up,5.0,False
def table_extras():
    e=empty('plate',(3.36,2.36,.74)); C.lathe([(0,0),(.06,0),(.095,.012),(.093,.015),(.06,.005),(0,.005)],mat('ceramic'),parent=e)
    for k in range(5): C.box((.075,.06,.008),(0,0,.012+k*.0125),mat('honey','#b8712e',.6),.002,parent=e); C.box((.073,.058,.0045),(0,0,.0183+k*.0125),mat('creamc','#f6e3bd',.6),.001,parent=e)
    C.ball(.01,(0,0,.077),mat('hred','#d8473a',.4,coat=.5),parent=e)
def s5(sc):
    m=Person(**MINA); j=Person(**JUN); b=Person(**BARI); cm=C.cup_latte(); cj=C.cup_mug(); hide('ext','frontplants'); table_extras(); st=Steam(.1,.2,3)
    def up(t):
        sj=ss(.3,1.3,t)-ss(2.5,3.3,t); sm=ss(1.0,2.0,t)-ss(3.1,3.9,t); couple_pose(m,j,cm,cj,t,sm,sj); 
        m.face('happy' if sm>.85 or t>3.2 else 'open','sip' if sm>.55 else('laugh' if t<.9 or t>3.5 else 'smile'),blink(t)); j.face('happy' if sj>.85 else 'open','sip' if sj>.55 else('laugh' if t>2.9 else 'smile'),blink(t,1)); bari_idle(b,t); b.face()
        c=cam(sc,[(0,(3.95,1.10,1.32),(3.36,2.75,1.02)),(4.2,(2.95,1.02,1.22),(3.38,2.75,1.04))],t,34,(3.38,2.7,1.1),4); st.set((3.36,2.52,.83),c,t,0)
    return up,4.2,False
def s6(sc):
    m=Person(**MINA); j=Person(**JUN); cm=C.cup_latte(); cj=C.cup_mug(); hide('ext','frontplants'); table_extras(); st=Steam(.1,.2,3)
    hs=[C.heart(.05,mat('hred','#d8473a',.4,coat=.5),(0,0,0)) for _ in range(5)]
    def up(t):
        sm=1-ss(1.35,2.3,t); couple_pose(m,j,cm,cj,t+5,sm,0); m.face('happy' if t>.5 else 'open','sip' if sm>.55 else('laugh' if t>2.0 else 'smile'),blink(t)); j.face('open','smile',blink(t,1))
        if t>1.9:
            w=ss(1.9,2.4,t); m.head.matrix_world=m.Hm@M.Rotation(.12*w*math.sin((t-1.9)*5),4,'Y')
        c=cam(sc,[(0,(3.42,1.42,1.18),(3.10,2.7,1.10)),(4.0,(3.24,1.60,1.18),(3.07,2.7,1.12))],t,38,(3.03,2.66,1.15),3.2)
        for i,q in enumerate(hs):
            v=(t-1.75-i*.28)/1.8; q.hide_render=not 0<v<1; q.location=(3.05+(-.25,.24,-.30,.29,-.21)[i]+.03*math.sin(v*5+i),2.72,1.22+.30*v); z=max(.01,math.sin(pi*max(0,min(1,v)))**.5)*(1,.7,.8,1.1,.6)[i]; q.scale=(z,)*3; q.rotation_euler=(pi/2,0,-.35)
        st.set((2.98,2.52,.82),c,t,0)
    return up,4.0,False
def s7(sc):
    a,h,ca,cb=friends(sc); hide('ext','frontplants'); e=empty('p',(5.95,3.02,.74)); C.lathe([(0,0),(.06,0),(.095,.012),(.093,.015),(.06,.005),(0,.005)],mat('ceramic'),parent=e)
    for k in range(5): C.box((.075,.06,.008),(0,0,.012+k*.0125),mat('honey','#b8712e',.6),.002,parent=e); C.box((.073,.058,.0045),(0,0,.0183+k*.0125),mat('creamc','#f6e3bd',.6),.001,parent=e)
    def up(t):
        ch=ss(.1,.75,t)-ss(1.1,1.5,t); s=ss(1.2,2.0,t)-ss(3.0,3.6,t); bench_pose(a,h,ca,cb,t,s,s*.98,cheer=ch)
        a.face('happy' if .5<t<1.4 or s>.85 else 'open','sip' if s>.55 else('laugh' if t<1.5 or t>3 else 'smile'),blink(t)); h.face('happy' if s>.85 or t>3.1 else 'open','sip' if s>.55 else 'laugh' if t>3.1 or t<1.2 else 'smile',blink(t,1))
        cam(sc,[(0,(5.55,1.35,1.42),(5.98,3.3,1.02)),(3.8,(5.95,1.55,1.30),(5.97,3.3,1.05))],t,31,(5.95,3.3,1.05),5)
    return up,3.8,False
def s8(sc):
    m=Person(**MINA); j=Person(**JUN); b=Person(**BARI); a,h,ca,cb=friends(sc); cm=C.cup_latte(); cj=C.cup_mug()
    def up(t):
        bench_pose(a,h,ca,cb,t,0,ss(.5,1.3,t)-ss(2.2,3,t)); couple_pose(m,j,cm,cj,t,ss(.4,1.2,t)-ss(2,2.8,t),0); bari_idle(b,t)
        for p in(m,j,a,h,b): p.face('open','laugh' if p in(j,a) else 'smile')
        cam(sc,[(0,(3.4,-3.7,1.55),(3.4,1,1.35)),(1.8,(3.45,-5.6,1.7),(3.5,0,2.0)),(5.0,(3.5,-9.0,2.05),(3.5,0,2.55))],t,30)
    return up,5.0,True
def dusk(sc):
    """gradient evening sky, seen by the camera only (lighting stays as designed)"""
    t=sc.world.node_tree; N=t.nodes; out=next(n for n in N if n.type=='OUTPUT_WORLD'); src=out.inputs['Surface'].links[0].from_socket
    g=N.new('ShaderNodeTexCoord'); x=N.new('ShaderNodeSeparateXYZ'); r=N.new('ShaderNodeValToRGB'); b=N.new('ShaderNodeBackground'); lp=N.new('ShaderNodeLightPath'); mx=N.new('ShaderNodeMixShader')
    e=r.color_ramp.elements; e[0].position=.30; e[0].color=(.115,.060,.085,1); e[1].position=.66; e[1].color=(.004,.008,.028,1); m=e.new(.45); m.color=(.026,.028,.075,1)
    L=t.links.new; L(g.outputs['Generated'],x.inputs[0]); L(x.outputs['Z'],r.inputs[0]); L(r.outputs[0],b.inputs[0]); L(lp.outputs['Is Camera Ray'],mx.inputs[0]); L(src,mx.inputs[1]); L(b.outputs[0],mx.inputs[2]); L(mx.outputs[0],out.inputs['Surface'])
def patch_head(sc,src,dst):
    """re-render just the box around the owner's head and feather it into an existing frame"""
    import cv2,numpy as np; from bpy_extras.object_utils import world_to_camera_view as wc
    R=sc.render; W,H=R.resolution_x,R.resolution_y; h=bpy.data.objects['bariH'].matrix_world; im=cv2.imread(src); assert im.shape[:2]==(H,W)
    q=[wc(sc,sc.camera,h@V((x,y,z))) for x in(-.27,.27) for y in(-.29,.26) for z in(-.10,.44)]; m=10
    x0=max(0,int(min(v.x for v in q)*W)-m); x1=min(W,int(max(v.x for v in q)*W)+m); y0=max(0,int(min(v.y for v in q)*H)-m); y1=min(H,int(max(v.y for v in q)*H)+m)
    if x1-x0<4 or y1-y0<4: cv2.imwrite(dst+'.t.jpg',im,[1,97]); os.replace(dst+'.t.jpg',dst); return
    R.use_border=R.use_crop_to_border=True; R.border_min_x,R.border_max_x=(x0+.01)/W,(x1+.01)/W; R.border_min_y,R.border_max_y=(y0+.01)/H,(y1+.01)/H
    f=R.image_settings.file_format; R.image_settings.file_format='PNG'; R.filepath=dst+'.tmp.png'; bpy.ops.render.render(write_still=True); R.image_settings.file_format=f
    n=cv2.imread(dst+'.tmp.png'); os.remove(dst+'.tmp.png'); assert n.shape[:2]==(y1-y0,x1-x0),(n.shape,x0,x1,y0,y1)
    a,b=H-y1,H-y0; k=np.ones((H,W),'f4'); g=8. # no feather where the box touches the picture edge
    X=np.arange(W); Y=np.arange(H); f1=lambda c,lo,hi,N: np.clip(np.minimum((c-lo+1)/g if lo>0 else 9,(hi-c)/g if hi<N else 9),0,1)
    k=(f1(Y,a,b,H)[:,None]*f1(X,x0,x1,W)[None])[a:b,x0:x1,None]; im[a:b,x0:x1]=(im[a:b,x0:x1]*(1-k)+n*k).round().astype('uint8')
    cv2.imwrite(dst+'.t.jpg',im,[1,97]); os.replace(dst+'.t.jpg',dst)
SHOTS=dict(s1=s1,s2=s2,s3=s3,s4=s4,s5=s5,s6=s6,s7=s7,s8=s8)
def main():
    import argparse; ap=argparse.ArgumentParser(); ap.add_argument('shot'); ap.add_argument('--times'); ap.add_argument('--w',type=int,default=1280); ap.add_argument('--spp',type=int,default=6); ap.add_argument('--out',default='out/still'); ap.add_argument('--mod',type=int,default=1); ap.add_argument('--rem',type=int,default=0); ap.add_argument('--port',action='store_true'); ap.add_argument('--patch',help='folder of finished frames: re-render only the owner\'s head and blend it in'); ap.add_argument('--threads',type=int,default=0); a=ap.parse_args()
    global PORT; PORT=a.shot if a.port else None
    t0=time.time(); f=SHOTS[a.shot]; night=a.shot in('s1','s8'); sc=C.init(night); up,dur,_=f(sc)
    if a.port and night: dusk(sc)
    R=sc.render; R.engine='CYCLES'; c=sc.cycles; c.samples=a.spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.05; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_prefilter='FAST'; c.use_light_tree=True; c.max_bounces=5; c.diffuse_bounces=2; c.glossy_bounces=2; c.transmission_bounces=2; c.transparent_max_bounces=10; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=3; c.seed=0
    R.use_persistent_data=True; R.resolution_x=a.w; R.resolution_y=a.w*9//16
    if a.port: R.resolution_x,R.resolution_y=R.resolution_y,R.resolution_x
    R.image_settings.file_format='JPEG'; R.image_settings.quality=96
    c.use_fast_gi=True; c.fast_gi_method='REPLACE'; c.ao_bounces_render=1; sc.world.light_settings.distance=1.5; sc.world.light_settings.ao_factor=.4 if night else 1.0
    for m in bpy.data.materials:
        if m.name not in('led',): m.cycles.emission_sampling='NONE'
    if a.threads: R.threads_mode='FIXED'; R.threads=a.threads
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.35 if night else .28
    os.makedirs(a.out,exist_ok=True); print('built',round(time.time()-t0,1),flush=True)
    fr=[round(float(x)*FPS) for x in a.times.split(',')] if a.times else range(round(dur*FPS))
    for i in fr:
        if i%a.mod!=a.rem: continue
        p=os.path.join(os.path.abspath(a.out),f'{a.shot}_{i:04d}.jpg')
        if os.path.exists(p) and not a.times: continue
        t1=time.time(); up(i/FPS); R.filepath=p+'.tmp.jpg'; bpy.context.view_layer.update(); 
        if a.patch: patch_head(sc,os.path.join(a.patch,os.path.basename(p)),p)
        else: bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.jpg',p)
        print('F',a.shot,i,round(time.time()-t1,1),flush=True)
if __name__=="__main__": main()
