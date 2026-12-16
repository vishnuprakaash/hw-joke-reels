import bpy, math, sys
from mathutils import Vector
ROOM = sys.argv[-5]; out = sys.argv[-1]; W,H,S = int(sys.argv[-4]), int(sys.argv[-3]), int(sys.argv[-2])
HERE = __import__("os").path.dirname(__import__("os").path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def mat(name, col, rough=0.5, metal=0.0, emit=None, estr=0.0, tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    if tex: tex(nt, b)
    return m
def box(name, loc, size, m, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = name
    o.scale = (size[0]/2, size[1]/2, size[2]/2); bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 3
    o.data.materials.append(m); return o
def cyl(name, loc, r, h, m, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc)
    o = bpy.context.object; o.name = name; o.data.materials.append(m)
    bpy.ops.object.shade_smooth(); return o
def tiles(scale, mortar, c1, c2):
    def f(nt, b):
        t = nt.nodes.new("ShaderNodeTexBrick"); t.inputs["Scale"].default_value = scale
        t.inputs["Mortar Size"].default_value = mortar; t.offset = 0.0
        t.inputs["Color1"].default_value = (*c1, 1); t.inputs["Color2"].default_value = (*c2, 1)
        t.inputs["Mortar"].default_value = (0.35, 0.33, 0.3, 1)
        tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        bm = nt.nodes.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.3
        nt.links.new(t.outputs["Fac"], bm.inputs["Height"]); nt.links.new(bm.outputs["Normal"], b.inputs["Normal"])
    return f
def speckle(c1, c2, scale=400):
    def f(nt, b):
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 8
        r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].color = (*c2, 1)
        r.color_ramp.elements[0].position = 0.45; r.color_ramp.elements[1].position = 0.6
        nt.links.new(n.outputs["Fac"], r.inputs["Fac"]); nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    return f
def wood(c1, c2):
    def f(nt, b):
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1, 1, 14)
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 3; n.inputs["Detail"].default_value = 6; n.inputs["Distortion"].default_value = 2
        r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].color = (*c2, 1)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], r.inputs["Fac"]); nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    return f
def city(nt, b):
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(HERE + "/city.png")
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    nt.links.new(t.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 2.5

# ---- materials
M = dict(
 floor=mat("floor", (0.2, 0.16, 0.12), 0.18, tex=tiles(1.7, 0.004, (0.20, 0.15, 0.11), (0.16, 0.12, 0.09))),
 wall=mat("wall", (0.42, 0.36, 0.30), 0.85),
 back=mat("backsplash", (0.8, 0.8, 0.76), 0.15, tex=tiles(9, 0.01, (0.82, 0.82, 0.78), (0.76, 0.77, 0.73))),
 cab=mat("cab", (0.05, 0.22, 0.22), 0.45),
 upper=mat("upper", (0.5, 0.33, 0.2), 0.5, tex=wood((0.42, 0.25, 0.13), (0.55, 0.36, 0.2))),
 granite=mat("granite", (0.03, 0.03, 0.03), 0.12, tex=speckle((0.02, 0.02, 0.02), (0.25, 0.22, 0.2))),
 steel=mat("steel", (0.8, 0.8, 0.82), 0.22, 1.0),
 dsteel=mat("dsteel", (0.5, 0.5, 0.52), 0.35, 1.0),
 black=mat("black", (0.01, 0.01, 0.01), 0.3),
 handle=mat("handle", (0.7, 0.6, 0.4), 0.3, 1.0),
 led=mat("led", (1, 0.8, 0.5), 0.5, emit=(1.0, 0.72, 0.42), estr=25),
 city=mat("city", (0, 0, 0), 0.0, tex=city),
 frame=mat("frame", (0.85, 0.84, 0.8), 0.4),
 jar=mat("jar", (0.9, 0.9, 0.9), 0.05),
 turmeric=mat("tur", (0.8, 0.5, 0.02), 0.6), chilli=mat("chi", (0.5, 0.05, 0.02), 0.6),
 green=mat("green", (0.08, 0.25, 0.06), 0.6), pot=mat("pot", (0.45, 0.2, 0.1), 0.7),
 fridge=mat("fridge", (0.55, 0.56, 0.58), 0.25, 0.8),
 ceiling=mat("ceil", (0.5, 0.48, 0.45), 0.9),
 cal=mat("cal", (0.9, 0.88, 0.82), 0.7), calred=mat("calred", (0.6, 0.06, 0.05), 0.6),
)

M.update(
 sofa=mat("sofa", (0.55, 0.36, 0.08), 0.9), cushion=mat("cushion", (0.12, 0.28, 0.3), 0.9),
 rug=mat("rug", (0.35, 0.12, 0.1), 0.95, tex=speckle((0.3, 0.1, 0.08), (0.42, 0.2, 0.12), 60)),
 curtain=mat("curtain", (0.75, 0.68, 0.55), 0.9), art=mat("art", (0.2, 0.35, 0.45), 0.6),
 shade=mat("shade", (1.0, 0.85, 0.6), 0.8, emit=(1.0, 0.7, 0.4), estr=3),
 bedsheet=mat("bedsheet", (0.62, 0.58, 0.52), 0.9), blanket=mat("blanket", (0.45, 0.12, 0.16), 0.9),
 pillow=mat("pillow", (0.85, 0.83, 0.78), 0.9),
 darkwood=mat("darkwood", (0.2, 0.11, 0.06), 0.5, tex=wood((0.16, 0.08, 0.04), (0.26, 0.14, 0.07))),
)
BW = 3.0
PX = 0.0

def back_wall_with_window(WX0, WX1, WZ0, WZ1, wallmat):
    box("bw_l", ((-3 + WX0) / 2, BW + 0.05, 1.4), (WX0 + 3, 0.1, 2.9), wallmat)
    box("bw_r", ((WX1 + 3) / 2, BW + 0.05, 1.4), (3 - WX1, 0.1, 2.9), wallmat)
    box("bw_b", ((WX0 + WX1) / 2, BW + 0.05, WZ0 / 2), (WX1 - WX0, 0.1, WZ0), wallmat)
    box("bw_t", ((WX0 + WX1) / 2, BW + 0.05, (WZ1 + 2.9) / 2), (WX1 - WX0, 0.1, 2.9 - WZ1), wallmat)
    bpy.ops.mesh.primitive_plane_add(size=1, location=((WX0 + WX1) / 2, BW + 0.9, (WZ0 + WZ1) / 2), rotation=(math.pi / 2, 0, 0))
    cp = bpy.context.object; cp.scale = (3.0, 2.2, 1); cp.data.materials.append(M["city"])
    for nm, loc, sz in (("wb", ((WX0+WX1)/2, BW, WZ0), (WX1-WX0+0.1, 0.1, 0.05)), ("wt", ((WX0+WX1)/2, BW, WZ1), (WX1-WX0+0.1, 0.1, 0.05)),
                        ("wl", (WX0, BW, (WZ0+WZ1)/2), (0.05, 0.1, WZ1-WZ0)), ("wr", (WX1, BW, (WZ0+WZ1)/2), (0.05, 0.1, WZ1-WZ0)),
                        ("wm", ((WX0+WX1)/2, BW, (WZ0+WZ1)/2), (0.03, 0.08, WZ1-WZ0))):
        box(nm, loc, sz, M["frame"])
    for i in range(1, 6):
        box(f"grill{i}", (WX0 + (WX1 - WX0) * i / 6, BW + 0.02, (WZ0 + WZ1) / 2), (0.012, 0.012, WZ1 - WZ0), M["dsteel"])

def curtains(WX0, WX1, WZ1):
    for side, x in (("l", WX0 - 0.22), ("r", WX1 + 0.22)):
        for j in range(5):
            cyl(f"cur{side}{j}", (x - 0.12 + j * 0.06, BW - 0.12, (WZ1 + 0.25) / 2 + 0.05), 0.045, WZ1 + 0.15, M["curtain"], 16)
    cyl("rod", ((WX0 + WX1) / 2, BW - 0.12, WZ1 + 0.22), 0.012, 0) if False else None
    box("rod", ((WX0 + WX1) / 2, BW - 0.12, WZ1 + 0.22), (WX1 - WX0 + 0.8, 0.02, 0.02), M["handle"])

def shell(wallmat):
    box("floor", (0, 0.5, -0.01), (6, 7, 0.02), M["floor"])
    box("ceiling", (0, 0.5, 2.85), (6, 7, 0.02), M["ceiling"])
    box("leftwall", (-2.25, 0.5, 1.4), (0.1, 7, 2.9), wallmat)
    box("rightwall", (2.25, 0.5, 1.4), (0.1, 7, 2.9), wallmat)

def table_lamp(x, y, z):
    cyl("lampbase", (x, y, z + 0.15), 0.05, 0.3, M["handle"])
    cyl("lampshade", (x, y, z + 0.38), 0.13, 0.2, M["shade"])
    bpy.ops.object.light_add(type="POINT", location=(x, y, z + 0.36)); L = bpy.context.object
    L.data.energy = 25; L.data.color = (1.0, 0.65, 0.35); L.data.shadow_soft_size = 0.1

def build_living():
    global PX
    PX = 0.2
    shell(M["wall"])
    box("backwall", (0, BW + 0.05, 1.4), (6, 0.1, 2.9), M["wall"])
    SX0, SX1, SD = -0.75, 1.15, 0.85
    box("sofabase", ((SX0 + SX1) / 2, BW - SD / 2, 0.22), (SX1 - SX0, SD, 0.3), M["sofa"], 0.03)
    for i in range(3):
        w = (SX1 - SX0 - 0.36) / 3; x = SX0 + 0.18 + w * (i + 0.5)
        box(f"seat{i}", (x, BW - SD / 2 - 0.05, 0.44), (w - 0.02, SD - 0.25, 0.14), M["sofa"], 0.05)
        box(f"back{i}", (x, BW - 0.16, 0.72), (w - 0.03, 0.22, 0.5), M["sofa"], 0.06)
    for x in (SX0 + 0.09, SX1 - 0.09):
        box("arm", (x, BW - SD / 2, 0.46), (0.18, SD, 0.36), M["sofa"], 0.05)
    for x, m in ((SX0 + 0.42, M["cushion"]), (SX1 - 0.42, M["blanket"])):
        box("cush", (x, BW - 0.33, 0.66), (0.36, 0.12, 0.34), m, 0.06)
    box("artframe", (0.2, BW - 0.01, 1.75), (1.1, 0.03, 0.65), M["darkwood"])
    box("art", (0.2, BW - 0.03, 1.75), (1.0, 0.01, 0.55), M["art"])
    cyl("flpole", (-1.15, BW - 0.35, 0.8), 0.015, 1.6, M["handle"])
    cyl("flshade", (-1.15, BW - 0.35, 1.62), 0.2, 0.3, M["shade"])
    bpy.ops.object.light_add(type="POINT", location=(-1.15, BW - 0.35, 1.55)); L = bpy.context.object
    L.data.energy = 50; L.data.color = (1.0, 0.65, 0.35); L.data.shadow_soft_size = 0.15
    box("sidetable", (1.55, BW - 0.3, 0.28), (0.4, 0.4, 0.56), M["darkwood"], 0.01)
    table_lamp(1.5, BW - 0.3, 0.56)
    box("photo", (1.68, BW - 0.25, 0.68), (0.14, 0.02, 0.2), M["frame"])
    cyl("plantpot", (2.0, BW - 0.3, 0.2), 0.14, 0.4, M["pot"])
    for a in range(9):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(2.0 + 0.1 * math.cos(a), BW - 0.3 + 0.06 * math.sin(a), 0.55 + 0.05 * (a % 4)))
        bpy.context.object.scale = (1, 0.6, 1.8); bpy.context.object.data.materials.append(M["green"]); bpy.ops.object.shade_smooth()
    box("rug", (0.2, 1.4, 0.003), (2.6, 1.8, 0.006), M["rug"])

def build_bedroom():
    global PX
    PX = 0.2
    shell(M["wall"])
    WX0, WX1, WZ0, WZ1 = -1.9, -1.0, 1.0, 2.2
    back_wall_with_window(WX0, WX1, WZ0, WZ1, M["wall"])
    curtains(WX0, WX1, WZ1)
    # bed centred, headboard on back wall
    BX0, BX1, BL = -0.5, 1.1, 1.7
    box("headboard", ((BX0 + BX1) / 2, BW - 0.05, 0.75), (BX1 - BX0 + 0.1, 0.08, 1.1), M["darkwood"], 0.02)
    box("bedframe", ((BX0 + BX1) / 2, BW - BL / 2, 0.2), (BX1 - BX0, BL, 0.3), M["darkwood"], 0.02)
    box("mattress", ((BX0 + BX1) / 2, BW - BL / 2, 0.45), (BX1 - BX0 - 0.04, BL - 0.1, 0.22), M["bedsheet"], 0.05)
    box("blanket", ((BX0 + BX1) / 2, BW - BL / 2 - 0.35, 0.58), (BX1 - BX0 + 0.04, BL - 0.7, 0.06), M["blanket"], 0.03)
    for x in (BX0 + 0.45, BX1 - 0.45):
        box("pillow", (x, BW - 0.3, 0.63), (0.65, 0.35, 0.16), M["pillow"], 0.07)
    for x in (BX0 - 0.35, BX1 + 0.35):
        box("nightstand", (x, BW - 0.25, 0.27), (0.45, 0.4, 0.54), M["darkwood"], 0.01)
        table_lamp(x, BW - 0.25, 0.54)
    # wardrobe right
    box("wardrobe", (2.0, BW - 0.35, 1.1), (0.5, 0.7, 2.2), M["upper"], 0.01)
    # wall art above bed
    box("artframe", ((BX0 + BX1) / 2, BW - 0.01, 1.85), (0.8, 0.03, 0.5), M["frame"])
    box("art", ((BX0 + BX1) / 2, BW - 0.03, 1.85), (0.7, 0.01, 0.4), M["art"])
    box("rug", (0.3, 0.6, 0.003), (2.4, 1.4, 0.006), M["rug"])
def build_kitchen():
    global PX
    PX = -0.4
    BW = 3.0  # back wall y
    # room shell
    box("floor", (0, 0.5, -0.01), (6, 7, 0.02), M["floor"])
    box("ceiling", (0, 0.5, 2.85), (6, 7, 0.02), M["ceiling"])
    WX0, WX1, WZ0, WZ1 = 0.2, 1.4, 1.2, 2.25
    box("bw_l", ((-3 + WX0) / 2, BW + 0.05, 1.4), (WX0 + 3, 0.1, 2.9), M["wall"])
    box("bw_r", ((WX1 + 3) / 2, BW + 0.05, 1.4), (3 - WX1, 0.1, 2.9), M["wall"])
    box("bw_b", ((WX0 + WX1) / 2, BW + 0.05, WZ0 / 2), (WX1 - WX0, 0.1, WZ0), M["wall"])
    box("bw_t", ((WX0 + WX1) / 2, BW + 0.05, (WZ1 + 2.9) / 2), (WX1 - WX0, 0.1, 2.9 - WZ1), M["wall"])
    box("leftwall", (-2.25, 0.5, 1.4), (0.1, 7, 2.9), M["wall"])
    box("rightwall", (2.25, 0.5, 1.4), (0.1, 7, 2.9), M["wall"])
    # backsplash band
    box("splash_l", ((-2.2 + WX0) / 2, BW - 0.005, 1.17), (WX0 + 2.2, 0.01, 0.62), M["back"])
    box("splash_r", ((WX1 + 2.2) / 2, BW - 0.005, 1.17), (2.2 - WX1, 0.01, 0.62), M["back"])
    box("splash_m", ((WX0 + WX1) / 2, BW - 0.005, (0.89 + WZ0) / 2), (WX1 - WX0, 0.01, WZ0 - 0.89), M["back"])
    # base cabinets along back wall x -1.3..2.2
    CX0, CX1 = -1.25, 2.2
    box("basecab", ((CX0 + CX1) / 2, BW - 0.3, 0.44), (CX1 - CX0, 0.6, 0.78), M["cab"])
    box("plinth", ((CX0 + CX1) / 2, BW - 0.33, 0.04), (CX1 - CX0, 0.5, 0.08), M["black"])
    n = 6; dw = (CX1 - CX0) / n
    for i in range(n):
        x = CX0 + dw * (i + 0.5)
        box(f"door{i}", (x, BW - 0.6, 0.47), (dw - 0.02, 0.02, 0.7), M["cab"], 0.004)
        box(f"h{i}", (x + (dw / 2 - 0.08) * (1 if i % 2 else -1), BW - 0.62, 0.72), (0.015, 0.02, 0.16), M["handle"])
    box("counter", ((CX0 + CX1) / 2, BW - 0.31, 0.87), (CX1 - CX0 + 0.04, 0.64, 0.04), M["granite"], 0.008)
    # upper cabinets with LED strip, gap over window
    for nm, x0, x1 in (("ul", CX0, 0.05), ("ur", 1.55, CX1)):
        box(nm, ((x0 + x1) / 2, BW - 0.18, 1.85), (x1 - x0, 0.36, 0.7), M["upper"], 0.005)
        k = max(1, round((x1 - x0) / 0.45)); w = (x1 - x0) / k
        for i in range(k):
            box(f"{nm}d{i}", (x0 + w * (i + 0.5), BW - 0.365, 1.85), (w - 0.015, 0.012, 0.66), M["upper"], 0.003)
            box(f"{nm}h{i}", (x0 + w * (i + 0.5), BW - 0.38, 1.56), (0.12, 0.015, 0.012), M["handle"])
        box(nm + "led", ((x0 + x1) / 2, BW - 0.3, 1.495), (x1 - x0 - 0.05, 0.03, 0.01), M["led"])
    # window over sink
    bpy.ops.mesh.primitive_plane_add(size=1, location=((WX0 + WX1) / 2, BW + 0.9, (WZ0 + WZ1) / 2), rotation=(math.pi / 2, 0, 0))
    cp = bpy.context.object; cp.scale = (3.0, 2.2, 1); cp.data.materials.append(M["city"])
    for nm, loc, sz in (("wb", ((WX0+WX1)/2, BW, WZ0), (WX1-WX0+0.1, 0.1, 0.05)), ("wt", ((WX0+WX1)/2, BW, WZ1), (WX1-WX0+0.1, 0.1, 0.05)),
                        ("wl", (WX0, BW, (WZ0+WZ1)/2), (0.05, 0.1, WZ1-WZ0)), ("wr", (WX1, BW, (WZ0+WZ1)/2), (0.05, 0.1, WZ1-WZ0)),
                        ("wm", ((WX0+WX1)/2, BW, (WZ0+WZ1)/2), (0.03, 0.08, WZ1-WZ0))):
        box(nm, loc, sz, M["frame"])
    for i in range(1, 6):  # grill bars typical of Indian windows
        box(f"grill{i}", (WX0 + (WX1 - WX0) * i / 6, BW + 0.02, (WZ0 + WZ1) / 2), (0.012, 0.012, WZ1 - WZ0), M["dsteel"])
    box("sill", ((WX0 + WX1) / 2, BW - 0.06, WZ0 - 0.03), (WX1 - WX0 + 0.2, 0.14, 0.03), M["granite"])
    # sink under window
    box("sink", (0.8, BW - 0.33, 0.86), (0.6, 0.42, 0.03), M["dsteel"])
    cyl("tap", (0.8, BW - 0.1, 1.0), 0.015, 0.28, M["steel"])
    bpy.ops.mesh.primitive_torus_add(location=(0.8, BW - 0.17, 1.14), major_radius=0.07, minor_radius=0.013, rotation=(math.pi/2, 0, math.pi/2))
    bpy.context.object.data.materials.append(M["steel"])
    # plant on sill
    cyl("pot", (1.2, BW - 0.06, WZ0 + 0.06), 0.06, 0.12, M["pot"])
    for a in range(7):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(1.2 + 0.05 * math.cos(a), BW - 0.06 + 0.03 * math.sin(a), WZ0 + 0.17 + 0.02 * (a % 3)))
        bpy.context.object.scale = (1, 0.6, 1.6); bpy.context.object.data.materials.append(M["green"]); bpy.ops.object.shade_smooth()
    # stove + pressure cooker + kadai on left counter
    box("stove", (-0.55, BW - 0.33, 0.905), (0.72, 0.42, 0.03), M["black"], 0.006)
    for x in (-0.73, -0.37):
        cyl("burner", (x, BW - 0.33, 0.925), 0.07, 0.012, M["dsteel"])
    pc = cyl("cooker", (-0.73, BW - 0.33, 1.02), 0.13, 0.19, M["steel"])
    cyl("lid", (-0.73, BW - 0.33, 1.12), 0.11, 0.02, M["steel"])
    cyl("whistle", (-0.73, BW - 0.33, 1.16), 0.02, 0.06, M["black"])
    box("handle_pc", (-0.73 + 0.22, BW - 0.33, 1.12), (0.2, 0.035, 0.03), M["black"], 0.01)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=(-0.37, BW - 0.33, 1.08))
    k = bpy.context.object; k.scale = (1, 1, 0.5); k.data.materials.append(M["dsteel"]); bpy.ops.object.shade_smooth()
    bs = k.modifiers.new("cut", "BOOLEAN"); bpy.ops.mesh.primitive_cube_add(location=(-0.37, BW - 0.33, 1.25), size=0.4); cut = bpy.context.object
    bs.object = cut; bpy.context.view_layer.objects.active = k; bpy.ops.object.modifier_apply(modifier="cut"); bpy.data.objects.remove(cut)
    sol = k.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.006
    # spice jars + steel dabbas on right counter
    for i, m in enumerate((M["turmeric"], M["chilli"], M["green"], M["turmeric"], M["chilli"])):
        x = 1.65 + i * 0.1
        cyl(f"j{i}", (x, BW - 0.12, 0.95), 0.035, 0.12, M["jar"]); cyl(f"jc{i}", (x, BW - 0.12, 0.93), 0.03, 0.08, m)
        cyl(f"jl{i}", (x, BW - 0.12, 1.02), 0.037, 0.02, M["steel"])
    for i in range(3):
        cyl(f"dabba{i}", (1.75 + i * 0.16, BW - 0.33, 0.95 + 0.0), 0.07, 0.12 - i * 0.02, M["steel"])
    box("micro", (1.95, BW - 0.3, 1.04), (0.5, 0.38, 0.3), M["black"], 0.01)
    box("microdoor", (1.9, BW - 0.495, 1.04), (0.34, 0.01, 0.22), M["dsteel"])
    # fridge on left wall corner
    box("fridge", (-1.85, BW - 0.45, 0.9), (0.7, 0.68, 1.8), M["fridge"], 0.02)
    box("fh", (-1.53, BW - 0.8, 1.1), (0.02, 0.03, 0.5), M["black"])
    # calendar on left wall above counter
    box("cal", (-0.75, BW - 0.005, 2.35), (0.32, 0.01, 0.42), M["cal"])
    box("calr", (-0.75, BW - 0.012, 2.5), (0.32, 0.01, 0.1), M["calred"])

{"kitchen": build_kitchen, "living": build_living, "bedroom": build_bedroom}[ROOM]()
# ---- lights
bpy.ops.object.light_add(type="POINT", location=(PX, BW - 0.9, 2.25)); L = bpy.context.object
L.data.energy = 45; L.data.color = (1.0, 0.68, 0.38); L.data.shadow_soft_size = 0.15
cyl("pendcord", (PX, BW - 0.9, 2.6), 0.005, 0.5, M["black"])
bpy.ops.mesh.primitive_cone_add(radius1=0.17, radius2=0.04, depth=0.18, location=(PX, BW - 0.9, 2.38))
bpy.context.object.data.materials.append(M["handle"]); bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(PX, BW - 0.9, 2.29)); bpy.context.object.data.materials.append(M["led"])
bpy.ops.object.light_add(type="POINT", location=(0.8, BW + 0.3, 1.9)); L = bpy.context.object
L.data.energy = 40; L.data.color = (0.3, 0.45, 1.0); L.data.shadow_soft_size = 1.0
bpy.ops.object.light_add(type="AREA", location=(0.4, -1.5, 1.8), rotation=(math.radians(80), 0, 0)); L = bpy.context.object
L.data.energy = 25; L.data.color = (0.45, 0.55, 1.0); L.data.size = 2.5
# world: dim blue
sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.012, 0.025, 1)
# ---- camera
bpy.ops.object.camera_add(location=(0.3, -0.9, 1.3)); cam = bpy.context.object
cam.rotation_euler = (math.radians(85), 0, 0); cam.data.lens = 20; cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 3.7; cam.data.dof.aperture_fstop = 2.8
sc.camera = cam
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = S; sc.cycles.use_denoising = True
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = 0.0
sc.render.filepath = out; sc.render.image_settings.file_format = "PNG"

from bpy_extras.object_utils import world_to_camera_view
import json as _json
bpy.context.view_layer.update()
def spot(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1)]
SPOTS = {"floor_left": spot((-0.75, 0.9, 0)), "floor_right": spot((1.2, 0.9, 0)),
         "floor_center": spot((0.3, 0.9, 0))}
if ROOM == "living":
    SPOTS.update(seat_left=spot((-0.2, BW - 0.7, 0.5)), seat_right=spot((0.7, BW - 0.7, 0.5)))
if ROOM == "bedroom":
    SPOTS.update(seat_left=spot((-0.1, BW - 1.65, 0.55)), seat_right=spot((0.7, BW - 1.65, 0.55)))
_json.dump(SPOTS, open(out.replace(".png", ".json"), "w"), indent=1)
bpy.ops.render.render(write_still=True)
print("done", out)
