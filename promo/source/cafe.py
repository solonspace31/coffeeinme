"""내안의 커피 - procedural 3D cafe (Blender/bpy). x: along the facade, y: into the shop, z: up. metres."""
import bpy, bmesh, math, json, os, random
from mathutils import Vector as V, Matrix as M, Euler
D=os.path.dirname(os.path.abspath(__file__)); T=lambda n:os.path.join(D,'tex',n); FT=lambda n:os.path.join(D,'fonts',n)
SH=json.load(open(T('shapes.json')))
sc=None; MATS={}; GROUP=['all']; GROUPS={}
def srgb(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in(0,2,4)]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c)+(1,)
def mat(name,col='#ffffff',rough=.55,metal=0,emit=0,img=None,scale=1,rot=0,uv=False,sheen=0,coat=0,sub=0,mode=None,alpha=None):
    if name in MATS: return MATS[name]
    m=bpy.data.materials.new(name); MATS[name]=m; m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links
    b=next(n for n in N if n.type=='BSDF_PRINCIPLED'); I=b.inputs
    I['Base Color'].default_value=srgb(col); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal
    if sheen: I['Sheen Weight'].default_value=sheen
    if coat: I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.15
    if emit: I['Emission Color'].default_value=srgb(col); I['Emission Strength'].default_value=emit
    if img:
        t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(T(img),check_existing=True)
        c=N.new('ShaderNodeTexCoord')
        if uv: L.new(c.outputs['UV'],t.inputs[0])
        else:
            mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,)*3; mp.inputs['Rotation'].default_value=(0,0,rot)
            t.projection='BOX'; t.projection_blend=.1; L.new(c.outputs['Object'],mp.inputs[0]); L.new(mp.outputs[0],t.inputs[0])
        L.new(t.outputs[0],I['Base Color'])
        if emit: L.new(t.outputs[0],I['Emission Color'])
    return m
def glassmat(name,refl=.06,tint=(1,1,1,1)):
    if name in MATS: return MATS[name]
    m=bpy.data.materials.new(name); MATS[name]=m; m.use_nodes=True; nt=m.node_tree; N=nt.nodes; N.clear(); L=nt.links
    o=N.new('ShaderNodeOutputMaterial'); mx=N.new('ShaderNodeMixShader'); t=N.new('ShaderNodeBsdfTransparent'); g=N.new('ShaderNodeBsdfGlossy')
    t.inputs[0].default_value=tint; g.inputs['Roughness'].default_value=.05
    f=N.new('ShaderNodeLayerWeight'); f.inputs[0].default_value=.25; mm=N.new('ShaderNodeMath'); mm.operation='MULTIPLY_ADD'; mm.inputs[1].default_value=refl*4; mm.inputs[2].default_value=refl*.3; mm.use_clamp=True
    L.new(f.outputs['Facing'],mm.inputs[0]); L.new(mm.outputs[0],mx.inputs[0]); L.new(t.outputs[0],mx.inputs[1]); L.new(g.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o.inputs[0])
    return m
def link(o,m=None,smooth=False,parent=None):
    sc.collection.objects.link(o)
    if m and o.data and not o.data.materials: o.data.materials.append(m)
    if smooth and o.type=='MESH': o.data.shade_smooth()
    if parent: o.parent=parent
    GROUPS.setdefault(GROUP[0],[]).append(o); return o
def obj(name,bm,m,smooth=False,loc=(0,0,0),rot=(0,0,0),parent=None):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new(name,me); o.location=loc; o.rotation_euler=rot
    return link(o,m,smooth,parent)
def empty(name='e',loc=(0,0,0),rotz=0,parent=None):
    o=bpy.data.objects.new(name,None); o.location=loc; o.rotation_euler=(0,0,rotz); return link(o,parent=parent)
def box(size,loc,m,bev=.006,rot=(0,0,0),parent=None,seg=2):
    """loc = centre"""
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts: v.co=V((v.co.x*size[0],v.co.y*size[1],v.co.z*size[2]))
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,min(size)*.45),segments=seg,affect='EDGES',profile=.5)
    o=obj('box',bm,m,False,loc,rot,parent)
    if bev>.012: o.data.shade_smooth(); 
    return o
def bb(x0,x1,y0,y1,z0,z1,m,**k): return box((x1-x0,y1-y0,z1-z0),((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),m,**k)
def lathe(prof,m,loc=(0,0,0),seg=40,sx=1,sy=1,a0=0,a1=2*math.pi,parent=None,rot=(0,0,0),uvtop=False):
    bm=bmesh.new(); full=abs(a1-a0-2*math.pi)<1e-6; n=seg if full else seg+1; rings=[]
    for r,z in prof:
        if r<1e-6: rings.append([bm.verts.new((0,0,z))]*n); continue
        rings.append([bm.verts.new((r*sx*math.cos(a0+(a1-a0)*i/seg),r*sy*math.sin(a0+(a1-a0)*i/seg),z)) for i in range(n)])
    for A,B in zip(rings,rings[1:]):
        for i in range(seg):
            j=(i+1)%n; q=[]
            for v in (A[i],A[j],B[j],B[i]):
                if v not in q: q.append(v)
            if len(q)>2: bm.faces.new(q)
    return obj('lathe',bm,m,True,loc,rot,parent)
def smoothprof(p,k=6):
    """catmull-rom through profile points"""
    out=[]; q=[p[0]]+list(p)+[p[-1]]
    for i in range(1,len(q)-2):
        a,b,c,d=[V((*x,0)) for x in q[i-1:i+3]]
        for s in range(k):
            t=s/k; v=.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3); out.append((max(v.x,0),v.y))
    return out+[p[-1]]
def cyl(r,h,loc,m,seg=24,bev=.003,rot=(0,0,0),parent=None,r2=None):
    r2=r if r2 is None else r2; b=min(bev,h*.4,r*.5)
    return lathe([(0,0),(r-b,0),(r,b),(r2,h-b),(r2-b,h),(0,h)],m,loc,seg,parent=parent,rot=rot)
def ball(r,loc,m,scale=(1,1,1),parent=None,rot=(0,0,0),u=28,v=18):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=u,v_segments=v,radius=r)
    for x in bm.verts: x.co=V((x.co.x*scale[0],x.co.y*scale[1],x.co.z*scale[2]))
    return obj('ball',bm,m,True,loc,rot,parent)
def disc(r,loc,m,parent=None,seg=40):
    bm=bmesh.new(); uv=bm.loops.layers.uv.new(); f=bm.faces.new([bm.verts.new((r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),0)) for i in range(seg)])
    for l in f.loops: l[uv].uv=(l.vert.co.x/r/2+.5,l.vert.co.y/r/2+.5)
    return obj('disc',bm,m,False,loc,parent=parent)
def plane(w,h,loc,rot,m,parent=None):
    """faces -y, upright, centred"""
    bm=bmesh.new(); uv=bm.loops.layers.uv.new(); vs=[bm.verts.new((x*w/2,0,z*h/2)) for x,z in((-1,-1),(1,-1),(1,1),(-1,1))]; f=bm.faces.new(vs)
    for l,c in zip(f.loops,((0,0),(1,0),(1,1),(0,1))): l[uv].uv=c
    return obj('plane',bm,m,False,loc,rot,parent)
def tube(pts,r,m,parent=None,cyclic=False,auto=True,res=8,bres=5,radii=None):
    c=bpy.data.curves.new('tube','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=bres; c.resolution_u=res; c.use_fill_caps=True
    s=c.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1); s.use_cyclic_u=cyclic
    for i,(b,p) in enumerate(zip(s.bezier_points,pts)):
        b.co=p; b.handle_left_type=b.handle_right_type='AUTO' if auto else 'VECTOR'
        if radii: b.radius=radii[i]
    return link(bpy.data.objects.new('tube',c),m,parent=parent)
def shape(polys,h,width,m,loc,rot,depth=.01,parent=None,bev=.0):
    """traced outlines (unit width, y down) -> extruded, facing -y, centred"""
    c=bpy.data.curves.new('shape','CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; c.extrude=depth/2; c.bevel_depth=bev
    for p in polys:
        s=c.splines.new('POLY'); s.points.add(len(p)-1); s.use_cyclic_u=True
        for q,(x,y) in zip(s.points,p): q.co=((x-.5)*width,(h/2-y)*width,0,1)
    o=bpy.data.objects.new('shape',c); o.matrix_world=M.Translation(loc)@Euler(rot).to_matrix().to_4x4()@M.Rotation(math.pi/2,4,'X')
    return link(o,m,parent=parent)
def logo(width,m,loc,rot=(0,0,0),depth=.01,parent=None): return shape(SH['logo'],SH['logo_h'],width,m,loc,rot,depth,parent)
def text(s,size,m,loc,rot=(0,0,0),font='GowunDodum-Regular.ttf',depth=.004,align='CENTER',parent=None):
    c=bpy.data.curves.new('txt','FONT'); c.body=s; c.size=size; c.extrude=depth; c.align_x=align; c.font=bpy.data.fonts.load(FT(font),check_existing=True)
    o=bpy.data.objects.new('txt',c); o.matrix_world=M.Translation(loc)@Euler(rot).to_matrix().to_4x4()@M.Rotation(math.pi/2,4,'X'); return link(o,m,parent=parent)
HEART=[(.5+.03*16*math.sin(t)**3, .5-.03*(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))) for t in[i*2*math.pi/48 for i in range(48)]]
def heart(width,m,loc,depth=.014,parent=None): return shape([HEART],1,width,m,loc,(0,0,0),depth,parent)
def leafmat(): return mat('leaf','#3f7a35',.4,coat=.3)
def leaf(base,az,pitch,L,W,m,droop=.6,parent=None):
    bm=bmesh.new(); n=8; rows=[]; p=V(base); a=pitch
    for i in range(n+1):
        t=i/n; w=W*math.sin(math.pi*min(1,t*.92+.06))**.8*.5; d=V((math.cos(az)*math.cos(a),math.sin(az)*math.cos(a),math.sin(a))); sd=V((-math.sin(az),math.cos(az),0)); up=sd.cross(d)*-1
        rows.append([bm.verts.new(p-sd*w+up*w*.35),bm.verts.new(p),bm.verts.new(p+sd*w+up*w*.35)]); p=p+d*L/n; a-=droop*2/n
    for A,B in zip(rows,rows[1:]):
        for i in(0,1): bm.faces.new((A[i],A[i+1],B[i+1],B[i]))
    return obj('leaf',bm,m,True,parent=parent)
def pot(loc,r,h,m): 
    lathe([(0,0),(r*.72,0),(r*.76,.01),(r,h),(r*.93,h),(r*.9,h-.04),(0,h-.04)],m,loc); lathe([(0,0),(r*.9,0),(r*1.0,.025),(0,.02)],m,loc)
def plant(kind,loc,seed=0):
    rnd=random.Random(seed); x,y,z=loc; lm=leafmat(); lm2=mat('leaf2','#5d9a45',.4,coat=.3); br=mat('bark','#8a6a4a',.8); w=mat('potw','#f3f0ea',.35); dk=mat('potd','#26262a',.4)
    if kind=='tree': # tall pot + trunk
        pot(loc,.16,.55,w if seed%2 else dk); tube([(x,y,z+.5),(x+.03,y,z+.85),(x-.02,y,z+1.25)],.02,br)
        for k in range(26):
            a=k*2.4+rnd.random(); q=rnd.random(); leaf((x-.02,y,z+.95+.35*q),a,.9*q+.1,.30+.12*rnd.random(),.085,lm if k%3 else lm2,.7)
    elif kind=='bush':
        pot(loc,.15,.5,w)
        for k in range(34):
            a=k*2.4; q=rnd.random(); leaf((x,y,z+.45+.3*q),a,1.2*q+.25,.22+.14*rnd.random(),.08,lm if k%2 else lm2,.6)
    elif kind=='palm':
        pot(loc,.18,.55,w); tube([(x,y,z+.5),(x,y,z+.95)],.03,br)
        for k in range(46): leaf((x,y,z+.92),k*2.4,1.45-1.0*(k/46),.62+.2*rnd.random(),.022,lm if k%2 else lm2,1.15)
    elif kind=='big':
        pot(loc,.13,.28,w)
        for k in range(12): 
            a=k*2.4; tube([(x,y,z+.25),(x+.08*math.cos(a),y+.08*math.sin(a),z+.45+.02*k)],.006,lm); leaf((x+.08*math.cos(a),y+.08*math.sin(a),z+.45+.02*k),a,.8,.3,.15,lm if k%3 else lm2,.7)
def table(loc,lx,ly,h=.74,m=None,black=True):
    x,y=loc; m=m or mat('walnut',img='walnut.png',scale=1.1,rough=.42,coat=.15); bk=mat('blackm','#1c1c1e',.45)
    box((lx,ly,.045),(x,y,h-.0225),m,.008)
    if black:
        for sx in(-1,1):
            for sy in(-1,1): box((.035,.035,h-.045),(x+sx*(lx/2-.04),y+sy*(ly/2-.04),(h-.045)/2),bk,.003)
            box((.03,ly-.08,.03),(x+sx*(lx/2-.04),y,h-.065),bk,.003)
    else:
        cyl(.04,h-.06,(x,y,.02),bk); cyl(.28,.02,(x,y,0),bk)
def chair(kind,loc,yaw):
    """sitter faces local -y"""
    e=empty('chair',(loc[0],loc[1],0),yaw)
    if kind=='green':
        f=mat('green','#8f9a3c',.9,sheen=.4); o=mat('oak',img='oak.png',scale=1.5,rough=.45)
        box((.46,.44,.075),(0,0,.42),f,.03,parent=e,seg=4); box((.46,.06,.36),(0,.23,.70),f,.028,rot=(-.14,0,0),parent=e,seg=4)
        for s in(-1,1):
            box((.035,.04,.62),(s*.255,-.18,.31),o,.008,parent=e); box((.035,.04,.72),(s*.255,.22,.36),o,.008,rot=(-.06,0,0),parent=e); box((.045,.46,.03),(s*.255,0,.635),o,.01,parent=e); box((.03,.4,.04),(s*.255,0,.36),o,.006,parent=e)
    else:
        c=mat(kind,{'black':'#1d1e22','cream':'#efe6d2','tan':'#d39a66'}[kind],.38,coat=.2); mt=mat('chrome','#c9c9cc',.18,1) if kind=='cream' else mat('blackm','#1c1c1e',.45)
        box((.44,.43,.08),(0,0,.43),c,.035,parent=e,seg=4); box((.42,.06,.46),(0,.22,.70),c,.028,rot=(-.15,0,0),parent=e,seg=4)
        for sx in(-1,1):
            for sy in(-1,1): tube([(sx*.17,sy*.15,.4),(sx*.21,sy*.2,.01)],.013,mt,parent=e)
    return e
def cup_mug(parent=None):
    e=parent or empty('mug'); w=mat('ceramic','#f7f6f2',.18,coat=.5)
    lathe(smoothprof([(.0,.0),(.036,.0),(.04,.006),(.043,.05),(.05,.10),(.052,.108),(.049,.110),(.045,.10),(.04,.05),(.036,.012),(0,.010)],5),w,parent=e,seg=56)
    tube([(-.043,0,.092),(-.072,0,.094),(-.088,0,.07),(-.074,0,.036),(-.041,0,.026)],.0075,w,parent=e)
    disc(.0455,(0,0,.096),mat('crema',img='crema.png',uv=True,rough=.25),e)
    for sgn in(1,-1): decal(e,sgn)
    return e
def decal(e,sgn):
    m=MATS.get('decal')
    if not m:
        m=mat('decal','#b87222',.35); nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(T('logo_soft.png'),check_existing=True); t.image.colorspace_settings.name='Non-Color'
        nt.links.new(t.outputs[0],b.inputs['Alpha'])
    bm=bmesh.new(); uv=bm.loops.layers.uv.new(); n=14; w=.95; z0,z1=.030,.080; g=[]
    for j in range(5):
        z=z0+(z1-z0)*j/4; r=.0407+(z-.006)*.098+.0012
        g.append([bm.verts.new((sgn*r*math.sin((i/n-.5)*w),-sgn*r*math.cos((i/n-.5)*w),z)) for i in range(n+1)])
    for j in range(4):
        for i in range(n):
            f=bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
            for l,(a,b_) in zip(f.loops,((i,j),(i+1,j),(i+1,j+1),(i,j+1))): l[uv].uv=(a/n,b_/4)
    obj('decal',bm,m,True,parent=e)
def cup_latte(parent=None):
    e=parent or empty('latte'); y=mat('yellow','#e9a90c',.2,coat=.6); w=mat('ceramic','#f7f6f2',.18,coat=.5)
    lathe(smoothprof([(0,0),(.028,0),(.031,.006),(.047,.03),(.058,.062),(.0605,.074)],6),y,parent=e,seg=56)
    lathe(smoothprof([(.0605,.074),(.0595,.0765),(.057,.074),(.05,.045),(.03,.012),(0,.010)],5),w,parent=e,seg=56)
    tube([(-.055,0,.062),(-.082,0,.068),(-.092,0,.046),(-.074,0,.028),(-.044,0,.027)],.0075,y,parent=e)
    disc(.0565,(0,0,.066),mat('latteart',img='latte.png',uv=True,rough=.3),e); return e
def cup_ice(parent=None):
    e=parent or empty('ice'); g=glassmat('tumbler',.12,(.97,.98,.98,1))
    lathe([(0,0),(.031,0),(.041,.135),(.0395,.135),(.030,.008),(0,.008)],g,parent=e,seg=48)
    m=MATS.get('iceliq')
    if not m:
        m=mat('iceliq','#c98a4a',.25,coat=.6); nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); c=nt.nodes.new('ShaderNodeTexCoord'); s=nt.nodes.new('ShaderNodeSeparateXYZ'); no=nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=30
        a=nt.nodes.new('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; a.inputs[1].default_value=.03; r=nt.nodes.new('ShaderNodeValToRGB'); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.02; mr.inputs[2].default_value=.135
        nt.links.new(c.outputs['Object'],s.inputs[0]); nt.links.new(c.outputs['Object'],no.inputs[0]); nt.links.new(no.outputs[0],a.inputs[0]); nt.links.new(s.outputs[2],a.inputs[2]); nt.links.new(a.outputs[0],mr.inputs[0]); nt.links.new(mr.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color'])
        R=r.color_ramp; R.elements[0].color=srgb('#f1dcc0'); R.elements[0].position=.25; R.elements[1].color=srgb('#8a4a1c'); R.elements[1].position=.95; k=R.elements.new(.6); k.color=srgb('#cf9355')
    lathe([(0,.009),(.0295,.009),(.0375,.115),(0,.115)],m,parent=e,seg=48)
    ic=glassmat('ice',.22,(.93,.90,.84,1))
    for x,y,z,r in((.013,.01,.116,.4),(-.014,.006,.118,1.2),(.002,-.016,.117,.9)): box((.022,.022,.02),(x,y,z),ic,.004,rot=(.2*r,.25,r),parent=e)
    return e
def bean(m1,m2):
    e=empty('bean')
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=28,v_segments=18,radius=1)
    for v in bm.verts:
        x,y,z=v.co; g=math.exp(-((y-.12*math.sin(x*2.6))/.13)**2)
        v.co=V((x*.0085,y*.0062,(z*.0034 if z>0 else z*.0044)))
        if z>0: v.co.z-=g*.0022
    obj('b',bm,m1,True,parent=e); return e
def frame_pic(loc,rot,img,w=.36,h=.33):
    o=mat('frame','#c9c4b8',.4); e=empty('fr',loc); e.rotation_euler=rot
    box((w,.02,h),(0,0,0),o,.004,parent=e); plane(w*.94,h*.94,(0,-.0115,0),(0,0,0),mat('pic_'+img,img=img,uv=True,rough=.3),e)
W,DP,CH=7.0,7.0,2.95
def build_room():
    wall=mat('wall','#e9e6e0',.85); brown=mat('brownp',img='redwood.png',scale=.6,rough=.38,coat=.2); brownv=mat('brownv',img='redwood.png',scale=.6,rough=.4,rot=math.pi/2)
    fl=mat('floor',img='floor.png',scale=.55,rough=.35,coat=.25); wal=mat('walnut',img='walnut.png',scale=1.1,rough=.42,coat=.15); oak=mat('oak',img='oak.png',scale=1.5,rough=.45); bk=mat('blackm','#1c1c1e',.45); white=mat('white','#f4f3f0',.35)
    gold=mat('gold','#c79a4b',.32,1); steel=mat('steel','#8b8d90',.35,.8)
    bb(-.0,W,0,DP,-.05,0,fl,bev=0); bb(-.1,0,0,DP+.1,0,CH,wall,bev=0); bb(W,W+.1,0,DP+.1,0,CH,wall,bev=0); bb(0,W,DP,DP+.1,0,CH,wall,bev=0); bb(-.1,W+.1,0,DP+.1,CH,CH+.1,mat('ceil','#f3f1ec',.9),bev=0)
    bb(0,.012,0.3,4.7,0,.08,white)
    # wall art: the owner's mural, raised off the wall like the real metal one
    shape(SH['art'],SH['art_h'],2.55,mat('artblk','#141414',.5),(.022,2.55,1.72),(0,0,math.pi/2),.012)
    # bean shelf
    for yy in(3.98,4.72):
        for xx in(.05,.33): bb(xx-.015,xx+.015,yy-.015,yy+.015,0,1.62,oak)
    pk=mat('pack','#f5f3ee',.45); lb=mat('label','#a35a2a',.6); nv=mat('navy','#22305a',.5)
    for i,z in enumerate((.22,.55,.88,1.2,1.5)):
        bb(.03,.35,3.97,4.73,z-.012,z+.012,oak); bb(.03,.045,3.97,4.73,z+.07,z+.11,oak)
        if i==4:
            for k in range(5): box((.07,.12,.2),(.2,4.09+k*.13,z+.112),pk,.018,rot=(0,-.08,0)); disc_=box((.004,.05,.05),(.238,4.09+k*.13,z+.10),lb,.001)
        if i==3:
            for k in range(6): box((.05,.08,.1),(.2,4.06+k*.115,z+.062),pk if k%2 else lb,.008)
        if i==2: box((.13,.16,.2),(.18,4.15,z+.112),nv,.004); box((.13,.16,.12),(.18,4.52,z+.072),nv,.004)
        if i==1: frame_pic((.18,4.25,z+.14),(0,0,math.pi/2),'pic1.png',.2,.24)
        if i==0: ball(.09,(.19,4.2,z+.1),lb,(.8,1,1.15)); ball(.09,(.19,4.5,z+.1),oak,(.8,1,1.15))
    # showcase
    sx0,sx1,sy=.75,2.05,4.95
    bb(sx0,sx1,sy,sy+.62,0,.55,bk); bb(sx0,sx1,sy+.55,sy+.62,.55,1.25,steel); bb(sx0,sx1,sy+.22,sy+.62,1.22,1.27,steel)
    for xx in(sx0+.01,sx1-.01): bb(xx-.012,xx+.012,sy+.04,sy+.6,.55,.6,steel)
    bm=bmesh.new(); r=[]
    for k in range(13):
        a=k/12*math.pi/2; y=sy+.02+.42*(1-math.cos(a)) ; z=.56+.68*math.sin(a); r.append((bm.verts.new((sx0,y,z)),bm.verts.new((sx1,y,z))))
    for A,B in zip(r,r[1:]): bm.faces.new((A[0],A[1],B[1],B[0]))
    obj('curve',bm,glassmat('caseglass',.05),True)
    lit=mat('caselit','#fff4dc',.5,emit=5); bb(sx0+.05,sx1-.05,sy+.5,sy+.53,1.17,1.2,lit)
    cols=['#4c9a3f','#d8b52a','#c8532a','#3b7fae','#e8d9a8']
    for z,n in((.57,11),(.80,10),(1.02,9)):
        bb(sx0+.03,sx1-.03,sy+.2,sy+.55,z-.012,z,glassmat('caseglass'))
        for k in range(n):
            x=sx0+.1+k*(1.1/(n-1)); c=cols[(k//3+int(z*10))%5]
            if z>1 and k>4: box((.09,.07,.05),(x,sy+.38,z+.026),mat('cakeb','#a86a35',.6),.006); box((.09,.07,.012),(x,sy+.38,z+.056),mat('cakec','#f3e2c0',.6),.004)
            else: lathe([(0,0),(.026,0),(.028,.1),(.011,.14),(.012,.17),(0,.17)],mat('b'+c,c,.12,coat=1),(x,sy+.36,z),seg=16)
    plane(.34,.31,(1.72,sy+.3,1.44),(-.1,0,0),mat('poster',img='poster.png',uv=True)); bb(1.55,1.89,sy+.32,sy+.335,1.28,1.6,white)
    # counter
    cx0,cx1=2.05,3.75
    bb(cx0,cx1,sy+.03,sy+.6,0,.96,brown); bb(cx0-.02,cx1+.02,sy-.06,sy+.66,.96,1.03,white,bev=.01)
    for k in range(17): bb(cx0+.02+k*.1,cx0+.09+k*.1,sy,sy+.04,.03,.94,brownv,bev=.005)
    plane(.27,.36,(2.3,sy-.004,.68),(0,0,0),mat('cake',img='cake.png',uv=True))
    for i,x in enumerate((3.10,3.36)): bb(x-.125,x+.125,sy+.02,sy+.03,1.035,1.36,oak,rot=(-.18,0,0)); plane(.225,.29,(x,sy+.012,1.195),(-.18,0,0),mat('menu%d'%i,img='menu%d.png'%(i+1),uv=True))
    box((.36,.03,.26),(3.52,sy+.42,1.27),white,.012,rot=(-.25,0,0)); box((.1,.12,.12),(3.52,sy+.45,1.09),white,.01)
    box((.3,.012,.19),(2.98,sy+.45,1.2),bk,.008,rot=(.2,0,0))
    # back bar
    bb(1.0,3.7,6.45,7,0,.9,brown); bb(1.0,3.7,6.42,7,.9,.95,white)
    bb(.1,.95,6.2,6.95,0,1.95,steel,bev=.015); bb(.52,.53,6.19,6.2,.05,1.9,bk)
    for z in(1.62,1.98): 
        bb(1.7,3.65,6.75,7,z,z+.04,brown)
        for k in range(12):
            x=1.8+k*.155; cyl(.035,.09,(x,6.86,z+.04),[white,mat('ybb','#e9a90c',.3),white,glassmat('caseglass')][(k*7+int(z*10))%4],r2=.04,seg=18)
    # espresso machine
    bb(2.45,3.15,6.5,6.9,1.02,1.4,mat('machine','#2c3036',.3,.3),bev=.03); bb(2.45,3.15,6.42,6.55,1.32,1.42,mat('chrome','#c9c9cc',.18,1),bev=.02); bb(2.45,3.15,6.42,6.6,.96,1.0,mat('chrome'),bev=.01)
    for x in(2.62,2.98): cyl(.035,.05,(x,6.46,1.27),mat('chrome')); box((.025,.12,.025),(x,6.38,1.28),bk,.008)
    cyl(.09,.25,(2.2,6.7,.95),bk); lathe([(.07,0),(.1,.18),(0,.2)],glassmat('caseglass'),(2.2,6.7,1.2),seg=20)
    # pendant light
    bb(1.7,3.7,sy+.1,sy+.16,2.2,2.26,mat('led','#fff6e8',.5,emit=9)); bb(1.69,3.71,sy+.095,sy+.165,2.262,2.285,white)
    for x in(1.95,3.45): bb(x-.002,x+.002,sy+.128,sy+.132,2.28,CH,white,bev=0)
    # logo wall + roasting window
    yw=5.0; bb(3.77,5.0,yw,yw+.12,0,1.12,wall,bev=0); bb(3.77,5.0,yw,yw+.12,1.84,CH,wall,bev=0); bb(3.77,3.83,yw,yw+.12,1.12,1.84,wall,bev=0)
    bb(3.83,5.0,yw-.02,yw+.13,1.10,1.13,brown); bb(3.83,5.0,yw-.02,yw+.13,1.82,1.85,brown); bb(3.83,3.86,yw-.02,yw+.13,1.12,1.84,brown)
    bb(3.85,5.0,yw+.05,yw+.055,1.12,1.84,glassmat('winr',.08,(.75,.76,.78,1)),bev=0)
    bb(3.84,4.62,yw-.018,yw,1.9,2.85,gold); logo(.62,mat('logow','#fbf8f0',.4,emit=.25),(4.23,yw-.026,2.37),depth=.012)
    rx=4.55; dr=mat('roaster','#b5432b',.3,.4,coat=.5) # drum roaster behind the glass
    cyl(.22,.4,(rx,5.75,1.2),dr,rot=(math.pi/2,0,0)); cyl(.16,.02,(rx,5.36,1.2),mat('chrome'),rot=(math.pi/2,0,0)); lathe([(.05,0),(.17,.22),(.16,.22),(.0,.02)],mat('chrome'),(rx,5.6,1.42)); bb(rx-.2,rx+.2,5.4,5.8,.3,1.0,bk)
    bb(3.83,3.9,yw+.12,7,0,CH,wall,bev=0)
    e=empty('clock',(4.08,yw-.03,1.42)); cyl(.17,.03,(0,.015,0),mat('silver','#d8d8d8',.25,.9),rot=(math.pi/2,0,0),parent=e); cyl(.155,.004,(0,-.014,0),mat('clockf','#51565c',.5),rot=(math.pi/2,0,0),parent=e)
    for k in range(12): a=k*math.pi/6; box((.008,.004,.028),(.13*math.sin(a),-.02,.13*math.cos(a)),white,.001,rot=(0,a,0),parent=e)
    box((.01,.004,.09),(.02,-.022,-.036),white,.001,rot=(0,2.6,0),parent=e); box((.007,.004,.12),(.05,-.024,.028),white,.001,rot=(0,1.05,0),parent=e)
    # rack with speaker
    for x in(3.95,4.6):
        for y in(4.62,4.92): bb(x-.012,x+.012,y-.012,y+.012,0,1.0,bk)
    for z in(.52,.88): bb(3.93,4.62,4.6,4.94,z,z+.022,oak)
    box((.44,.2,.24),(4.27,4.77,.665),mat('spk','#7a3f24',.5),.02); plane(.38,.18,(4.27,4.668,.665),(0,0,0),mat('spkg','#b8a27c',.9)); frame_pic((4.12,4.85,1.02),(-.1,0,0),'menu2.png',.2,.24); box((.2,.16,.09),(4.45,4.78,.95),bk,.01)
    # column + half wall + bench + panel
    bb(4.98,5.12,4.3,5.1,0,CH,brownv); bb(5.1,W,4.42,4.5,0,1.08,wall,bev=0); bb(5.05,W,4.39,4.53,1.08,1.18,brown)
    bb(W-.06,W,.25,4.42,0,1.2,brown); bb(W-.12,W,.25,4.42,1.2,1.24,brown); bb(W-.5,W-.05,.25,4.40,.0,.45,brown,bev=.01)
    for i,y in enumerate((1.3,2.5,3.7)): frame_pic((W-.075,y,1.42),(-.12,0,-math.pi/2),'pic1.png')
    # furniture
    table((.85,2.45),.72,1.4,m=mat('walnuty',img='walnut.png',scale=1.1,rot=math.pi/2,rough=.42,coat=.15)); 
    for y in(2.12,2.78): chair('tan',(.38,y),math.pi*1.5+math.pi); chair('black',(1.38,y),math.pi/2)
    table((3.35,2.35),1.25,.8,m=mat('walnut'),black=False)
    for x in(3.03,3.70): chair('green',(x,2.88),0); chair('green',(x,1.82),math.pi)
    table((5.95,3.15),.62,1.7,m=mat('walnuty')); table((5.95,1.2),.62,.9,m=mat('walnuty'))
    for y,c in((2.6,'black'),(3.15,'cream'),(3.7,'black'),(1.2,'black')): chair(c,(5.42,y),math.pi/2)
    # plants
    GROUP[0]='frontplants'
    for i,(k,x) in enumerate((('bush',2.35),('bush',2.95),('tree',3.75),('tree',4.3))): plant(k,(x,.42,0),i+1)
    GROUP[0]='all'
    plant('palm',(.38,.75,0),2); plant('big',(3.62,4.62,0),3); plant('big',(4.78,4.55,0),5); plant('big',(1.0,4.7,0),6)
    # downlights
    dl=mat('dl','#fff1dc',.5,emit=14)
    for x in(1.2,3.4,5.6):
        for y in(1,2.4,3.8): cyl(.055,.01,(x,y,CH-.012),dl,seg=20)
def build_facade():
    al=mat('alu','#8d857c',.35,.7); gr=mat('granite',img='granite.png',scale=.6,rough=.5); band=mat('band','#4a352f',.45); st=mat('street','#55555a',.9)
    zt,zm=3.0,2.15
    # frame around the opening
    for x in(0,2.0,4.65,W): bb(x-.035,x+.035,-.06,.06,0,zt,al)
    for z in(0.03,zm,zt): bb(0,W,-.055,.055,z-.03,z+.03,al)
    g=glassmat('shopglass',.018) # clean glass: only a hint of reflection
    bb(2.0,W,-.004,.004,.05,zm,g,bev=0); bb(0,W,-.004,.004,zm,zt,g,bev=0); bb(0,.95,-.004,.004,.05,zm,g,bev=0); bb(.93,.97,-.03,.03,0,zm,al)
    d=empty('door',(.99,0,0)); bb(0,.97,-.004,.004,.06,zm-.05,g,bev=0,parent=d)
    for a in((0,.97,.03,.11),(0,.97,zm-.11,zm-.04)): bb(a[0],a[1],-.02,.02,a[2],a[3],al,parent=d)
    for x in(.0,.93): bb(x,x+.04,-.02,.02,.03,zm-.04,al,parent=d)
    gd=mat('brass','#c9a24a',.25,1); tube([(.85,-.03,.9),(.85,-.08,.93),(.85,-.08,1.22),(.85,-.03,1.25)],.012,gd,parent=d)
    e=box((.26,.012,.12),(.45,-.03,1.42),mat('signwood','#4a2f20',.5),.004,parent=d); text('OPEN',.07,mat('logow','#fbf8f0',.4,emit=.25),(.45,-.04,1.395),font='DoHyeon-Regular.ttf',depth=.002,parent=d)
    GROUP[0]='ext'
    bb(-.03,W+.03,-.1,.1,3.0,3.12,band)
    # stone cladding: piers, lintel band and upper panels
    bb(-1.3,-.03,-.25,.05,0,3.1,gr); bb(W+.03,W+1.3,-.25,.05,0,3.1,gr); bb(-1.3,W+1.3,-.25,.05,3.1,3.45,band)
    for i in range(5):
        for j in range(2): x0=-1.3+i*1.925; bb(x0+.006,x0+1.919,-.25,.05,3.46+j*1.35,3.46+j*1.35+1.34,gr,bev=.008)
    for s in(-1.3,W+.03): bb(s,s+1.27,-.262,-.24,.75,.95,band)
    dark=mat('nbr','#2a2c33',.7); bb(-9,-1.32,-.2,.2,0,6.2,dark); bb(W+1.32,16,-.2,.2,0,6.2,dark)
    for x in(-5,-3.2,W+2.2,W+4.2): bb(x,x+1.5,-.22,-.19,3.6,5.0,mat('nwin','#5f7390',.3,emit=.25)); bb(x,x+1.5,-.22,-.19,.4,2.6,mat('nwin2','#37404f',.3,emit=.12))
    bb(-12,20,-3.2,-.0,-.06,-.001,mat('pave','#8a837b',.85),bev=0)
    for k in range(24): bb(-9+k*1.0,-9+k*1.0+.012,-3.2,-.25,-.002,.0015,mat('joint','#55504b',.9),bev=0)
    for y in(-1.2,-2.2): bb(-12,20,y,y+.012,-.002,.0015,mat('joint'),bev=0)
    bb(-12,20,-3.4,-3.2,-.12,.02,mat('kerb','#a39d95',.8)); bb(-12,20,-14,-3.4,-.16,-.1,st,bev=0); bb(-12,20,-7.6,-7.48,-.1,-.096,mat('yline','#e0a526',.7),bev=0)
    # light box sign
    bb(2.45,4.55,-.5,-.22,3.35,5.3,mat('signcase','#c9ccd0',.4,.5),bev=.01); bb(2.49,4.51,-.512,-.49,3.39,5.26,mat('signface','#fff8ee',.5,emit=1.25),bev=.004)
    br=mat('signink','#8a3a20',.6,emit=.12); logo(1.28,br,(3.5,-.522,4.22),depth=.02); text('로스터리 카페',.14,br,(4.42,-.52,5.07),depth=.006,align='RIGHT',font='DoHyeon-Regular.ttf')
    # blade sign
    bb(W+.3,W+.82,-1.0,-.86+.0,2.45,3.1,mat('signcase'),bev=.01); bb(W+.53,W+.59,-.86,-.25,2.95,3.0,mat('blackm'))
    for y,r in((-1.006,0),): bb(W+.32,W+.8,y-.004,y,2.47,3.08,mat('blade','#ffc048',.5,emit=1.6),bev=0); logo(.36,mat('bladeink','#7a2c10',.6),(W+.56,y-.012,2.78),depth=.01)
    # planter boxes and street lamp in place of the banner
    GROUP[0]='all'
def area(name,loc,target,size,energy,col='#ffffff',sy=None,spread=None):
    l=bpy.data.lights.new(name,'AREA'); l.size=size; l.energy=energy; l.color=srgb(col)[:3]
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    if spread: l.spread=spread
    o=bpy.data.objects.new(name,l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.visible_glossy=False; return o
def spot(loc,target,energy,ang,col='#ffe2b8',blend=.6,r=.03):
    l=bpy.data.lights.new('spot','SPOT'); l.energy=energy; l.color=srgb(col)[:3]; l.spot_size=ang; l.spot_blend=blend; l.shadow_soft_size=r
    o=bpy.data.objects.new('spot',l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler(); return o
def lights(mode):
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND')
    if mode=='night':
        N=w.node_tree.nodes; L=w.node_tree.links; lp=N.new('ShaderNodeLightPath'); mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; cs=[i for i in mx.inputs if i.type=='RGBA']; cs[0].default_value=srgb('#a88a70'); cs[1].default_value=srgb('#33508c'); L.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); L.new(next(o for o in mx.outputs if o.type=='RGBA'),bg.inputs[0]); bg.inputs[1].default_value=.62
        area('ceil1',(2.0,2.4,CH-.06),(2.0,2.4,0),3.2,120,'#ffdcae',3.8); area('ceil2',(5.2,2.4,CH-.06),(5.2,2.4,0),3,100,'#ffdcae',3.8); area('back',(2.4,5.8,CH-.06),(2.4,5.8,0),2.4,45,'#ffe0b8',1.2)
        area('signglow',(3.5,-.9,4.3),(3.5,0,4.0),1.6,14,'#fff0dc'); area('signdown',(3.5,-.8,3.3),(3.5,-1.4,0),1.8,22,'#fff0dc'); area('bladeg',(W+.56,-1.15,2.8),(W+.3,0,1.6),.5,18,'#ffa030'); area('lamp',(-1,-6,6),(2,-1,0),1.2,170,'#ffc68a')
        area('moon',(9,-9,9),(3,0,1),4,230,'#7f9fe0')
    else:
        bg.inputs[0].default_value=srgb('#fff0dc'); bg.inputs[1].default_value=1.0
        l=bpy.data.lights.new('sun','SUN'); l.energy=3.2; l.angle=.03; l.color=srgb('#ffe9c8')[:3]; o=bpy.data.objects.new('sun',l); sc.collection.objects.link(o); o.rotation_euler=V((-.55,.8,-.62)).to_track_quat('-Z','Y').to_euler()
        area('win',(3.5,.12,1.6),(3.5,3,1.0),6.4,130,'#fff6ea',2.6)
        area('ceil1',(2.0,2.6,CH-.06),(2.0,2.6,0),3.2,75,'#ffe0b8',3.8); area('ceil2',(5.4,2.6,CH-.06),(5.4,2.6,0),2.6,56,'#ffe0b8',3.6); area('back',(2.4,5.9,CH-.06),(2.4,5.9,0),2.4,56,'#ffe0b8',1.6)
    for y in(1.0,2.2,3.4,4.5): spot((.42,y,CH-.03),(.0,y,1.2),26,1.15)
    for y in(1.3,2.5,3.7): spot((W-.42,y,CH-.03),(W,y,1.2),20,1.15)
    spot((4.23,4.4,CH-.03),(4.23,5,2.3),24,.9)
# ---------------------------------------------------------------- people
class Person:
    def __init__(s,name,skin='#f0c3a0',hair='#2a1b14',top='#d99a2b',pants='#3b4256',style='bob',shoe='#efe9df',sleeve='long',apron=None,glasses=False,scarf=None,k=1.0):
        prev=GROUP[0]; GROUP[0]='P_'+name; s.name=name; s.k=k
        sk=mat('skin'+skin,skin,.5); b=next(n for n in sk.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Subsurface Weight'].default_value=.0
        hr=mat('hair'+hair,hair,.42,sheen=.2); tp=mat('top'+top,top,.85,sheen=.5); pt=mat('pt'+pants,pants,.85); ink=mat('eye','#17110f',.12,coat=1); pk=mat('blush','#ef8f7c',.8); lip=mat('lip','#8c3a30',.5)
        s.torso=empty(name+'T'); s.head=empty(name+'H')
        s.prof=[(0,-.09),(.10,-.085),(.150,-.03),(.152,.06),(.142,.18),(.140,.30),(.125,.39),(.075,.45),(.052,.468)]
        lathe(smoothprof(s.prof,5),tp,parent=s.torso,sx=1.16,sy=.86); cyl(.05,.12,(0,0,.43),sk,parent=s.torso)
        ring=[(.066*math.cos(a),.06*math.sin(a)-.004,.462) for a in[i*math.pi/4 for i in range(8)]]; tube(ring,.02 if not scarf else .035,tp if not scarf else mat('sc'+scarf,scarf,.9,sheen=.5),parent=s.torso,cyclic=True)
        if apron:
            am=mat('ap'+apron,apron,.8); lathe(smoothprof([(.158,-.16),(.166,-.03),(.166,.06),(.155,.18),(.151,.33)],5),am,parent=s.torso,sx=1.16,sy=.9,a0=math.pi*1.13,a1=math.pi*1.87)
            for q in(-1,1): tube([(q*.085,-.125,.33),(q*.08,-.09,.42),(q*.05,.03,.475)],.009,am,parent=s.torso)
            tube([(-.18,-.02,.06),(0,.145,.07),(.18,-.02,.06)],.01,am,parent=s.torso)
            logo(.085,mat('logow','#fbf8f0',.4,emit=.25),(0,-.139,.30),depth=.002,parent=s.torso)
        # head centre is .19 above the head origin (neck)
        R=s.R=.19; hc=s.hc=V((0,-.015,.185))
        def hp(x,z,o=0): # point on face at lateral x, height z
            y=-math.sqrt(max(1e-6,1-(x/(R*.98))**2-(z/(R*1.0))**2))*R*.95; p=V((x,y,z)); return hc+p*(1+o/R)
        ball(R,hc,sk,(.98,.95,1.0),s.head,u=40,v=28); s.hp=hp
        for q in(-1,1): ball(.035,hc+V((q*R*.96,.012,-.02)),sk,(.5,.8,1),s.head)
        ball(.018,hp(0,-.028,.002),sk,(1,.9,.8),s.head)
        s.open=[]; s.happy=[]
        for q in(-1,1):
            x=q*.066; p=hp(x,.012,-.003); n=(p-hc).normalized(); e=ball(.0235,p,ink,(.82,.45,1.18),s.head,rot=(0,0,math.atan2(n.x,-n.y))); s.open.append(e); s.hl=ball(.0065,(-.006,-.0095,.011),mat('hl','#ffffff',.3,emit=1.5),parent=e,u=10,v=8)
            s.happy.append(tube([hp(x-.026,.002,.003),hp(x,.024,.003),hp(x+.026,.002,.003)],.005,ink,parent=s.head))
            tube([hp(x-.025,.064,.002),hp(x+.0,.072,.002),hp(x+.025,.064 ,.002)],.0052,hr,parent=s.head,radii=[.5,1,.5])
            p=hp(q*.107,-.042,-.004); n=(p-hc).normalized(); ball(.026,p,pk,(1,.22,.7),s.head,rot=(0,0,math.atan2(n.x,-n.y)))
        s.smile=tube([hp(-.034,-.068,.002),hp(0,-.084,.002),hp(.034,-.068,.002)],.0048,lip,parent=s.head)
        s.sip=ball(.012,hp(0,-.074,0),lip,(1,.5,.8),s.head)
        bm=bmesh.new(); rg=[]
        for k in(1,.75,.5,.25): rg.append([bm.verts.new(hp(.042*k*math.cos(a),-.078+(-.066+.036*math.sin(a)*(1 if math.sin(a)<0 else .1)+.078)*k,.003)) for a in[i*math.pi/16 for i in range(32)]])
        for A,B in zip(rg,rg[1:]):
            for i in range(32): bm.faces.new((A[i],A[(i+1)%32],B[(i+1)%32],B[i]))
        bm.faces.new(rg[-1]); s.laugh=obj('laugh',bm,mat('mouth','#7a2a26',.6),False,parent=s.head)
        if glasses:
            gm=mat('blackm','#1c1c1e',.45)
            for q in(-1,1):
                c=hp(q*.066,.012,.014); tube([c+V((.042*math.cos(a),abs(math.cos(a)*q+1)*.0+ (.012 if q*math.cos(a)>0 else -.002),.040*math.sin(a))) for a in[i*math.pi/4 for i in range(8)]],.0042,gm,parent=s.head,cyclic=True)
                tube([hp(q*.108,.018,.02),hc+V((q*R*1.02,-.03,.02)),hc+V((q*R*1.0,.03,.01))],.004,gm,parent=s.head)
            tube([hp(-.024,.016,.014),hp(0,.022,.016),hp(.024,.016,.014)],.004,gm,parent=s.head)
        s._hair(style,hr,hc,R)
        s.fore=[]; s.up=[]; s.hand=[]; s.leg=[]; s.shoe=[]
        for q in(-1,1):
            s.fore.append(tube([(0,0,0)]*3,.03,sk if sleeve=='short' else tp,radii=[1.1,1.1,.95] if sleeve=='short' else [1.5,1.3,1.15]))
            if sleeve=='short': s.up.append(tube([(0,0,0)]*2,.048,tp,radii=[1.0,1.12]))
            h=empty('hand'); ball(.036,(0,0,0),sk,(.95,.8,1.1),h); ball(.016,(q*-.03,-.012,.014),sk,(.8,.8,1.5),h,rot=(0,q*-.5,0)); s.hand.append(h)
            s.leg.append(tube([(0,0,0)]*3,.062,pt,radii=[1.2,1.05,.8]))
            f=empty('shoe'); ball(.062,(0,-.035,.035),mat('sh'+shoe,shoe,.5),(.85,1.75,.72),f); box((.1,.21,.02),(0,-.035,.004),mat('sole','#d8d2c8',.7),.009,parent=f); s.shoe.append(f)
        GROUP[0]=prev; s.face('open','smile')
    def _hair(s,style,hr,hc,R):
        ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(max(0,min(1,(x-a)/(b-a))))
        bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=72,v_segments=48,radius=1)
        for v in bm.verts:
            d=v.co.normalized(); az=math.atan2(d.x,-d.y); el=math.asin(max(-1,min(1,d.z))); f=abs(az)
            if style=='short': line=.50+.10*math.sin(az*2+.6)-ss(.75,1.15,f)*.55-ss(1.6,2.1,f)*.75
            elif style=='bun': line=.62-.12*math.cos(az*2)-ss(.8,1.25,f)*.55-ss(1.7,2.2,f)*.8
            else: line=.36+.07*math.cos(az*7)*(f<.7)-ss(.62,.82,f)*2.2
            r=R*(.86+.255*ss(line-.09,line+.06,el)); 
            p=V((d.x*.99,d.y*.97,d.z*1.0))*r
            if style in('bob','long') and f>.72 and el<.15:
                q=ss(.72,.95,f); dep=(-el+.15)/1.72; ln={'bob':.10,'long':.27}[style]
                rad=R*(1.10+(.03 if style=='bob' else -.06)*math.sin(dep*3)); zz=.03-dep*(R+ln); w=1-ss(.72,1.0,dep)*.95
                p=p.lerp(V((math.sin(az)*rad*w,-math.cos(az)*rad*.98*w+(.035*dep if style=='long' else 0),zz)),q)
            v.co=hc+p
        obj('hair',bm,hr,True,parent=s.head)
        if style=='bun': ball(.075,hc+V((0,.10,.19)),hr,(1.1,1,.9),s.head)
    def face(s,eyes='open',mouth='smile',blink=0):
        for e in s.open:
            e.hide_render=eyes!='open'; e.scale=(1,1,max(.12,1-blink))
            for c in e.children: c.hide_render=eyes!='open' or blink>.3
        for e in s.happy: e.hide_render=eyes!='happy'
        s.smile.hide_render=mouth!='smile'; s.laugh.hide_render=mouth!='laugh'; s.sip.hide_render=mouth!='sip'
    def pose(s,pos,yaw,pel=.68,lean=0,hy=0,hp=0,ht=0,hands=(None,None),feet=(None,None),twist=0,elbow=(0,0),bob=0):
        """hands: world targets (right=0,left=1); feet: local offsets"""
        B=M.Translation((pos[0],pos[1],pel+bob))@M.Rotation(yaw,4,'Z'); s.B=B
        Tm=B@M.Rotation(twist,4,'Z')@M.Rotation(lean,4,'X'); s.torso.matrix_world=Tm; s.Tm=Tm
        Hm=Tm@M.Translation((0,-.005,.455))@M.Rotation(hy,4,'Z')@M.Rotation(hp-lean*.6,4,'X')@M.Rotation(ht,4,'Y'); s.head.matrix_world=Hm; s.Hm=Hm
        for i,q in enumerate((-1,1)):
            S=Tm@V((q*.150,0,.375)); t=hands[i]; t=Tm@V((q*.215,-.03,-.03)) if t is None else V(t); L1,L2=.235,.235
            d=t-S; L=min(d.length,L1+L2-.002); d.normalize(); tt=S+d*L; a=(L1*L1-L2*L2+L*L)/(2*L); h=math.sqrt(max(0,L1*L1-a*a))
            pole=Tm.to_3x3()@V((q*(.6+elbow[i]),.45,s.pz[i] if hasattr(s,'pz') else -.9 if not(i==1 and pel<.6) else -.12)); pole=(pole-d*pole.dot(d)).normalized(); E_=S+d*a+pole*h
            P=s.fore[i].data.splines[0].bezier_points
            for b,c in zip(P,(S,E_,tt)): b.co=c
            if s.up:
                P=s.up[i].data.splines[0].bezier_points; P[0].co=S; P[1].co=S.lerp(E_,.78)
            zax=(tt-E_).normalized(); rot=zax.to_track_quat('Z','Y').to_matrix().to_4x4(); yf=B.to_3x3()@V((0,-1,0)); s.hand[i].matrix_world=M.Translation(tt+zax*.018)@M.Rotation(yaw+twist,4,'Z')
            H_=B@V((q*.085,0,-.02)); f=feet[i]; sit=pel<.6
            if f is None: f=(q*.09,-.40 if sit else 0,0)
            F=B@V((f[0],f[1],0)); F.z=f[2]+.075; A=F+B.to_3x3()@V((0,.02,.0)); fw=B.to_3x3()@V((0,-1,0))
            d=A-H_; L1,L2=(.32,.34); L=min(d.length,L1+L2-.002); d.normalize(); a=(L1*L1-L2*L2+L*L)/(2*L); h=math.sqrt(max(0,L1*L1-a*a)); po=fw+V((0,0,.3)); po=(po-d*po.dot(d)).normalized(); Kn=H_+d*a+po*h
            for b,c in zip(s.leg[i].data.splines[0].bezier_points,(H_,Kn,A)): b.co=c
            s.shoe[i].matrix_world=M.Translation((F.x,F.y,f[2]))@M.Rotation(yaw,4,'Z')@M.Rotation(f[3] if len(f)>3 else 0,4,'X')
    def mouth(s): return s.Hm@(s.hp(0,-.074,.006))
def sip_cup(p,cup,table_pos,s,h,r,tiltmax=None):
    tiltmax={.075:.40,.11:.62,.135:.42}[h] if tiltmax is None else tiltmax; gr=.018 if h==.135 else .045
    """s 0..1 table->mouth. returns grip point (world) for the right hand."""
    yaw=p.B.to_euler().z; up=min(1,s/.75); up=up*up*(3-2*up); tl=max(0,(s-.6)/.4)*tiltmax
    A=M.Translation(table_pos)@M.Rotation(yaw,4,'Z'); Bm=M.Translation(p.mouth())@M.Rotation(yaw,4,'Z')@M.Rotation(-tl,4,'X')@M.Translation((0,-r,-h+.004))
    loc=A.translation.lerp(Bm.translation,up); loc+= (M.Rotation(yaw,3,'Z')@V((0,-.06,.0)))*math.sin(math.pi*up)
    q=A.to_quaternion().slerp(Bm.to_quaternion(),1 if s>.6 else up); m=M.Translation(loc)@q.to_matrix().to_4x4(); cup.matrix_world=m; return m@V((-(r+gr),0,h*.5))
# ---------------------------------------------------------------- effects
def steam_mat():
    m=bpy.data.materials.new('steam'); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; N.clear(); L=nt.links
    o=N.new('ShaderNodeOutputMaterial'); mx=N.new('ShaderNodeMixShader'); t=N.new('ShaderNodeBsdfTransparent'); e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(1,.97,.93,1); e.inputs[1].default_value=.9
    c=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.name='MAP'; mp.inputs['Scale'].default_value=(2.0,1.5,1); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.6; n.inputs['Distortion'].default_value=1.1; n.inputs['Detail'].default_value=2
    r=N.new('ShaderNodeMapRange'); r.inputs[1].default_value=.5; r.inputs[2].default_value=.78
    sp=N.new('ShaderNodeSeparateXYZ'); L.new(c.outputs['UV'],sp.inputs[0]); L.new(c.outputs['UV'],mp.inputs[0]); L.new(mp.outputs[0],n.inputs[0]); L.new(n.outputs[0],r.inputs[0])
    def ma(op,a,b):
        x=N.new('ShaderNodeMath'); x.operation=op
        for i,v in enumerate((a,b)):
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            elif v is not None: L.new(v,x.inputs[i])
        return x.outputs[0]
    sx=ma('SINE',ma('MULTIPLY',sp.outputs[0],math.pi),None); sy=ma('SINE',ma('MULTIPLY',ma('POWER',sp.outputs[1],.6),math.pi),None)
    f=ma('MULTIPLY',ma('MULTIPLY',ma('POWER',sx,1.6),sy),ma('MULTIPLY',r.outputs[0],.30)); L.new(f,mx.inputs[0]); L.new(t.outputs[0],mx.inputs[1]); L.new(e.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o.inputs[0]); return m
class Steam:
    def __init__(s,w,h,seed=0): s.m=steam_mat(); s.o=plane(w,h,(0,0,0),(0,0,0),s.m); s.h=h; s.seed=seed; s.o.visible_shadow=False
    def set(s,pos,cam,t,amt=1):
        d=V(cam)-V(pos); s.o.location=V(pos)+V((0,0,s.h/2)); s.o.rotation_euler=(0,0,math.atan2(d.y,d.x)+math.pi/2); s.o.hide_render=amt<=0
        s.m.node_tree.nodes['MAP'].inputs['Location'].default_value=(s.seed*3.1,-t*.55,t*.12+s.seed)
def init(night=False):
    global sc
    bpy.ops.wm.read_factory_settings(use_empty=True); import addon_utils; addon_utils.enable('cycles')
    sc=bpy.context.scene; MATS.clear(); GROUPS.clear(); GROUP[0]='all'; build_room(); build_facade(); lights('night' if night else 'day')
    c=bpy.data.cameras.new('cam'); o=bpy.data.objects.new('cam',c); sc.collection.objects.link(o); sc.camera=o
    return sc
