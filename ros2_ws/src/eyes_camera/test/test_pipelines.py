import os

from eyes_camera.pipelines import argus_pipeline, load_camera_info, uvc_mjpeg_pipeline

CFG = os.path.join(os.path.dirname(__file__), '..', 'config')


def test_uvc_pipeline_jetson_mono():
    p = uvc_mjpeg_pipeline('/dev/left_eye_cam', 1280, 720, 120)
    assert 'device=/dev/left_eye_cam' in p and 'framerate=120/1' in p
    assert 'nvv4l2decoder mjpeg=1' in p and 'format=GRAY8' in p and p.endswith('sync=false')


def test_uvc_pipeline_desktop_bgr():
    p = uvc_mjpeg_pipeline('/dev/video0', jetson=False, gray=False)
    assert 'jpegdec' in p and 'format=BGR' in p and 'nvv4l2decoder' not in p


def test_argus_pipeline():
    p = argus_pipeline(1, 1280, 720, 60)
    assert 'sensor-id=1' in p and 'framerate=60/1' in p


def test_camera_info_yaml():
    ci = load_camera_info(os.path.join(CFG, 'left_eye.yaml'))
    assert ci['width'] == 1280 and len(ci['k']) == 9 and len(ci['p']) == 12
