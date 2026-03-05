# System Block Diagram — Vision-Based AoA Sensor

```
                        ┌─────────────────────────────────────────────────────┐
                        │                  SENSOR UNIT                        │
                        │                                                     │
  ┌─────────────┐       │  ┌──────────────┐     ┌──────────────────────────┐ │
  │  Aircraft   │       │  │  Power Input │     │   Raspberry Pi CM4       │ │
  │  Bus Power  │──────▶│  │  9–28 V DC   │     │   Quad-core 1.5 GHz      │ │
  │  (12V/28V)  │       │  │              │     │   4 GB LPDDR4            │ │
  └─────────────┘       │  │  ┌─────────┐ │     │   32 GB eMMC             │ │
                        │  │  │DC-DC    │ │     │                          │ │
  ┌─────────────┐       │  │  │Murata   │ │     │  ┌────────────────────┐  │ │
  │  CAN Bus    │◀─────▶│  │  │9–36V→5V │ │     │  │ Vision Pipeline    │  │ │
  │  (Aircraft) │       │  │  │3A       │ │     │  │                    │  │ │
  └─────────────┘       │  │  └────┬────┘ │     │  │ 1. Capture frame   │  │ │
                        │  │       │ 5V   │     │  │ 2. HSV segment     │  │ │
  ┌─────────────┐       │  └───────┼──────┘     │  │ 3. Contour detect  │  │ │
  │  Serial     │◀─────▶│          │             │  │ 4. PCA line fit    │  │ │
  │  (RS-232)   │       │          ▼             │  │ 5. Angle compute   │  │ │
  └─────────────┘       │  ┌──────────────┐     │  │ 6. Calibrate → AoA │  │ │
                        │  │ Carrier PCB  │     │  └────────┬───────────┘  │ │
                        │  │              │◀───▶│           │              │ │
                        │  │ • MCP2515    │     │           ▼              │ │
                        │  │   CAN ctrl  │     │  ┌────────────────────┐  │ │
                        │  │ • TJA1050   │     │  │  Output Module     │  │ │
                        │  │   CAN PHY   │     │  │  • CAN frame       │  │ │
                        │  │ • MAX3232   │     │  │  • Serial NMEA-    │  │ │
                        │  │   RS-232    │     │  │    style sentence  │  │ │
                        │  │ • GPIO      │     │  │  • UDP (WiFi opt.) │  │ │
                        │  │ • CSI-2     │     │  └────────────────────┘  │ │
                        │  └──────┬───────┘     └──────────────────────────┘ │
                        │         │ CSI-2                                     │
                        │         ▼                                           │
                        │  ┌──────────────┐                                  │
                        │  │ Camera       │  ← M12 lens, 120° FoV            │
                        │  │ Pi Cam v3    │    Sony IMX708, 12 MP            │
                        │  │ IMX708       │    MIPI CSI-2 interface          │
                        │  └──────────────┘                                  │
                        │                                                     │
                        └─────────────────────────────────────────────────────┘
                                              │
                                              │ Camera field of view
                                              ▼
                        ┌─────────────────────────────────────────────────────┐
                        │                 AIRCRAFT SURFACE                    │
                        │                                                     │
                        │    ╔══╗    ╔══╗    ╔══╗    ╔══╗    ╔══╗           │
                        │    ║  ║    ║  ║    ║  ║    ║  ║    ║  ║           │
                        │    ╚══╝    ╚══╝    ╚══╝    ╚══╝    ╚══╝           │
                        │   tuft1   tuft2   tuft3   tuft4   tuft5            │
                        │   (red yarn tufts, 10 cm, VHB adhesive base)       │
                        │                                                     │
                        │   Airflow →                                         │
                        └─────────────────────────────────────────────────────┘
```

---

## Signal Flow

```
 Camera (IMX708)
      │
      │  MIPI CSI-2 (4-lane, up to 1080p60)
      ▼
 CM4 GPU / ISP ──── Raw Bayer → Debayer → BGR frame (1280×720 @ 30fps)
      │
      │  Shared memory
      ▼
 Python Vision Pipeline (OpenCV, NumPy)
      │
      ├── Preprocessing (GaussianBlur 5×5)
      │
      ├── HSV Segmentation → Binary mask
      │
      ├── Morphological cleanup (OPEN + CLOSE)
      │
      ├── Contour detection (findContours)
      │
      ├── Aspect ratio filter (elongated tufts only)
      │
      ├── PCA line fit → raw angle θ (degrees from horizontal)
      │
      ├── Calibration polynomial → AoA (degrees)
      │
      └── Output formatter
             │
             ├── CAN frame (0x620) — 2-byte AoA, 1-byte confidence, 1-byte n_tufts
             │    └── MCP2515 via SPI → TJA1050 → CAN bus
             │
             └── Serial sentence  "$PAOA,{aoa:.1f},{conf:.2f},{n}*{checksum}\r\n"
                  └── MAX3232 → RS-232
```

---

## CAN Frame Format

| Byte | Field | Type | Range | Units |
|---|---|---|---|---|
| 0–1 | AoA | int16, 0.1° LSB | −300 to +300 | 0.1° |
| 2 | Confidence | uint8, 0–100 | 0 to 100 | % |
| 3 | N tufts | uint8 | 0 to 10 | count |
| 4–5 | Raw image angle | int16, 0.1° LSB | −900 to +900 | 0.1° |
| 6 | Status flags | uint8 | bit field | — |
| 7 | Checksum (XOR 0–6) | uint8 | — | — |

**CAN ID:** 0x620 (configurable via DIP switch or software)
**Update rate:** 15 Hz nominal, 30 Hz max

**Status flags (byte 6):**
- Bit 0: Camera OK
- Bit 1: Calibration loaded
- Bit 2: Low confidence warning (< 50%)
- Bit 3: No tufts detected
- Bits 4–7: Reserved

---

## Mechanical Drawing (Top View)

```
         ┌──────────────────────────┐
         │    ● lens aperture (Ø18) │  ← camera faces aircraft surface
         │                          │
         │  [100mm × 68mm × 50mm]   │
         │  Aluminium, IP65         │
         │                          │
         │  ○  mounting hole (M4)   │
         │                          │
         │  ○  mounting hole (M4)   │
         │                          │
         │  ┤ J1 (5-pin circular)   │  ← power + CAN + serial
         │  ┤ J2 (2-pin circular)   │  ← power redundant
         └──────────────────────────┘

    Side view (showing field of view):

         ┌────────────────────┐
         │       UNIT         │
         └────────┬───────────┘
                  │
                  │  FoV ≈ 120° horizontal
                 ╱│╲
               ╱  │  ╲
             ╱    │    ╲
    ─────────────────────────  aircraft surface
         ║    ║    ║    ║       tufts (viewed from above)
```
