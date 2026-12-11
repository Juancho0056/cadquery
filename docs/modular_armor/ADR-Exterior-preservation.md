# ADR — Preserve reference exterior before native reconstruction

## Context
Visual review of R10E and R11 in the user's slicer confirms that the R11 loft is aesthetically unacceptable: rounded head, degraded arm contours and distorted/missing muzzle interface. The R10E inspection contains the original R07 upper-body reference mesh (141496 vertices, 283152 triangles). R11 contains a different native-loft tessellation (17038 vertices, 34072 triangles). R11 documentation reports 41 section contour comparisons, maximum deviation 5.608 mm. Mesh resolution alone does not measure accuracy.

## Decision
- Freeze R10E/R07 exterior as the visual and dimensional reference. R10E remains inspection-only, not a validated assembly or print release.
- Reject the R11 loft as a replacement exterior. Retain the native interior-access and magnet-carrier experiments as engineering prototypes only.
- Prefer hybrid architecture: preserve the exterior mesh and mating interfaces; generate interior tools, carriers and closures parametrically in CadQuery. Do not apply destructive cuts until local support, exterior preservation, thickness, insertion and fit are checked.
- Full native reconstruction is a separate feature-by-feature effort. Head, arms, muzzle interface and body transitions require local surface reconstruction, not global loft smoothing.
- Proposed screening for unchanged exterior: compare against the reference in common assembly coordinates, including bidirectional surface deviation and sections at critical interfaces; require exact preservation of untouched mesh regions for hybrid edits. Native replacements need visual acceptance and interface-specific tolerances before replacing reference.
- Preserve all queued fabrication files. Do not commit third-party geometry or derived reference meshes without license verification. Use generic module names.

## Consequences
R11 remains useful for testing interior access but is not an accepted exterior. No new geometry, manufacturing release, physical validation or CI is claimed by this decision.
