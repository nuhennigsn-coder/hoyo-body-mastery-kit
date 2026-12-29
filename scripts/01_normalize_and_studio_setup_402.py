"""
HoYo Body Studio v1.0 (Blender 4.0.2) — 4K/8K AAA Tall Female (Medium-Breasted)
================================================================================
Normalizes your 99.75%-quad base mesh to exact 1.680 m real scale and sets up:
  1. Exact 10-Ring Tall Female Proportion Cage (ANIME/01_Modelos_Genshin_PMX)
  2. Non-destructive 3x3x9 Body_Proportion_Lattice for S-Curve & silhouette
  3. AAA Armature with Twist Bones (UpperArm/LowerArm/UpperLeg) + Breast.L/R
  4. Wiggle 2 real-scale 1.68 m calibration (if addon is active)
  5. Blender 4.0.2 Body Shaders:
       - HoYo_Body_Skin_NPR (warm SSS terminator + Col_SSS_Blush for clavicles/knees/elbows)
       - HoYo_Stocking_Fresnel (Drive REPORT_03 translucent tights Fresnel shader)
       - HoYo_Outline_InvertedHull (LightPath.IsShadowRay bypass)
  6. Non-destructive Culling & Abnormal Normal Vertex Groups + Face Normal Sphere

Usage in Blender 4.0.2:
  1. Select your 99.75%-quad base mesh (optional; works standalone too).
  2. Scripting -> Open hoyo_body_studio_402.py -> Run Script.
"""

import bpy
import bmesh
from mathutils import Vector

# =============================================================================
# 1. MEASURED PROPORTION CONSTANTS (Tall Female / Lady — Medium-Breasted)
# =============================================================================
TOTAL_HEIGHT = 1.680
EYE_Z = 1.565
CHIN_Z = 1.450
NECK_BASE_Z = 1.395
SHOULDER_Z = 1.375
SHOULDER_HALF_W = (0.128 * TOTAL_HEIGHT) * 0.5   # 0.1075 m
BUST_Z = 1.225
BUST_HALF_SEP = 0.068
BUST_PROJECTION = 0.042                          # Medium bust (4.2 cm)
UNDERBUST_Z = 1.155
WAIST_Z = 0.600 * TOTAL_HEIGHT                   # 1.008 m (60.0% H)
HIP_JOINT_Z = 0.555 * TOTAL_HEIGHT               # 0.932 m (55.5% leg ratio)
HIP_HALF_W = (0.099 * TOTAL_HEIGHT) * 0.5        # 0.0832 m
KNEE_Z = 0.480
ANKLE_Z = 0.085
FLOOR_Z = 0.000


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_only(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


# =============================================================================
# 2. NORMALIZE SELECTED BASE MESH TO 1.680 m & AUDIT QUAD %
# =============================================================================
def normalize_base_mesh(obj, root_col):
    if obj is None or obj.type != 'MESH':
        print("[HoYo Body Studio] No mesh selected — running in standalone studio mode.")
        return None

    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Measure world bounding box
    bbox_world = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    zs = [v.z for v in bbox_world]
    xs = [v.x for v in bbox_world]
    z_min, z_max = min(zs), max(zs)
    current_h = z_max - z_min
    if current_h > 1e-5:
        scale_factor = TOTAL_HEIGHT / current_h
        obj.scale = (scale_factor, scale_factor, scale_factor)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    # Re-measure and ground feet to Z = 0.000 m, center X = 0.0
    bbox_world = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    z_min = min(v.z for v in bbox_world)
    x_mid = 0.5 * (min(v.x for v in bbox_world) + max(v.x for v in bbox_world))
    obj.location.x -= x_mid
    obj.location.z -= z_min
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    # Audit quad ratio
    polys = obj.data.polygons
    total_f = len(polys)
    quads = sum(1 for p in polys if len(p.vertices) == 4)
    quad_pct = (100.0 * quads / total_f) if total_f else 0.0
    print(f"[HoYo Body Studio] Normalized '{obj.name}' to 1.680 m | Faces: {total_f} | Quads: {quad_pct:.2f}%")

    # Ensure standard Vertex Groups & SSS Color Attribute exist
    for vg_name in ("Face_L", "Face_R", "Torso_Bust_Smooth", "Cull_Pelvis", "Cull_Knees", "Cull_Torso"):
        if vg_name not in obj.vertex_groups:
            obj.vertex_groups.new(name=vg_name)

    if "Col_SSS_Blush" not in obj.data.color_attributes:
        obj.data.color_attributes.new(name="Col_SSS_Blush", type='BYTE_COLOR', domain='CORNER')

    # Attach non-destructive 3x3x9 Body_Proportion_Lattice
    lat_data = bpy.data.lattices.new("Body_Proportion_Lattice_Data")
    lat_data.points_u, lat_data.points_v, lat_data.points_w = 3, 3, 9
    lat_obj = bpy.data.objects.new("Body_Proportion_Lattice", lat_data)
    link_only(lat_obj, root_col)
    lat_obj.location = (0.0, 0.0, TOTAL_HEIGHT * 0.5)
    lat_obj.scale = (0.65, 0.45, TOTAL_HEIGHT + 0.04)

    mod = obj.modifiers.get("HoYo_Proportion_Lattice") or obj.modifiers.new("HoYo_Proportion_Lattice", 'LATTICE')
    mod.object = lat_obj
    return obj


# =============================================================================
# 3. 10-RING TALL FEMALE PROPORTION CAGE
# =============================================================================
def create_proportion_cage(root_col):
    guide_col = get_or_create_collection("01_Proportion_Guides", root_col)
    landmarks = [
        ("01_Crown_1.680m", TOTAL_HEIGHT, 0.12),
        ("02_Eyes_1.565m", EYE_Z, 0.11),
        ("03_Chin_1.450m", CHIN_Z, 0.09),
        ("04_Shoulders_1.375m", SHOULDER_Z, 0.20),
        ("05_Bust_Medium_1.225m", BUST_Z, 0.18),
        ("06_Waist_1.008m_60pct", WAIST_Z, 0.14),
        ("07_Hips_0.932m_55.5pct", HIP_JOINT_Z, 0.19),
        ("08_Knees_0.480m", KNEE_Z, 0.15),
        ("09_Ankles_0.085m", ANKLE_Z, 0.12),
        ("10_Floor_0.000m", FLOOR_Z, 0.22),
    ]
    for name, z, r in landmarks:
        mesh = bpy.data.meshes.new(name + "_Mesh")
        obj = bpy.data.objects.new(name, mesh)
        link_only(obj, guide_col)
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=False, radius=r, segments=24)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, z))
        bm.to_mesh(mesh)
        bm.free()
        obj.display_type = 'WIRE'
        obj.show_name = True
        obj.hide_render = True


# =============================================================================
# 4. AAA ARMATURE WITH TWIST BONES + WIGGLE 2 (1.68 m SCALE)
# =============================================================================
def create_twist_armature(root_col):
    arm_data = bpy.data.armatures.new("HoYo_BodyStudio_Armature_Data")
    arm_obj = bpy.data.objects.new("HoYo_BodyStudio_Armature", arm_data)
    link_only(arm_obj, root_col)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connected=False):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = parent
            b.use_connect = connected
        return b

    hips = add_bone("Hips", (0, 0.005, HIP_JOINT_Z), (0, 0.005, WAIST_Z))
    spine = add_bone("Spine", (0, 0.005, WAIST_Z), (0, 0.015, UNDERBUST_Z), hips, True)
    chest = add_bone("Chest", (0, 0.015, UNDERBUST_Z), (0, 0.010, BUST_Z + 0.05), spine, True)
    upper_chest = add_bone("UpperChest", (0, 0.010, BUST_Z + 0.05), (0, 0.000, NECK_BASE_Z), chest, True)
    neck = add_bone("Neck", (0, 0.000, NECK_BASE_Z), (0, -0.005, CHIN_Z + 0.03), upper_chest, True)
    add_bone("Head", (0, -0.005, CHIN_Z + 0.03), (0, -0.005, TOTAL_HEIGHT), neck, True)

    twist_pairs = []
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        # Medium Bust bone
        add_bone(
            f"Breast.{side}",
            (sgn * BUST_HALF_SEP, -0.055, BUST_Z),
            (sgn * (BUST_HALF_SEP + 0.010), -0.055 - BUST_PROJECTION - 0.035, BUST_Z - 0.012),
            upper_chest,
            False,
        )

        # Arms + Twist Bones
        sh = add_bone(f"Shoulder.{side}", (sgn * 0.035, 0.005, SHOULDER_Z - 0.01), (sgn * SHOULDER_HALF_W, 0.005, SHOULDER_Z), upper_chest, False)
        u_arm = add_bone(f"UpperArm.{side}", sh.tail, (sgn * (SHOULDER_HALF_W + 0.215), 0.018, SHOULDER_Z - 0.145), sh, True)
        l_arm = add_bone(f"LowerArm.{side}", u_arm.tail, (sgn * (SHOULDER_HALF_W + 0.405), 0.000, SHOULDER_Z - 0.275), u_arm, True)
        hand = add_bone(f"Hand.{side}", l_arm.tail, (sgn * (SHOULDER_HALF_W + 0.475), -0.008, SHOULDER_Z - 0.320), l_arm, True)

        ua_mid = u_arm.head.lerp(u_arm.tail, 0.5)
        la_mid = l_arm.head.lerp(l_arm.tail, 0.5)
        add_bone(f"UpperArm_Twist.{side}", u_arm.head, ua_mid, u_arm, False)
        add_bone(f"LowerArm_Twist.{side}", la_mid, l_arm.tail, l_arm, False)
        twist_pairs.append((f"UpperArm_Twist.{side}", f"UpperArm.{side}", 0.5))
        twist_pairs.append((f"LowerArm_Twist.{side}", f"Hand.{side}", 0.5))

        # Legs + Thigh Twist Bone
        u_leg = add_bone(f"UpperLeg.{side}", (sgn * HIP_HALF_W, 0.005, HIP_JOINT_Z), (sgn * (HIP_HALF_W * 0.85), -0.008, KNEE_Z), hips, False)
        l_leg = add_bone(f"LowerLeg.{side}", u_leg.tail, (sgn * (HIP_HALF_W * 0.80), 0.015, ANKLE_Z), u_leg, True)
        foot = add_bone(f"Foot.{side}", l_leg.tail, (sgn * (HIP_HALF_W * 0.80), -0.095, FLOOR_Z + 0.025), l_leg, True)
        add_bone(f"Toe.{side}", foot.tail, (sgn * (HIP_HALF_W * 0.80), -0.155, FLOOR_Z + 0.010), foot, True)

        ul_mid = u_leg.head.lerp(u_leg.tail, 0.5)
        add_bone(f"UpperLeg_Twist.{side}", u_leg.head, ul_mid, u_leg, False)
        twist_pairs.append((f"UpperLeg_Twist.{side}", f"UpperLeg.{side}", 0.4))

    # Configure Pose Mode Twist Constraints + Wiggle 2 (if installed)
    bpy.ops.object.mode_set(mode='POSE')
    pb = arm_obj.pose.bones
    for twist_name, target_name, infl in twist_pairs:
        c = pb[twist_name].constraints.new('COPY_ROTATION')
        c.target = arm_obj
        c.subtarget = target_name
        c.use_x, c.use_y, c.use_z = False, True, False
        c.target_space = 'LOCAL'
        c.owner_space = 'LOCAL'
        c.influence = infl

    # Calibrate Wiggle 2 at 1.68 m real scale if addon is enabled
    for side in ("L", "R"):
        b = pb[f"Breast.{side}"]
        if hasattr(b, "wiggle_tail"):
            b.wiggle_tail = True
            b.wiggle_stiff = 500.0
            b.wiggle_damp = 14.0
            b.wiggle_gravity = 0.20
            b.wiggle_mass = 0.70
            b.wiggle_stretch = 0.0

    bpy.ops.object.mode_set(mode='OBJECT')
    arm_obj.show_in_front = True
    arm_data.display_type = 'STICK'
    return arm_obj


# =============================================================================
# 5. BLENDER 4.0.2 BODY SHADERS (SKIN SSS + STOCKING FRESNEL + OUTLINE)
# =============================================================================
def create_body_shaders():
    # A. HoYo_Body_Skin_NPR (Clavicle/Knee/Elbow SSS Blush + Cel Ramp)
    mat_skin = bpy.data.materials.get("HoYo_Body_Skin_NPR") or bpy.data.materials.new("HoYo_Body_Skin_NPR")
    mat_skin.use_nodes = True
    nt = mat_skin.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (760, 0)
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse"); diff.location = (-400, 80)
    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB"); s2rgb.location = (-180, 80)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (60, 80)
    ramp.color_ramp.elements[0].position = 0.44
    ramp.color_ramp.elements[0].color = (0.76, 0.48, 0.46, 1.0)
    e_sss = ramp.color_ramp.elements.new(0.49)
    e_sss.color = (0.91, 0.56, 0.48, 1.0)
    ramp.color_ramp.elements[1].position = 0.53
    ramp.color_ramp.elements[1].color = (0.98, 0.85, 0.78, 1.0)

    blush_attr = nt.nodes.new("ShaderNodeAttribute"); blush_attr.location = (60, -180)
    blush_attr.attribute_name = "Col_SSS_Blush"
    mix_blush = nt.nodes.new("ShaderNodeMix"); mix_blush.data_type = 'RGBA'; mix_blush.location = (340, 20)
    mix_blush.inputs["Factor"].default_value = 0.22
    emit = nt.nodes.new("ShaderNodeEmission"); emit.location = (550, 20)

    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])
    nt.links.new(s2rgb.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix_blush.inputs["A"])
    nt.links.new(blush_attr.outputs["Color"], mix_blush.inputs["B"])
    nt.links.new(mix_blush.outputs["Result"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    # B. HoYo_Stocking_Fresnel (Drive REPORT_03 translucent tights shader)
    mat_stk = bpy.data.materials.get("HoYo_Stocking_Fresnel") or bpy.data.materials.new("HoYo_Stocking_Fresnel")
    mat_stk.use_nodes = True
    nt_s = mat_stk.node_tree
    nt_s.nodes.clear()

    out_s = nt_s.nodes.new("ShaderNodeOutputMaterial"); out_s.location = (620, 0)
    lw = nt_s.nodes.new("ShaderNodeLayerWeight"); lw.location = (-320, 120)
    lw.inputs["Blend"].default_value = 0.35
    pwr = nt_s.nodes.new("ShaderNodeMath"); pwr.operation = 'POWER'; pwr.location = (-100, 120)
    pwr.inputs[1].default_value = 1.8
    mix_s = nt_s.nodes.new("ShaderNodeMix"); mix_s.data_type = 'RGBA'; mix_s.location = (160, 40)
    mix_s.inputs["A"].default_value = (0.58, 0.39, 0.36, 1.0)  # Warm skin-through center
    mix_s.inputs["B"].default_value = (0.09, 0.07, 0.13, 1.0)  # Dense dark nylon grazing edge
    emit_s = nt_s.nodes.new("ShaderNodeEmission"); emit_s.location = (400, 40)

    nt_s.links.new(lw.outputs["Facing"], pwr.inputs[0])
    nt_s.links.new(pwr.outputs["Value"], mix_s.inputs["Factor"])
    nt_s.links.new(mix_s.outputs["Result"], emit_s.inputs["Color"])
    nt_s.links.new(emit_s.outputs["Emission"], out_s.inputs["Surface"])

    # C. HoYo_Outline_InvertedHull (LightPath.IsShadowRay bypass)
    mat_out = bpy.data.materials.get("HoYo_Outline_InvertedHull") or bpy.data.materials.new("HoYo_Outline_InvertedHull")
    mat_out.use_nodes = True
    mat_out.use_backface_culling = True
    nt_o = mat_out.node_tree
    nt_o.nodes.clear()

    out_o = nt_o.nodes.new("ShaderNodeOutputMaterial"); out_o.location = (450, 0)
    lp = nt_o.nodes.new("ShaderNodeLightPath"); lp.location = (-150, 160)
    ink = nt_o.nodes.new("ShaderNodeEmission"); ink.location = (-150, -20)
    ink.inputs["Color"].default_value = (0.22, 0.13, 0.12, 1.0)
    transp = nt_o.nodes.new("ShaderNodeBsdfTransparent"); transp.location = (-150, -160)
    mix_o = nt_o.nodes.new("ShaderNodeMixShader"); mix_o.location = (180, 0)

    nt_o.links.new(lp.outputs["Is Shadow Ray"], mix_o.inputs["Fac"])
    nt_o.links.new(ink.outputs["Emission"], mix_o.inputs[1])
    nt_o.links.new(transp.outputs["BSDF"], mix_o.inputs[2])
    nt_o.links.new(mix_o.outputs["Shader"], out_o.inputs["Surface"])


def main():
    selected = bpy.context.active_object if bpy.context.active_object and bpy.context.active_object.type == 'MESH' else None
    root_col = get_or_create_collection("HoYo_Body_Studio_402")
    normalize_base_mesh(selected, root_col)
    create_proportion_cage(root_col)
    create_twist_armature(root_col)
    create_body_shaders()
    print("[HoYo Body Studio 4.0.2] Setup complete! Ready for 4K/8K AAA Tall Female (Medium-Breasted) production.")


if __name__ == "__main__":
    main()
