# Bill of materials — Prosthetic Eyes

**Prices as of 2026-12-22.** INR prices include GST where the seller shows it. 1 USD = ₹92 (https://www.investingcube.com/cryptocurrency/usd-inr-forecast-rupee-pulls-back-from-96-78-peak-to-92-15/). "est." means no live listing was verified. Shipping is not included. The Jetson AGX Orin dev kit is already owned (₹0). 3D printing is quoted separately by the print service.

## Recommended build (USB global-shutter cameras + SCS0009 bus servos)

| # | Item | Qty | Recommended part | Link (India) | Link (global) | Unit price | Total (₹) |
|---|---|---|---|---|---|---|---|
| 1 | Eye camera | 2 | Waveshare OV9281 1MP Mono USB Camera (A), SKU 31671, global shutter, 25x25 mm | https://thinkrobotics.com/products/ov9281-1mp-mono-usb-camera-a (₹3,299.99); alt https://hubtronics.in/ov9281-1mp-usb-camera-a (₹2,932) | https://www.waveshare.com/product/modules/ov9281-1mp-usb-camera-a.htm ($26.99) | ₹3,299.99 | 6,599.98 |
| 2 | Bus servo | 5 (4 + 1 spare) | Feetech SCS0009 | https://evelta.com/scs0009-6v-2-3kg-1-416-300deg-ttl-serial-bus-servo-motor/ (₹1,026.60) | https://www.seeedstudio.com/Feetech-SCS0009-Servo-p-6535.html ($9.00) | ₹1,026.60 | 5,133.00 |
| 3 | USB bus servo adapter | 1 | Waveshare Bus Servo Adapter (A), SKU 25514 | https://robocraze.com/products/waveshare-serial-bus-servo-control-board-for-st-sc-series-servos (₹484) | https://www.waveshare.com/bus-servo-adapter-a.htm ($4.99) | ₹484 | 484.00 |
| 4 | Servo PSU 5 V 5 A, 5.5x2.1 jack | 1 | Waveshare PSU-5V5A or any regulated local 5 V 5 A SMPS | local SMPS (no verified listing found) | https://www.waveshare.com/product/raspberry-pi/psu-5v5a-5.5-2.1.htm ($6.49) | ₹597 (converted) | 597.08 |
| 5 | Inline fuse holder + 5 A slow-blow fuse + 470–1000 µF/10 V capacitor | 1 set | generic | est. | est. | ₹150 est. | 150.00 |
| 6 | Camera lead through gimbal: SH1.0 4-pin pigtail + thin USB-A plug lead | 2 | generic JST-SH 1.0 4-pin + 28–30 AWG silicone USB lead | est. | est. | ₹200 est. | 400.00 |
| 7 | 3-pin servo bus hub / Y harness (only if SCS0009 has a single lead) | 1 | Feetech/Waveshare bus hub or DIY | est. | est. | ₹300 est. | 300.00 |
| 8 | Overhead ground-truth webcam | 1 | Logitech C270 (720p30 UVC) | https://www.reliancedigital.in/product/logitech-c270-hd-web-camera (₹2,195) | https://www.logitech.com/en-in/shop/p/c270-hd-webcam.960-000584 (₹2,595 official) | ₹2,195 | 2,195.00 |
| 9 | M3 screw/nut/washer kit | 1 | Zbotic multi-size assortment | https://zbotic.in/product/multi-size-screw-nut-assortment-kit/ (₹944) | — | ₹944 | 944.00 |
| 10 | M2 screws + nuts (see fastener table) | 1 lot | M2 x 6/8/10 socket or pan head, M2 nuts | est. | est. | ₹200 est. | 200.00 |
| | **Grand total** | | | | | | **₹17,003 ≈ US$185** |

Verified-price items only (1–4, 8, 9): ₹15,953 ≈ US$173. Estimated items (5, 6, 7, 10): ₹1,050.

## Optional / Plan B (not in total)
| Item | Part | Price | Link |
|---|---|---|---|
| CSI colour cameras + AGX Orin adapter | Arducam B0472 IMX219 kit (6 cameras + adapter + 6 FPC) | $179 (≈ ₹16,500 + import) | https://www.arducam.com/product/arducam-imx219-multi-camera-kit-for-the-nvidia-jetson-agx-orin/ ; India listing (price not shown) https://www.theengineerstore.in/products/arducam-b0472-imx219-multi-camera-kit-for-the-nvidia-jetson-agx-orin |
| Cheaper servo alternative | Waveshare SC09 (4–6 V only) | ₹920.40 | https://evelta.com/2-3kg-serial-bus-servo-300-rotation-angle |
| M3 brass heat-set inserts | 1400-piece M2/M3/M4 kit (or buy a small M3 pack) | ₹3,199 | https://probots.co.in/1400-piece-m2-m3-m4-brass-threaded-nuts-assortment.html |
| Alternative adapter | Feetech FE-URT-1 | $10 | https://www.seeedstudio.com/Feetech-FE-URT-1-p-6705.html |

## Fasteners for the CAD (both eyes; matches cad/eyes.py v1)
| Use | Fastener | Qty | Notes |
|---|---|---|---|
| Servo mounting tabs (Ø2.0 holes, 28.5 mm spacing) into Ø1.7 pilots in fork arms and base towers | M2 x 6 self-tapping pan head | 8 | 2 per servo |
| Horn to eyeball boss / fork crossbar | M2 x 5 self-tapping | 8 | 2 per horn; pilot holes drilled on assembly (no SCS0009 horn drawing found) |
| Horn to servo spline | horn screw supplied with the servo | 4 | put in through the 6 mm access hole |
| Tilt idler | M3 x 10 countersunk (DIN 7991) + printed idler bushing | 2 sets | screw self-taps into the bushing's 2.5 mm pilot (no nut); the bushing (5.0 mm OD) turns in the 5.2 mm eyeball bore; flush head because the inner arms are 5 mm apart |
| Camera board to cradle posts (Ø2 holes on 21 x 21 mm, OV9281) | M2 x 8 self-tapping | 8 | 4 per eye; Pi Camera v2 profile: M2 x 4 |
| Front cap to rear shell | none | — | spigot press fit, plus a drop of CA glue if loose |
| Base mounting feet | M3 x 16 + nut | 4 | Ø3.4 through holes |
| Bus adapter standoffs | M2.5 x 6 + nylon standoffs | 4 | adapter holes M2.5 on 37 x 28 mm (https://www.waveshare.com/bus-servo-adapter-a.htm) |

Heat-set inserts are optional. With an FDM service and PLA/PETG, they make the M3 joints re-openable. Without them, use through-bolts with nuts.
