# Estado
Base previamente confirmada: 141 PASS (7720e8b). Se preserva serial_arm anterior y se incorpora cadena genérica con puertos compactos simétricos, segmentos intercambiables de longitud configurable y pruebas de una, dos y tres articulaciones. Seis pruebas nuevas escritas; resultado exacto pendiente. Garra/base, exportación, validación física pendientes. No apto para carga.

## Modular magnetic armor (independent scope)
R07 frozen for physical print feedback. R08: 28 local meshes audited, 8/8 local CAD tests, four positioned STEP tools/disks reimported. See [R08](modular_armor/R08.md). Assembly, magnet retention/force, physical validation and remote CI remain NOT_RUN. No production release.

R09: six additional measured channel frames; eight upper-body disk positions, 10/10 local tests, inspection-only STEP/3MF. Rear candidate positions retracted 2 mm; alignment unresolved. Lower seats unresolved. See [R09](modular_armor/R09.md). R07 print files unchanged.

R10/R10B: provisional assembly registration and magnetic alignment; 15/15 local tests. Rigid magnet-only poses rejected due to sampled interference; surface-driven pose and local cavity adaptation next. See [R10B](modular_armor/R10B.md). No print release; R07 unchanged.

R10C: native cavity and coaxial seat tools; 18/18 local tests, ten STEP solids. Direct cutting rejected by sampled clearance, exterior reserve, unsupported floor and candidate gap screens. See [R10C](modular_armor/R10C.md). R07 and manufacturing plates unchanged.

R10D: independent carrier and magnetic gap test fixture; 22/22 local tests, four positioned carrier candidates rejected in current pose. Fixture 3MF and STEP generated; physical force and slicer NOT_RUN. See [R10D](modular_armor/R10D.md). Manufacturing plates unchanged.

R10E: 3312 symmetric seat/shift candidates screened; rear candidate gap 2.47 mm but tested insertion paths fail wall target. 26/26 local tests. No production fit; move to R11 internal-access parametric body reconstruction. See [R10E](modular_armor/R10E.md). Manufacturing plates unchanged.

R11: native section-loft upper-body prototype with open base and two inward-facing rear seats; 29/29 local tests. Sampled axial skin 1.85–1.87 mm and eight insertion positions per side pass; exterior contour differs locally up to 5.61 mm, not approved. No manufacturing release; R07 unchanged. See [R11](modular_armor/R11.md).

Visual review: R11 exterior rejected. R10E/R07 reference exterior frozen; hybrid internal CAD adaptation prioritized. Native reconstruction is separate and requires interface-specific geometry and visual acceptance. See [ADR](modular_armor/ADR-Exterior-preservation.md). No manufacturing changes.

R11B: user authorized original native design iteration. 15 independently exported CAD solids, 32/32 local tests; visual inspection only, no magnet seats or assembly validation. R07 fabrication and R10E reference preserved. See [R11B](modular_armor/R11B.md).

R11C: refined original body silhouette after R11B visual rejection. 12 native solids, 5 new local tests passed; visual acceptance pending. Existing fabrication unchanged. See [R11C](modular_armor/R11C.md).

R11D: measured 166 exterior contours and native ruled-loft upper body. 98/103 sampled contours within 0.5 mm, max 3.56 mm. Two local tests passed; head/interface defects and surface banding remain. Other nine body parts remain reference meshes. Visual inspection only. See [R11D](modular_armor/R11D.md). Existing fabrication unchanged.

R11F/R11G: user-generated QuadriFlow A refined via guarded projection; editable 89,944 quads and detail 359,776 quads, two synthetic tests passed. Residual deviations and mechanical features not accepted. See [R11G](modular_armor/R11G.md). No manufacturing changes.

R11H/R11L: visual hybrid upper plus nine topology-preserved editable parts, measured mating-plane assembly poses, 10 closed single-component meshes. Local OBJ and 3MF roundtrip pass; no full native CAD, GUI, magnet fit, physical or CI validation. See [R11L](modular_armor/R11L.md). Body only; manufacturing files unchanged.

R11M–R11O: corrected face pose, color inspection and two measured eye inserts; 12 editable meshes. Waist sampled overlap zero, five torso slots and both arms screened; arms below preferred wall. Full mechanical/physical fit remains unresolved. See [R11O](modular_armor/R11O.md). Existing manufacturing unchanged.

R11P/R12A: ear mounting visually accepted; R11P frozen as reference. Two non-destructive regional body controls, 4 corner checks and 194 unchanged sampled internal loops. Flank/belly controls rejected visually. Blender GUI, full parameterization, mechanical/physical fit and CI pending. See [R12A](modular_armor/R12A.md). No manufacturing changes.
