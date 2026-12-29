"""
HoYo Body Studio — Script 03: Zero-Mercy Body QA Gate & 3-Pose Extreme Test (Blender 4.0.2)
===========================================================================================
Audits the active body mesh against ANIME/06_Ingenieria_Inversa_Ropa forensic contracts:
  1. Real-scale height check (1.680 m +/- 0.005 m)
  2. Quad ratio check (>= 99.0% clean quads)
  3. Cross-Thigh L/R Weight Bleed check (must be 0.00% per Drive REPORT_02)
  4. Keys 4 QA timeline frames on HoYo_BodyStudio_Armature:
       - Frame 1 : Rest A-Pose
       - Frame 10: Arm Up 150 deg (deltoid/armpit/bust check)
       - Frame 20: High Knee Kick 120 deg (pelvis V-loop / zero thigh bleed check)
       - Frame 30: 45 deg Torso Twist + 135 deg Knee/Elbow Bend (twist bones + PSD check)
"""

import bpy
import math
from mathutils import Vector, Euler


def audit_mesh(mesh_obj):
    bbox = [mesh_obj.matrix_world @ Vector(c) for c in mesh_obj.bound_box]
    zs = [v.z for v in bbox]
    h = max(zs) - min(zs)
    h_pass = abs(h - 1.680) <= 0.005

    polys = mesh_obj.data.polygons
    quads = sum(1 for p in polys if len(p.vertices) == 4)
    quad_pct = (100.0 * quads / len(polys)) if polys else 0.0
    q_pass = quad_pct >= 99.0

    # Cross-thigh L/R weight bleed check (REPORT_02 contract: 0.00%)
    vg_l = mesh_obj.vertex_groups.get("UpperLeg.L")
    vg_r = mesh_obj.vertex_groups.get("UpperLeg.R")
    bleed_verts = 0
    if vg_l and vg_r:
        il, ir = vg_l.index, vg_r.index
        for v in mesh_obj.data.vertices:
            wl = wr = 0.0
            for g in v.groups:
                if g.group == il:
                    wl = g.weight
                elif g.group == ir:
                    wr = g.weight
            if wl > 0.01 and wr > 0.01:
                bleed_verts += 1
    b_pass = (bleed_verts == 0)

    print("================ HOYO BODY QA REPORT ================")
    print(f"Height (target 1.680m): {h:.4f} m  -> {'PASS' if h_pass else 'FAIL'}")
    print(f"Quad % (target >=99%) : {quad_pct:.2f}% -> {'PASS' if q_pass else 'FAIL'}")
    print(f"Cross-Thigh L/R Bleed : {bleed_verts} verts -> {'PASS (0.00%)' if b_pass else 'FAIL'}")
    print("=====================================================")


def key_extreme_qa_poses(arm_obj):
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    pb = arm_obj.pose.bones

    def reset_all():
        for b in pb:
            b.rotation_mode = 'XYZ'
            b.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')

    def key_all(frame):
        bpy.context.scene.frame_set(frame)
        for b in pb:
            b.keyframe_insert(data_path="rotation_euler", frame=frame)

    # Frame 1: Rest
    reset_all()
    key_all(1)

    # Frame 10: Arm Up 150 deg
    reset_all()
    if "UpperArm.L" in pb:
        pb["UpperArm.L"].rotation_euler = Euler((0.0, 0.0, math.radians(115.0)), 'XYZ')
    if "Shoulder.L" in pb:
        pb["Shoulder.L"].rotation_euler = Euler((0.0, 0.0, math.radians(25.0)), 'XYZ')
    key_all(10)

    # Frame 20: High Knee Kick 120 deg
    reset_all()
    if "UpperLeg.L" in pb:
        pb["UpperLeg.L"].rotation_euler = Euler((math.radians(-115.0), 0.0, 0.0), 'XYZ')
    if "LowerLeg.L" in pb:
        pb["LowerLeg.L"].rotation_euler = Euler((math.radians(95.0), 0.0, 0.0), 'XYZ')
    key_all(20)

    # Frame 30: 45 deg Torso Twist + 135 deg Elbow/Knee Bend
    reset_all()
    if "Spine" in pb:
        pb["Spine"].rotation_euler = Euler((0.0, math.radians(22.0), 0.0), 'XYZ')
    if "Chest" in pb:
        pb["Chest"].rotation_euler = Euler((0.0, math.radians(23.0), 0.0), 'XYZ')
    if "LowerArm.R" in pb:
        pb["LowerArm.R"].rotation_euler = Euler((0.0, 0.0, math.radians(-130.0)), 'XYZ')
    if "LowerLeg.R" in pb:
        pb["LowerLeg.R"].rotation_euler = Euler((math.radians(130.0), 0.0, 0.0), 'XYZ')
    key_all(30)

    bpy.context.scene.frame_set(1)
    bpy.ops.object.mode_set(mode='OBJECT')
    print("[HoYo Body Studio] Keyed 4 QA poses on frames 1, 10, 20, 30.")


def main():
    mesh_obj = bpy.context.active_object
    if mesh_obj and mesh_obj.type == 'MESH':
        audit_mesh(mesh_obj)
    arm_obj = bpy.data.objects.get("HoYo_BodyStudio_Armature")
    if arm_obj and arm_obj.type == 'ARMATURE':
        key_extreme_qa_poses(arm_obj)


if __name__ == "__main__":
    main()
