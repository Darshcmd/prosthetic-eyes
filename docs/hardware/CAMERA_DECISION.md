# Camera decision — Prosthetic Eyes

Prices and facts checked 2026-12-22. 1 USD ≈ ₹92 (USD/INR near 92.15 on 17 Dec 2026, https://www.investingcube.com/cryptocurrency/usd-inr-forecast-rupee-pulls-back-from-96-78-peak-to-92-15/).

## The problem

- The Jetson AGX Orin dev kit has a single 120-pin (2 x 60) high-density camera connector. It has no Raspberry-Pi-style 15-pin or 22-pin CSI port. A Pi camera cannot plug in with a cable alone. You need an adapter board (https://forums.developer.nvidia.com/t/camera-adapter-for-nvidia-jetson-agx-orin/279314).
- Each eyeball is 46 mm across with a 2 mm wall, so the inside is about 42 mm. The camera board must be 25 x 25 mm or smaller, with about 12 mm of lens depth.
- The camera cable must flex through pan ±35° and tilt ±25°, millions of times over the project.
- The brief asks for a global shutter and a narrow view.

## Options compared

| Option | Connects how | Shutter | Board | Fits 46 mm eye? | Cable through gimbal | Driver risk | Cost for 2 eyes |
|---|---|---|---|---|---|---|---|
| **A. Waveshare OV9281 1MP Mono USB Camera (A)** (SKU 31671) | USB 2.0 UVC (USB-C port + SH1.0 4-pin header) | **Global** | 25 x 25 mm | Yes | 4 thin wires (very flexible) | None (UVC, works on any kernel) | ₹6,600 (2 x ₹3,299.99) |
| B. Arducam B0472 IMX219 multi-camera kit for AGX Orin | CSI via Arducam AGX Orin adapter on the 120-pin connector | Rolling | IMX219 module (about 25 x 24 mm, in a case) | Yes, after removing the case | 15/22-pin FFC (stiff, fatigue risk) | Medium: Arducam kernel driver, one driver per L4T version | $179 (about ₹16,500 + import) for adapter + 6 cameras |
| C. Arducam B0223 OV9281 MIPI (global shutter) | CSI, needs an extra MIPI adapter for AGX Orin | Global | 40 x 40 mm | **No** | FFC | Medium | $51.99 each + adapter |
| D. Arducam B0332 / B0385 OV9281 / OV9782 USB with M12 lens | USB UVC | Global | 38 x 38 mm | **No** | USB | None | about $30–40 each |
| E. Arducam 8MP IMX219 USB (B0196) | USB UVC | Rolling | 38 x 38 mm | **No** | USB | None | about $32 each |
| F. Allied Vision AGX Orin adapter board | CSI, for Alvium cameras only | — | — | — | — | High (Alvium driver, not IMX219) | £120 adapter alone |

Sources:
- Waveshare OV9281 USB (A): 25 x 25 mm, global shutter, mono, 120 fps MJPG at 1280x720, M7 lens 1.65 mm F2.2, 120° FOV, USB-C plus SH1.0 4-pin, 5 V, $26.99. https://www.waveshare.com/product/modules/ov9281-1mp-usb-camera-a.htm
- India price ₹3,299.99 at ThinkRobotics (https://thinkrobotics.com/products/ov9281-1mp-mono-usb-camera-a); ₹2,932 at Hubtronics (https://hubtronics.in/ov9281-1mp-usb-camera-a).
- Arducam B0472 kit: $179, 6 x IMX219 with case, 6 x 30 cm 15-22 pin FPC, 1 x AGX Orin camera adapter, dev kits only (https://www.arducam.com/product/arducam-imx219-multi-camera-kit-for-the-nvidia-jetson-agx-orin/). AU retail $269 ex GST (https://iot-store.com.au/products/b0472-arducam-imx219-nvidia-jetson-agx-orin). India listing at The Engineer Store, price not shown (https://www.theengineerstore.in/products/arducam-b0472-imx219-multi-camera-kit-for-the-nvidia-jetson-agx-orin).
- Arducam AGX Orin quick start: `./install_full.sh -m imx219`, 6 CSI ports of 2 lanes each, "only 6 of the same camera are supported", tested on L4T 36.4.3 / JetPack 6.2 (https://arducam-doc.pages.dev/Nvidia-Jetson-Camera/Nvidia-Jetson-Orin-Series/NVIDIA-Jetson-AGX-Orin/Quick-Start-Guide/).
- B0223: 40 x 40 mm, $51.99, needs an additional MIPI adapter board on AGX Orin (https://www.arducam.com/product/arducam-ov9281-mipi-1mp-monochrome-global-shutter-ir-camera-module-for-jetson-nano/, https://www.fabtolab.com/arducam-b0223-omnivision-ov928-1mp-global-shutter-noir-camera-module-jetson-nano-1280-800-resolution-mipi-120fps-color-mono-raw-bayer-optical-1-4-inch-fov-130-degree).
- B0332 OV9281 USB: 38 x 38 mm (https://robotshop.com/products/arducam-120fps-global-shutter-usb-camera-board-1mp-ov9281-uvc-m12-lens). IMX219 USB: 38 x 38 mm (https://www.arducam.com/?p=11551).
- Allied Vision adapter: £120.26 (https://www.digikey.co.uk/en/products/detail/allied-vision-inc/ADAPTER-BOARD-AGX-ORIN-DEV-KIT/22195410).

The Arducam AGX Orin adapter board is **not sold alone** in any listing found. It ships only inside a kit with 6 cameras. A forum user hit the same wall (link above).

## Recommendation: Option A, two Waveshare OV9281 USB (A) cameras

Why:
1. **It meets the brief.** It has a global shutter and 120 fps, so saccades do not smear.
2. **It fits.** The 25 x 25 mm board and short M7 lens fit inside the 46 mm sphere. No other global-shutter board found is that small.
3. **The cable flexes well.** Four thin wires from the SH1.0 header bend through a gimbal far better than a flat FFC. This removes the main mechanical risk.
4. **There is no driver risk.** UVC works on JetPack 6.2 (L4T 36.4.x) and on JetPack 7.2 (Ubuntu 24.04). The Arducam CSI path needs a kernel driver matched to each L4T release, and installs have failed on some L4T versions (https://forum.arducam.com/t/missing-arducam-driver-deb-package-for-jetson-agx-orin-l4t-35-6-3/9590).
5. **It is cheap.** Two cameras cost ₹6,600, against about ₹16,500 plus import for B0472.

Trade-offs to accept:
- **Mono, not colour.** Mono is fine for cups, a ball and people. For colour-based ball ID, use a high-contrast ball (white on a dark table) or shape cues. Person re-ID in mono loses clothing colour. Use appearance-embedding re-ID on grey images, and log this as a limitation.
- **The lens is wide (120°), not narrow.** Make the "narrow view" a **software fovea**: crop the centre of the 1280x720 frame. A 427x240 centre crop gives about 40° horizontal, and a 320x180 crop about 30°. That makes FOV an **experimental variable** you can sweep in the EGO study, which a fixed lens cannot do. Optional: swap to a longer-focal M7 lens. That is not verified: check that the lens holder is M7 x 0.35 and that longer M7 lenses are sold before ordering.
- **MJPEG over USB 2.0.** Decode on the Jetson hardware decoder (`nvv4l2decoder mjpeg=1` or `nvjpegdec`). Put each camera on its own USB port to keep 120 fps on both.
- **No hardware stereo sync.** Timestamps are good to a few ms. That is enough for gaze control. For precise stereo depth, add the Plan B CSI cameras later.

### CAD impact (tell the main session)
- The mount changes from Pi Cam v2 (25 x 23.862 mm, Ø2.2 holes on 21 x 12.5 mm) to the 25 x 25 mm Waveshare board. Its hole pattern is shown only in the product drawing, so **measure it on arrival**. Until then, make the rear-shell mount parametric, or use a 25.2 x 25.2 mm pocket with a press-fit lip and 2 x M2 clamp screws.
- Do not use the USB-C receptacle inside the eye. Use the SH1.0 4-pin header. Its cable exits as a Ø3–4 mm round bundle, so the FFC slot can become a Ø5 mm hole near the tilt axis.

## Plan B: Arducam B0472 kit (colour, native CSI, ISP)
Use it if colour or tight stereo sync becomes essential.
- Buy B0472 and use 2 of its 6 IMX219 cameras (74° diagonal FOV). Keep the other 4 as spares or for an overhead camera.
- Flash **JetPack 6.2 / L4T 36.4.3**, the version Arducam tested. Run `./install_full.sh -m imx219`, then test with `nvarguscamerasrc sensor-id=0/1` (see JETSON_SETUP.md).
- Remove each camera's case and check the module fits the 25 x 25 mm pocket.
- **Use the cable from the kit (30 cm, 15-to-22 pin).** The thinner 0.5 mm-pitch 22-pin end flexes better, so put it on the moving side if the connectors allow. Bend the FFC only about its own width axis (a roll, not a twist). Route it as a U-loop (service loop) through the pan axis with a radius of 10 mm or more, and clamp it on both sides of the moving joint so the connector never takes the flex. Pan ±35° works best as a "clock-spring" loop around the pan axis. Tilt ±25° works as a rolling U-loop. FFC vendors give no bend-cycle rating (e.g. https://www.dfrobot.com/product-2035.html calls it "repeated bending" without a number). Keep 2 spare cables, and treat the FFC as a wear part.
- Driver risk: if you upgrade JetPack, you must reinstall the matching Arducam driver.

## Plan C: one CSI camera + one USB camera
Not recommended. The cameras would differ, so stereo would be messy.

## Not possible
- A Pi Camera v2 straight into the AGX Orin. There is no connector for it, and the only adapter found comes in the B0472 kit.
- The Raspberry Pi Global Shutter Camera (C/CS mount). It is too large for the eye.
