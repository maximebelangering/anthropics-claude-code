# Aerial Runoff Calculator - Usage Guide

## Quick Start

### Option 1: Automated Setup (Linux/Mac)

```bash
./quick_start.sh
```

This script will:
- Create a virtual environment
- Install all dependencies
- Run the test suite
- Provide instructions to start the app

### Option 2: Manual Setup

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # Linux/Mac
# OR
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt

# Run tests
python test_calculator.py

# Start the web app
streamlit run app.py
```

## Using the Web Application

### Step 1: Launch the App

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`

### Step 2: Upload Your Image

1. Click "Browse files" in the sidebar
2. Select an aerial or satellite image of your site
3. Supported formats: JPG, PNG, TIFF

**Image Requirements:**
- Aerial or satellite view (top-down perspective)
- Clear visibility of ground surfaces
- RGB color image
- Recommended resolution: 1000x1000 pixels or higher

### Step 3: Configure Settings

#### Site Information
- **Site Name**: Enter a descriptive name for your project
- **Pixel Size (meters)**: Physical size each pixel represents
  - For high-res drone imagery: 0.05 - 0.1 m
  - For satellite imagery: 0.3 - 1.0 m
  - For Google Earth screenshots: estimate based on scale

**Tip**: To determine pixel size:
1. Measure a known object in the image (e.g., building width)
2. Count the pixels
3. Divide: pixel_size = actual_size_m / pixel_count

#### Runoff Calculation (Optional)
- **Enable "Calculate Peak Runoff"**: Check this box
- **Rainfall Intensity**: Enter design storm intensity in inches/hour
  - 2-year storm: ~2.0 in/hr
  - 5-year storm: ~3.0 in/hr
  - 10-year storm: ~4.0 in/hr
  - 100-year storm: ~6.0+ in/hr
  - (Values vary by location - check local IDF curves)

#### Segmentation Method
- **Use Simple Segmentation**: Recommended for first-time users
  - Fast, no training required
  - Works well for typical aerial imagery
  - Color-based classification

- **Uncheck for Deep Learning**: Requires trained model weights
  - Higher accuracy
  - Better for complex scenes
  - Needs `models/aerial_segmentation.pth`

### Step 4: Review Results

The app provides four tabs:

#### 📊 Overview Tab
- **Key Metrics**:
  - Composite Runoff Coefficient (C): Weighted average for entire site
  - Imperviousness: % of impervious surfaces
  - Pervious Coverage: % of pervious surfaces
- **Total Area**: Displayed in m² and acres
- **Surface Distribution**: Table showing each surface type
- **Pie Chart**: Visual breakdown of surface percentages

#### 🗺️ Segmentation Map Tab
- **Original Image**: Your uploaded image
- **Segmented Overlay**: Color-coded surface types overlaid
- **Download Button**: Save the segmentation visualization

#### 📈 Detailed Analysis Tab
- Expandable sections for each surface type
- Individual statistics per surface:
  - Runoff coefficient
  - Pixel count
  - Area percentage
  - Physical area (m² and acres)
  - Color indicator

#### 💧 Runoff Calculation Tab
- **Peak Runoff Estimates** (if enabled):
  - Cubic feet per second (cfs)
  - Gallons per minute (gpm)
  - Cubic meters per second (m³/s)
  - Liters per second (L/s)
- **Calculation Details**: Shows the Rational Method formula and values
- **About Section**: Explains the methodology

## Interpreting Results

### Composite Runoff Coefficient (C)

The composite C value is a weighted average based on surface distribution:

- **C < 0.30**: Low runoff, highly pervious site (mostly vegetation)
- **C = 0.30-0.50**: Moderate runoff, mixed development
- **C = 0.50-0.70**: High runoff, significant impervious coverage
- **C > 0.70**: Very high runoff, heavily developed site

### Imperviousness

Percentage of impervious surfaces (buildings, pavement, water):

- **< 10%**: Natural/undeveloped
- **10-25%**: Low-density residential
- **25-40%**: Medium-density residential
- **40-60%**: High-density residential/light commercial
- **> 60%**: Commercial/industrial

### Typical Site Examples

#### Low-Density Residential
- Buildings: 15%
- Pavement: 10%
- Grass: 50%
- Trees: 25%
- **Composite C**: ~0.30
- **Imperviousness**: ~25%

#### Commercial Development
- Buildings: 35%
- Pavement: 40%
- Grass: 15%
- Trees: 10%
- **Composite C**: ~0.70
- **Imperviousness**: ~75%

## Programmatic Usage

### Basic Example

```python
from PIL import Image
import numpy as np
from segmentation_model import get_simple_predictions
from runoff_calculator import RunoffCalculator

# Load image
image = Image.open("site.jpg").convert('RGB')
image_np = np.array(image)

# Segment image
mask = get_simple_predictions(image_np)

# Calculate runoff
calculator = RunoffCalculator()
df, summary = calculator.generate_report(mask, pixel_size_m=0.5)

print(f"Composite C: {summary['composite_runoff_coefficient']:.3f}")
```

### Advanced Example with Peak Runoff

```python
from runoff_calculator import RunoffCalculator
import numpy as np

# Assuming you have a segmentation mask
calculator = RunoffCalculator()

# Generate report
df, summary = calculator.generate_report(
    mask,
    pixel_size_m=0.3,
    site_name="Development Site A"
)

# Calculate peak runoff for 10-year storm
runoff = calculator.estimate_peak_runoff(
    composite_c=summary['composite_runoff_coefficient'],
    area_acres=summary['total_area_acres'],
    rainfall_intensity_in_hr=4.0  # 10-year storm
)

print(f"Peak Runoff: {runoff['peak_runoff_cfs']:.2f} cfs")
```

## Best Practices

### Image Selection
1. **Use high-quality aerial imagery**
   - Clear, well-lit conditions
   - Minimal cloud cover or shadows
   - Recent imagery (current site conditions)

2. **Consistent perspective**
   - Nadir (directly overhead) is best
   - Avoid oblique angles
   - Minimal distortion

3. **Appropriate scale**
   - Site should fill most of the image
   - Include entire drainage area
   - Avoid excessive zoom

### Accuracy Tips

1. **Verify pixel size**
   - Use known reference objects
   - Check against imagery metadata
   - Conservative estimates are safer

2. **Review segmentation**
   - Check if colors match surface types
   - Dark shadows may be misclassified
   - Manual verification recommended

3. **Site-specific coefficients**
   - Default C values are typical ranges
   - Adjust for local conditions if needed
   - Consider soil type and slope

4. **Rational Method limitations**
   - Best for areas < 200 acres
   - Assumes uniform rainfall
   - Peak flow only (not volume or duration)

### Quality Control

Before using results for design:

- [ ] Visual inspection of segmentation
- [ ] Verify total area matches expectations
- [ ] Cross-check with GIS data if available
- [ ] Compare C value with similar sites
- [ ] Validate with field observations
- [ ] Consult with licensed engineer

## Troubleshooting

### "Module not found" error
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Segmentation looks incorrect
- Try adjusting the image brightness/contrast
- Ensure image is RGB (not grayscale)
- Check that image is aerial view (not street-level)
- Consider trying different segmentation method

### Runoff coefficient seems wrong
- Verify pixel size is correct
- Check that surface types are classified correctly
- Ensure entire drainage area is included
- Review individual surface percentages

### Performance issues
- Reduce image size (resize to 1000-2000 pixels)
- Use "Simple Segmentation" mode
- Close other applications
- Check available RAM

## Application Scenarios

### Pre-Development Analysis
1. Upload current site aerial image
2. Calculate existing runoff coefficient
3. Document baseline conditions
4. Use for environmental impact assessment

### Post-Development Planning
1. Create site plan with proposed surfaces
2. Estimate post-development C value
3. Calculate increased runoff
4. Design stormwater BMPs accordingly

### Stormwater BMP Sizing
1. Calculate composite C and area
2. Determine peak runoff for design storm
3. Size detention ponds or swales
4. Verify regulatory compliance

### Site Comparison
1. Analyze multiple development scenarios
2. Compare runoff impacts
3. Optimize site layout
4. Balance development with drainage

## Regulatory Applications

Many jurisdictions require runoff analysis for:
- Site development permits
- Stormwater management plans
- Environmental impact statements
- Post-construction stormwater compliance

**Important**: This tool provides estimates for preliminary analysis. Always verify with:
- Licensed professional engineer
- Local drainage criteria
- Site-specific investigations
- Regulatory authority review

## Support

For technical issues or questions:
1. Check this guide first
2. Review the README.md
3. Run test_calculator.py to verify installation
4. Check the main Claude Code repository

---

**Disclaimer**: Results are estimates for planning purposes only. Consult licensed civil engineers for final design and permitting applications. Runoff coefficients may vary based on local conditions, soil types, slopes, and rainfall patterns.
