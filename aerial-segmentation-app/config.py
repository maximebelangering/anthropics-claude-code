"""
Configuration for surface types and runoff coefficients.
Based on standard civil engineering hydrology values.
"""

# Surface type classifications for semantic segmentation
SURFACE_CLASSES = {
    0: "buildings",
    1: "pavement",
    2: "grass",
    3: "trees",
    4: "bare_soil",
    5: "water",
    6: "gravel"
}

# Runoff coefficients (C values) for the Rational Method: Q = CiA
# Values based on typical ranges from civil engineering handbooks
RUNOFF_COEFFICIENTS = {
    "buildings": 0.95,      # Roofs, impervious surfaces
    "pavement": 0.90,       # Asphalt, concrete pavement
    "grass": 0.25,          # Lawn, turf (average slope 2-7%)
    "trees": 0.15,          # Dense vegetation, forest
    "bare_soil": 0.40,      # Bare packed earth
    "water": 1.00,          # Water bodies (100% runoff)
    "gravel": 0.60          # Gravel surfaces
}

# Color map for visualization (RGB values)
SURFACE_COLORS = {
    "buildings": [128, 0, 0],        # Dark red
    "pavement": [64, 64, 64],        # Dark gray
    "grass": [0, 255, 0],            # Green
    "trees": [0, 100, 0],            # Dark green
    "bare_soil": [165, 42, 42],      # Brown
    "water": [0, 0, 255],            # Blue
    "gravel": [192, 192, 192]        # Light gray
}

# Model configuration
MODEL_INPUT_SIZE = (512, 512)
MODEL_ENCODER = "resnet34"
MODEL_ENCODER_WEIGHTS = "imagenet"
