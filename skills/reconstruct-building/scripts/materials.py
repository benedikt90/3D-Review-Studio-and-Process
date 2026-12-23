"""Optional procedural finishes for Cycles. World position is in metres, so scale carries over.

Every colour is a required linear RGB value: estimate it from sunlit and shaded photographs.
Each material holds one node called Wear. wear(0) renders the clean control, wear(1) the finish.
A face attribute named 'seed' (0 to 1, written by kit.py) gives each stone or slate its own tone.
stone(ledges=...) takes (streak start, ledge underside) height pairs, so runs start at real ledges.
"""
import bpy
def wear(v):
    for m in bpy.data.materials:
        if m.node_tree and 'Wear' in m.node_tree.nodes: m.node_tree.nodes['Wear'].outputs[0].default_value=v
class N:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.t.nodes.clear();s.out=s.n('ShaderNodeOutputMaterial');s.x=0
        s.geo=s.n('ShaderNodeNewGeometry');s.pos=s.geo.outputs['Position'];s.sep=s.n('ShaderNodeSeparateXYZ');s.l(s.pos,s.sep.inputs[0]);s.wear=s.n('ShaderNodeValue');s.wear.name=s.wear.label='Wear';s.wear.outputs[0].default_value=1
        s.seed=s.n('ShaderNodeAttribute');s.seed.attribute_name='seed'
    def n(s,k,**kw):
        q=s.t.nodes.new(k)
        for a,b in kw.items(): setattr(q,a,b)
        return q
    def l(s,a,b): s.t.links.new(a,b)
    def noise(s,scale,detail=3,vec=None,stretch=None,rough=.55):
        v=vec or s.pos
        if stretch: m=s.n('ShaderNodeVectorMath',operation='MULTIPLY');s.l(v,m.inputs[0]);m.inputs[1].default_value=stretch;v=m.outputs[0]
        q=s.n('ShaderNodeTexNoise');q.inputs['Scale'].default_value=scale;q.inputs['Detail'].default_value=detail;q.inputs['Roughness'].default_value=rough;s.l(v,q.inputs['Vector']);return q.outputs['Fac'] if 'Fac' in q.outputs else q.outputs[0]
    def math(s,op,a,b=None,c=None,clamp=False):
        q=s.n('ShaderNodeMath',operation=op);q.use_clamp=clamp
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: s.l(v,q.inputs[i])
        return q.outputs[0]
    def ramp(s,v,a,b,c=0,d=1):
        q=s.n('ShaderNodeMapRange');q.clamp=True;s.l(v,q.inputs[0])
        for i,x in enumerate((a,b,c,d)): q.inputs[i+1].default_value=x
        return q.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        q=s.n('ShaderNodeMix',data_type='RGBA',blend_type=mode);(s.l(f,q.inputs[0]) if not isinstance(f,(int,float)) else setattr(q.inputs[0],'default_value',f))
        for i,v in((6,a),(7,b)):
            if isinstance(v,tuple): q.inputs[i].default_value=(*v,1)
            else: s.l(v,q.inputs[i])
        return q.outputs[2]
    def w(s,v): return s.math('MULTIPLY',v,s.wear.outputs[0],clamp=True)
    def done(s,col,rough=.7,metal=0,bump=None,bs=.002,spec=.4,coat=0):
        b=s.n('ShaderNodeBsdfPrincipled')
        for k,v in(('Base Color',col),('Roughness',rough),('Metallic',metal),('Specular IOR Level',spec),('Coat Weight',coat)):
            if isinstance(v,tuple): b.inputs[k].default_value=(*v,1)
            elif isinstance(v,(int,float)): b.inputs[k].default_value=v
            else: s.l(v,b.inputs[k])
        if bump is not None:
            q=s.n('ShaderNodeBump');q.inputs['Distance'].default_value=bs;q.inputs['Strength'].default_value=.8;s.l(bump,q.inputs['Height']);s.l(q.outputs[0],b.inputs['Normal'])
        s.l(b.outputs[0],s.out.inputs[0]);return s.m
def stone(name,base,var=.10,rough=.78,grain=60,gb=.0016,streak=.35,foot=.35,ledges=(),warm=(1.04,1.0,.93),ao=0):
    "painted limestone: block tone, mineral mottling, gravity streaks below actual ledges, splash at grade"
    s=N(name);k=s.ramp(s.seed.outputs['Fac'],0,1,1-var,1+var*.7);q=s.n('ShaderNodeCombineColor');[s.l(k,q.inputs[i]) for i in range(3)];c=s.mix(1.,base,q.outputs[0],'MULTIPLY')
    c=s.mix(s.ramp(s.noise(.55,4),.38,.68,0,.35),c,tuple(b*w for b,w in zip(base,warm)));c=s.mix(s.math('MULTIPLY',s.ramp(s.noise(7,5),.45,.75),.10),c,tuple(b*.80 for b in base))
    st=s.ramp(s.noise(3.2,5,stretch=(1,1,.07)),.50,.72);z=s.sep.outputs[2];m=None
    for a,b in ledges:
        r=s.ramp(z,a,b);r=s.math('MULTIPLY',r,s.math('LESS_THAN',z,b+.02));m=r if m is None else s.math('MAXIMUM',m,r)
    if m is not None: c=s.mix(s.w(s.math('MULTIPLY',s.math('MULTIPLY',st,m),streak)),c,tuple(b*f for b,f in zip(base,(.50,.47,.44))))
    dn=s.n('ShaderNodeSeparateXYZ');s.l(s.geo.outputs['Normal'],dn.inputs[0]);up=s.ramp(dn.outputs[2],.55,.95);c=s.mix(s.w(s.math('MULTIPLY',up,s.ramp(s.noise(2.1,5),.35,.65,.10,.45))),c,tuple(b*f for b,f in zip(base,(.55,.54,.50))))
    f=s.math('MULTIPLY',s.ramp(z,4.1,3.2),s.ramp(s.noise(1.8,4),.35,.7,.2,1));c=s.mix(s.w(s.math('MULTIPLY',f,foot)),c,tuple(b*g for b,g in zip(base,(.58,.55,.50))))
    if ao:   # soot and lichen held in carved recesses
        a=s.n('ShaderNodeAmbientOcclusion');a.samples=6;a.inputs['Distance'].default_value=.13;k=s.math('MULTIPLY',s.ramp(a.outputs['AO'],.80,.30),s.ramp(s.noise(5,5),.25,.6,.35,1));c=s.mix(s.w(s.math('MULTIPLY',k,ao)),c,tuple(b*f for b,f in zip(base,(.33,.29,.23))))
    return s.done(c,s.ramp(s.noise(11,3),.3,.7,rough-.07,rough+.08),0,s.math('ADD',s.noise(grain,4),s.math('MULTIPLY',s.noise(grain*4,2),.4)),gb,.32)
def granite(name,base,var=.12,rough=.62,speck=.5,wet=.0,sc_=90,stain=.4):
    s=N(name);k=s.ramp(s.seed.outputs['Fac'],0,1,1-var,1+var);q=s.n('ShaderNodeCombineColor');[s.l(k,q.inputs[i]) for i in range(3)];c=s.mix(1.,base,q.outputs[0],'MULTIPLY')
    c=s.mix(s.ramp(s.noise(sc_,2),.5,.66,0,speck),c,tuple(b*.45 for b in base));c=s.mix(s.ramp(s.noise(sc_*.8,2,stretch=(1.1,.9,1.3)),.58,.70,0,speck*.7),c,tuple(min(1,b*1.7) for b in base))
    c=s.mix(s.w(s.math('MULTIPLY',s.ramp(s.noise(4.2,6,stretch=(1,1,.22)),.46,.74),stain*.8)),c,tuple(b*.52 for b in base));return s.done(c,s.ramp(s.noise(5,3),.3,.7,rough-.1,rough+.1),0,s.noise(sc_*1.4,3),.0012,.4)
def paint(name,col,rough=.45,metal=0,var=.12,dust=.25,bump=0,dcol=None,spec=.45):
    s=N(name);c=s.mix(s.ramp(s.noise(2.3,4),.35,.7,0,1),col,tuple(min(1,q*(1+var)) for q in col));dn=s.n('ShaderNodeSeparateXYZ');s.l(s.geo.outputs['Normal'],dn.inputs[0])
    d=s.math('MULTIPLY',s.ramp(dn.outputs[2],.1,.9,.25,1),s.ramp(s.noise(6,5),.42,.72));c=s.mix(s.w(s.math('MULTIPLY',d,dust)),c,dcol or tuple(.5*q+.16 for q in col))
    return s.done(c,s.ramp(s.noise(9,3),.3,.7,rough-.06,rough+.10),metal,s.noise(120,2) if bump else None,bump or .001,spec)
def glass(name,tint,boost):
    s=N(name);f=s.n('ShaderNodeFresnel');f.inputs[0].default_value=1.5;g=s.n('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.015;g.inputs['Color'].default_value=(.95,.98,1,1);t=s.n('ShaderNodeBsdfTransparent');t.inputs[0].default_value=(*tint,1);m=s.n('ShaderNodeMixShader')
    s.l(s.math('ADD',s.math('MULTIPLY',f.outputs[0],boost),s.w(s.ramp(s.noise(3,4),.5,.8,0,.02)),clamp=True),m.inputs[0]);s.l(t.outputs[0],m.inputs[1]);s.l(g.outputs[0],m.inputs[2]);s.l(m.outputs[0],s.out.inputs[0])
