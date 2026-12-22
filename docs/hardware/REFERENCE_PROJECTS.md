# Reference projects — Prosthetic Eyes

## Image 2 (identified)
**Ikkalebob (Will Cogley) — "Simplified 3D Printed Animatronic Dual Eye Mechanism", Instructables 2019.**
https://www.instructables.com/Simplified-3D-Printed-Animatronic-Dual-Eye-Mechani/
It uses 6 SG90 servos, both eyes linked for X and Y, 4 eyelids, M2/M3 hardware and an Arduino Uno with a PCA9685.
Our design keeps its idea of a compact frame with a servo under each eye. It drops the linkages and eyelids, and gives each eye its own direct-drive pan/tilt so the servo angle equals the gaze angle.

## Image 1 (not identified)
Target: a 3D-printed dual eye with a one-piece silver/grey glasses-shaped front frame (two rings joined by a bridge, tabs below each ring). It has blue painted irises, a grey upper-eyelid shell inside each ring, an SG90 mounted vertically under each eye, and a third SG90 on the left side.

**Result: no confident match found.** Searches covered Instructables, MakerWorld, Thingiverse (via search engines), PCBWay, Hackaday and Make. Direct page fetches from MakerWorld and Instructables were blocked (HTTP 403, or title only), so these candidates could not be checked visually.

| Candidate | Link | Why it might match | Confidence |
|---|---|---|---|
| ManlyMorgan — "Animatronic Eyes (Double and Single, 3D Printed, Compact, With Arduino)" | https://www.instructables.com/Animatronic-Eyes-Double-and-Single-Fully-3D-Printe ; MakerWorld https://makerworld.com/models/1217039 ; GitHub https://github.com/ManlyMorgan/Animatronic-Eye | Compact double-eye version with SG90-class servos (3 per eye listed) | Low |
| Daniel Yordanov — "Animatronic Eyes", PCBWay, Jan 2026 | https://www.pcbway.com/project/shareproject/Animatronic_Eyes_d2ecc88f.html | 4 micro servos (X, Y, 2 lids), store-bought doll eyes (could be blue) | Low |
| MakerWorld — "Big Animatronic Eyes (4 servos)" | https://makerworld.com/en/models/2660483-big-animatronic-eyes-4-servos | One servo per eye plus lids, paper-clip linkages | Low |
| Ikkalebob — "DIY Compact 3D Printed Animatronic Eye Mechanism" (2019) | https://www.instructables.com/DIY-Compact-3D-Printed-Animatronic-Eye-Mechanism | Same author family, snap-in eyes, lids | Low (style differs: no glasses frame) |
| Thingiverse wink-capable compact eye | https://www.thingiverse.com/thing:2668124 | Compact eye with separate lids | Low |
| Rynnat — project-eye (CadQuery, 3x SG90) | https://github.com/Rynnat/project-eye | 3 SG90 servos (matches the count), eyelids | Low (single eye) |
| MakerWorld "Big Animatronic Eyes (4 servos)": checked visually | (above) | — | **No**: black boxy frames, no glasses frame |
| Ikkalebob "3D Printed Animatronic Eye Mechanism on the Cheap": checked visually | https://www.instructables.com/3D-Printed-Animatronic-Eye-Mechanism-on-the-Cheap/ | — | **No**: single eye |
| Tioh — "Movable eyes for the ping pong ball with eyelid" (Thingiverse search hit, thumbnail did not load) | https://www.thingiverse.com/thing:217178 | 40 mm ping-pong eyes with eyelid shells, similar eye size | Low, unchecked |
| kakiemon — "animatronic eye mechanics with adjustable eye distance" (Thingiverse search hit, thumbnail did not load) | https://www.thingiverse.com/thing:4058084 | Dual eye, adjustable spacing | Low, unchecked |

Next step for the user: run a reverse image search (Google Lens or Bing Visual Search) on image 1. That is the fastest way to find it. The project does not depend on image 1: our CAD is original.

## Other useful references
- Pollen Robotics **AmazingHand** uses 8x SCS0009 driven by a Waveshare bus servo driver from Python. It proves our servo + adapter pairing works. https://github.com/pollen-robotics/AmazingHand
- Feetech official SDK (SCS/STS): https://github.com/ftservo/FTServo_Python
- Hackaday write-up of the Ikkalebob eye: https://hackaday.com/2023/02/15/realistic-animatronic-eyes-are-an-easy-diy-build
