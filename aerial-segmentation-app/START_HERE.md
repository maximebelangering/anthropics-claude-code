# 👋 START HERE - Aerial Runoff Calculator

## What Does This App Do?

Drop in an aerial image → Get instant runoff analysis for stormwater management!

**Perfect for:**
- Civil engineers doing site development
- Stormwater management planning
- Environmental impact assessments
- Calculating imperviousness for permits

---

## 🚀 How to Run (30 seconds)

### Step 1: Open Terminal
Navigate to this directory (you're probably already here!)

### Step 2: Run the App
```bash
./run_app.sh
```

### Step 3: Open Browser
App opens automatically at: `http://localhost:8501`

### Step 4: Upload & Analyze
- Click "Browse files"
- Select any aerial image
- Get instant results!

---

## 🎯 Your First Analysis (2 minutes)

### Get a Test Image:
1. Go to Google Earth: https://earth.google.com/
2. Search for any neighborhood or development
3. Take a screenshot
4. Save as `my_site.png`

### Analyze It:
1. Run `./run_app.sh`
2. Upload `my_site.png`
3. Set pixel size: `0.5` meters
4. View results!

**You'll see:**
- Runoff coefficient (e.g., C = 0.45)
- Surface type breakdown (% buildings, grass, etc.)
- Color-coded segmentation map
- Imperviousness percentage

---

## 📊 What You Get

### Composite Runoff Coefficient (C)
The weighted average that tells you how much rainfall becomes runoff:
- **Low (0.15-0.30)**: Mostly natural/green space
- **Medium (0.30-0.50)**: Residential
- **High (0.50-0.70)**: Commercial
- **Very High (0.70+)**: Heavy urban/industrial

### Surface Breakdown
Automatic detection of:
- Buildings & roofs
- Pavement & asphalt
- Grass & lawns
- Trees & vegetation
- Bare soil
- Water bodies
- Gravel areas

### Peak Runoff (Optional)
Using the Rational Method (Q = CiA):
- Input: rainfall intensity
- Output: peak flow in cfs, gpm, m³/s, L/s
- Perfect for sizing detention ponds

---

## 💡 Example Results

**Site:** Suburban residential neighborhood (1 acre)

**Surface Distribution:**
- Buildings: 20%
- Pavement: 15%
- Grass: 50%
- Trees: 15%

**Calculated:**
- **Composite C = 0.38**
- **Imperviousness = 35%**
- **Peak Runoff (2 in/hr storm) = 0.76 cfs**

**Interpretation:**
- Moderate runoff potential
- Typical for residential development
- May need small detention feature
- Meets most local stormwater requirements

---

## 📁 Files You Need to Know

| File | Purpose |
|------|---------|
| `run_app.sh` | **START HERE** - Launches the app |
| `QUICKSTART.md` | 3-minute quick start guide |
| `USAGE_GUIDE.md` | Detailed user manual |
| `README.md` | Technical documentation |
| `app.py` | The web application |
| `test_calculator.py` | Test the calculations work |

---

## ⚡ Quick Tips

### Best Results:
- ✅ Use clear, high-contrast aerial images
- ✅ Top-down view (not oblique)
- ✅ Recent imagery showing current conditions
- ✅ Good lighting (no heavy shadows)

### Pixel Size:
- Google Earth screenshot: **0.5 m**
- Drone imagery: **0.05-0.1 m**
- Satellite imagery: **0.3-1.0 m**
- Measure a known object to verify!

### Design Storms:
Check your local codes, but typical values:
- **2-year storm**: 2.0 in/hr
- **5-year storm**: 3.0 in/hr
- **10-year storm**: 4.0 in/hr
- **100-year storm**: 6.0+ in/hr

---

## 🎓 Understanding Your Results

### If Composite C is:
- **< 0.30**: Very green site, minimal runoff impact
- **0.30-0.50**: Balanced development, moderate runoff
- **0.50-0.70**: Heavy development, need stormwater BMPs
- **> 0.70**: Urban site, detention/retention required

### If Imperviousness is:
- **< 25%**: Low impact development
- **25-40%**: Moderate impact, typical residential
- **40-60%**: High impact, commercial/dense residential
- **> 60%**: Very high impact, may trigger regulations

---

## 🆘 Troubleshooting

### Installation issues?
```bash
venv/bin/pip install -r requirements.txt
```

### App won't start?
```bash
# Make sure you're in the right directory
cd /home/user/anthropics-claude-code/aerial-segmentation-app

# Use the launcher
./run_app.sh
```

### Segmentation looks wrong?
- Ensure your image is aerial/satellite view (top-down)
- Check that it's not too dark or blurry
- Try the checkbox "Use Simple Segmentation"

---

## 🎉 Ready to Go!

Just run:
```bash
./run_app.sh
```

Then drag and drop an aerial image and see the magic happen! 🌧️

---

**Questions?** Check the other guides:
- Quick start: `QUICKSTART.md`
- Detailed guide: `USAGE_GUIDE.md`
- Technical docs: `README.md`
