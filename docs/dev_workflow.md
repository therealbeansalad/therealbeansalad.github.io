# Development Workflow — Laptop ↔ Raspberry Pi Setup

**Audience:** Embedded Software Engineer, anyone running the dev rig
**Relates to:** `docs/dev_setup.md`, `firmware/README.md`

---

## Overview

You work on your **laptop** using VS Code with Remote SSH. VS Code tunnels into the Pi over your local network and presents the Pi's filesystem, terminal, and debugger as if it were a local project. You never manually copy files.

```
  YOUR LAPTOP                           RASPBERRY PI 4B
  ┌─────────────────────┐               ┌──────────────────────┐
  │  VS Code            │               │                      │
  │  + Remote-SSH ext.  │◄─── SSH ─────►│  /opt/aoa-sensor/    │
  │                     │               │  Python 3.11         │
  │  Browser / terminal │               │  picamera2 + OpenCV  │
  │                     │◄─── X11 ─────►│  cv2.imshow window   │
  └─────────────────────┘               └──────────────────────┘
         │ Ethernet or WiFi                       │
         └───────────────────────────────────────┘
```

---

## Laptop Software Requirements

Install these once:

| Software | Purpose | Where to get |
|---|---|---|
| **VS Code** | Primary editor | code.visualstudio.com |
| **Remote - SSH** (VS Code extension) | Edit Pi files over SSH, integrated terminal on Pi | VS Code Extensions panel: search "Remote SSH" |
| **SSH client** | Terminal access | Built-in on macOS and Linux; **Windows Terminal** on Windows (comes with Win 11) |
| **Git** | Version control | git-scm.com |
| **XQuartz** *(macOS only)* | X11 server — forwards Pi display windows to your screen | xquartz.org |
| **MobaXterm** *(Windows only)* | SSH client + built-in X11 server in one app | mobaxterm.mobatek.net (free edition) |

> **Linux laptop:** X11 is built in. No extra software needed for display forwarding.

---

## Network Setup

### Option A — Direct Ethernet (recommended for lab work)

Plug an Ethernet cable directly from your laptop to the Pi 4B. Both ends negotiate link-local addresses automatically (no router required). The Pi advertises itself via mDNS:

```bash
ssh pi@aoa-sensor.local
```

Completely isolated from office WiFi — no IP conflicts, no DHCP delays, consistent latency.

### Option B — Shared WiFi network

Both devices on the same WiFi. The Pi hostname resolves via mDNS on most networks:

```bash
ssh pi@aoa-sensor.local
```

If mDNS doesn't resolve, find the Pi's IP from your router admin page and use that directly:

```bash
ssh pi@192.168.1.42
```

### First-time connection

Accept the host key fingerprint when prompted. Optionally add your SSH public key to the Pi to avoid typing a password every time:

```bash
# On your laptop
ssh-copy-id pi@aoa-sensor.local
```

---

## Primary Workflow — VS Code Remote SSH

This is how you develop day-to-day. Everything happens on the Pi; VS Code just provides the interface.

### Connect

1. Open VS Code
2. `Ctrl+Shift+P` (or `Cmd+Shift+P` on Mac) → type **"Remote-SSH: Connect to Host…"**
3. Enter `pi@aoa-sensor.local` → Enter
4. VS Code installs its server component on the Pi (one-time, ~1 min) and reconnects
5. `File → Open Folder` → navigate to `/opt/aoa-sensor`

You now have:
- **File explorer** showing the Pi's filesystem
- **Editor** — files save directly on the Pi
- **Integrated terminal** (`Ctrl+\`` or `Terminal → New Terminal`) — this is a shell **on the Pi**

### Run the pipeline from the VS Code terminal

```bash
cd /opt/aoa-sensor
python -m vision.pipeline --camera 0 --fiducial --display
```

### Run tests

```bash
python -m pytest tests/ -v
```

### Git workflow

Commit and push from VS Code's Source Control panel (left sidebar) or from the terminal:

```bash
git add vision/tuft_detector.py
git commit -m "Improve aspect ratio filter"
git push
```

---

## Viewing Video Output

`cv2.imshow()` requires a display. Choose the method that fits your setup:

### Method 1 — X11 Forwarding (recommended for dev)

Open a **second** SSH session with X forwarding enabled (separate from VS Code):

**macOS:**
```bash
# Make sure XQuartz is running first (it may auto-launch)
ssh -X pi@aoa-sensor.local
python -m vision.pipeline --camera 0 --fiducial --display
```

**Linux:**
```bash
ssh -X pi@aoa-sensor.local
python -m vision.pipeline --camera 0 --fiducial --display
```

**Windows (MobaXterm):**
- Open MobaXterm → New Session → SSH → host: `aoa-sensor.local`, username: `pi`
- MobaXterm starts its X server automatically — X11 forwarding works out of the box
- Run the pipeline command in the MobaXterm terminal

The OpenCV annotated video window appears on your laptop screen. There is ~30–100 ms of display latency over a local Ethernet connection — this is fine for debugging, not for real-time visual assessment.

> **Keyboard shortcuts in the display window:**
> - `q` — quit pipeline
> - `r` — lock fiducial reference angle (when `--fiducial` is active)

### Method 2 — HDMI Monitor (simplest, zero latency)

The Pi 4B has two micro-HDMI ports. Plug a monitor into the **top port** (HDMI 0). Run the pipeline normally — the window appears on the monitor.

Best for:
- High frame-rate visual quality checking in the lab
- Situations where X11 forwarding is unavailable or slow
- Demos

### Method 3 — Headless / log only (no video)

Simply omit `--display`. The pipeline runs and logs to the terminal:

```bash
python -m vision.pipeline --camera 0 --fiducial --log-level DEBUG
```

Per-frame output:
```
2026-03-04 10:22:01 DEBUG vision.pipeline: frame=0042  aoa=8.3  rect=-10.1  conf=0.91  tufts=3  fid=OK
```

Useful for automated testing and performance profiling where display overhead would skew timing measurements.

---

## Terminal Reference

| Terminal | Where it runs | Use it for |
|---|---|---|
| **VS Code integrated terminal** | Pi | Editing, running pipeline, pytest, git |
| **Standalone SSH (`ssh -X ...`)** | Pi | Running pipeline with display output |
| **Laptop local terminal** | Laptop | Initial setup, `ssh-copy-id`, local git operations |

You will typically have **two sessions open in parallel**: VS Code (for editing and one terminal) and a standalone SSH session with `-X` for the display window.

---

## Quick Reference — Common Commands

```bash
# Connect with display forwarding
ssh -X pi@aoa-sensor.local

# Run pipeline — dev rig mode with display
python -m vision.pipeline --camera 0 --fiducial --display

# Run pipeline — headless (log only)
python -m vision.pipeline --camera 0 --fiducial --log-level DEBUG

# Run calibration wizard
python -m vision.calibration --interactive --output cal/dev_cal.json

# Run with calibration loaded
python -m vision.pipeline --camera 0 --fiducial --calibration cal/dev_cal.json --display

# Generate ArUco fiducial marker image
python -m vision.fiducial --id 0 --output docs/fiducial/aruco_id0_4x4.png

# Run tests
python -m pytest tests/ -v

# Check pipeline service status (production/CM4 only)
sudo systemctl status aoa-sensor
sudo journalctl -u aoa-sensor -f

# Check camera is detected
libcamera-hello --list-cameras

# Check CAN interface (production only)
ip link show can0
candump can0
```

---

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `ssh: Could not resolve hostname aoa-sensor.local` | mDNS not working on your network | Use IP address directly; or install `avahi-daemon` on Pi |
| `X11 connection rejected` (macOS) | XQuartz not running | Open XQuartz app first, then SSH |
| `cannot connect to X server` (Windows) | No X server running | Use MobaXterm or start VcXsrv before SSHing |
| OpenCV window appears but is black | picamera2 not installed / camera not detected | Run `libcamera-hello --list-cameras` on Pi |
| VS Code "Could not establish connection" | Pi not reachable | Check Ethernet cable / WiFi; try `ping aoa-sensor.local` |
| Very high X11 display lag | WiFi congestion | Switch to direct Ethernet; or reduce resolution with `--display` at 640×480 |
