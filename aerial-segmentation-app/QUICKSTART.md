# Quick Start Guide - 3 Minutes to Your First Analysis

## 🚀 Launch the App (2 commands)

```bash
cd /home/user/anthropics-claude-code/aerial-segmentation-app
./run_app.sh
```

**That's it!** The app will open in your browser at `http://localhost:8501`

---

## 📸 Get a Test Image

### Option 1: Use Google Earth (Recommended for testing)

1. Open [Google Earth](https://earth.google.com/) in your browser
2. Search for any development site or neighborhood
3. Zoom to show about 1-2 city blocks
4. Take a screenshot (Windows: Win+Shift+S, Mac: Cmd+Shift+4)
5. Save as `test_site.png`

### Option 2: Download a Sample

Use any aerial or satellite image you have, or search "aerial view development site" on Google Images.

---

## 🎯 First Analysis (1 minute)

1. **Upload Image**
   - Click "Browse files" in sidebar
   - Select your aerial image

2. **Basic Settings**
   - Site Name: `Test Site`
   - Pixel Size: `0.5` meters

3. **Done!**
   - View your composite runoff coefficient
   - See the color-coded segmentation
   - Check the surface type breakdown

---

## 🌧️ Calculate Runoff (Optional)

1. Check ✅ **"Calculate Peak Runoff"** in sidebar
2. Set rainfall intensity: `2.0` in/hr (typical storm)
3. View peak runoff estimates in the "Runoff Calculation" tab

---

## 💡 Understanding the Results

### Composite Runoff Coefficient (C)
- **0.15-0.30**: Natural/park land (low runoff)
- **0.30-0.50**: Residential area (moderate runoff)
- **0.50-0.70**: Commercial area (high runoff)
- **0.70-0.95**: Urban/industrial (very high runoff)

### Imperviousness
- Percentage of hard surfaces (buildings, pavement, water)
- **< 25%**: Low impact
- **25-60%**: Moderate impact
- **> 60%**: High impact (regulatory concern)

### Surface Colors in Map
- 🟥 **Dark Red**: Buildings/Roofs
- ⬛ **Dark Gray**: Pavement/Asphalt
- 🟩 **Green**: Grass/Lawn
- 🟢 **Dark Green**: Trees/Forest
- 🟫 **Brown**: Bare Soil
- 🟦 **Blue**: Water Bodies
- ⬜ **Light Gray**: Gravel

---

## 🎓 Example: Residential Development

**Typical Results:**
- Buildings: 20%
- Pavement: 15%
- Grass: 45%
- Trees: 20%

**Calculated:**
- Composite C: **0.38**
- Imperviousness: **35%**
- Peak Runoff (2 in/hr, 1 acre): **0.76 cfs**

This tells you:
- Moderate runoff potential
- Typical for suburban residential
- May need small detention pond

---

## 🛠️ Troubleshooting

### App won't start?
```bash
# Reinstall dependencies
venv/bin/pip install -r requirements.txt
```

### "Module not found" error?
```bash
# Make sure you're using the virtual environment
venv/bin/streamlit run app.py
```

### Segmentation looks wrong?
- Ensure image is aerial view (top-down)
- Check image quality (not too dark/blurry)
- Try a different image to verify

---

## ⚡ Pro Tips

1. **Best image quality**: High contrast, clear sky, no shadows
2. **Accurate pixel size**: Measure a known object (e.g., building width)
3. **Design storms**: Check local codes for rainfall intensity
4. **Verify results**: Compare similar sites, validate with field data

---

## 📋 What's Next?

- **Save your results**: Download the segmentation map
- **Run multiple sites**: Compare different development scenarios
- **Export data**: Copy the table for reports
- **Read the docs**: Check `USAGE_GUIDE.md` for advanced features

---

## 🆘 Need Help?

- Check `USAGE_GUIDE.md` for detailed instructions
- Review `README.md` for technical details
- Run `python test_calculator.py` to verify installation

---

**Ready to analyze your site? Just run `./run_app.sh` and drop in an aerial image!** 🌧️
