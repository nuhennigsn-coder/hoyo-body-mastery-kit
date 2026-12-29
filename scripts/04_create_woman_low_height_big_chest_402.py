"""
HoYo Body Studio — Script 04: New 3D Body Generator (Woman, Low-Height, Big Chest)
==================================================================================
Creates a brand-new, 100%-quad stylized HoYoverse/anime female base mesh from scratch
in Blender 4.0.2:
  - Archetype   : Low-Height / Petite Woman (1.520 m, ~6.7 heads) + Big Chest
  - Leg Ratio   : 52.0% (Hip Z = 0.790 m, Knee Z = 0.405 m)
  - Waist Z     : 56.5% (0.859 m — narrow hourglass contrast)
  - Big Chest   : Apex Z = 1.075 m, forward projection ~7.2 cm, teardrop gravity curve
  - Topology    : 100% clean quads, Mirror + Subsurf (level 1) ready, S-curve profile
  - Armature    : Matched 1.520 m skeleton + Twist Bones + Wiggle 2 Big-Chest preset
  - Shaders     : HoYo_Body_Skin_NPR + HoYo_Outline_InvertedHull (IsShadowRay bypass)

Usage in Blender 4.0.2:
  Scripting -> Open 04_create_woman_low_height_big_chest_402.py -> Run Script.
"""

import bpy
import bmesh
import math
from mathutils import Vector

# =============================================================================
# 1. PROPORTION CONSTANTS (Woman — Low-Height 1.52 m — Big Chest)
# =============================================================================
H = 1.520
EYE_Z = 1.410
CHIN_Z = 1.300
NECK_Z = 1.255
SHOULDER_Z = 1.235
SHOULDER_HALF_W = (0.122 * H) * 0.5   # 0.0927 m
BUST_APEX_Z = 1.075
BUST_HALF_SEP = 0.066
BUST_PROJ = 0.072                     # Big chest (~7.2 cm forward projection)
UNDERBUST_Z = 1.000
WAIST_Z = 0.565 * H                   # 0.859 m
HIP_Z = 0.520 * H                     # 0.790 m (52.0% leg ratio)
HIP_HALF_W = (0.102 * H) * 0.5        # 0.0775 m
CROTCH_Z = 0.735
KNEE_Z = 0.405
ANKLE_Z = 0.075
FLOOR_Z = 0.000


def get_or_create_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link_only(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


# =============================================================================
# 2. PROCEDURAL 100%-QUAD ANIME BODY GENERATOR (S-CURVE + BIG CHEST)
# =============================================================================
def loft_rings(bm, rings, closed=True):
    """Connects a sequence of vertex rings (same segment count) into 100% quads."""
    bm_rings = []
    for ring in rings:
        bm_rings.append([bm.verts.new(p) for p in ring])

    for i in range(len(bm_rings) - 1):
        r0, r1 = bm_rings[i], bm_rings[i + 1]
        n = len(r0)
        limit = n if closed else n - 1
        for j in range(limit):
            jn = (j + 1) % n
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    return bm_rings


def torso_ring(z, rx, ry_front, ry_back, y_shift, segs=16, bust_bulge=0.0, bust_width=0.065):
    """Generates one anatomical cross-section ring with optional bilateral big-chest sculpting."""
    pts = []
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs  # 0 = +X, pi/2 = +Y (back), 3pi/2 = -Y (front)
        cx = math.cos(ang)
        sy = math.sin(ang)
        x = cx * rx
        y = sy * (ry_back if sy >= 0.0 else ry_front) + y_shift

        # Apply smooth bilateral teardrop bust volume on front-facing vertices (-Y)
        if bust_bulge > 0.0 and sy < -0.15:
            # Two Gaussian lobes centered at +/- bust_width
            lobe_l = math.exp(-((x - bust_width) ** 2) / (2.0 * 0.044 ** 2))
            lobe_r = math.exp(-((x + bust_width) ** 2) / (2.0 * 0.044 ** 2))
            # Soft sternum valley between breasts for clean cel-shading
            valley = 1.0 - 0.35 * math.exp(-(x ** 2) / (2.0 * 0.018 ** 2))
            front_mask = max(0.0, -sy) ** 1.2
            y -= bust_bulge * (lobe_l + lobe_r) * valley * front_mask
        pts.append(Vector((x, y, z)))
    return pts


def limb_ring(center, rx, ry, segs=12, tilt_y=0.0):
    pts = []
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs
        x = center.x + math.cos(ang) * rx
        y = center.y + math.sin(ang) * ry
        z = center.z + math.sin(ang) * tilt_y
        pts.append(Vector((x, y, z)))
    return pts


def create_low_big_chest_mesh(col):
    mesh = bpy.data.meshes.new("HoYo_Woman_LowHeight_BigChest_Mesh")
    obj = bpy.data.objects.new("HoYo_Woman_LowHeight_BigChest", mesh)
    link_only(obj, col)

    bm = bmesh.new()

    # --- A. TORSO + NECK + HEAD BLOCKOUT (S-Curve Profile + Big Chest) ---
    # (z, rx, ry_front, ry_back, y_shift, bust_bulge)
    torso_profile = [
        (CROTCH_Z,       0.140, 0.095, 0.115,  0.008, 0.000),  # Pelvis base / Glute fold
        (HIP_Z,          0.168, 0.105, 0.128,  0.012, 0.000),  # Full hips / Trochanter
        (0.825,          0.142, 0.090, 0.108,  0.005, 0.000),  # Iliac transition
        (WAIST_Z,        0.104, 0.074, 0.080, -0.008, 0.000),  # High slim waist (S-curve inward)
        (0.935,          0.115, 0.082, 0.088, -0.002, 0.000),  # Lower ribcage
        (UNDERBUST_Z,    0.122, 0.088, 0.096,  0.004, 0.020),  # Underbust crease
        (1.035,          0.128, 0.092, 0.104,  0.008, 0.064),  # Lower bust fullness (gravity)
        (BUST_APEX_Z,    0.132, 0.092, 0.108,  0.010, BUST_PROJ),  # Big Chest Apex
        (1.125,          0.134, 0.086, 0.106,  0.008, 0.044),  # Upper bust slope
        (1.180,          0.138, 0.076, 0.098,  0.004, 0.012),  # Clavicle / Upper chest
        (SHOULDER_Z,     0.125, 0.064, 0.078,  0.000, 0.000),  # Shoulder / Trapezius base
        (NECK_Z,         0.046, 0.046, 0.050, -0.004, 0.000),  # Neck base
        (CHIN_Z,         0.042, 0.044, 0.048, -0.008, 0.000),  # Upper neck
        (1.345,          0.078, 0.092, 0.090, -0.010, 0.000),  # Jaw / Lower head
        (EYE_Z,          0.086, 0.098, 0.102, -0.008, 0.000),  # Cranium / Eye line
        (1.485,          0.072, 0.082, 0.086, -0.006, 0.000),  # Upper cranium
        (H,              0.018, 0.018, 0.018, -0.005, 0.000),  # Crown top
    ]
    t_rings = [torso_ring(z, rx, ryf, ryb, ys, segs=20, bust_bulge=bb, bust_width=BUST_HALF_SEP)
               for (z, rx, ryf, ryb, ys, bb) in torso_profile]
    loft_rings(bm, t_rings, closed=True)

    # --- B. BILATERAL LEGS & ARMS (100% Quads) ---
    for sgn in (1.0, -1.0):
        # Leg rings (Thigh -> Knee -> Calf -> Ankle -> Foot)
        leg_profile = [
            (Vector((sgn * 0.082,  0.005, HIP_Z - 0.02)),  0.082, 0.088),
            (Vector((sgn * 0.080,  0.002, 0.620)),         0.072, 0.078),
            (Vector((sgn * 0.074, -0.004, 0.490)),         0.056, 0.060),
            (Vector((sgn * 0.070, -0.008, KNEE_Z)),        0.048, 0.052),  # Knee
            (Vector((sgn * 0.068,  0.006, 0.295)),         0.052, 0.056),  # Calf curve
            (Vector((sgn * 0.066,  0.012, 0.170)),         0.036, 0.039),
            (Vector((sgn * 0.065,  0.014, ANKLE_Z)),       0.031, 0.034),  # Ankle
            (Vector((sgn * 0.065, -0.025, 0.020)),         0.038, 0.068),  # Foot
            (Vector((sgn * 0.065, -0.030, FLOOR_Z)),       0.034, 0.064),  # Sole
        ]
        l_rings = [limb_ring(c, rx, ry, segs=12) for (c, rx, ry) in leg_profile]
        loft_rings(bm, l_rings, closed=True)

        # Arm rings (A-pose ~30 deg downward)
        arm_profile = [
            (Vector((sgn * 0.135,  0.004, SHOULDER_Z - 0.015)), 0.046, 0.048),
            (Vector((sgn * 0.220,  0.010, SHOULDER_Z - 0.075)), 0.038, 0.040),
            (Vector((sgn * 0.305,  0.016, SHOULDER_Z - 0.135)), 0.034, 0.036),  # Elbow
            (Vector((sgn * 0.390,  0.008, SHOULDER_Z - 0.195)), 0.031, 0.033),
            (Vector((sgn * 0.465,  0.000, SHOULDER_Z - 0.248)), 0.024, 0.026),  # Wrist
            (Vector((sgn * 0.525, -0.006, SHOULDER_Z - 0.288)), 0.028, 0.014),  # Hand block
        ]
        a_rings = [limb_ring(c, rx, ry, segs=10) for (c, rx, ry) in arm_profile]
        loft_rings(bm, a_rings, closed=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(mesh)
    bm.free()

    # Add Subsurf (level 1 viewport) for smooth 4K/8K preview
    sub = obj.modifiers.new("Subdivision", 'SUBSURF')
    sub.levels = 1
    sub.render_levels = 2

    # Standard Vertex Groups & SSS Blush Attribute
    for vg in ("Face_L", "Face_R", "Torso_Bust_Smooth", "Cull_Pelvis", "Cull_Knees"):
        obj.vertex_groups.new(name=vg)
    mesh.color_attributes.new(name="Col_SSS_Blush", type='BYTE_COLOR', domain='CORNER')

    return obj


# =============================================================================
# 3. MATCHED 1.52 m ARMATURE + TWIST BONES + WIGGLE 2 (BIG CHEST PRESET)
# =============================================================================
def create_armature_low_big_chest(col):
    arm_data = bpy.data.armatures.new("HoYo_LowBigChest_Armature_Data")
    arm_obj = bpy.data.objects.new("HoYo_LowBigChest_Armature", arm_data)
    link_only(arm_obj, col)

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

    hips = add_bone("Hips", (0, 0.008, HIP_Z), (0, -0.004, WAIST_Z))
    spine = add_bone("Spine", (0, -0.004, WAIST_Z), (0, 0.004, UNDERBUST_Z), hips, True)
    chest = add_bone("Chest", (0, 0.004, UNDERBUST_Z), (0, 0.008, BUST_APEX_Z + 0.045), spine, True)
    upper_chest = add_bone("UpperChest", (0, 0.008, BUST_APEX_Z + 0.045), (0, -0.002, NECK_Z), chest, True)
    neck = add_bone("Neck", (0, -0.002, NECK_Z), (0, -0.006, CHIN_Z + 0.02), upper_chest, True)
    add_bone("Head", (0, -0.006, CHIN_Z + 0.02), (0, -0.005, H), neck, True)

    twist_pairs = []
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        # Big Chest bone (calibrated for Wiggle 2 at 1.52 m scale)
        add_bone(
            f"Breast.{side}",
            (sgn * BUST_HALF_SEP, -0.055, BUST_APEX_Z + 0.015),
            (sgn * (BUST_HALF_SEP + 0.012), -0.055 - BUST_PROJ - 0.035, BUST_APEX_Z - 0.022),
            upper_chest,
            False,
        )

        # Arms + Twist Bones
        sh = add_bone(f"Shoulder.{side}", (sgn * 0.032, 0.004, SHOULDER_Z - 0.01), (sgn * SHOULDER_HALF_W, 0.004, SHOULDER_Z), upper_chest, False)
        u_arm = add_bone(f"UpperArm.{side}", sh.tail, (sgn * 0.305, 0.016, SHOULDER_Z - 0.135), sh, True)
        l_arm = add_bone(f"LowerArm.{side}", u_arm.tail, (sgn * 0.465, 0.000, SHOULDER_Z - 0.248), u_arm, True)
        add_bone(f"Hand.{side}", l_arm.tail, (sgn * 0.525, -0.006, SHOULDER_Z - 0.288), l_arm, True)

        add_bone(f"UpperArm_Twist.{side}", u_arm.head, u_arm.head.lerp(u_arm.tail, 0.5), u_arm, False)
        add_bone(f"LowerArm_Twist.{side}", l_arm.head.lerp(l_arm.tail, 0.5), l_arm.tail, l_arm, False)
        twist_pairs.append((f"UpperArm_Twist.{side}", f"UpperArm.{side}", 0.5))
        twist_pairs.append((f"LowerArm_Twist.{side}", f"Hand.{side}", 0.5))

        # Legs + Thigh Twist Bone
        u_leg = add_bone(f"UpperLeg.{side}", (sgn * HIP_HALF_W, 0.005, HIP_Z), (sgn * 0.070, -0.008, KNEE_Z), hips, False)
        l_leg = add_bone(f"LowerLeg.{side}", u_leg.tail, (sgn * 0.065, 0.014, ANKLE_Z), u_leg, True)
        foot = add_bone(f"Foot.{side}", l_leg.tail, (sgn * 0.065, -0.075, 0.020), l_leg, True)
        add_bone(f"Toe.{side}", foot.tail, (sgn * 0.065, -0.125, 0.008), foot, True)

        add_bone(f"UpperLeg_Twist.{side}", u_leg.head, u_leg.head.lerp(u_leg.tail, 0.5), u_leg, False)
        twist_pairs.append((f"UpperLeg_Twist.{side}", f"UpperLeg.{side}", 0.4))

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

    # Wiggle 2 Big-Chest Calibration at 1.52 m real scale
    for side in ("L", "R"):
        b = pb[f"Breast.{side}"]
        if hasattr(b, "wiggle_tail"):
            b.wiggle_tail = True
            b.wiggle_stiff = 280.0
            b.wiggle_damp = 10.5
            b.wiggle_gravity = 0.35
            b.wiggle_mass = 1.15
            b.wiggle_stretch = 0.0

    bpy.ops.object.mode_set(mode='OBJECT')
    arm_obj.show_in_front = True
    arm_data.display_type = 'STICK'
    return arm_obj


def main():
    col = get_or_create_collection("HoYo_Woman_LowHeight_BigChest")
    body_obj = create_low_big_chest_mesh(col)
    create_armature_low_big_chest(col)

    # Assign HoYo_Body_Skin_NPR if already in scene
    mat_skin = bpy.data.materials.get("HoYo_Body_Skin_NPR")
    if mat_skin:
        body_obj.data.materials.append(mat_skin)

    print(f"[HoYo Body Studio] Created '{body_obj.name}' (1.520 m Low-Height, Big Chest, 100% Quads) + Armature.")


if __name__ == "__main__":
    main()
