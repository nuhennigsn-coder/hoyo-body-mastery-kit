"""
HoYo Body Studio — Script 02: Corrective Shape Keys (PSD/RBF Drivers) for Blender 4.0.2
=======================================================================================
Creates the 8 bilateral AAA Corrective Shape Keys on the active body mesh and wires
local-rotation Drivers to HoYo_BodyStudio_Armature:
  - COR_Shoulder_Up_150_L / R  (UpperArm Z/X elevation > 90 deg)
  - COR_Hip_Flex_120_L / R     (UpperLeg X flexion > 60 deg)
  - COR_Knee_Bend_135_L / R    (LowerLeg X bend > 60 deg)
  - COR_Elbow_Bend_135_L / R   (LowerArm Z/X bend > 60 deg)

Usage:
  Select your normalized body mesh -> Scripting -> Run Script.
  Then pose each joint to its target angle and sculpt the corresponding COR_* key.
"""

import bpy
import math


CORRECTIVE_SPECS = [
    # (shape_key_base, bone_base, rot_axis, trigger_deg, sign)
    ("COR_Shoulder_Up_150", "UpperArm", "ROT_Z", 120.0, 1.0),
    ("COR_Hip_Flex_120", "UpperLeg", "ROT_X", 110.0, -1.0),
    ("COR_Knee_Bend_135", "LowerLeg", "ROT_X", 125.0, 1.0),
    ("COR_Elbow_Bend_135", "LowerArm", "ROT_Z", 125.0, 1.0),
]


def add_driven_corrective(mesh_obj, arm_obj, key_name, bone_name, rot_axis, trigger_deg, sign):
    if mesh_obj.data.shape_keys is None:
        mesh_obj.shape_key_add(name="Basis", from_mix=False)

    sk = mesh_obj.data.shape_keys.key_blocks.get(key_name)
    if sk is None:
        sk = mesh_obj.shape_key_add(name=key_name, from_mix=False)
    sk.value = 0.0

    # Remove existing driver if re-running
    mesh_obj.data.shape_keys.driver_remove(f'key_blocks["{key_name}"].value')
    fcurve = sk.driver_add("value")
    drv = fcurve.driver
    drv.type = 'SCRIPTED'

    var = drv.variables.new()
    var.name = "ang"
    var.type = 'TRANSFORMS'
    t = var.targets[0]
    t.id = arm_obj
    t.bone_target = bone_name
    t.transform_type = rot_axis
    t.transform_space = 'LOCAL_SPACE'

    trig_rad = math.radians(trigger_deg)
    # Smooth linear ramp 0..1 as joint approaches trigger angle
    drv.expression = f"min(1.0, max(0.0, ({sign} * ang) / {trig_rad:.4f}))"


def main():
    mesh_obj = bpy.context.active_object
    if mesh_obj is None or mesh_obj.type != 'MESH':
        raise RuntimeError("Select your body mesh before running Script 02.")

    arm_obj = bpy.data.objects.get("HoYo_BodyStudio_Armature")
    if arm_obj is None or arm_obj.type != 'ARMATURE':
        raise RuntimeError("HoYo_BodyStudio_Armature not found. Run Script 01 first.")

    count = 0
    for base_key, base_bone, axis, deg, sign in CORRECTIVE_SPECS:
        for side in ("L", "R"):
            bone_name = f"{base_bone}.{side}"
            if bone_name not in arm_obj.pose.bones:
                continue
            side_sign = sign if side == "L" else -sign if axis == "ROT_Z" else sign
            add_driven_corrective(mesh_obj, arm_obj, f"{base_key}_{side}", bone_name, axis, deg, side_sign)
            count += 1

    print(f"[HoYo Body Studio] Wired {count} PSD/RBF Corrective Shape Key drivers on '{mesh_obj.name}'.")


if __name__ == "__main__":
    main()
