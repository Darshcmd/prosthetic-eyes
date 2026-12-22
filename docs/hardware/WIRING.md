# Wiring — Prosthetic Eyes

## Bus adapter choice
| Option | Price | Notes | Verdict |
|---|---|---|---|
| **Waveshare Bus Servo Adapter (A)** (SKU 25514) | ₹484 Robocraze (https://robocraze.com/products/waveshare-serial-bus-servo-control-board-for-st-sc-series-servos), ₹499.99 ThinkRobotics (https://thinkrobotics.com/products/serial-bus-servo-driver); $4.99 (https://www.waveshare.com/bus-servo-adapter-a.htm) | USB-C, supports ST and SC series, 5.5 x 2.1 mm DC jack or screw terminal for servo power, A/B jumper (USB or UART mode), 42 x 33 mm, M2.5 holes on 37 x 28 mm. Pollen Robotics AmazingHand drives SCS0009 with a Waveshare bus driver (https://github.com/pollen-robotics/AmazingHand) | **Chosen** |
| Feetech FE-URT-1 | $10 Seeed (https://www.seeedstudio.com/Feetech-FE-URT-1-p-6705.html) | Mini-USB, SCS 3-pin and SMS 4-pin ports, 5.08 power terminal. Discontinued at Switch Science; successor URT-2 at $14.76 (https://www.switch-science.com/products/7490, https://www.robotshop.com/products/feetech-fe-urt-2-usb-to-ttl-485-bus-programmer) | Fine, but pricier and harder to get in India |
| DIY half-duplex (USB-UART + 74LS241 or 74HC126 tri-state buffer) | about ₹150 in parts (not verified) | TX goes through the buffer enabled by a direction pin, and RX ties to the bus. Needs direction-pin timing, which most USB-UART chips do not give cleanly at 1 Mbps | Only if the adapter is unobtainable |

Waveshare's page says the DC input must **match the servo voltage**. With SC servos, feed it 5–6 V, not the 9–12.6 V written for ST servos. Set the jumper to the USB position. The page does not say whether that is "A" or "B": check the silkscreen and wiki on arrival.

**Unverified:** the plug on the SCS0009 lead may not match the adapter's 3-pin socket. AmazingHand uses this pairing, which suggests it fits. Also, whether the SCS0009 has a second pass-through port is not confirmed. If each servo has only one lead, use a **3-pin bus hub/splitter** (BOM item, estimated) or make a Y harness from the same connector type.

## Power budget
| Load | Normal | Worst case | Source |
|---|---|---|---|
| 4x SCS0009 | 4 x 0.15 A = 0.6 A | 4 x 1.0 A stall = **4.0 A** | Evelta / Waveshare SC09 |
| 2x OV9281 USB cameras | from Jetson USB, 5 V | — | https://www.waveshare.com/product/modules/ov9281-1mp-usb-camera-a.htm |
| Overhead USB webcam | from Jetson USB | — | — |
| Jetson AGX Orin dev kit | its own USB-C PD supply (in the box) | up to 60 W MAXN | https://docs.nvidia.com/jetson/agx-orin-devkit/user-guide/latest/howto.html, https://jetson-tools.nvidia.com/powerestimator/userguide |

**Servo supply: 5 V 5 A regulated adapter with a 5.5 x 2.1 mm jack** (Waveshare PSU, $6.49, https://www.waveshare.com/product/raspberry-pi/psu-5v5a-5.5-2.1.htm). 5 V sits safely inside both the SCS0009 range (4–7.4 V) and the SC09 range (4–6 V). Torque at 5 V is lower than the 6 V rating but still far above the eye load. If you use SCS0009 only and want full speed, a regulated **6.0 V** supply is fine. **Never exceed 6 V with SC09.**

**Fuse:** 5 A slow-blow in an inline holder on the +V lead, between the PSU and the adapter. Four stalled servos draw 4 A. A short pulls far more and blows the fuse.

**Ground:** the servo PSU negative, the adapter GND and the Jetson GND must be common. The USB cable already connects the adapter's logic GND to the Jetson. Do **not** power servos from Jetson USB or from the 40-pin header.

Add a 470–1000 µF / 10 V electrolytic capacitor across servo V+ and GND at the adapter. It absorbs current spikes during fast saccades (standard practice; value not from a cited source).

## ASCII diagram
```
 230 V AC ──► [5 V 5 A PSU] ──+5V──[5 A fuse]──┬──► Adapter DC jack (+)
                         │                     └─(470µF cap to GND)
                         └──GND────────────────────► Adapter DC jack (−)

 Jetson AGX Orin dev kit (own USB-C PD supply)
   USB-A port 1 ──USB──► Waveshare Bus Servo Adapter (A)  [jumper = USB mode]
                           └─ 3-pin bus (GND, V+, DATA) ──┬─ ID1 left_eye_pan
                                                          ├─ ID2 left_eye_tilt
                                                          ├─ ID3 right_eye_pan
                                                          └─ ID4 right_eye_tilt
   USB port 2 ──USB──► Left eye OV9281 USB camera  (SH1.0 4-pin inside eye)
   USB port 3 ──USB──► Right eye OV9281 USB camera (SH1.0 4-pin inside eye)
   USB port 4 ──USB──► Overhead webcam (Logitech C270, ground truth)
   Common GND: PSU − ⇄ adapter GND ⇄ (via USB shield/GND) Jetson GND
```
Use separate USB ports or root hubs for the two eye cameras. Each runs MJPEG at up to 120 fps on USB 2.0.

## Mermaid
```mermaid
flowchart LR
  AC[230V AC] --> PSU[5V 5A PSU]
  PSU -->|+5V via 5A fuse| AD[Waveshare Bus Servo Adapter A]
  PSU -->|GND| AD
  J[Jetson AGX Orin<br/>own USB-C PD supply] -->|USB, /dev/eye_servos| AD
  AD -->|TTL half-duplex bus 1 Mbps| S1[ID1 L pan]
  AD --> S2[ID2 L tilt]
  AD --> S3[ID3 R pan]
  AD --> S4[ID4 R tilt]
  J -->|USB 2.0| CL[Left OV9281 USB cam]
  J -->|USB 2.0| CR[Right OV9281 USB cam]
  J -->|USB 2.0| OH[Overhead C270]
```

## Camera cable through the gimbal
- Cut the supplied SH1.0 4-pin cable, or buy SH1.0 4-pin pigtails. Solder them to a thin USB-A plug lead: 28–30 AWG silicone wires, with D+ and D− twisted together, 50 cm or shorter.
- Route to match the CAD: the lead leaves the eyeball through the rear slot (19 x 4 mm, just below centre), hangs down behind the fork crossbar, and goes through the camera slot in the base. Leave 60–80 mm of free length between the eyeball and the base clamp: pan ±35° twists this length, and tilt ±25° bends it. Strain-relieve the lead at the base with a zip tie.
- Pin order on the SH1.0 header is **not verified**. Check it against the Waveshare wiki before soldering.

## Bring-up order
1. Test each servo alone on the adapter: ping it, set its ID, set the baud to 1 M.
2. Chain all 4 servos. Run a sync-read of positions.
3. Mount the servos in CAD parts with the horns off. Command 512 (centre), then fit the horns at the straight-ahead position.
4. Set software limits (pan ±30°, tilt ±20°) before the first motion test.
