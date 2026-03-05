# Development & Test Rig Setup

**Purpose:** Bench-based development and validation of the vision pipeline, tuft detection, and calibration workflow — without the production enclosure, carrier PCB, or aviation power/data interfaces.

The goal is the minimum hardware needed to run real tuft imagery through the full software stack.

---

## Philosophy

| Production Unit | Dev Rig |
|---|---|
| CM4 on custom carrier PCB | Raspberry Pi 4B (full board — all ports accessible) |
| Aviation circular connectors | USB-C from bench supply; SSH over Ethernet/WiFi |
| IP65 enclosure | Open board on bench |
| CAN bus / RS-232 output | Terminal / log file output |
| M12 fixed-focus lens | Pi Camera v3 (stock lens) |
| Power converter (9–28 V) | Bench supply set to 5 V / 3 A |
| Fiducial: N/A | ArUco reference marker (printed card) |
| Real airflow (flight / tunnel) | 120 mm PC fan powered from bench supply |

The camera, platform, OS, and vision code are **identical** to production. Only the packaging and interfaces are stripped back.

---

## Bill of Materials — Dev Rig

All prices USD, single-unit retail (Amazon / Pimoroni / Digi-Key).

| # | Component | Description | Qty | Unit Cost | Extended |
|---|---|---|---|---|---|
| 1 | Raspberry Pi 4B (4 GB) | Full-board SBC; USB, HDMI, Ethernet, CSI-2 | 1 | $55.00 | $55.00 |
| 2 | Pi Camera Module 3 | 12 MP IMX708, 66° HFoV, autofocus — same as production | 1 | $35.00 | $35.00 |
| 3 | Camera ribbon cable, 300 mm | Longer FFC for bench flexibility | 1 | $4.00 | $4.00 |
| 4 | MicroSD card, 32 GB (A2) | OS + code storage | 1 | $9.00 | $9.00 |
| 5 | USB-C cable, 1 m | Power from bench supply to Pi | 1 | $5.00 | $5.00 |
| 6 | USB-C to screw-terminal adapter | Connects bench supply binding posts to USB-C | 1 | $6.00 | $6.00 |
| 7 | Small articulating arm / magic arm | Camera positioning on bench | 1 | $18.00 | $18.00 |
| 8 | ¼"-20 camera mount adapter | Attaches Pi camera to articulating arm | 1 | $5.00 | $5.00 |
| 9 | Red acrylic yarn tufts, 10 cm | Same spec as production (cut from ball) | 20 | $0.10 | $2.00 |
| 10 | 3M VHB 4905 tape strips | Tuft base adhesion to test surface | 20 | $0.15 | $3.00 |
| 11 | Fiducial board — ArUco marker | A4 card print, mounted on foam board (see below) | 1 | $2.00 | $2.00 |
| 12 | Foam board A4, 5 mm | Rigid backing for fiducial card | 1 | $1.50 | $1.50 |
| 13 | Small binder clips × 4 | Secure fiducial to test surface / wind tunnel wall | 4 | $0.25 | $1.00 |
| 14 | 120 mm PC fan (12 V, PWM) | Airflow source for tuft deflection — powered from bench supply | 1 | $12.00 | $12.00 |
| 15 | 120 mm fan guard / grille | Safety and flow conditioning | 1 | $3.00 | $3.00 |
| 16 | Fan mount / stand (3D print or cardboard jig) | Holds fan at fixed distance and angle to test surface | 1 | $2.00 | $2.00 |
| | **Bench supply** | **Assumed in lab — 0–30 V / 5 A (also powers fan at 5–12 V)** | — | — | — |
| | **Ethernet cable / WiFi** | **Lab network — assumed available** | — | — | — |
| | **Total** | | | | **$163.50** |

---

## What You Don't Need (vs. Production BOM)

| Production item | Why omitted |
|---|---|
| Custom carrier PCB | Pi 4B has all interfaces onboard |
| Murata DC-DC converter | Bench supply provides 5 V directly |
| Aviation circular connectors | USB-C + bench probes are fine |
| MCP2515 / TJA1050 CAN hardware | No CAN bus in lab; use terminal output |
| MAX3232 RS-232 | Use SSH / log files instead |
| Aluminium IP65 enclosure | Not needed on bench |
| M12 wide-angle lens | Pi Cam v3 stock lens adequate for dev |
| Thermal pad + paste | Passive cooling sufficient for intermittent bench use |

---

## Physical Setup

```
    BENCH SUPPLY (0–30 V / 5 A)
          │
          ├── 5 V rail ── USB-C ──► Raspberry Pi 4B ◄── SSH (Ethernet)
          │                         │
          │                         │ CSI-2, 300 mm ribbon
          │                         ▼
          │                    Pi Camera Mod 3
          │                         │
          │                         │ FoV (66° H)
          │                         ▼
          │    ┌──────────────────────────────────────────────┐
          │    │           TEST SURFACE                       │
          │    │                                              │
          │    │   ║   ║   ║   ║   ║   ← tufts (red yarn)   │
          │    │                                              │
          │    │  [ArUco fiducial card]  ← reference marker  │
          │    └──────────────────────────────────────────────┘
          │                    ▲
          │             airflow│
          │         ┌──────────┴──────────┐
          │         │   120 mm PC fan     │  ← pointed at test surface
          │         │   on stand / jig    │
          │         └─────────────────────┘
          │                    ▲
          └── 5–12 V rail ─────┘  (vary voltage to control fan speed / airspeed)
```

**Fan positioning:**
- Mount fan **200–400 mm** from the test surface for consistent, attached flow
- Point fan perpendicular to test surface to simulate zero AoA baseline; tilt fan or surface to simulate AoA sweep
- Add a 120 mm grille on the outlet for safety and minor flow conditioning
- At 12 V a typical 120 mm fan produces ~1.5–2.5 m/s at 300 mm distance — enough to deflect 10 cm yarn tufts clearly
- Reduce to 6–8 V for lighter deflection; increase to 12 V for maximum deflection

**Bench supply tip:** Run the Pi from the 5 V USB-C output (if your supply has one) and the fan from a separate variable rail — that way you can sweep fan voltage freely without affecting the Pi.

Camera mounted on articulating arm above / at angle to test surface.
Adjust arm to frame both tufts and fiducial marker in same shot.

---

## Fiducial Reference Marker

### Purpose

When the camera is repositioned or the mount angle changes, the absolute angle of tufts in the image frame shifts — even if the real AoA hasn't changed. The fiducial corrects for this by providing a **known reference orientation** in every frame.

The pipeline detects the ArUco marker, measures its apparent rotation in the image, and uses that to normalise all tuft angles against a fixed reference (e.g., the chord line or freestream direction).

### Printing the Fiducial

1. Open `docs/fiducial/aruco_id0_4x4.pdf` (or generate with the script below)
2. Print at 100% scale on A4 — the marker should be at least **80 mm × 80 mm**
3. Mount on 5 mm foam board and laminate or cover with matte film to prevent glare
4. Mark the **top edge** of the card clearly — this edge should align with your reference direction (e.g., parallel to freestream or chord line)

### Generating the marker

```python
import cv2
import cv2.aruco as aruco
import numpy as np

aruco_dict = aruco.getPredefinedDictionary(aruco.DICT_4X4_50)
marker_img = np.zeros((300, 300), dtype=np.uint8)
aruco.generateImageMarker(aruco_dict, id=0, sidePixels=300, img=marker_img)
cv2.imwrite("docs/fiducial/aruco_id0_4x4.png", marker_img)
```

Print at ~100 mm physical size for comfortable detection at 300–600 mm camera distance.

### Placement

```
  TOP EDGE → aligns with freestream / chord reference direction
  ┌──────────────────────┐
  │ ┌──────────────────┐ │
  │ │   ArUco marker   │ │
  │ │     ID = 0       │ │
  │ │  (DICT_4X4_50)   │ │
  │ └──────────────────┘ │
  └──────────────────────┘
  ↑ white border required for detection

  Place this at the same depth plane as the tufts,
  within the camera's field of view.
  Avoid placing directly in the flow path (it will flutter the tufts nearby).
```

---

## Software Configuration for Dev Rig

Run the pipeline with rectification enabled:

```bash
python -m vision.pipeline \
    --camera 0 \
    --fiducial \
    --fiducial-id 0 \
    --display
```

To capture a calibration reference frame (sets the zero-angle from the current fiducial pose):

```bash
# Press 'r' in the display window to record reference angle
# Or set it programmatically:
python -m vision.pipeline --camera 0 --fiducial --set-reference
```

The pipeline will print per-frame output to the terminal:

```
[frame 0042]  raw=-11.3°  rectified=-8.7°  aoa=---  tufts=3  conf=0.91  fiducial=OK
```

---

## Recommended Bench Workflow

1. **Mount** the Pi and camera on the articulating arm above the test surface
2. **Attach tufts** to the test surface with VHB tape — align them perpendicular to the expected flow direction (they should point straight at the fan at zero AoA)
3. **Place the fiducial card** in-frame, top edge parallel to freestream (i.e., parallel to the fan axis)
4. **Position the fan** 200–400 mm from the test surface, pointed directly at the tufts
5. **Turn the fan on** at low voltage (6–8 V) — tufts should deflect and stabilise
6. **Start the pipeline** with `--fiducial --display`
7. **Press `r`** in the window to lock the reference angle (zero AoA baseline, fan blowing straight)
8. **Sweep AoA** by tilting the test surface (or rotating the fan mount) in measured increments; observe tuft deflection in the display
9. **Run calibration wizard** with a protractor or inclinometer as reference:
   ```bash
   python -m vision.calibration --interactive --output cal/dev_cal.json
   ```
10. **Reload with calibration**:
    ```bash
    python -m vision.pipeline --camera 0 --fiducial --calibration cal/dev_cal.json --display
    ```

### Fan speed vs. tuft behaviour

| Bench supply voltage | Approx. airspeed @ 300 mm | Tuft behaviour |
|---|---|---|
| 5 V | ~0.8 m/s | Slight deflection, may flutter |
| 8 V | ~1.5 m/s | Clear, stable deflection — good for calibration |
| 12 V | ~2.5 m/s | Strong deflection, tufts taut — best for detection confidence |

Aim for **8–12 V** during calibration for the most stable tuft angles. Use lower voltage if tufts are too short or lightweight to deflect smoothly.
