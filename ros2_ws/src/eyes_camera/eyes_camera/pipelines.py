"""GStreamer pipeline strings and camera_info loading (no ROS).

Default eye camera (DESIGN.md v0.2): Waveshare OV9281 1MP Mono USB Camera (A), UVC,
global shutter, MJPEG 1280x720 up to 120 fps. Plan B: IMX219 on CSI via nvarguscamerasrc.
"""
import yaml


def uvc_mjpeg_pipeline(device='/dev/left_eye_cam', width=1280, height=720, fps=120,
                       jetson=True, gray=True):
    """UVC MJPEG camera. On Jetson the JPEG decode runs on the hardware decoder
    (nvv4l2decoder mjpeg=1); elsewhere jpegdec. Output GRAY8 (mono) or BGR."""
    fmt = 'GRAY8' if gray else 'BGR'
    src = (f'v4l2src device={device} io-mode=2 ! '
           f'image/jpeg,width={width},height={height},framerate={fps}/1 ! ')
    if jetson:
        dec = ('nvv4l2decoder mjpeg=1 ! nvvidconv ! '
               + ('video/x-raw,format=GRAY8 ! ' if gray else
                  'video/x-raw,format=BGRx ! videoconvert ! video/x-raw,format=BGR ! '))
    else:
        dec = f'jpegdec ! videoconvert ! video/x-raw,format={fmt} ! '
    return src + dec + 'appsink drop=true max-buffers=1 sync=false'


def argus_pipeline(sensor_id=0, width=1280, height=720, fps=60, flip=0, gray=False):
    """Plan B: CSI camera (IMX219) through the Jetson ISP (nvarguscamerasrc)."""
    out = ('video/x-raw,format=GRAY8 ! ' if gray else
           'video/x-raw,format=BGRx ! videoconvert ! video/x-raw,format=BGR ! ')
    return (
        f'nvarguscamerasrc sensor-id={sensor_id} ! '
        f'video/x-raw(memory:NVMM),width={width},height={height},framerate={fps}/1,format=NV12 ! '
        f'nvvidconv flip-method={flip} ! ' + out
        + 'appsink drop=true max-buffers=1 sync=false'
    )


def load_camera_info(path):
    """Read a ROS camera_calibration yaml into a plain dict."""
    with open(path) as f:
        d = yaml.safe_load(f)
    return {
        'width': d['image_width'],
        'height': d['image_height'],
        'distortion_model': d.get('distortion_model', 'plumb_bob'),
        'd': d['distortion_coefficients']['data'],
        'k': d['camera_matrix']['data'],
        'r': d['rectification_matrix']['data'],
        'p': d['projection_matrix']['data'],
    }
