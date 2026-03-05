# Business Case: Vision-Based AoA Sensor

**Date:** March 2026
**Prepared by:** Business Development Specialist

---

## 1. Problem Statement

Angle of attack is one of the most safety-critical flight parameters, directly linked to stall onset and aerodynamic efficiency. Despite its importance, reliable AoA measurement remains expensive and technically complex for the majority of aircraft operators:

- **Traditional vane-type AoA sensors** (e.g., Garmin, uAvionix): $500–$5,000 installed. Require pitot/static plumbing, certification, and regular maintenance. Single-point measurement only.
- **Differential pressure sensors**: Accurate but require pneumatic lines, anti-ice systems, and complex installation.
- **Accelerometer-based estimation**: Low cost but highly inaccurate during manoeuvres and turbulence.

There is no low-cost, installation-simple, multi-point AoA sensor on the market suitable for experimental aircraft, UAVs, or flight test applications.

---

## 2. Solution

A self-contained vision-based AoA sensor that:
- Mounts externally with two fasteners and a single power/data cable
- Uses a camera and onboard computer vision to track coloured tufts applied to the aircraft surface
- Outputs calibrated AoA in real time over CAN bus, serial (RS-232/RS-485), or wireless
- Provides multi-point flow visualisation (multiple tufts = flow field, not just scalar angle)
- Requires no pneumatic plumbing, no pitot tubes, and no structural modification

**Unit BOM cost target:** ~$275
**Target retail price:** $649–$899 (unit margin >55%)

---

## 3. Market Analysis

### 3.1 Target Segments

| Segment | Description | Size (Est.) | Willingness to Pay |
|---|---|---|---|
| Experimental / Homebuilt Aircraft | EAA community, kit builders (RV, Lancair, Kitfox, etc.) | ~35,000 registered (US) | $400–$900 |
| UAV / UAS Operators | Fixed-wing surveillance, delivery, mapping | ~15,000 commercial operators (US/EU) | $500–$1,500 |
| Flight Test Organisations | OEMs, MROs, universities, test pilots | ~500 globally | $1,500–$5,000 (test-grade) |
| UAM / eVTOL Developers | Pre-certification development programs | ~200 globally | $2,000–$10,000 (engineering data) |

### 3.2 Addressable Market (US + EU, Year 1)

| Market | SAM | Capture Rate (Yr 1) | Revenue |
|---|---|---|---|
| Experimental aircraft | $30M | 0.5% | $150K |
| UAV operators | $22M | 0.3% | $66K |
| Flight test | $12M | 2% | $240K |
| **Total Year 1** | | | **~$456K** |

### 3.3 Competitive Landscape

| Competitor | Product | Price | Weaknesses vs. Ours |
|---|---|---|---|
| uAvionix AV-20-S | Vane-type AoA | $699 | Single point, requires installation hole, no flow visualisation |
| Garmin GI 260 | Alpha Systems vane | $1,295 | Expensive, complex install, FAA cert required for certified aircraft |
| AMETEK / Goodrich | Aerospace-grade vane | $2,000+ | Not practical for experimental / UAV |
| DIY solutions | Arduino + IMU | $50–$150 | Inaccurate, no certification path, no support |

**Our differentiation:** Visual flow field data, multi-point sensing, plug-and-play install, real-time output, configurable tuft mapping, and an open calibration framework.

---

## 4. Revenue Model

| Revenue Stream | Description | Margin |
|---|---|---|
| Hardware unit sales | Sensor unit (camera, compute, enclosure) | 55–65% gross |
| Tuft kit consumables | Pre-cut, colour-coded adhesive tufts | 70%+ gross |
| Calibration service | Remote calibration support / data review | ~90% gross |
| Data logging license | Cloud dashboard for flight data analysis | SaaS, $29/mo |
| OEM / integration licenses | White-label or API for avionics integrators | Negotiated |

---

## 5. Financial Projections

| Year | Units Sold | ASP | Revenue | COGS | Gross Profit |
|---|---|---|---|---|---|
| Year 1 | 400 | $799 | $320K | $130K | $190K (59%) |
| Year 2 | 1,200 | $749 | $899K | $360K | $539K (60%) |
| Year 3 | 3,000 | $699 | $2.1M | $780K | $1.32M (63%) |

**Break-even** (covering ~$180K development and tooling): mid-Year 1 at ~230 units.

---

## 6. Go-to-Market Strategy

### Phase 1 — Early Adopters (Months 1–6)
- Partner with 3–5 EAA chapters for beta testing and testimonials
- Exhibit at EAA AirVenture Oshkosh (July)
- Launch on Aircraft Spruce and direct-to-consumer website

### Phase 2 — Scale (Months 6–18)
- Distribution agreement with Aircraft Spruce, Stein Air, SteinAir
- Targeted advertising on VAF forums, YouTube (Van's Aircraft community)
- Outreach to UAV OEMs for embedded supply agreements
- Pursue ASTM / FAA MOSAIC compatibility statement for LSA aircraft

### Phase 3 — Enterprise (Year 2+)
- Flight test organisation contracts (engineering-grade unit with data logging)
- OEM white-label deals for kit aircraft manufacturers
- Explore STC pathway for certified aircraft derivative

---

## 7. Risks and Mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| CV accuracy insufficient in flight | Medium | High | Rigorous wind tunnel + flight test validation; fallback to IMU fusion |
| Camera obscured by contamination | Medium | Medium | Hydrophobic coating on lens; user-facing cleaning alert |
| Regulatory hurdles for certified aircraft | High | Medium | Target experimental/UAV market first; defer certified path |
| Competitor launches similar product | Low | High | File provisional patent; move fast to market |
| Component supply (CM4 availability) | Medium | Medium | Qualify CM4 + alternative SBC (Radxa CM3) |

---

## 8. Funding Requirements

| Category | Cost |
|---|---|
| Engineering development (6 months) | $120,000 |
| Wind tunnel test campaign | $25,000 |
| Flight test (2 aircraft, 10 hours) | $18,000 |
| Tooling and initial production run (200 units) | $45,000 |
| Marketing and trade shows | $20,000 |
| Legal (IP filing, compliance) | $12,000 |
| **Total Funding Required** | **$240,000** |

Funding sources: Founders' capital, SBIR Phase I application (NASA or DOD), angel investment, or strategic partnership with avionics distributor.
