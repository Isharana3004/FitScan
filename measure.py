"""Pixels -> centimetres. Pure geometry, no ML.

Idea: the user gives their real height, we compare it with their height in pixels
to get cm-per-pixel. Lengths come from landmark distances. Widths at chest/waist/hip
come from the silhouette mask, and circumference is estimated by treating the
cross-section as an ellipse (front width + an assumed depth/width ratio).
"""
import math

import numpy as np

# MediaPipe landmark indices
NOSE = 0
L_SH, R_SH = 11, 12
L_EL, R_EL = 13, 14
L_WR, R_WR = 15, 16
L_HIP, R_HIP = 23, 24
L_KN, R_KN = 25, 26
L_AN, R_AN = 27, 28
L_HEEL, R_HEEL = 29, 30

REQUIRED = [NOSE, L_SH, R_SH, L_HIP, R_HIP, L_KN, R_KN, L_AN, R_AN, L_HEEL, R_HEEL]

# Tunable constants (calibrate with a few real photos + a tape measure)
NOSE_FRAC = 0.92          # nose tip sits at ~92% of standing height
SHOULDER_FACTOR = 1.15    # landmark-to-landmark width -> visible shoulder width
DEPTH_RATIO = {"chest": 0.68, "waist": 0.70, "hip": 0.72}  # front-to-back depth / side-to-side width
# Where to read silhouette width: fraction of the way from shoulder line down to hip line
ROW_POS = {"chest": 0.30, "waist": 0.68, "hip": 1.10}


def _dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def _row_width(mask, y, cx, thresh=0.5):
    """Median width (px) of the body run that contains/near x=cx, over a few rows around y."""
    h, w = mask.shape[:2]
    widths = []
    for yy in range(int(y) - 4, int(y) + 5):
        yy = min(max(yy, 0), h - 1)
        row = mask[yy] > thresh
        idx = np.flatnonzero(row)
        if idx.size == 0:
            continue
        x = int(min(max(cx, 0), w - 1))
        if not row[x]:
            x = int(idx[np.argmin(np.abs(idx - x))])  # nearest body pixel
        left = x
        while left > 0 and row[left - 1]:
            left -= 1
        right = x
        while right < w - 1 and row[right + 1]:
            right += 1
        widths.append(right - left + 1)
    return float(np.median(widths)) if widths else None


def ellipse_circumference(width_cm, depth_ratio):
    """Ramanujan's approximation. a, b are the ellipse semi-axes."""
    a = width_cm / 2
    b = a * depth_ratio
    h = ((a - b) ** 2) / ((a + b) ** 2)
    return math.pi * (a + b) * (1 + 3 * h / (10 + math.sqrt(4 - 3 * h)))


def compute_measurements(pts, mask, height_cm):
    missing = [i for i in REQUIRED if pts[i][2] < 0.5]
    if missing:
        raise ValueError(
            "Couldn't see your full body clearly (head to heels). "
            "Retake the photo with everything in frame."
        )

    heel_y = (pts[L_HEEL][1] + pts[R_HEEL][1]) / 2
    px_height = (heel_y - pts[NOSE][1]) / NOSE_FRAC
    if px_height <= 0:
        raise ValueError("Pose looks cropped or upside down. Stand upright, full body in frame.")
    scale = height_cm / px_height  # cm per pixel

    sh_y = (pts[L_SH][1] + pts[R_SH][1]) / 2
    hip_y = (pts[L_HIP][1] + pts[R_HIP][1]) / 2
    torso_px = hip_y - sh_y
    if torso_px <= 0:
        raise ValueError("Couldn't find a clear torso. Stand upright facing the camera.")
    cx = float(np.mean([pts[i][0] for i in (L_SH, R_SH, L_HIP, R_HIP)]))

    widths = {}
    for name, frac in ROW_POS.items():
        w_px = _row_width(mask, sh_y + frac * torso_px, cx)
        if w_px is None:
            raise ValueError("Couldn't find your silhouette. Use a plain background.")
        widths[name] = w_px * scale
    circ = {k: ellipse_circumference(widths[k], DEPTH_RATIO[k]) for k in widths}

    shoulder_px = _dist(pts[L_SH], pts[R_SH])
    mid_sh = ((pts[L_SH][0] + pts[R_SH][0]) / 2, sh_y)
    mid_hip = ((pts[L_HIP][0] + pts[R_HIP][0]) / 2, hip_y)
    arm_px = (
        _dist(pts[L_SH], pts[L_EL]) + _dist(pts[L_EL], pts[L_WR])
        + _dist(pts[R_SH], pts[R_EL]) + _dist(pts[R_EL], pts[R_WR])
    ) / 2
    leg_px = (
        _dist(pts[L_HIP], pts[L_KN]) + _dist(pts[L_KN], pts[L_AN])
        + _dist(pts[R_HIP], pts[R_KN]) + _dist(pts[R_KN], pts[R_AN])
    ) / 2

    warnings = []
    if widths["waist"] > widths["hip"] * 1.25:
        warnings.append(
            "Waist reads wider than hips. Your arms may be touching your body. "
            "Stand with arms slightly away from your sides."
        )
    if abs(pts[L_SH][1] - pts[R_SH][1]) > 0.1 * shoulder_px:
        warnings.append("Shoulders look tilted. Stand level and face the camera straight on.")
    if shoulder_px < 0.55 * torso_px:
        warnings.append("You may not be facing the camera. Turn to face it directly.")

    return {
        "scale_cm_per_px": scale,
        "shoulder_cm": shoulder_px * scale * SHOULDER_FACTOR,
        "torso_cm": _dist(mid_sh, mid_hip) * scale,
        "arm_cm": arm_px * scale,
        "leg_cm": leg_px * scale,
        "width_cm": widths,
        "circ_cm": circ,
        "warnings": warnings,
    }
