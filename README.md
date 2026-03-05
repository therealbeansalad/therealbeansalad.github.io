# Vision-Based Angle of Attack Sensor (Tuft Detection)

A low-cost, real-time angle of attack (AoA) sensor using computer vision to detect the orientation of flow-visualization tufts mounted on an aircraft surface.

## How It Works

1. A small camera mounted on the aircraft captures continuous video of one or more tufts — short lengths of yarn attached to the surface
2. The vision pipeline segments each tuft using HSV colour thresholding, fits a line to the detected tuft body using PCA, and extracts its orientation angle
3. A calibration model (polynomial fit from ground/tunnel reference data) maps the raw image angle to physical AoA in degrees
4. The result is output over serial/CAN at ≥15 fps with ≤100 ms latency

## Repository Layout

```
vision/           Core detection, calibration, and pipeline code
hardware/         System block diagram and wiring diagram (ASCII)
docs/             Business case, BOM, and project timeline
firmware/         Embedded deployment entry point and platform notes
tests/            Unit tests
```

## Quickstart

### Requirements

- Python 3.10+
- OpenCV 4.x (`pip install opencv-python`)
- NumPy (`pip install numpy`)

### Run the live pipeline

```bash
python -m vision.pipeline --camera 0 --calibration cal/default.json --display
```

### Run with a recorded video file

```bash
python -m vision.pipeline --source path/to/video.mp4 --calibration cal/default.json --display
```

### Calibrate

```bash
python -m vision.calibration --interactive
```

Follow the prompts to record (tuft_angle, true_AoA) pairs at known conditions and save the calibration file.

### Run tests

```bash
python -m pytest tests/ -v
```

## Hardware

| Component | Description |
|---|---|
| Raspberry Pi CM4 | Embedded compute (1.5 GHz quad-core, 4 GB RAM) |
| Pi Camera v3 | 12 MP, 66° FOV, autofocus |
| Custom carrier PCB | Power, CAN, UART, GPIO breakout |
| Aluminum enclosure | IP65, shock/vibration rated |
| DC-DC converter | 9–28 V input → 5 V / 3 A |

See `docs/bom.md` for full costed BOM. See `hardware/` for diagrams.

## Team

| Role | Responsibility |
|---|---|
| Project Manager | Schedule, milestones, risk |
| Aerospace Engineer | Aerodynamics, validation, test |
| Embedded Software Engineer | Hardware, firmware, real-time pipeline |
| Business Development | Market, pricing, go-to-market |

## Status

Phase 1 — Requirements & hardware selection (in progress)
