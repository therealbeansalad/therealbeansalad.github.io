# Project Timeline — Vision-Based AoA Sensor

**Start Date:** March 2026
**Target Launch:** March 2027
**Duration:** 12 months

---

## Phase Overview

```
Month:  1    2    3    4    5    6    7    8    9    10   11   12
        ├────┤    ├────┤    ├────┤    ├────┤    ├────┤    ├────┤
Phase 1 [====]
Phase 2      [=========]
Phase 3                  [=========]
Phase 4                             [====]
Phase 5                                  [=========]
Phase 6                                             [=========]
```

| Phase | Name | Duration | Owner |
|---|---|---|---|
| 1 | Requirements & Hardware Selection | Months 1–2 | All |
| 2 | Hardware Design & Prototype Build | Months 2–4 | Embedded SW |
| 3 | Vision Pipeline Development | Months 3–5 | Embedded SW + Aero |
| 4 | Wind Tunnel Validation | Months 6–7 | Aerospace |
| 5 | Flight Test | Months 7–9 | Aerospace + PM |
| 6 | Production Preparation & Launch | Months 10–12 | BizDev + PM |

---

## Phase 1: Requirements & Hardware Selection (Months 1–2)

**Goal:** Lock hardware architecture, define acceptance criteria, confirm suppliers.

| Task | Owner | Duration | Deliverable |
|---|---|---|---|
| Define AoA measurement range and accuracy requirements | Aerospace | 1 week | Requirements document |
| Define environmental envelope (temp, vibration, EMI, IP) | Aerospace + Embedded | 1 week | Environmental spec |
| Camera and lens trade study (FOV, resolution, latency) | Embedded | 2 weeks | Camera selection report |
| SBC trade study (CM4 vs CM3 vs Jetson Nano) | Embedded | 1 week | Platform selection memo |
| Power supply architecture and aircraft interface spec | Embedded | 1 week | Power ICD |
| Output interface spec (CAN, serial, display protocol) | Embedded | 1 week | Interface spec |
| Tuft material selection (yarn type, colour, adhesive) | Aerospace | 1 week | Tuft spec sheet |
| Initial competitive landscape review | BizDev | 2 weeks | Competitive analysis |
| Supplier qualification and BOM draft | Embedded + PM | 1 week | Draft BOM |

**Milestone M1 (End of Month 2):** Signed-off requirements document, locked BOM, hardware ordered.

---

## Phase 2: Hardware Design & Prototype Build (Months 2–4)

**Goal:** Prototype sensor unit operational on bench.

| Task | Owner | Duration | Deliverable |
|---|---|---|---|
| Carrier PCB schematic design | Embedded | 2 weeks | KiCad schematic |
| PCB layout (4-layer, EMI managed) | Embedded | 2 weeks | Gerber files |
| PCB fabrication and assembly (3 prototypes) | Embedded / PCBWay | 2 weeks | Assembled PCBs |
| Enclosure design and 3D-print prototype | Embedded | 1 week | 3D model + print |
| CM4 OS image and driver bringup | Embedded | 1 week | Bootable image |
| Camera interface verification (MIPI CSI) | Embedded | 3 days | Frame capture demo |
| CAN/serial interface verification | Embedded | 3 days | Data output confirmed |
| Power supply bench test (input range, efficiency) | Embedded | 3 days | Power test report |
| Bench environmental mock-up (heat soak, vibration) | Embedded | 1 week | Test report |

**Milestone M2 (End of Month 4):** Prototype unit streaming camera frames and outputting data over CAN on bench.

---

## Phase 3: Vision Pipeline Development (Months 3–5)

**Goal:** Real-time tuft detection and AoA estimation running on embedded hardware at ≥15 fps.

| Task | Owner | Duration | Deliverable |
|---|---|---|---|
| Collect labelled tuft dataset (indoor / wind tunnel) | Aerospace + Embedded | 2 weeks | Image dataset (≥500 frames) |
| Implement HSV colour segmentation | Embedded | 1 week | `tuft_detector.py` v1 |
| Implement PCA line fitting and angle extraction | Embedded | 1 week | `tuft_detector.py` v2 |
| Implement calibration module (polynomial fit) | Embedded | 3 days | `calibration.py` |
| Implement end-to-end pipeline with CAN output | Embedded | 1 week | `pipeline.py` |
| Performance profiling on CM4 (target ≥15 fps) | Embedded | 3 days | Profiling report |
| Optimise: ROI crop, resolution reduction, NumPy vectorisation | Embedded | 1 week | Performance test |
| Unit tests and CI setup | Embedded | 3 days | Test suite + GitHub Actions |
| Indoor validation: tuft angle vs. protractor reference | Aerospace | 1 week | Validation report |

**Milestone M3 (End of Month 5):** Pipeline running at ≥15 fps on CM4, ±2° accuracy on bench.

---

## Phase 4: Wind Tunnel Validation (Months 6–7)

**Goal:** Validate AoA accuracy across full operating envelope in controlled flow.

| Task | Owner | Duration | Deliverable |
|---|---|---|---|
| Select wind tunnel facility and book test slot | PM | 1 week | Booking confirmation |
| Prepare test article (wing section with tuft array) | Aerospace | 1 week | Test article |
| Mount sensor unit in tunnel, set up reference instruments | Aerospace + Embedded | 2 days | Setup complete |
| Collect data: AoA sweep −10° to +20° at 3 airspeeds | Aerospace | 2 days | Raw data logs |
| Collect data: sideslip, yaw, roll coupling effects | Aerospace | 1 day | Raw data logs |
| Analyse results, update calibration model | Aerospace + Embedded | 1 week | Calibration v2 |
| Document accuracy, hysteresis, repeatability | Aerospace | 1 week | Validation report |

**Milestone M4 (End of Month 7):** Wind tunnel validation complete; sensor accuracy ≤±1.5° RMS across −5° to +15° AoA at 40–120 kt.

---

## Phase 5: Flight Test (Months 7–9)

**Goal:** Validate performance in the real flight environment.

| Task | Owner | Duration | Deliverable |
|---|---|---|---|
| Select test aircraft and partner pilot | PM + Aerospace | 1 week | Test plan |
| Install sensor on test aircraft | Embedded + Aerospace | 1 day | Installation confirmed |
| Flight test Phase A: steady-state manoeuvres | Aerospace | 3 flights | Raw flight data |
| Flight test Phase B: approach to stall, dynamic manoeuvres | Aerospace | 3 flights | Raw flight data |
| Flight test Phase C: varying lighting / weather conditions | Aerospace | 2 flights | Raw flight data |
| Post-flight data analysis and calibration refinement | Aerospace + Embedded | 2 weeks | Updated calibration |
| Write flight test report | Aerospace | 1 week | Flight test report |
| Software updates from flight test findings | Embedded | 1 week | Software v1.1 |

**Milestone M5 (End of Month 9):** Flight test complete; accuracy ≤±2° in typical VFR conditions; pilot usability confirmed.

---

## Phase 6: Production Preparation & Launch (Months 10–12)

**Goal:** Production-ready product on sale to customers.

| Task | Owner | Duration | Deliverable |
|---|---|---|---|
| Finalise production PCB (design for manufacture review) | Embedded | 1 week | Final Gerbers |
| Order production enclosures (aluminium machined) | PM | 1 week | PO placed |
| Order first production run: 200 units of PCBs | PM | 2 weeks | PCBs received |
| Assembly and test procedure documentation | Embedded | 1 week | Assembly SOP |
| Assemble and test 50 pre-production units | Embedded + PM | 2 weeks | 50 units shipped for beta |
| Beta user programme (10 customers, free units for feedback) | BizDev + PM | 4 weeks | Beta feedback report |
| Regulatory review (FCC Part 15, RoHS) | PM + Legal | 3 weeks | Compliance docs |
| Marketing materials: website, product photos, demo video | BizDev | 3 weeks | Marketing assets |
| Distributor agreements signed (Aircraft Spruce, Stein Air) | BizDev | 2 weeks | Signed contracts |
| Pricing finalised and online store live | BizDev + PM | 1 week | Store live |
| Press release and community announcement | BizDev | 1 week | Press release |
| First production units shipped to customers | PM | — | Launch |

**Milestone M6 (End of Month 12):** Product launched; 200 units assembled; first sales orders fulfilled.

---

## Key Milestones Summary

| ID | Milestone | Target Date | Owner |
|---|---|---|---|
| M1 | Requirements locked, hardware ordered | April 2026 | PM |
| M2 | Prototype streaming data on bench | June 2026 | Embedded |
| M3 | Pipeline at ≥15 fps, ±2° bench accuracy | August 2026 | Embedded + Aero |
| M4 | Wind tunnel validated | September 2026 | Aerospace |
| M5 | Flight test complete | November 2026 | Aerospace + PM |
| M6 | Product launched | March 2027 | All |

---

## Risk Register

| Risk | Probability | Impact | Mitigation | Owner |
|---|---|---|---|---|
| CM4 supply delay | Medium | High | Pre-order 50 units at Phase 1; qualify alternate SBC | Embedded |
| Wind tunnel availability | Medium | Medium | Book 3 months in advance; identify backup facility | PM |
| Pipeline fps target not met on CM4 | Medium | High | Profile early; plan ROI/resolution trade; consider Jetson Nano fallback | Embedded |
| Camera occlusion in flight (bugs, rain) | High | Medium | Hydrophobic coating; driver alert on low confidence | Aerospace |
| FCC certification delay | Low | Medium | Engage compliance consultant at Month 9 | PM |
| Beta user feedback requires redesign | Low | High | Run beta before full production build | PM |
