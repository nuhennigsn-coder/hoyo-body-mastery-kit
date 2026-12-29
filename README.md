# HoYo Body Mastery Kit (Blender 4.0.2) — 4K/8K AAA Tall Female

Production kit for normalizing 99.75%-quad anime base meshes to **1.680 m** real-scale HoYoverse / *Genshin Impact* Tall Female (Medium-Breasted) proportions, with Twist Bones, Wiggle 2 real-scale calibration, PSD/RBF Corrective Shape Keys, and Blender 4.0.2 NPR body shaders.

## Ground-Truth Sources
- **Google Drive (`ANIME/01_Modelos_Genshin_PMX/`):** Official PMX skeletons (Jean `qin`, Ningguang, Lisa).
- **Google Drive (`ANIME/06_Ingenieria_Inversa_Ropa/`):** `REPORT_01_TOPOLOGY_AND_CULLING.md`, `REPORT_02_RIGGING_WEIGHTS_PHYSICS.md`, `REPORT_03_UV_TEXTURES_SHADERS.md`.

## Scripts (`scripts/`)
1. `01_normalize_and_studio_setup_402.py` — Normalizes the selected base mesh to `1.680 m` (`Z_min = 0.000 m`), audits quad %, creates the 10-ring Tall Female Proportion Cage, `Body_Proportion_Lattice` (3×3×9), `HoYo_BodyStudio_Armature` (with Twist Bones + Wiggle 2 at 1.68 m scale), and 3 Blender 4.0.2 shaders (`HoYo_Body_Skin_NPR`, `HoYo_Stocking_Fresnel`, `HoYo_Outline_InvertedHull`).
2. `02_psd_rbf_correctives_402.py` — Creates 8 bilateral Corrective Shape Keys (`COR_Shoulder_Up_150_L/R`, `COR_Hip_Flex_120_L/R`, `COR_Knee_Bend_135_L/R`, `COR_Elbow_Bend_135_L/R`) with local-rotation Drivers.
3. `03_qa_weight_bleed_and_poses_402.py` — Zero-Mercy Body QA auditor (height `1.680 m ± 5 mm`, quads `>= 99%`, `0.00%` cross-thigh L/R weight bleed) + keys 4 QA poses on frames `1 / 10 / 20 / 30`.

## Quickstart (Blender 4.0.2)
1. Select your base mesh → run `01_normalize_and_studio_setup_402.py` → refine silhouette & S-curve with `Body_Proportion_Lattice`.
2. Bind weights via `robust_weight_transfer` or `Empty Groups` + `mio3_copy_weight`.
3. Run `02_psd_rbf_correctives_402.py` and `03_qa_weight_bleed_and_poses_402.py`, scrub frames `1 / 10 / 20 / 30`, and sculpt correctives as needed.
4. Smooth sternum/clavicle/bust normals with `bnpr/Abnormal` and paint `Col_SSS_Blush` on clavicles, elbows, and knees.
