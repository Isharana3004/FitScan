"""Calories, macros and meal plan. Rules only, no ML."""

ACTIVITY = {
    "Sedentary (desk job, little exercise)": 1.2,
    "Light (1-3 workouts/week)": 1.375,
    "Moderate (3-5 workouts/week)": 1.55,
    "Very active (6-7 workouts/week)": 1.725,
}
ADJUST_KCAL = {"gain": 400, "lose": -400, "maintain": 0}
PROTEIN_G_PER_KG = {"gain": 1.8, "lose": 2.0, "maintain": 1.6}


def bmi(weight_kg, height_cm):
    return weight_kg / (height_cm / 100) ** 2


def bmr(sex, weight_kg, height_cm, age):
    """Mifflin-St Jeor."""
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    return base + (5 if sex == "Male" else -161)


def tdee(sex, weight_kg, height_cm, age, activity_factor):
    return bmr(sex, weight_kg, height_cm, age) * activity_factor


def target_calories(tdee_kcal, goal, sex):
    target = tdee_kcal + ADJUST_KCAL[goal]
    floor = 1500 if sex == "Male" else 1200  # never recommend below this
    return round(max(target, floor))


def macros(kcal, weight_kg, goal):
    protein_g = weight_kg * PROTEIN_G_PER_KG[goal]
    fat_g = 0.25 * kcal / 9
    carbs_g = max((kcal - protein_g * 4 - fat_g * 9) / 4, 0)
    return {"protein_g": round(protein_g), "fat_g": round(fat_g), "carbs_g": round(carbs_g)}


def pick_meal_plan(meals, diet_type, kcal):
    """meals = parsed meals.json. Returns (tier_kcal, list_of_meals) for the nearest tier."""
    tiers = sorted(int(k) for k in meals[diet_type])
    tier = min(tiers, key=lambda t: abs(t - kcal))
    return tier, meals[diet_type][str(tier)]
