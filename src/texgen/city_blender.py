# City seen from the suite windows, rendered in Blender (Cycles) as three depth layers, day + night.
# usage: python3 city_blender.py <day|night> <far|mid|near> <out.png> [scale]
# A view layer in the app is a flat plane at distance D, so each picture is an ordinary wide perspective render from the eye point.
import bpy,sys,math,random,os
import numpy as np
from mathutils import noise,Vector
tod,layer,out=sys.argv[1:4]; out=os.path.abspath(out); SC=float(sys.argv[4]) if len(sys.argv)>4 else 1
night=tod=='night'; R=random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
EYE=95.0; HF=62
EL={'far':(-6,42),'mid':(-14,10),'near':(-40,-2)}[layer]; W={'far':2048,'mid':3072,'near':3072}[layer]
t=lambda d:math.tan(math.radians(d))
asp=(t(EL[1])-t(EL[0]))/(2*t(HF)); S.render.resolution_x=int(W*SC); S.render.resolution_y=int(round(W*asp*SC))
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera=co
co.location=(0,0,EYE); co.rotation_euler=(math.pi/2,0,0)     # looks along +Y
cam.sensor_fit='HORIZONTAL'; cam.angle=math.radians(2*HF); cam.shift_y=(t(EL[1])+t(EL[0]))/2/(2*t(HF)); cam.clip_end=60000; cam.clip_start=1
S.render.engine='CYCLES'; S.cycles.samples=40 if not night else 48; S.cycles.use_denoising=True; S.cycles.max_bounces=3; S.cycles.diffuse_bounces=1; S.cycles.glossy_bounces=2
S.render.film_transparent=layer!='far'; S.render.image_settings.color_mode='RGBA'; S.render.filepath=out
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast' if not night else 'AgX - Base Contrast'
HAZE=(.60,.70,.80) if not night else (.030,.036,.070)
# ---------- world / sun
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; N=w.node_tree.nodes; K=w.node_tree.links; N.clear()
o=N.new('ShaderNodeOutputWorld'); bg=N.new('ShaderNodeBackground'); K.new(bg.outputs[0],o.inputs[0])
tc=N.new('ShaderNodeTexCoord'); sep=N.new('ShaderNodeSeparateXYZ'); K.new(tc.outputs['Generated'],sep.inputs[0])
cr=N.new('ShaderNodeValToRGB'); K.new(sep.outputs[2],cr.inputs[0]); e=cr.color_ramp.elements
def ramp(el,stops):
    while len(el)>2: el.remove(el[-1])
    for i,(p,c) in enumerate(stops):
        x=el[i] if i<2 else el.new(p); x.position=p; x.color=(*c,1)
if night: ramp(e,[(0,(.075,.060,.085)),(.06,(.042,.044,.085)),(.22,(.012,.018,.046)),(.6,(.004,.007,.020))])
else: ramp(e,[(0,(.74,.80,.86)),(.05,(.62,.74,.88)),(.22,(.30,.50,.80)),(.65,(.10,.24,.56))])
mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.5,1.5,6.5); K.new(tc.outputs['Generated'],mp.inputs[0])
nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2.1; nz.inputs['Detail'].default_value=11; nz.inputs['Roughness'].default_value=.60; K.new(mp.outputs[0],nz.inputs['Vector'])
cc=N.new('ShaderNodeValToRGB'); ramp(cc.color_ramp.elements,[(.50,(0,0,0)),(.74,(.9,.9,.9) if not night else (.25,.25,.25))]); K.new(nz.outputs[0],cc.inputs[0])
mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; K.new(cc.outputs[0],mx.inputs[0]); K.new(cr.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(.95,.96,.98,1) if not night else (.050,.046,.066,1)
K.new(mx.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=1.0 if not night else 1.0
if not night:
    l=bpy.data.lights.new('s','SUN'); l.energy=3.6; l.angle=.01; l.color=(1,.93,.82); lo=bpy.data.objects.new('s',l); lo.rotation_euler=(math.radians(52),0,math.radians(-48)); S.collection.objects.link(lo)
# ---------- materials with distance haze
def hazed(m,shader,k):
    n=m.node_tree.nodes; L=m.node_tree.links; o=n.new('ShaderNodeOutputMaterial'); cd=n.new('ShaderNodeCameraData')
    a=n.new('ShaderNodeMath'); a.operation='MULTIPLY'; a.inputs[1].default_value=-1/k; L.new(cd.outputs['View Distance'],a.inputs[0])
    b=n.new('ShaderNodeMath'); b.operation='EXPONENT'; L.new(a.outputs[0],b.inputs[0]); c=n.new('ShaderNodeMath'); c.operation='SUBTRACT'; c.inputs[0].default_value=1; L.new(b.outputs[0],c.inputs[1])
    h=n.new('ShaderNodeEmission'); h.inputs[0].default_value=(*HAZE,1); mix=n.new('ShaderNodeMixShader'); L.new(c.outputs[0],mix.inputs[0]); L.new(shader,mix.inputs[1]); L.new(h.outputs[0],mix.inputs[2]); L.new(mix.outputs[0],o.inputs[0])
HK=5200 if not night else 7000
def simple(name,col,rough=.9,noise_scale=0,col2=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; n.clear(); p=n.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value=(*col,1); p.inputs['Roughness'].default_value=rough
    if noise_scale:
        g=n.new('ShaderNodeNewGeometry'); z=n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=noise_scale; z.inputs['Detail'].default_value=6; m.node_tree.links.new(g.outputs['Position'],z.inputs['Vector']); r=n.new('ShaderNodeValToRGB'); ramp(r.color_ramp.elements,[(.35,col),(.65,col2)]); m.node_tree.links.new(z.outputs[0],r.inputs[0]); m.node_tree.links.new(r.outputs[0],p.inputs['Base Color'])
    hazed(m,p.outputs[0],HK); return m
def facade():
    # uv in metres; attribute 'sty' = wall colour, 'prm' = (glassiness, lit share, seed)
    m=bpy.data.materials.new('facade'); m.use_nodes=True; n=m.node_tree.nodes; L=m.node_tree.links; n.clear()
    def M(op,a,b=None):
        x=n.new('ShaderNodeMath'); x.operation=op
        for i,v in enumerate((a,b)):
            if v is None: continue
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: L.new(v,x.inputs[i])
        return x.outputs[0]
    uv=n.new('ShaderNodeUVMap'); uv.uv_map='uv'; s=n.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0],s.inputs[0])
    st=n.new('ShaderNodeVertexColor'); st.layer_name='sty'; pr=n.new('ShaderNodeVertexColor'); pr.layer_name='prm'; ps=n.new('ShaderNodeSeparateColor'); L.new(pr.outputs[0],ps.inputs[0]); gl,lit,sd=ps.outputs
    geo=n.new('ShaderNodeNewGeometry'); nn=n.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'],nn.inputs[0]); side=M('LESS_THAN',M('ABSOLUTE',nn.outputs[2]),.5)
    u=M('DIVIDE',s.outputs[0],M('ADD',M('MULTIPLY',sd,1.4),2.2)); v=M('DIVIDE',s.outputs[1],3.3)
    fu,fv=M('FRACT',u),M('FRACT',v)
    half=M('ADD',M('MULTIPLY',gl,.17),.31)
    wu=M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',fu,.5)),half); wv=M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',fv,.52)),M('ADD',M('MULTIPLY',gl,.12),.27))
    win=M('MULTIPLY',M('MULTIPLY',wu,wv),side)
    cell=n.new('ShaderNodeCombineXYZ'); L.new(M('FLOOR',u),cell.inputs[0]); L.new(M('FLOOR',v),cell.inputs[1]); L.new(M('MULTIPLY',sd,977),cell.inputs[2]); wn=n.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions='3D'; L.new(cell.outputs[0],wn.inputs[0])
    wall=n.new('ShaderNodeBsdfPrincipled'); wall.inputs['Roughness'].default_value=.8
    z=n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=.06; z.inputs['Detail'].default_value=5; L.new(geo.outputs['Position'],z.inputs['Vector'])
    hv=n.new('ShaderNodeHueSaturation'); L.new(st.outputs[0],hv.inputs['Color']); L.new(M('ADD',M('MULTIPLY',z.outputs[0],.5),.75),hv.inputs['Value']); L.new(hv.outputs[0],wall.inputs['Base Color'])
    glass=n.new('ShaderNodeBsdfPrincipled'); glass.inputs['Base Color'].default_value=(.035,.055,.075,1); glass.inputs['Roughness'].default_value=.08; glass.inputs['Specular IOR Level'].default_value=.9
    gc=n.new('ShaderNodeMix'); gc.data_type='RGBA'; L.new(wn.outputs[0],gc.inputs[0]); gc.inputs[6].default_value=(.02,.035,.05,1); gc.inputs[7].default_value=(.16,.20,.23,1); L.new(gc.outputs[2],glass.inputs['Base Color'])
    if night:
        on=M('LESS_THAN',wn.outputs[0],lit); wr=n.new('ShaderNodeValToRGB'); ramp(wr.color_ramp.elements,[(0,(1,.56,.24)),(.55,(1,.74,.45)),(1,(.80,.90,1))]); sc=n.new('ShaderNodeSeparateColor'); L.new(wn.outputs[1],sc.inputs[0]); L.new(sc.outputs[1],wr.inputs[0])
        L.new(wr.outputs[0],glass.inputs['Emission Color']); L.new(M('MULTIPLY',on,M('ADD',M('MULTIPLY',M('POWER',sc.outputs[2],2.5),1.9),.16)),glass.inputs['Emission Strength'])
        # street glow climbing the lower floors
        pz=n.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'],pz.inputs[0]); wall.inputs['Emission Color'].default_value=(1,.55,.28,1); L.new(M('MULTIPLY',M('EXPONENT',M('MULTIPLY',pz.outputs[2],-.07)),.035),wall.inputs['Emission Strength'])
    mix=n.new('ShaderNodeMixShader'); L.new(win,mix.inputs[0]); L.new(wall.outputs[0],mix.inputs[1]); L.new(glass.outputs[0],mix.inputs[2]); hazed(m,mix.outputs[0],HK); return m
class Mesh:
    def __init__(s): s.v=[];s.f=[];s.uv=[];s.sty=[];s.prm=[]
    def box(s,x,y,z0,w,d,h,a,sty,prm):
        c,q=math.cos(a),math.sin(a); P=[(x+c*i*w/2-q*j*d/2,y+q*i*w/2+c*j*d/2) for i,j in((-1,-1),(1,-1),(1,1),(-1,1))]; b=len(s.v)
        s.v+=[(*p,z0) for p in P]+[(*p,z0+h) for p in P]; off=R.random()*9
        for k in range(4):
            k2=(k+1)%4; L=w if k%2==0 else d; s.f.append((b+k,b+k2,b+4+k2,b+4+k)); s.uv+=[(off,z0),(off+L,z0),(off+L,z0+h),(off,z0+h)]
        s.f.append((b+4,b+5,b+6,b+7)); s.uv+=[(0,0)]*4; s.sty+=[sty]*20; s.prm+=[prm]*20
    def make(s,name,mat):
        m=bpy.data.meshes.new(name); m.from_pydata(s.v,[],s.f); u=m.uv_layers.new(name='uv'); u.data.foreach_set('uv',np.array(s.uv,'f').ravel())
        for nm,dt in(('sty',s.sty),('prm',s.prm)): a=m.color_attributes.new(nm,'FLOAT_COLOR','CORNER'); a.data.foreach_set('color',np.c_[np.array(dt,'f'),np.ones(len(dt),'f')].ravel())
        m.materials.append(mat); o=bpy.data.objects.new(name,m); S.collection.objects.link(o); return o
PAL=[(.62,.58,.52),(.50,.48,.45),(.70,.68,.64),(.36,.34,.33),(.55,.45,.36),(.42,.46,.50),(.24,.26,.29),(.66,.62,.58),(.40,.28,.22)]
def tower(M,x,y,h,w,d,a):
    sty=R.choice(PAL); j=.85+R.random()*.3; sty=tuple(c*j for c in sty); g=R.random(); g=1 if g>.6 else g*.6
    if g==1: sty=R.choice([(.20,.24,.28),(.30,.33,.35),(.45,.46,.46)])
    prm=(g,.02+R.random()**2*.26,R.random())
    if h>45 and R.random()<.55:                      # podium + shaft (+ setback)
        M.box(x,y,0,w*1.25,d*1.25,h*.16,a,sty,prm); M.box(x,y,h*.16,w,d,h*.72,a,sty,prm); M.box(x,y,h*.88,w*.78,d*.78,h*.12,a,sty,prm)
    else: M.box(x,y,0,w,d,h,a,sty,prm)
    roof=(.33,.33,.33); z=(0,0,R.random())
    M.box(x+w*.12*math.cos(a),y,h,w*.34,d*.4,3+R.random()*2,a,roof,z)
    for _ in range(R.randint(1,4)): M.box(x+(R.random()-.5)*w*.6,y+(R.random()-.5)*d*.6,h,2+R.random()*2,2+R.random()*2,1.2+R.random()*1.5,a,(.55,.56,.56),z)
def field(M,y0,y1,step,hf,keep=lambda x,y:True,spread=2.05):
    y=y0
    while y<y1:
        X=y*spread+80; x=-X
        while x<X:
            px,py=x+(R.random()-.5)*step*.3,y+(R.random()-.5)*step*.3
            if keep(px,py): tower(M,px,py,hf(px,py),step*(.42+R.random()*.3),step*(.42+R.random()*.3),(noise.noise((px/900,py/900,3))*.9)+(R.random()-.5)*.06)
            x+=step
        y+=step
def hill(cx,cy,rx,ry,h,res=170,rough=.10):
    g=bpy.data.meshes.new('h'); v=[];f=[]
    for j in range(res+1):
        for i in range(res+1):
            a,b=(i/res*2-1)*1.25,(j/res*2-1)*1.25; r=a*a+b*b; z=h*math.exp(-2.4*r)-h*.045; q=noise.fractal((a*2.6+5,b*2.6,1),1,2,6); v.append((cx+a*rx,cy+b*ry,z*(1+rough*3*q)))
    f=[(j*(res+1)+i,j*(res+1)+i+1,(j+1)*(res+1)+i+1,(j+1)*(res+1)+i) for j in range(res) for i in range(res)]; g.from_pydata(v,[],f); g.shade_smooth(); return g,v
def add(m,mat): m.materials.append(mat); o=bpy.data.objects.new(m.name,m); S.collection.objects.link(o); return o
def ground(mat,y1=40000):   # stops where the next layer takes over, so no hard edge shows
    m=bpy.data.meshes.new('g'); m.from_pydata([(-30000,-200,0),(30000,-200,0),(30000,y1,0),(-30000,y1,0)],[],[(0,1,2,3)]); add(m,mat)
gm=simple('asphalt',(.10,.105,.11),.9,.02,(.16,.17,.16)) if not night else simple('asphalt',(.035,.032,.034))
F=facade()
if layer=='far':
    ground(gm); M=Mesh(); field(M,2300,6200,105,lambda x,y:18+R.random()**3*95+(40 if R.random()<.04 else 0)); M.make('city',F)
    rk=simple('ridge',(.13,.17,.10),1,.004,(.24,.25,.20)) if not night else simple('ridge',(.010,.012,.016))
    def ridge(y,h,amp,seed):
        v=[];n=900
        for i in range(n+1):
            x=(i/n*2-1)*y*2.2; q=noise.hetero_terrain((x/2600+seed,.3,seed),.8,2.1,9,.7); z=h*(.45+.55*max(0,q))+amp*abs(noise.fractal((x/420,seed,0),1,2,7)); v+= [(x,y,-50),(x,y+0.35*z*3,z)]
        # relief facing us
        m=bpy.data.meshes.new('r'); rows=26; V=[];Fc=[]
        for j in range(rows+1):
            for i in range(n+1):
                top=v[i*2+1]; k=j/rows; x=top[0]; d=noise.fractal((x/300,k*5,seed*3),1,2,6)*90*(1-k)*k*4; V.append((x,y-900*(1-k)+d,top[2]*(k**.85)+d*.12))
        for j in range(rows):
            for i in range(n): a=j*(n+1)+i; Fc.append((a,a+1,a+n+2,a+n+1))
        m.from_pydata(V,[],Fc); add(m,rk)
    ridge(8200,420,130,1.7); ridge(12500,820,230,4.2)
elif layer=='mid':
    HX,HY=430,1500                                   # Namsan to the right of centre, like the original layout
    tr=simple('trees',(.035,.075,.022),1,.03,(.085,.125,.035)) if not night else simple('trees',(.006,.010,.008))
    g,v=hill(HX,HY,900,620,205); add(g,tr)
    ico=[]; bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1); t0=bpy.context.object; base=np.array([x.co for x in t0.data.vertices]); tf=np.array([p.vertices for p in t0.data.polygons]); bpy.data.objects.remove(t0)
    vis=[p for p in v if p[2]>6 and p[1]<HY+60]; V=[];T=[]
    for i in range(26000):
        p=R.choice(vis); r=3.2+R.random()*4.2; q=np.array([p[0]+(R.random()-.5)*12,p[1]+(R.random()-.5)*9,p[2]+r*.35]); V.append(base*[r,r,r*(.9+R.random()*.5)]*(1+.25*np.random.rand(len(base),1))+q); T.append(tf+i*len(base))
    m=bpy.data.meshes.new('t'); m.from_pydata(np.concatenate(V).tolist(),[],np.concatenate(T).tolist()); add(m,tr)
    # N Seoul Tower
    top=max(v,key=lambda p:p[2]); tx,ty,tz=top[0],top[1]-8,top[2]-4
    wh=simple('conc',(.72,.72,.70),.6); dk=simple('dark',(.10,.12,.14),.2); rd=simple('mast',(.60,.16,.10),.6)
    if night:
        for mt,c,s in((wh,(.25,.55,1),.5),(dk,(1,.80,.5),1.8),(rd,(1,.2,.12),1.0)): p=[x for x in mt.node_tree.nodes if x.type=='BSDF_PRINCIPLED'][0]; p.inputs['Emission Color'].default_value=(*c,1); p.inputs['Emission Strength'].default_value=s
    def cyl(z,r,h,mt,r2=None): bpy.ops.mesh.primitive_cone_add(vertices=40,radius1=r,radius2=r if r2 is None else r2,depth=h,location=(tx,ty,tz+z+h/2)); bpy.context.object.data.materials.append(mt)
    k=1.0
    cyl(0,16,9,wh); cyl(9,6.5,72,wh,4.6); cyl(80,8,4,wh,14); cyl(84,14,5,dk); cyl(89,14.6,1.6,wh); cyl(90.6,13,5,dk); cyl(95.6,13.4,1.6,wh); cyl(97.2,10,5,dk,8); cyl(102,6,9,wh,4.5)
    for i in range(8): cyl(111+i*8,2.4-i*.24,8,rd if i%2==0 else wh,2.2-i*.24)
    M=Mesh(); field(M,620,2350,62,lambda x,y:14+R.random()**2.6*80+(45 if R.random()<.05 else 0),lambda x,y:((x-HX)/760)**2+((y-HY)/520)**2>1 and not(y>HY and abs(x-HX)<700)); M.make('city',F)
    ground(gm,2380)
else:
    M=Mesh(); ROAD=lambda x,y:abs(((x+y*.22+70)%210)-105)>11 and abs(((y-x*.10+40)%190)-95)>10
    field(M,74,640,31,lambda x,y:(12+R.random()**1.7*34+(22 if R.random()<.12 else 0))*(1 if y>150 else .72),ROAD,2.3); M.make('city',F)
    ground(gm,652)
    tr=simple('trees',(.04,.085,.025),1,.2,(.09,.14,.04)) if not night else simple('trees',(.010,.016,.010)); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1); t0=bpy.context.object; base=np.array([x.co for x in t0.data.vertices]); tf=np.array([p.vertices for p in t0.data.polygons]); bpy.data.objects.remove(t0); V=[];T=[];i=0
    for _ in range(26000):
        x,y=(R.random()*2-1)*1300,70+R.random()*560; a=abs(((x+y*.22+70)%210)-105); b=abs(((y-x*.10+40)%190)-95)
        if not(8<a<12.5 or 7<b<11): continue
        r=2+R.random()*1.6; V.append(base*r*(1+.3*np.random.rand(len(base),1))+[x,y,3+r*.5]); T.append(tf+i*len(base)); i+=1
    m=bpy.data.meshes.new('t'); m.from_pydata(np.concatenate(V).tolist(),[],np.concatenate(T).tolist()); add(m,tr)
    # traffic
    C=Mesh(); cols=[(.8,.8,.8),(.06,.06,.07),(.5,.5,.52),(.9,.9,.88),(.35,.05,.05),(.10,.16,.30)]; HL=[];TL=[]
    for _ in range(5200):
        x,y=(R.random()*2-1)*1300,70+R.random()*560; a=((x+y*.22+70)%210)-105; b=((y-x*.10+40)%190)-95
        if abs(a)<6.5: ang=math.pi/2+.217; s=1 if a>0 else -1
        elif abs(b)<6: ang=.0997; s=1 if b>0 else -1
        else: continue
        C.box(x,y,.2,4.5,1.9,1.3,ang,R.choice(cols),(0,0,0)); (HL if s>0 else TL).append((x,y,ang))
    C.make('cars',F)
    if night:
        def glow(nm,c,s,pts,r,z):
            mt=bpy.data.materials.new(nm); mt.use_nodes=True; n=mt.node_tree.nodes; n.clear(); e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(*c,1); e.inputs[1].default_value=s; o=n.new('ShaderNodeOutputMaterial'); mt.node_tree.links.new(e.outputs[0],o.inputs[0]); g=Mesh()
            for x,y,a in pts: g.box(x,y,z,r,r,r*.6,a,(0,0,0),(0,0,0))
            g.make(nm,mt)
        glow('hl',(1,.88,.66),14,HL,1.3,1.5); glow('tl',(1,.07,.03),9,TL,1.3,1.5)
        lamps=[]; 
        for yy in range(70,640,24):
            for k in range(-7,8):
                for sg in(-11,11): lamps.append((k*210+35-yy*.22+sg,yy,0))
        glow('sl',(1,.66,.33),16,lamps,1.0,8)
        road=[x for x in gm.node_tree.nodes if x.type=='BSDF_PRINCIPLED'][0]; road.inputs['Emission Color'].default_value=(1,.52,.24,1); road.inputs['Emission Strength'].default_value=.016
S.cycles.device='CPU'; S.render.threads_mode='AUTO'
bpy.ops.render.render(write_still=True); print('saved',out,S.render.resolution_x,S.render.resolution_y)
