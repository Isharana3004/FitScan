"""Pose detection: the only ML part. MediaPipe gives 33 landmarks + a body silhouette mask."""
import base64

import cv2
import mediapipe as mp
import numpy as np

_mp_pose = mp.solutions.pose
_mp_draw = mp.solutions.drawing_utils


def read_image(file_bytes, max_side=1280):
    """Decode uploaded bytes to a BGR image, shrinking very large photos."""
    arr = np.frombuffer(file_bytes, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not read that image. Try a JPG or PNG.")
    h, w = img.shape[:2]
    scale = max_side / max(h, w)
    if scale < 1:
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    return img


def detect(img_bgr):
    """Return (points, landmarks, mask) or (None, None, None) if no person found.

    points: {landmark_index: (x_px, y_px, visibility)}
    mask:   float array HxW, ~1 where the body is, ~0 for background
    """
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    with _mp_pose.Pose(
        static_image_mode=True, model_complexity=1, enable_segmentation=True
    ) as pose:
        res = pose.process(rgb)
    if not res.pose_landmarks:
        return None, None, None
    h, w = img_bgr.shape[:2]
    pts = {
        i: (lm.x * w, lm.y * h, lm.visibility)
        for i, lm in enumerate(res.pose_landmarks.landmark)
    }
    return pts, res.pose_landmarks, res.segmentation_mask


def draw_skeleton(img_bgr, landmarks):
    """Return a data-URI (base64 JPEG) of the photo with the skeleton drawn on it.

    A data-URI is embedded straight into the page, so it can't "expire" the way
    Streamlit's temporary media files can (that caused a broken-image icon).
    """
    out = img_bgr.copy()
    _mp_draw.draw_landmarks(out, landmarks, _mp_pose.POSE_CONNECTIONS)
    h, w = out.shape[:2]
    scale = 800 / max(h, w)
    if scale < 1:
        out = cv2.resize(out, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 88])
    if not ok:
        raise ValueError("Could not encode the preview image.")
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")