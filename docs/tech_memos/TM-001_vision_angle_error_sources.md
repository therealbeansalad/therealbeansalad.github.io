# TM-001 — Vision Pipeline Angle Measurement Error Sources

**Document number:** TM-001
**Date:** March 2026
**Author:** Aerospace Engineer / Embedded Software Engineer
**Status:** Draft
**Relates to:** `vision/tuft_detector.py`, `vision/calibration.py`, `vision/fiducial.py`

---

## 1. Purpose

This memo characterises the systematic error sources present in the arctan2-based tuft angle measurement method used in the vision pipeline. It identifies which errors are correctable through the existing calibration and fiducial workflow, which require additional correction steps, and which are negligible for the intended use case.

This is intended as a reference for the aerospace and embedded software engineers when assessing measurement accuracy, designing calibration procedures, and extending the system to curved-surface (fuselage) applications.

---

## 2. Background

The vision pipeline computes tuft orientation angle using Principal Component Analysis (PCA) on the pixel coordinates of each detected tuft contour. The primary axis of the contour is extracted and its angle computed as:

```
θ_image = arctan2(dy, dx)   [degrees, normalised to ±90°]
```

This `θ_image` is then passed through a polynomial calibration to produce a physical angle of attack (AoA) value. The measurement is inherently a 2D projection of a 3D physical quantity, and several geometric factors introduce systematic error between `θ_image` and the true flow angle.

---

## 3. Error Sources

### 3.1 Camera Mounting Angle

There are three independent rotational degrees of freedom for the camera mount. Their effects are distinct and require different corrections.

#### 3.1.1 Roll (rotation about the optical axis)

**Mechanism:** A camera physically rotated by angle φ about its optical axis (i.e., twisted on its mount) adds a constant offset of φ to every tuft angle measurement, regardless of AoA or tuft position in the frame.

```
θ_measured = θ_true + φ_roll
```

**Magnitude:** Equal to the mounting roll error. A 5° roll produces exactly 5° of AoA bias on every reading.

**Correctable?** Yes — fully. This is precisely the error the ArUco fiducial system corrects. The fiducial measures the apparent rotation of a reference marker in the image and subtracts it as a constant correction. Residual error after fiducial correction is bounded by ArUco detection accuracy, typically < 0.1°.

---

#### 3.1.2 Pitch or Yaw (camera tilted toward or away from the surface)

**Mechanism:** When the camera is pitched (or yawed), the image plane is no longer parallel to the surface. The perspective projection of a tuft at true angle α produces an apparent image angle α' given by:

```
α' = arctan( tan(α) / cos(β) )
```

where β is the camera pitch angle from perpendicular to the surface. This is a non-linear, angle-dependent error.

**Magnitude:**

| Camera pitch β | Tuft true angle α = 5° | α = 15° | α = 30° |
|---|---|---|---|
| 5° | 0.04° error | 0.1° | 0.5° |
| 15° | 0.3° | 1.0° | 4.0° |
| 30° | 1.4° | 4.0° | 12.0° |

**Correctable?** Partially. The polynomial calibration (image_angle → AoA) absorbs the linear component of this error, provided the camera pitch does not change between calibration and operation. The non-linear residual at large tuft deflection angles is not captured by a degree-1 polynomial. Full correction requires either:

- A **homography transform** computed from four known reference points visible in the image (corrects perspective skew across the whole frame), or
- Keeping camera pitch < ~10° from perpendicular, where the non-linear error is < 0.3° across typical AoA ranges (−10° to +20°).

**Recommendation (near-term):** Design the production camera mount to constrain pitch/yaw to < 10° from perpendicular to the aircraft surface at the tuft location.

---

### 3.2 Surface Curvature

**Mechanism:** On a flat surface, a tuft aligned with the freestream lies in a plane parallel to the image plane, and its projection onto the image plane is geometrically clean. On a curved surface (fuselage, wing leading edge, nacelle), the tuft lies tangent to the local surface normal — which is not perpendicular to the camera viewing direction. The tuft's 3D orientation therefore has a component pointing toward or away from the camera.

The camera only captures the projection of this 3D direction onto its image plane. Even at zero AoA, a tuft on a surface that is curved away from the camera will appear rotated in the image.

The apparent angle for a tuft at circumferential position φ around a cylindrical body (where φ = 0 is the camera-facing point) with true flow angle α is:

```
α'_apparent = arctan( tan(α) / cos(φ) )
```

Note this has the same mathematical form as the camera pitch error (Section 3.1.2). The errors have the same magnitude at equivalent angles.

**Magnitude:**

| Circumferential position φ | Flow at α = 5° | α = 15° | α = 30° |
|---|---|---|---|
| 10° from camera-facing | 0.1° error | 0.3° | 1.0° |
| 20° | 0.3° | 1.0° | 3.5° |
| 30° | 0.7° | 2.0° | 7.0° |

**Correctable?** Partially, and only if calibrated per-tuft location.

- A single polynomial calibration fitted to the aggregate of all tufts will be wrong for any tuft that is not at the same circumferential position as the calibration reference point.
- Correct approach for curved surfaces: **per-tuft calibration**, where each tuft's image_angle → AoA mapping is stored independently, accounting for its position on the surface.
- For high accuracy on complex geometry: apply a **3D surface model correction** — given the known surface geometry (from CAD), compute the expected projection factor for each tuft position and apply a per-tuft geometric correction before the polynomial step.

**Note:** This is a future concern for fuselage applications. For the initial flat-surface (wing upper surface) use case, φ ≈ 0 and the error is negligible.

---

### 3.3 Distance to the Yarn Surface

**Does distance directly affect angle measurement?**

No — not directly. The angle `arctan2(dy, dx)` is computed on pixel *directions*, not positions. A tuft 200 mm from the camera appears smaller than one at 400 mm but at the same axis angle in the image. Pure distance uncertainty does not bias the angle reading.

**However, distance indirectly introduces two real error mechanisms:**

#### 3.3.1 Off-Axis Perspective Error

A tuft at the edge of the image frame is not viewed straight-on — the camera-to-tuft ray has an off-axis component. The projected angle of the tuft in the image differs from the angle that would be seen from directly above it.

For the Pi Camera Module 3 with 66° HFoV (33° half-angle at the frame edge):

| Tuft position in frame | Off-axis angle | Angle error (tuft at 15°) |
|---|---|---|
| Frame centre | 0° | ~0° |
| 25% from centre | ~17° | ~0.7° |
| Frame edge | ~33° | ~2.5° |

Camera distance determines where tufts appear in the frame. If the camera is moved closer to the surface, tufts shift outward in the frame, and the off-axis perspective error increases — even though the distance itself is not the direct cause.

**Mitigation:** Place tufts in the central 60% of the frame (within ~20° of the optical axis). The lens undistortion step (if implemented) also corrects this.

#### 3.3.2 Depth Variation on Curved Surfaces

If tufts are at different depths from the camera — as occurs on a curved surface viewed from a fixed position — each tuft is effectively viewed from a slightly different angle. This compounds the curvature error in Section 3.2 and makes a single-frame homography less effective.

---

## 4. Summary Table

| Error source | Mechanism | Correctable by fiducial? | Correctable by polynomial cal? | Needs extra work? |
|---|---|---|---|---|
| Camera roll | Constant angular offset on all readings | ✅ Yes, fully | ✅ Yes | — |
| Camera pitch/yaw | Angle-dependent non-linear projection | ❌ No | ⚠️ Linear term only | Homography / mount constraint |
| Surface curvature | Per-tuft projection factor varies with position | ❌ No | ⚠️ Only if per-tuft cal | Per-tuft cal or surface model |
| Distance (angle) | None — direction is distance-invariant | — | — | Not needed |
| Off-axis perspective | Position-in-frame dependent angle shift | ❌ No | ⚠️ Partially, if fixed setup | Lens undistortion + frame centering |
| Depth variation | Compound of curvature + off-axis effects | ❌ No | ⚠️ Partially | Surface model |

---

## 5. Accuracy Budget (Flat Surface, Fixed Mount, < 10° Camera Pitch)

For the initial flat-surface wing application with the camera mounted perpendicular to the surface and tufts in the central frame region:

| Error source | Expected contribution | Notes |
|---|---|---|
| Camera roll (post-fiducial) | < 0.1° | Bounded by ArUco detection accuracy |
| Camera pitch (< 10°, α < 20°) | < 0.3° | Acceptable without extra correction |
| Surface curvature | < 0.1° | Flat surface assumed |
| Off-axis perspective (central 60% of frame) | < 0.7° | Lens undistortion would reduce to < 0.1° |
| PCA fitting noise (contour pixel noise) | ~ 0.2° | Statistical, reduces with tuft length |
| Calibration polynomial residual | ~ 0.5–1.0° | Depends on number of calibration points |
| **Total RMS estimate** | **~ 1.0–1.5°** | Consistent with wind tunnel validation target |

---

## 6. Recommendations for Future Work

| Priority | Action | Benefit |
|---|---|---|
| Short-term | Lens undistortion pass (OpenCV `undistort()` with calibrated intrinsics) | Removes off-axis perspective error; < 0.2° residual across full frame |
| Medium-term | Constrain camera mount pitch/yaw to < 10° in production bracket design | Keeps non-linear pitch error < 0.3° without software correction |
| Long-term (fuselage) | Per-tuft calibration indexed by tuft ID and surface position | Corrects curvature-induced projection error per measurement point |
| Long-term (fuselage) | 3D surface model integration with projection correction | Full geometric correction; enables arbitrary surface geometries |
| Long-term | Homography-based frame rectification using 4-point reference | Corrects combined pitch + off-axis errors in one transform |

---

## 7. References

- `vision/tuft_detector.py` — PCA angle extraction implementation
- `vision/calibration.py` — Polynomial calibration model
- `vision/fiducial.py` — ArUco roll-correction implementation
- `hardware/system_block_diagram.md` — Camera mounting geometry
- OpenCV documentation: `cv2.PCACompute`, `cv2.undistort`, `cv2.findHomography`
