"""Weekly workout plan from rules: body shape + goal + level + equipment + days/week."""

DAY_NAMES = {
    3: ["Mon", "Wed", "Fri"],
    4: ["Mon", "Tue", "Thu", "Fri"],
    5: ["Mon", "Tue", "Wed", "Thu", "Fri"],
}

# (title, muscle groups to hit). A group listed twice = two different exercises for it.
TEMPLATES = {
    3: [
        ("Full body A", ["legs", "chest", "back", "core"]),
        ("Full body B", ["glutes", "shoulders", "back", "core"]),
        ("Full body C", ["legs", "chest", "shoulders", "triceps"]),
    ],
    4: [
        ("Upper A", ["chest", "back", "shoulders", "biceps", "triceps"]),
        ("Lower A", ["legs", "glutes", "legs", "core"]),
        ("Upper B", ["shoulders", "chest", "back", "triceps", "biceps"]),
        ("Lower B", ["glutes", "legs", "glutes", "core"]),
    ],
    5: [
        ("Push", ["chest", "shoulders", "chest", "triceps"]),
        ("Pull", ["back", "back", "biceps", "core"]),
        ("Legs", ["legs", "glutes", "legs", "core"]),
        ("Upper", ["chest", "back", "shoulders", "biceps"]),
        ("Lower", ["glutes", "legs", "core", "glutes"]),
    ],
}

# Extra exercise per day to build proportion (not "fix" anything)
FOCUS = {
    "Pear": ["shoulders", "back"],
    "Inverted triangle": ["glutes", "legs"],
    "Rectangle": ["shoulders", "glutes"],
    "Hourglass": [],
}

CARDIO = {
    "gain": "1-2 easy sessions a week (20 min walk or cycle) so you don't burn off the surplus.",
    "lose": "3 sessions a week of 30 min brisk walking or cycling. Add one 10-15 min HIIT session if you're intermediate.",
    "maintain": "2 sessions a week, 30 min of anything you enjoy.",
}


def _eligible(exercises, level, equipment):
    pool = []
    for e in exercises:
        if equipment == "home" and e["equipment"] != "none":
            continue
        if level == "beginner" and e["level"] != "beginner":
            continue
        pool.append(e)
    # own level first, then (for gym users) machine/weights before bodyweight
    pool.sort(
        key=lambda e: (
            0 if e["level"] == level else 1,
            0 if (equipment == "gym" and e["equipment"] == "gym") else 1,
        )
    )
    return pool


def _pick(pool, group, used, offset):
    cands = [e for e in pool if e["group"] == group and e["name"] not in used]
    if not cands:
        return None
    e = cands[offset % len(cands)]
    used.add(e["name"])
    return e


def _prescription(e, goal, level):
    if e.get("timed"):
        return "3 x 30-45 sec"
    if e["group"] == "core":
        return "3 x 15-20"
    if goal == "gain":
        return "4 x 8-10" if level == "intermediate" else "3 x 10-12"
    if goal == "lose":
        return "3 x 12-15"
    return "3 x 10-12"


def build_weekly_plan(exercises, shape, goal, level, equipment, days):
    pool = _eligible(exercises, level, equipment)
    focus = FOCUS.get(shape, [])
    schedule = []
    for i, (title, groups) in enumerate(TEMPLATES[days]):
        used = set()
        rows = []
        day_groups = list(groups)
        if focus:
            day_groups.append(focus[i % len(focus)])
        for g in day_groups:
            e = _pick(pool, g, used, offset=i)
            if e:
                rows.append(
                    {"Exercise": e["name"], "Muscle": g, "Sets x reps": _prescription(e, goal, level)}
                )
        schedule.append({"day": DAY_NAMES[days][i], "title": title, "rows": rows})
    return {"schedule": schedule, "cardio": CARDIO[goal]}
