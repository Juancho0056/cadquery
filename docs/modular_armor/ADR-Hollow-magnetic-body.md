# ADR — Hollow magnetic body (R12C.9)
Accepted design direction 2026-12-12; no fabrication release. Preserve reference exterior and existing body split. Do not overwrite reference geometry or commit third-party meshes.

## Frozen reference archives (local, not in Git)
- Capibara_R12C6_Master.zip — visual reference, SHA-256 `103c5a106e0cb31b38f2de4f1adc9088bc44b142cc49366a492b9dcdff372871`.
- Capibara_R12C8_Experimental.zip — repair candidate, SHA-256 `77dda85b2b7ccda6351c342fcdd03964d6e70f028b05daa867d67534bbbb319a`; 44 residual crossings and 15 candidate contacts remain.
- R12C.7 audit and magnet coupons included in local frozen-reference backup with verified manifest. The repository tracks the decision and hashes only; retain the local archive separately.

## Experimental evidence
User qualitative tests with 6 x 2.7 mm disks: total face gap 2.0 mm very strong; 2.4 strong; 3.2 acceptable; 4.4 weak; 5.6 very weak, for direct pull, shear and peel. Not measured newtons. Rear physical armor reported weak. Preliminary target body cover 1.2 mm + armor cover 0.8 mm, nominal 2.0 mm face gap, maximum target 2.4 mm including clearances; validate actual paired orientation and gap. Use interior-access circular seats and captive retention, not longer blind channels. Rear three-point distribution is a candidate, not a final layout.

## R12C.9 experimental cavity tool
Independent upper-torso subtraction tool from actual reference mesh rasterized at 0.4 mm. Two nominal 14 x 26 mm elliptical access windows flank central waist connector. Existing meshes, old channels and lower body unchanged. Connected watertight positive-volume tool; estimated removal 41.736 cm³ / 21.17% of raster upper body volume; zero tool voxels outside original solid at Z >= 23.8 mm; raster reserve 2.8 mm above Z=34. These are discrete screening results, not continuous clearance certification or slicer savings. Boolean not executed; Blender inspection script creates disabled non-destructive modifier. Do not print. Actual cavity wall, insertion access, residual intersections, roof printability, arm reinforcement, magnet seats and armor alignment remain unresolved.

## Gates
Finish local intersection repair; verify Boolean and exact fit; improve hollow shell with structural webs; design new circular seats after paired geometry registration; retention safety; physical force/fit and slicer comparison; parameterization and release. Preserve R12C.6 visual reference and R12C.8 experimental reference throughout.
