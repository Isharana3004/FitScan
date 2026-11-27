"""Body shape from ratios. Thresholds are rough placeholders: tune them with real photos."""

# shoulder / hip width ratio cut-offs, per sex
THRESHOLDS = {
    "Male": {"inverted": 1.40, "pear": 1.20},
    "Female": {"inverted": 1.20, "pear": 1.00},
}
HOURGLASS_WAIST_HIP = 0.78  # waist width / hip width at or below this = defined waist


def classify_shape(shoulder_cm, waist_width_cm, hip_width_cm, sex):
    sh_hip = shoulder_cm / hip_width_cm
    waist_hip = waist_width_cm / hip_width_cm
    t = THRESHOLDS.get(sex, THRESHOLDS["Female"])

    if sh_hip >= t["inverted"]:
        name = "Inverted triangle"
    elif sh_hip <= t["pear"]:
        name = "Pear"
    elif waist_hip <= HOURGLASS_WAIST_HIP:
        name = "Hourglass"
    else:
        name = "Rectangle"
    return name, {"shoulder_to_hip": round(sh_hip, 2), "waist_to_hip": round(waist_hip, 2)}
