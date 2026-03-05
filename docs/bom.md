# Bill of Materials — AoA Sensor Unit

**Revision:** 1.0
**Date:** March 2026
**Prepared by:** Embedded Software Engineer

All prices are USD, per-unit quantities, sourced from Digi-Key / Mouser / RS Components at 100-unit MOQ unless noted.

---

## Core Electronics

| Ref | Component | Description | Supplier | Part Number | Qty | Unit Cost | Extended |
|---|---|---|---|---|---|---|---|
| U1 | Raspberry Pi CM4 | CM4 4GB RAM, 32GB eMMC, WiFi | Approved resellers | SC0686 | 1 | $55.00 | $55.00 |
| U2 | CM4 I/O Board (custom) | Custom carrier PCB: CAN, UART, GPIO, power | PCBWay (custom) | — | 1 | $22.00 | $22.00 |
| CAM1 | Raspberry Pi Camera Module 3 | 12MP Sony IMX708, 66° HFoV, autofocus | RS Components | SC0872 | 1 | $35.00 | $35.00 |
| U3 | MCP2515 CAN Controller | SPI-to-CAN for avionics bus output | Digi-Key | MCP2515-I/SO | 1 | $2.10 | $2.10 |
| U4 | TJA1050 CAN Transceiver | CAN bus physical layer driver | Digi-Key | TJA1050T/VM,118 | 1 | $1.40 | $1.40 |
| U5 | MAX3232 RS-232 Transceiver | Serial output for legacy avionics | Digi-Key | MAX3232CSE+ | 1 | $1.85 | $1.85 |

**Electronics Subtotal: $117.35**

---

## Power Supply

| Ref | Component | Description | Supplier | Part Number | Qty | Unit Cost | Extended |
|---|---|---|---|---|---|---|---|
| PS1 | Murata OKI-78SR-5/3-W36-C | 9–36 V input, 5 V / 3 A switching reg. | Digi-Key | OKI-78SR-5/3-W36-C | 1 | $14.50 | $14.50 |
| C1–C4 | Bulk capacitors (100 µF, 25 V) | Input/output filtering | Digi-Key | UVR1E101MED | 4 | $0.35 | $1.40 |
| F1 | Polyfuse 2A | Input over-current protection | Digi-Key | MF-R200 | 1 | $0.55 | $0.55 |
| TVS1 | P6KE36A TVS diode | Input transient/reverse protection | Digi-Key | P6KE36CAHE3/54 | 1 | $0.65 | $0.65 |

**Power Subtotal: $17.10**

---

## Enclosure & Mechanical

| Ref | Component | Description | Supplier | Part Number | Qty | Unit Cost | Extended |
|---|---|---|---|---|---|---|---|
| ENC1 | Aluminum enclosure 100×68×50mm | IP65, anodised, flanged | Hammond Mfg | 1551HFLBK | 1 | $18.50 | $18.50 |
| LENS1 | M12 lens, 2.8mm, 120° FoV | Wide-angle, low distortion | AliExpress (qualified) | — | 1 | $12.00 | $12.00 |
| GASKET1 | Silicone gasket | Camera port / enclosure seal | Custom cut | — | 1 | $1.50 | $1.50 |
| MOUNT1 | #4-40 SS fasteners (×8) | Enclosure assembly | McMaster-Carr | 92196A109 | 1 lot | $2.00 | $2.00 |
| MOUNT2 | Mounting bracket (Al, custom) | Aircraft surface attachment, 2× M4 | Custom (CNC) | — | 1 | $8.00 | $8.00 |

**Mechanical Subtotal: $42.00**

---

## Connectors & Cables

| Ref | Component | Description | Supplier | Part Number | Qty | Unit Cost | Extended |
|---|---|---|---|---|---|---|---|
| J1 | Amphenol PT06SE-14-5S | 5-pin circular mil-spec power/data connector | Digi-Key | AMP-PT06SE-14-5S | 1 | $9.50 | $9.50 |
| J2 | Amphenol PT06SE-8-2S | 2-pin circular power (redundant) | Digi-Key | AMP-PT06SE-8-2S | 1 | $7.00 | $7.00 |
| CBL1 | 22 AWG shielded cable, 1 m | CAN/serial harness | Belden / cut | 9841 | 1 | $4.50 | $4.50 |
| FERRULE | Cable ferrules (10-pk) | Wire termination | Digi-Key | CRIMPFOX-R2.5 | 1 lot | $1.20 | $1.20 |

**Connectors Subtotal: $22.20**

---

## Consumables (Tuft Kit — sold separately)

| Ref | Component | Description | Qty | Unit Cost | Extended |
|---|---|---|---|---|---|
| TFT1 | Red acrylic yarn tufts | 10 cm lengths, pre-cut | 20 | $0.10 | $2.00 |
| ADH1 | 3M VHB 4905 tape strips | Tuft base adhesive | 20 | $0.15 | $3.00 |
| ADH2 | Cyanoacrylate spot adhesive | Tip anchor (optional) | 1 | $1.50 | $1.50 |

**Consumables Subtotal: $6.50**

---

## Thermal & Miscellaneous

| Ref | Component | Description | Qty | Unit Cost | Extended |
|---|---|---|---|---|---|
| THM1 | Thermal pad (CM4 to enclosure) | Heat sinking | 1 | $0.80 | $0.80 |
| THM2 | Thermal paste syringe | Heatsink compound | 1 | $1.20 | $1.20 |
| LABEL | Asset label (silver polyester) | Regulatory / ID label | 1 | $0.50 | $0.50 |

**Miscellaneous Subtotal: $2.50**

---

## BOM Summary

| Category | Cost |
|---|---|
| Core electronics | $117.35 |
| Power supply | $17.10 |
| Enclosure & mechanical | $42.00 |
| Connectors & cables | $22.20 |
| Thermal & misc | $2.50 |
| **Total Unit BOM (sensor only)** | **$201.15** |
| Tuft kit (consumable, sold separately) | $6.50 |
| **Total incl. tuft kit** | **$207.65** |

---

## Cost Reduction Roadmap

| Action | Estimated Saving |
|---|---|
| Custom PCBA (replace CM4 with RP2350 + ISP) at 1K+ units | −$35/unit |
| Direct OEM lens sourcing (500+ units) | −$6/unit |
| Enclosure injection moulding at 2K+ units | −$10/unit |
| **Target BOM at scale (2,000+ units)** | **~$150/unit** |

---

## Procurement Notes

1. **Raspberry Pi CM4**: Stock availability has improved post-2024 shortage. Qualify Radxa CM3 (RK3566) as drop-in alternative for supply resilience.
2. **Camera module**: Pi Camera v3 is preferred for driver compatibility. Arducam 12MP IMX708 is compatible and available from multiple distributors.
3. **Lens**: Validate M12 lens with camera sensor for optimal MTF; avoid lenses with barrel distortion >2% at field edge.
4. **PCB fabrication**: Target IPC Class 2; ENIG surface finish; 4-layer stackup recommended for EMI management.
5. **Enclosure**: Confirm IP65 rating with camera aperture seal. Consider conformal coating on PCB for moisture resistance.
