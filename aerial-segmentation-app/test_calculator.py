"""
Test script for runoff calculator functionality.
Demonstrates usage without requiring image upload.
"""

import numpy as np
from runoff_calculator import RunoffCalculator
from config import SURFACE_CLASSES


def create_synthetic_mask(height=1000, width=1000):
    """
    Create a synthetic segmentation mask for testing.
    Simulates a typical development site with mixed surfaces.
    """
    mask = np.zeros((height, width), dtype=np.uint8)

    # Buildings (20% of area) - top-left quadrant
    mask[0:400, 0:500] = 0

    # Pavement (15% of area) - roads and parking
    mask[400:500, 0:1000] = 1
    mask[0:1000, 500:650] = 1

    # Grass (35% of area) - lawns
    mask[500:1000, 0:500] = 2

    # Trees (20% of area) - landscaping
    mask[500:800, 650:1000] = 3

    # Bare soil (5% of area)
    mask[800:900, 650:1000] = 4

    # Water (3% of area) - retention pond
    mask[900:1000, 650:1000] = 5

    # Gravel (2% of area) - gravel areas
    mask[0:100, 650:800] = 6

    return mask


def test_basic_calculation():
    """Test basic runoff coefficient calculation."""
    print("=" * 70)
    print("TEST 1: Basic Runoff Coefficient Calculation")
    print("=" * 70)

    # Create synthetic mask
    mask = create_synthetic_mask()

    # Initialize calculator
    calculator = RunoffCalculator()

    # Calculate surface areas
    surface_areas = calculator.calculate_surface_areas(mask, pixel_size_m=0.5)

    print("\nSurface Type Distribution:")
    print("-" * 70)
    for surface_name, info in sorted(surface_areas.items(), key=lambda x: x[1]['percentage'], reverse=True):
        print(f"{surface_name.replace('_', ' ').title():20s} "
              f"{info['percentage']:6.2f}% "
              f"C={info['runoff_coefficient']:.2f} "
              f"Area={info['area_m2']:10.2f} m²")

    # Calculate composite coefficient
    composite_c = calculator.calculate_composite_runoff_coefficient(surface_areas)

    print("\n" + "=" * 70)
    print(f"Composite Runoff Coefficient: {composite_c:.3f}")
    print("=" * 70)


def test_full_report():
    """Test full report generation."""
    print("\n" + "=" * 70)
    print("TEST 2: Full Report Generation")
    print("=" * 70)

    # Create synthetic mask
    mask = create_synthetic_mask(height=800, width=1200)

    # Initialize calculator
    calculator = RunoffCalculator()

    # Generate full report
    df, summary = calculator.generate_report(
        mask,
        pixel_size_m=0.3,
        site_name="Test Development Site"
    )

    print(f"\nSite: {summary['site_name']}")
    print(f"Total Area: {summary['total_area_m2']:.2f} m² ({summary['total_area_acres']:.4f} acres)")
    print(f"Composite Runoff Coefficient: {summary['composite_runoff_coefficient']:.3f}")
    print(f"Imperviousness: {summary['imperviousness_percentage']:.2f}%")
    print(f"Pervious Coverage: {summary['pervious_percentage']:.2f}%")

    print("\nDetailed Surface Breakdown:")
    print("-" * 70)
    print(df.to_string(index=False))


def test_peak_runoff():
    """Test peak runoff calculation."""
    print("\n" + "=" * 70)
    print("TEST 3: Peak Runoff Estimation (Rational Method)")
    print("=" * 70)

    # Create synthetic mask
    mask = create_synthetic_mask()

    # Initialize calculator
    calculator = RunoffCalculator()

    # Generate report
    df, summary = calculator.generate_report(
        mask,
        pixel_size_m=0.5,
        site_name="Stormwater Analysis Site"
    )

    # Calculate peak runoff for different storm intensities
    storm_intensities = [1.0, 2.0, 3.0, 5.0]  # inches per hour

    print(f"\nSite Area: {summary['total_area_acres']:.4f} acres")
    print(f"Composite C: {summary['composite_runoff_coefficient']:.3f}")
    print("\nPeak Runoff Estimates:")
    print("-" * 70)
    print(f"{'Storm (in/hr)':<15} {'Q (cfs)':<12} {'Q (gpm)':<12} {'Q (m³/s)':<12}")
    print("-" * 70)

    for intensity in storm_intensities:
        results = calculator.estimate_peak_runoff(
            summary['composite_runoff_coefficient'],
            summary['total_area_acres'],
            intensity
        )

        print(f"{intensity:<15.1f} "
              f"{results['peak_runoff_cfs']:<12.2f} "
              f"{results['peak_runoff_gpm']:<12.1f} "
              f"{results['peak_runoff_m3s']:<12.3f}")


def test_imperviousness_scenarios():
    """Test different imperviousness scenarios."""
    print("\n" + "=" * 70)
    print("TEST 4: Imperviousness Scenarios")
    print("=" * 70)

    scenarios = {
        "Low Density Residential": {
            "buildings": 15,
            "pavement": 10,
            "grass": 50,
            "trees": 25
        },
        "Medium Density Residential": {
            "buildings": 25,
            "pavement": 20,
            "grass": 35,
            "trees": 20
        },
        "Commercial Development": {
            "buildings": 35,
            "pavement": 40,
            "grass": 15,
            "trees": 10
        },
        "Industrial Site": {
            "buildings": 40,
            "pavement": 45,
            "grass": 5,
            "trees": 5,
            "gravel": 5
        }
    }

    calculator = RunoffCalculator()

    print(f"\n{'Scenario':<30} {'Composite C':<15} {'Imperviousness':<15}")
    print("-" * 70)

    for scenario_name, percentages in scenarios.items():
        # Create mask based on percentages
        mask = np.zeros((1000, 1000), dtype=np.uint8)
        current_pos = 0

        for surface_name, percentage in percentages.items():
            # Find class ID for this surface
            class_id = [k for k, v in SURFACE_CLASSES.items() if v == surface_name][0]

            # Calculate number of pixels
            num_pixels = int((percentage / 100) * 1000000)
            end_pos = min(current_pos + num_pixels, 1000000)

            # Fill mask
            mask.flat[current_pos:end_pos] = class_id
            current_pos = end_pos

        # Calculate statistics
        surface_areas = calculator.calculate_surface_areas(mask)
        composite_c = calculator.calculate_composite_runoff_coefficient(surface_areas)

        # Calculate imperviousness
        total_pixels = mask.size
        impervious = ['buildings', 'pavement', 'water']
        impervious_pct = sum(
            surface_areas[s]['percentage']
            for s in impervious
            if s in surface_areas
        )

        print(f"{scenario_name:<30} {composite_c:<15.3f} {impervious_pct:<15.1f}%")


def main():
    """Run all tests."""
    print("\n" + "=" * 70)
    print("AERIAL RUNOFF CALCULATOR - TEST SUITE")
    print("=" * 70)

    try:
        test_basic_calculation()
        test_full_report()
        test_peak_runoff()
        test_imperviousness_scenarios()

        print("\n" + "=" * 70)
        print("ALL TESTS COMPLETED SUCCESSFULLY")
        print("=" * 70 + "\n")

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
