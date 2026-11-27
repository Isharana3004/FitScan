# FitScan

Upload a front photo, get approximate body measurements, a body shape, a diet plan and a weekly workout.

- **ML:** MediaPipe Pose (pre-trained, inference only): 33 landmarks + body silhouette.
- **Everything else:** geometry and rules (cm-per-pixel scaling, ellipse circumference, Mifflin-St Jeor, JSON meal/exercise banks).

## Run locally

```bash
python -m venv venv
venv\Scripts\activate        # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
```

Use Python 3.9-3.12 (MediaPipe doesn't support newer versions yet).

## Deploy free

Push to GitHub, then on share.streamlit.io choose the repo and `app.py` as the main file.
If the install fails, pick Python 3.11 under Advanced settings.

## Files

| File | Job |
|---|---|
| `app.py` | Streamlit UI |
| `pose.py` | MediaPipe landmarks + silhouette |
| `measure.py` | pixels to cm, circumference estimates |
| `shape.py` | body shape from ratios |
| `diet.py` | calories, macros, meal plan picker |
| `exercise.py` | weekly workout builder |
| `meals.json`, `exercises.json` | data banks |

## Limits

- One front photo: circumferences are estimates (about ±3-5 cm). Tune the constants at the top of `measure.py` and `shape.py` against a tape measure.
- No body-fat %. Not medical advice.
- Photos are processed in memory and not stored.
