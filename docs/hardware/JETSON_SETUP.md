# Jetson AGX Orin setup — Prosthetic Eyes

## 0. Pick the software line
| Line | OS | ROS 2 | Notes |
|---|---|---|---|
| **JetPack 6.2.x (L4T 36.4.x)** — recommended | Ubuntu 22.04 | **Humble** (EOL May 2027) | Matches DESIGN.md. Arducam's AGX Orin CSI driver is tested on L4T 36.4.3 (https://arducam-doc.pages.dev/Nvidia-Jetson-Camera/Nvidia-Jetson-Orin-Series/NVIDIA-Jetson-AGX-Orin/Quick-Start-Guide/) |
| JetPack 7.2.x (L4T 39.2.x) | Ubuntu 24.04, kernel 6.8 | **Jazzy** (EOL May 2029) | JetPack 7.2 added Orin support (https://forums.developer.nvidia.com/t/jetpack-7-2-jetson-software-goes-agentic-with-jetson-linux-39-2/372060). Fine for the **USB camera path**. Arducam CSI driver support was not verified |

ROS EOL dates: https://docs.ros.org/en/jazzy/Releases.html, https://endoflife.date/ros-2.
**Humble reaches end of life in May 2027.** If the project runs past mid-2027, plan a move to JetPack 7.2 + Jazzy. The ROS packages are plain rclpy: they build and pass all 47 tests unchanged in the `ros:jazzy-ros-base` container (2026-12-22).

## 1. Check what is flashed
```bash
cat /etc/nv_tegra_release        # e.g. "# R36 (release), REVISION: 4.3" = JetPack 6.2
dpkg -l | grep nvidia-jetpack    # JetPack meta-package version
lsb_release -a                   # Ubuntu 22.04 (JP6) or 24.04 (JP7)
uname -r
```
If it is older than R36.4, re-flash with NVIDIA SDK Manager from an Ubuntu x86 host. Hold the Force Recovery button, connect USB-C, and select JetPack 6.2.x. Guide: https://docs.nvidia.com/jetson/agx-orin-devkit/user-guide/latest/howto.html

## 2. Power mode
```bash
sudo nvpmodel -q --verbose       # list modes; IDs are in /etc/nvpmodel.conf
sudo nvpmodel -m 0               # mode 0 = MAXN on the dev kit (confirm with -q)
sudo jetson_clocks               # pin clocks to max for latency tests
sudo jetson_clocks --show
sudo apt install -y python3-pip && sudo pip3 install -U jetson-stats   # 'jtop' monitor
```
The dev kit's MAXN is up to 60 W (https://jetson-tools.nvidia.com/powerestimator/userguide). Mode IDs differ by module and flash configuration, so always run `-q` first.

## 3. Install ROS 2 Humble (JetPack 6 / Ubuntu 22.04)
```bash
sudo apt update && sudo apt install -y locales software-properties-common curl
sudo locale-gen en_US en_US.UTF-8 && sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
sudo add-apt-repository universe
export ROS_APT_SOURCE_VERSION=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | grep -F "tag_name" | awk -F\" '{print $4}')
curl -L -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.$(. /etc/os-release && echo $VERSION_CODENAME)_all.deb"
sudo dpkg -i /tmp/ros2-apt-source.deb
sudo apt update && sudo apt install -y ros-humble-ros-base ros-dev-tools \
  ros-humble-usb-cam ros-humble-v4l2-camera ros-humble-image-transport-plugins \
  ros-humble-vision-msgs ros-humble-robot-state-publisher ros-humble-xacro \
  ros-humble-joint-state-publisher ros-humble-rqt-image-view
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
```
This follows the official steps at https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html. Re-check that page, since the apt-source method changes. On JetPack 7.2, replace `humble` with `jazzy`.

## 4. Cameras — recommended USB path (Waveshare OV9281 USB (A))
```bash
sudo apt install -y v4l-utils
v4l2-ctl --list-devices
v4l2-ctl -d /dev/video0 --list-formats-ext      # expect MJPG 1280x720 @120
```
Stable names: use `/dev/v4l/by-path/...` (fixed per physical USB port), or the udev rule below.

GStreamer test with hardware JPEG decode:
```bash
gst-launch-1.0 v4l2src device=/dev/eye_left io-mode=2 ! \
  image/jpeg,width=1280,height=720,framerate=120/1 ! \
  nvv4l2decoder mjpeg=1 ! nvvidconv ! 'video/x-raw,format=BGRx' ! fpsdisplaysink video-sink=xvimagesink sync=false
```
If `nvv4l2decoder mjpeg=1` fails on your release, use `jpegdec` (CPU) to test, then try `nvjpegdec`.

ROS 2 node (usb_cam):
```bash
ros2 run usb_cam usb_cam_node_exe --ros-args -r __ns:=/left_eye \
  -p video_device:=/dev/eye_left -p pixel_format:=mjpeg2rgb \
  -p image_width:=1280 -p image_height:=720 -p framerate:=120.0 \
  -p camera_name:=left_eye -p frame_id:=left_camera_optical_frame
```
Pixel-format names vary between usb_cam versions. Run `ros2 run usb_cam usb_cam_node_exe --ros-args -p pixel_format:=help`, or read the node's README.

Camera udev rule (`/etc/udev/rules.d/99-eye-cameras.rules`). The two cameras are identical, so match them by **USB port path**. Find the path with `udevadm info -a -n /dev/video0 | grep KERNELS`:
```
SUBSYSTEM=="video4linux", KERNELS=="1-2.1:1.0", ATTR{index}=="0", SYMLINK+="eye_left"
SUBSYSTEM=="video4linux", KERNELS=="1-2.2:1.0", ATTR{index}=="0", SYMLINK+="eye_right"
```
(The KERNELS values are placeholders. Replace them with your own.)

## 4b. Cameras — Plan B CSI path (Arducam B0472 IMX219)
```bash
cd ~ && wget https://github.com/ArduCAM/MIPI_Camera/releases/download/v0.0.3/install_full.sh
chmod +x install_full.sh && ./install_full.sh -m imx219 && sudo reboot
v4l2-ctl --list-devices
gst-launch-1.0 nvarguscamerasrc sensor-id=0 ! 'video/x-raw(memory:NVMM),width=1280,height=720,framerate=60/1' ! nvvidconv ! nveglglessink -e
gst-launch-1.0 nvarguscamerasrc sensor-id=1 ! 'video/x-raw(memory:NVMM),width=1280,height=720,framerate=60/1' ! nvvidconv ! nveglglessink -e
```
Source: Arducam AGX Orin quick start (link above). Check `v4l2-ctl --list-formats-ext` to confirm 720p60 is listed. Sensor IDs count up from silkscreen "camera0". The installer refuses L4T versions it does not know (https://forum.arducam.com/t/missing-arducam-driver-deb-package-for-jetson-agx-orin-l4t-35-6-3/9590), so stay on L4T 36.4.3 for this path. In ROS, use the Isaac ROS Argus camera or a GStreamer-based node.

## 5. Servo adapter
```bash
lsusb                      # find the adapter's VID:PID (often QinHeng 1a86:xxxx — CH340 = 7523, CH343 = 55d3)
dmesg | tail               # shows /dev/ttyUSB0 (ch341 driver) or /dev/ttyACM0 (cdc_acm, CH343)
sudo apt remove -y brltty  # Ubuntu 22.04's braille daemon can grab CH340 ports
sudo usermod -aG dialout $USER   # log out and back in
```
The USB chip on Waveshare Bus Servo Adapter (A) is **not stated** on its product page. Read it with `lsusb` and fill in the rule. `/etc/udev/rules.d/99-eye-servos.rules`:
```
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="55d3", SYMLINK+="eye_servos", MODE="0660", GROUP="dialout"
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="7523", SYMLINK+="eye_servos", MODE="0660", GROUP="dialout"
```
```bash
sudo udevadm control --reload-rules && sudo udevadm trigger
ls -l /dev/eye_servos
```
Lower USB latency, which matters for 1 Mbps request/response at 100+ Hz:
```bash
cat /sys/bus/usb-serial/devices/ttyUSB0/latency_timer 2>/dev/null   # ch341 may not expose it; FTDI does
```

Servo SDK test:
```bash
pip3 install pyserial
git clone https://github.com/ftservo/FTServo_Python.git
# edit the scscl/ping example: DEVICENAME='/dev/eye_servos', BAUDRATE=1000000, ID=1
python3 FTServo_Python/scscl/ping.py      # example paths may differ; see repo README
```
Remember: use the SCS series (`scscl`, **big-endian**), not `sms_sts`.

## 6. Overhead ground-truth camera
Plug the Logitech C270 into any USB port. It is UVC, so `v4l2-ctl` should list it. Run it with `usb_cam` in namespace `/overhead`. Calibrate with an AprilTag/ChArUco board on the table so ball and cup positions come out in table coordinates.

## 7. Quick health checklist
- [ ] `cat /etc/nv_tegra_release` shows R36.4.x (or R39.2.x on the JP7 line)
- [ ] `ros2 doctor` passes
- [ ] Both eye cameras show 120 fps MJPEG; `ros2 topic hz /left_eye/image_raw` reads 100 or more
- [ ] `/dev/eye_servos` exists; all 4 IDs answer ping at 1 Mbps
- [ ] `jtop` shows no thermal throttling during YOLO + 2 cameras
