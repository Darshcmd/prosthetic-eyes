# Servo decision — Prosthetic Eyes

Checked 2026-12-22. 1 USD ≈ ₹92.

## Decision
**4x Feetech SCS0009 serial bus servo (plus 1 spare).** Bus IDs 1–4 as in DESIGN.md.
Drop-in alternative: **Waveshare SC09**. It has the same 2.3 kg·cm class, the same SC protocol and almost the same size (23.2 x 12.0 x 25.5 mm). It is cheaper in India but rated to only **6 V max**.

## SCS0009 specs (verified)
| Spec | Value | Source |
|---|---|---|
| Size | 23.2 x 12.1 x 25.25 mm | https://evelta.com/scs0009-6v-2-3kg-1-416-300deg-ttl-serial-bus-servo-motor/ |
| Weight | 13.2 ± 1 g | Evelta (same) |
| Stall torque | 2.3 kg·cm @ 6 V (rated 0.7 kg·cm; Seeed says 0.75) | Evelta; https://www.seeedstudio.com/Feetech-SCS0009-Servo-p-6535.html |
| No-load speed | **0.1 s / 60° @ 6 V** | Evelta |
| Voltage | 4.0–7.4 V | Evelta; Seeed |
| Current | about 150 mA running, **about 1.0 A stall** @ 6 V | Evelta (search snippet); Waveshare SC09 lists 1.0 A locked-rotor (https://www.waveshare.com/product/modules/motors-servos/sc09-servo.htm) |
| Gear | 1:416 metal gears, PC case | Evelta |
| Range / resolution | 300°, 10-bit (0–1023), about 0.293° per step | Evelta; Seeed |
| Bus | TTL half-duplex asynchronous serial, daisy-chain | Evelta; Seeed |
| Price | **₹1,026.60** incl. GST (₹870 ex), 43 in stock, Evelta; **US$9.00** Seeed (SKU 100067882) | links above |

Eye load check: a 46 mm PLA eyeball with a camera weighs about 25–35 g. That is an estimate, not weighed. With its centre of mass on the tilt axis, the holding torque is well under 0.1 kg·cm. Rated torque of 0.7 kg·cm gives more than 5x margin. 0.1 s/60° means about 600°/s, which is enough for saccade-like moves.

## Protocol and register map (SCS / "SCSCL" series)
Source: Feetech's official Python SDK https://github.com/ftservo/FTServo_Python, files `scservo_sdk/scscl.py` and `scservo_def.py`. Cross-checked with the Waveshare SC memory map https://docs.waveshare.com/Memory_Map_Explanation/SC_Servo_Memory_Map_Explanation.

- **Endianness: big-endian.** `scscl` sets `protocol_end = 1`, and the Waveshare map says the high byte sits at the lower address. The STS/SMS series are little-endian (`protocol_end = 0`). **Do not reuse STS code unchanged.**
- **Default baud: 1,000,000.** Register 6 = 0 means 1 M (0=1M, 1=500k, 2=250k, 3=128k, 4=115200, 5=76800, 6=57600, 7=38400). Default ID = 1, so **set the IDs one servo at a time** before you chain them.
- Packet: `FF FF ID LEN INSTR PARAMS... CHECKSUM`, where checksum = `~(ID+LEN+INSTR+sum(params)) & 0xFF`. Instructions: PING 0x01, READ 0x02, WRITE 0x03, REG_WRITE 0x04, ACTION 0x05, SYNC_READ 0x82, SYNC_WRITE 0x83. Broadcast ID 0xFE.

| Addr | Name | Bytes | R/W | Notes |
|---|---|---|---|---|
| 5 | ID | 1 | RW (EPROM) | 0–253, default 1 |
| 6 | Baud rate | 1 | RW (EPROM) | 0 = 1 Mbps (default) |
| 9 | Min angle limit | 2 | RW (EPROM) | default 20 |
| 11 | Max angle limit | 2 | RW (EPROM) | default 1003 (min = max = 0 gives motor mode) |
| **40** | **Torque enable** | 1 | RW | 0 = off, 1 = on, 2 = damping |
| **42** | **Goal position** | 2 | RW | 0–1023 |
| 44 | Goal time | 2 | RW | ms; used only when speed = 0 |
| **46** | **Goal speed** | 2 | RW | steps/s, 0–1000 |
| 48 | Lock (EPROM) | 1 | RW | 0 = unlocked (write EPROM), 1 = locked |
| **56** | **Present position** | 2 | R | 0–1023 |
| 58 | Present speed | 2 | R | sign bit 15 |
| 60 | Present load | 2 | R | 0.1 %, bit 10 = direction |
| 62 | Present voltage | 1 | R | 0.1 V |
| 63 | Present temperature | 1 | R | °C |
| 66 | Moving | 1 | R | 1 = moving |
| 69 | Present current | 2 | R | (listed in SDK) |

The SDK's `WritePos(id, pos, time, speed)` writes 6 bytes from address 42 (position, time, speed). `SyncWritePos` uses SYNC_WRITE so all 4 servos update in one packet. Use it every control tick.

Angle mapping (direct drive): `steps = 512 + round(angle_deg / 0.2933)`. Pan ±35° = ±119 steps. Tilt ±25° = ±85 steps. Calibrate each servo's zero offset after assembly, and store it in the ROS config, not in the servo.

Change an ID (one servo on the bus): unlock (48 = 0), write 5 = new ID, lock (48 = 1). The SDK example `scscl/ChangeId` does this.

## Alternatives compared
| Servo | Size (mm) | Torque | Speed | Feedback | Price | Verdict |
|---|---|---|---|---|---|---|
| **Feetech SCS0009** | 23.2 x 12.1 x 25.25, 13 g | 2.3 kg·cm stall @6 V | 0.1 s/60° @6 V | position, speed, load, voltage, temperature | ₹1,026.60 / $9 | **Chosen** |
| Waveshare SC09 | 23.2 x 12.0 x 25.5 | 2.3 kg·cm @6 V | 0.1 s/60° @6 V | same | ₹920.40 Evelta (https://evelta.com/2-3kg-serial-bus-servo-300-rotation-angle), ₹1,049 Robocraze (out of stock); $8.99 | Good substitute; **4–6 V only** |
| Feetech STS3032 | 23.2 x 12.1 x 28.5, 20 g | 4.5 kg·cm @6 V | not found | 12-bit, 360°, full telemetry | $38.68–$61, mostly sold out (https://aifitlab.com/products/feetech-sts3032-servo-motor, https://www.robotshop.com/products/feetech-6v-45-kg-serial-bus-servo) | 4x the price, taller, needs a different CAD pocket |
| Dynamixel XL-320 | 24 x 36 x 27, 16.7 g | 0.39 N·m (about 4 kg·cm) @7.4 V | 114 rpm @7.4 V | full (Protocol 2.0) | $26.90 RobotShop; no India stock found (https://robotshop.com/products/robotis-dynamixel-xl-320-smart-servo-actuator, https://emanual.robotis.com/docs/en/dxl/x/xl320/) | Bigger, pricier, plastic gears |
| MG90S + potentiometer tap | SG90 class | about 2 kg·cm (not verified) | about 0.1 s/60° (not verified) | analog only: needs a wire soldered to the pot and an ADC/MCU | ₹199 Robu (https://stgaws.robu.in/?p=23904), ₹229 Robocraze (https://robocraze.com/products/mg90s-servo-motor) | Cheapest, but adds an MCU, noisy feedback and hacked servos |
| Waveshare ST3020 | large (97 g) | 25 kg·cm @12 V | 0.167 s/60° @12 V | full | $19.99 (https://www.waveshare.com/st3020-servo.htm) | Far too big for an eye |

## Why not the MG996R
- It is **40.7 x 19.7 x 42.9 mm and 55 g**, about 4x the SCS0009 (https://core-electronics.com.au/mg996r-metal-gear-servo-11-kg-cm.html). Two of them cannot sit inside a 64 mm IPD eye frame with direct drive.
- 11 kg·cm is about 100x more torque than an eyeball needs. The extra mass and inertia slow the gimbal.
- It is **slower**: 0.18 s/60° @6 V against 0.1 s (https://waveshare.com/MG996R-Servo.htm).
- It has **no position feedback**, and the brief needs servo feedback to know where the eye points.
- PWM servos jitter and need a PWM driver board. The bus servos run on one wire, read their angle back, and the Jetson reads them over USB.
