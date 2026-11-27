import json
from pathlib import Path

import pandas as pd
import streamlit as st

from diet import ACTIVITY, bmi, macros, pick_meal_plan, target_calories, tdee
from exercise import build_weekly_plan
from measure import compute_measurements
from pose import detect, draw_skeleton, read_image
from shape import classify_shape

BASE = Path(__file__).parent
GOALS = {"Gain muscle / weight": "gain", "Lose fat": "lose", "Maintain": "maintain"}


@st.cache_data
def load_json(name):
    return json.loads((BASE / name).read_text(encoding="utf-8"))


st.set_page_config(page_title="FitScan", page_icon="🏋️", layout="wide")
st.markdown(
    "<style>.stDeployButton, .stAppDeployButton, "
    "[data-testid='stAppDeployButton'] {display: none !important;}</style>",
    unsafe_allow_html=True,
)
st.title("FitScan: body shape, diet and workout planner")
st.caption(
    "Estimates only, not medical advice. Photos are processed in memory and not stored. "
    "Check with a doctor or trainer if you have injuries or health conditions."
)

# ---------- Sidebar inputs ----------
with st.sidebar:
    st.header("Your details")
    height = st.number_input("Height (cm)", 120, 220, 170)
    weight = st.number_input("Weight (kg)", 30.0, 200.0, 65.0, step=0.5)
    age = st.number_input("Age", 18, 80, 21)
    sex = st.selectbox("Sex (used for the calorie formula)", ["Male", "Female"])
    goal_label = st.selectbox("Goal", list(GOALS))
    activity_label = st.selectbox("Activity level", list(ACTIVITY))
    diet_label = st.selectbox("Diet preference", ["Vegetarian", "Non-vegetarian"])
    level = st.selectbox("Training experience", ["beginner", "intermediate"])
    equipment = st.selectbox("Equipment", ["home", "gym"])
    days = st.selectbox("Workout days per week", [3, 4, 5])

goal = GOALS[goal_label]
diet_type = "veg" if diet_label == "Vegetarian" else "nonveg"

# ---------- Photo ----------
st.subheader("1. Upload a photo")
st.write(
    "Full body, head to heels, facing the camera, standing straight with arms slightly away "
    "from your sides. Fitted clothes, plain background, camera at waist height, a few metres away."
)
photo = st.file_uploader("Front photo", type=["jpg", "jpeg", "png"])
if st.button("Analyze photo", type="primary"):
    if photo is None:
        st.warning("Upload a photo first.")
    else:
        try:
            img = read_image(photo.getvalue())
            pts, landmarks, mask = detect(img)
            if pts is None:
                st.error("No person detected. Try a clearer, full-body photo.")
            else:
                m = compute_measurements(pts, mask, height)
                shape_name, ratios = classify_shape(
                    m["shoulder_cm"], m["width_cm"]["waist"], m["width_cm"]["hip"], sex
                )
                st.session_state["body"] = {
                    "annotated": draw_skeleton(img, landmarks),
                    "measures": m,
                    "shape": shape_name,
                    "ratios": ratios,
                    "height_used": height,
                }
        except ValueError as e:
            st.error(str(e))

body = st.session_state.get("body")
shape_name = body["shape"] if body else "Not analyzed"

tab_body, tab_diet, tab_work = st.tabs(["Body", "Diet", "Workout"])

# ---------- Body tab ----------
with tab_body:
    if not body:
        st.info("Upload a photo and click Analyze to see your measurements.")
    else:
        if body["height_used"] != height:
            st.warning("You changed your height. Click Analyze again to rescale the measurements.")
        m = body["measures"]
        rows = [
            ("Shoulder width", m["shoulder_cm"]),
            ("Torso length", m["torso_cm"]),
            ("Arm length", m["arm_cm"]),
            ("Leg length (hip to ankle)", m["leg_cm"]),
            ("Chest (approx)", m["circ_cm"]["chest"]),
            ("Waist (approx)", m["circ_cm"]["waist"]),
            ("Hips (approx)", m["circ_cm"]["hip"]),
        ]
        # Everything centered in the middle column
        _, mid, _ = st.columns([1, 2, 1])
        with mid:
            st.markdown(
                '<div style="text-align:center">'
                f'<img src="{body["annotated"]}" alt="Detected pose" '
                'style="max-width:100%; max-height:520px; border-radius:8px;">'
                '<p style="opacity:0.6; margin-top:6px;">Detected pose</p>'
                "</div>",
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<h2 style="text-align:center">Body shape: {body["shape"]}</h2>',
                unsafe_allow_html=True,
            )
            st.dataframe(
                pd.DataFrame(
                    {
                        "Measurement": [r[0] for r in rows],
                        "cm": [round(r[1], 1) for r in rows],
                        "inches": [round(r[1] / 2.54, 1) for r in rows],
                    }
                ),
                hide_index=True,
            )
            st.caption(
                f"Shoulder:hip ratio {body['ratios']['shoulder_to_hip']}, "
                f"waist:hip ratio {body['ratios']['waist_to_hip']}. "
                "Circumferences are estimated from one front photo, so expect roughly ±3-5 cm."
            )
            for w in m["warnings"]:
                st.warning(w)

# ---------- Diet tab ----------
with tab_diet:
    b = bmi(weight, height)
    t = tdee(sex, weight, height, age, ACTIVITY[activity_label])
    target = target_calories(t, goal, sex)
    mac = macros(target, weight, goal)

    if b < 18.5 and goal == "lose":
        st.warning("Your BMI is under 18.5. Losing weight isn't advisable. Consider 'Maintain' or 'Gain'.")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("BMI", f"{b:.1f}")
    c2.metric("Maintenance kcal", round(t))
    c3.metric("Target kcal", target)
    c4.metric("Protein", f"{mac['protein_g']} g")
    c5.metric("Carbs / Fat", f"{mac['carbs_g']} / {mac['fat_g']} g")

    tier, plan = pick_meal_plan(load_json("meals.json"), diet_type, target)
    st.subheader("Sample day of eating")
    st.dataframe(
        pd.DataFrame(plan).rename(columns={"meal": "Meal", "items": "What to eat", "kcal": "kcal"}),
        hide_index=True,
    )
    st.caption(
        f"Closest plan is the {tier} kcal template (total ≈ {sum(p['kcal'] for p in plan)} kcal). "
        f"Your target is {target} kcal, so scale portions up or down a little. "
        "Adjust after 2-3 weeks based on how your weight actually changes."
    )

# ---------- Workout tab ----------
with tab_work:
    if not body:
        st.info("No photo analyzed yet, so this is a balanced plan. Analyze a photo to tailor it to your shape.")
    result = build_weekly_plan(load_json("exercises.json"), shape_name, goal, level, equipment, days)
    st.write(f"Focus: **{shape_name}**, goal: **{goal_label}**, {days} days/week, {equipment}, {level}.")
    for d in result["schedule"]:
        st.subheader(f"{d['day']}: {d['title']}")
        st.dataframe(pd.DataFrame(d["rows"]), hide_index=True)
    st.markdown(f"**Cardio:** {result['cardio']}")
    st.caption(
        "Shape-based focus builds proportion, it doesn't 'fix' anything. "
        "Spot-reducing fat from one body part isn't possible. Add weight or reps gradually each week."
    )