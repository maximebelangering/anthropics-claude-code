# Aerial Image Semantic Segmentation for Runoff Coefficient Analysis

A Python-based application for analyzing aerial/satellite imagery to calculate stormwater runoff coefficients based on surface type distribution. This tool uses semantic segmentation to identify different land cover types and computes composite runoff coefficients for civil engineering and hydrological applications.

## Features

- **Semantic Segmentation**: Automatically detect and classify surface types in aerial images
- **Surface Types Detected**:
  - Buildings/Roofs (C = 0.95)
  - Pavement/Asphalt (C = 0.90)
  - Grass/Lawn (C = 0.25)
  - Trees/Dense Vegetation (C = 0.15)
  - Bare Soil (C = 0.40)
  - Water Bodies (C = 1.00)
  - Gravel (C = 0.60)
- **Runoff Coefficient Calculation**: Weighted average based on surface distribution
- **Peak Runoff Estimation**: Using the Rational Method (Q = CiA)
- **Interactive Web Interface**: Built with Streamlit for easy image upload and visualization
- **Detailed Reports**: Area breakdowns, percentages, and imperviousness metrics
- **Visual Overlays**: Color-coded segmentation maps overlaid on original images

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Setup

1. Clone or navigate to this directory:
```bash
cd aerial-segmentation-app
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Running the Web Application

Start the Streamlit app:

```bash
streamlit run app.py
```

The application will open in your default web browser (typically at `http://localhost:8501`).

### Using the Application

1. **Upload Image**: Click "Upload Aerial Image" in the sidebar and select your aerial/satellite image
2. **Configure Settings**:
   - Set the site name
   - Specify pixel size in meters (for accurate area calculations)
   - Optionally enable peak runoff calculation and set rainfall intensity
3. **View Results**: The app displays:
   - Composite runoff coefficient
   - Imperviousness percentage
   - Surface type distribution (table and pie chart)
   - Segmentation visualization overlay
   - Optional peak runoff estimates

### Programmatic Usage

You can also use the components programmatically:

```python
import numpy as np
from PIL import Image
from segmentation_model import get_simple_predictions, create_overlay_visualization
from runoff_calculator import RunoffCalculator

# Load image
image = Image.open("site_aerial.jpg").convert('RGB')
image_np = np.array(image)

# Get segmentation
mask = get_simple_predictions(image_np)

# Calculate runoff statistics
calculator = RunoffCalculator()
df_results, summary = calculator.generate_report(
    mask,
    pixel_size_m=0.5,  # 0.5 meters per pixel
    site_name="My Development Site"
)

# Print composite coefficient
print(f"Composite C: {summary['composite_runoff_coefficient']:.3f}")

# Create visualization
overlay = create_overlay_visualization(image_np, mask, alpha=0.5)
Image.fromarray(overlay).save("segmentation_result.png")
```

## Project Structure

```
aerial-segmentation-app/
├── app.py                      # Streamlit web application
├── config.py                   # Configuration (surface types, coefficients, colors)
├── segmentation_model.py       # Semantic segmentation model
├── runoff_calculator.py        # Runoff coefficient calculations
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── models/                     # Directory for trained model weights
├── data/                       # Directory for input images
└── examples/                   # Example images and outputs
```

## Technical Details

### Segmentation Methods

The application supports two segmentation approaches:

1. **Deep Learning Model** (U-Net++):
   - Uses ResNet34 encoder with ImageNet pre-training
   - 7-class semantic segmentation
   - Requires trained weights (models/aerial_segmentation.pth)
   - Higher accuracy for complex scenes

2. **Rule-Based Segmentation** (Default):
   - Color-based HSV thresholding
   - No training required
   - Works out-of-the-box
   - Good for typical aerial imagery

### Runoff Coefficient Calculation

The composite runoff coefficient is calculated using a weighted average:

```
C_composite = Σ(C_i × A_i) / A_total
```

Where:
- `C_i` = Runoff coefficient for surface type i
- `A_i` = Area of surface type i
- `A_total` = Total drainage area

### Peak Runoff Estimation (Rational Method)

```
Q = C × i × A
```

Where:
- `Q` = Peak runoff rate (cfs)
- `C` = Composite runoff coefficient
- `i` = Rainfall intensity (in/hr)
- `A` = Drainage area (acres)

## Runoff Coefficient Reference

Standard runoff coefficients used (from civil engineering hydrology references):

| Surface Type | Runoff Coefficient (C) | Description |
|--------------|------------------------|-------------|
| Buildings/Roofs | 0.95 | Impervious surfaces |
| Pavement | 0.90 | Asphalt, concrete |
| Water | 1.00 | Lakes, ponds, rivers |
| Gravel | 0.60 | Gravel roads, parking |
| Bare Soil | 0.40 | Packed earth |
| Grass | 0.25 | Lawns, turf (2-7% slope) |
| Trees | 0.15 | Dense vegetation, forest |

## Applications

- **Stormwater Management**: Design drainage systems and detention ponds
- **Site Development**: Analyze pre/post-development runoff impacts
- **Environmental Assessments**: Calculate imperviousness for regulatory compliance
- **Hydrological Studies**: Watershed analysis and flood modeling
- **Civil Engineering**: Support for site planning and design

## Limitations

- Accuracy depends on image quality and resolution
- Rule-based segmentation works best with typical aerial RGB imagery
- Runoff coefficients are generalized values (site-specific conditions may vary)
- Rational Method is appropriate for small drainage areas (typically < 200 acres)

## Future Enhancements

- [ ] Pre-trained model weights for improved accuracy
- [ ] Support for multispectral imagery (NIR, NDVI)
- [ ] Batch processing for multiple sites
- [ ] Export to GIS formats (GeoJSON, Shapefile)
- [ ] Custom runoff coefficient configuration
- [ ] Time-series analysis for site monitoring
- [ ] Integration with rainfall data APIs

## Contributing

This is a demonstration application. For production use, consider:
- Training the segmentation model on domain-specific aerial imagery
- Validating runoff coefficients for your local conditions
- Implementing proper coordinate systems for GIS integration
- Adding uncertainty quantification

## License

This project is part of the Claude Code repository. See the main repository LICENSE for details.

## Acknowledgments

- Runoff coefficients based on standard civil engineering hydrology references
- Segmentation model architecture from `segmentation-models-pytorch`
- Built with Streamlit for interactive visualization

## Contact & Support

For issues or questions about this application, please refer to the main Claude Code repository.

---

**Disclaimer**: This tool provides estimates for planning purposes. Always consult with licensed civil engineers and verify calculations for actual design and permitting applications.
