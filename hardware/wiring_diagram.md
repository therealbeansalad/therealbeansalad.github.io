# Wiring Diagram — AoA Sensor Unit

## External Connector Pinout

### J1 — Main Connector (Amphenol PT06SE-14-5S, 5-pin circular)

```
        J1 (Mating: PT06SE-14-5P)
        ┌──────────────────────────┐
        │    ●   ●   ●   ●   ●    │
        │    A   B   C   D   E    │
        └──────────────────────────┘

  Pin  Signal       Wire Colour   Description
  ─────────────────────────────────────────────────
  A    VCC_IN       Red           9–28 V DC input, 1.5 A max
  B    GND          Black         Power return / chassis ground
  C    CAN_H        White/Grn     CAN bus High (ISO 11898-2)
  D    CAN_L        White/Red     CAN bus Low  (ISO 11898-2)
  E    TX_232       Yellow        RS-232 transmit (sensor → display)
```

### J2 — Redundant Power (Amphenol PT06SE-8-2S, 2-pin circular)

```
  Pin  Signal       Wire Colour   Description
  ─────────────────────────────────────────────────
  A    VCC_IN       Red           9–28 V DC (redundant feed)
  B    GND          Black         Power return
```

---

## Internal Wiring (Carrier PCB → Sub-assemblies)

```
AIRCRAFT BUS (9–28 V DC)
        │
        │  J1 pin A (VCC_IN)
        ▼
  ┌─────────────────────────────────────────────────────────────┐
  │                      CARRIER PCB                            │
  │                                                             │
  │   F1 (2A Polyfuse) ──── TVS1 (P6KE36A) ──── PS1 (Murata)  │
  │   VCC_IN ──────────────────────────────────► 5V_SYS        │
  │                                                             │
  │   5V_SYS ──────────────────────────────────► CM4 (5V)      │
  │   5V_SYS ──┬─────────────────────────────── C1,C2 (100µF) │
  │            └─────────────────────────────── 3.3V_LDO       │
  │                                             (CM4 internal)  │
  │                                                             │
  │  CM4 SPI0 ──────────────────────────────── MCP2515         │
  │    CS0  → MCP2515 /CS                                      │
  │    CLK  → MCP2515 SCK                                      │
  │    MOSI → MCP2515 SI                                       │
  │    MISO → MCP2515 SO                                       │
  │    GPIO25 → MCP2515 /INT                                   │
  │                                                             │
  │  MCP2515 TXD/RXD ──────────────────────── TJA1050         │
  │    TXD → TJA1050 TXD                                       │
  │    RXD → TJA1050 RXD                                       │
  │    TJA1050 CANH ──────────────────────── J1 pin C (CAN_H) │
  │    TJA1050 CANL ──────────────────────── J1 pin D (CAN_L) │
  │                                                             │
  │  CM4 UART0 TX ─────────────────────────── MAX3232         │
  │    T1IN → MAX3232 T1IN                                     │
  │    T1OUT → J1 pin E (RS-232 TX to display)                │
  │                                                             │
  │  CM4 CSI-2 (J11 connector) ───────────── Camera Module    │
  │    DATA0+/- (MIPI D0)                                      │
  │    DATA1+/- (MIPI D1)                                      │
  │    CLK+/-  (MIPI CLK)                                      │
  │    3.3V    → Camera VCC                                    │
  │    I2C0    → Camera I2C (focus control)                    │
  │                                                             │
  └─────────────────────────────────────────────────────────────┘
```

---

## CAN Bus Termination

```
  CAN_H ────────────────────────────────────── CAN_H (aircraft bus)
                                    │
                                   120Ω  ← Termination resistor
                                    │      (install only if sensor
  CAN_L ──────────────────────────── CAN_L    is a bus end-point)
```

CAN bus termination (120 Ω) is provided via solder jumper JP1 on the carrier PCB. Leave open if the aircraft already has bus termination.

---

## Power Budget

| Rail | Consumer | Current (typ.) | Current (max.) |
|---|---|---|---|
| 5V | CM4 (CPU active) | 600 mA | 1,200 mA |
| 5V | Camera module | 200 mA | 350 mA |
| 5V | MCP2515 + TJA1050 | 50 mA | 80 mA |
| 5V | MAX3232 | 10 mA | 20 mA |
| **5V total** | | **860 mA** | **1,650 mA** |
| | | | |
| Input (12V typical) | All | 380 mA | 730 mA |
| Input (28V typical) | All | 165 mA | 315 mA |

PS1 (Murata OKI-78SR) rated at 3 A continuous — adequate margin.

---

## Harness Specification

| Wire | Gauge | Colour | Length | Notes |
|---|---|---|---|---|
| VCC_IN | 22 AWG | Red | 500 mm min | Rated 0.9 A @ 22 AWG |
| GND | 22 AWG | Black | 500 mm min | Single-point ground |
| CAN_H | 24 AWG (twisted pair) | White/Green | 500 mm min | Twist ≥20 turns/m |
| CAN_L | 24 AWG (twisted pair) | White/Red | 500 mm min | With CAN_H |
| RS-232 TX | 24 AWG | Yellow | 500 mm min | Shielded |

Shielding: CAN and RS-232 wires should be individually shielded and shield tied to chassis ground at one end only.

---

## Grounding Notes

1. All grounds return to a single chassis ground point on the carrier PCB (star topology)
2. Digital GND and power GND are connected via a 0 Ω jumper (R_GND) — can be cut if ground loops are observed
3. Camera module DGND is routed separately on the PCB and joined at the CM4 ground plane
4. Shield ground of external harness connects to chassis at J1 backshell only
