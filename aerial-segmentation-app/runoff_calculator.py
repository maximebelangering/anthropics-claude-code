"""
Runoff coefficient calculator for stormwater management.
Calculates weighted average runoff coefficient based on surface types.
"""

import numpy as np
from typing import Dict, Tuple
import pandas as pd

from config import SURFACE_CLASSES, RUNOFF_COEFFICIENTS


class RunoffCalculator:
    """
    Calculate runoff coefficients from segmentation results.
    Uses the Rational Method: Q = CiA
    where C = runoff coefficient, i = rainfall intensity, A = drainage area
    """

    def __init__(self):
        self.surface_classes = SURFACE_CLASSES
        self.runoff_coefficients = RUNOFF_COEFFICIENTS

    def calculate_surface_areas(
        self,
        segmentation_mask: np.ndarray,
        pixel_size_m: float = None
    ) -> Dict[str, Dict[str, float]]:
        """
        Calculate area statistics for each surface type.

        Args:
            segmentation_mask: Segmentation mask with class labels
            pixel_size_m: Physical size of each pixel in meters (optional)
                         If None, returns areas in pixels

        Returns:
            Dictionary with surface statistics including:
            - pixel_count: Number of pixels
            - percentage: Percentage of total area
            - area_m2: Area in square meters (if pixel_size_m provided)
        """
        total_pixels = segmentation_mask.size
        results = {}

        for class_id, surface_name in self.surface_classes.items():
            # Count pixels for this class
            pixel_count = np.sum(segmentation_mask == class_id)
            percentage = (pixel_count / total_pixels) * 100

            surface_info = {
                'pixel_count': int(pixel_count),
                'percentage': float(percentage),
                'runoff_coefficient': self.runoff_coefficients[surface_name]
            }

            # Calculate physical area if pixel size provided
            if pixel_size_m is not None:
                area_m2 = pixel_count * (pixel_size_m ** 2)
                surface_info['area_m2'] = float(area_m2)
                surface_info['area_acres'] = float(area_m2 * 0.000247105)  # Convert to acres

            results[surface_name] = surface_info

        return results

    def calculate_composite_runoff_coefficient(
        self,
        surface_areas: Dict[str, Dict[str, float]]
    ) -> float:
        """
        Calculate weighted average (composite) runoff coefficient.

        Args:
            surface_areas: Dictionary of surface area statistics

        Returns:
            Composite runoff coefficient (weighted average)
        """
        total_area = sum(info['pixel_count'] for info in surface_areas.values())

        if total_area == 0:
            return 0.0

        # Calculate weighted average C value
        weighted_sum = sum(
            info['pixel_count'] * info['runoff_coefficient']
            for info in surface_areas.values()
        )

        composite_c = weighted_sum / total_area

        return float(composite_c)

    def generate_report(
        self,
        segmentation_mask: np.ndarray,
        pixel_size_m: float = None,
        site_name: str = "Site"
    ) -> Tuple[pd.DataFrame, Dict[str, float]]:
        """
        Generate comprehensive runoff analysis report.

        Args:
            segmentation_mask: Segmentation mask with class labels
            pixel_size_m: Physical size of each pixel in meters
            site_name: Name of the site being analyzed

        Returns:
            Tuple of (DataFrame with detailed results, summary dict)
        """
        # Calculate surface areas
        surface_areas = self.calculate_surface_areas(segmentation_mask, pixel_size_m)

        # Calculate composite coefficient
        composite_c = self.calculate_composite_runoff_coefficient(surface_areas)

        # Create DataFrame for detailed results
        data = []
        for surface_name, info in surface_areas.items():
            row = {
                'Surface Type': surface_name.replace('_', ' ').title(),
                'Area (%)': f"{info['percentage']:.2f}",
                'Pixels': info['pixel_count'],
                'Runoff Coefficient (C)': info['runoff_coefficient']
            }

            if pixel_size_m is not None:
                row['Area (m²)'] = f"{info['area_m2']:.2f}"
                row['Area (acres)'] = f"{info['area_acres']:.4f}"

            data.append(row)

        df = pd.DataFrame(data)

        # Sort by percentage (descending)
        df = df.sort_values('Area (%)', ascending=False, key=lambda x: x.astype(float))

        # Calculate summary statistics
        total_pixels = segmentation_mask.size
        summary = {
            'site_name': site_name,
            'total_pixels': int(total_pixels),
            'composite_runoff_coefficient': composite_c,
            'imperviousness_percentage': self._calculate_imperviousness(surface_areas),
            'pervious_percentage': self._calculate_pervious(surface_areas)
        }

        if pixel_size_m is not None:
            total_area_m2 = total_pixels * (pixel_size_m ** 2)
            summary['total_area_m2'] = total_area_m2
            summary['total_area_acres'] = total_area_m2 * 0.000247105

        return df, summary

    def _calculate_imperviousness(self, surface_areas: Dict[str, Dict[str, float]]) -> float:
        """
        Calculate percentage of impervious surfaces.
        Includes buildings and pavement.
        """
        impervious_surfaces = ['buildings', 'pavement', 'water']
        total_pixels = sum(info['pixel_count'] for info in surface_areas.values())

        if total_pixels == 0:
            return 0.0

        impervious_pixels = sum(
            surface_areas[surface]['pixel_count']
            for surface in impervious_surfaces
            if surface in surface_areas
        )

        return (impervious_pixels / total_pixels) * 100

    def _calculate_pervious(self, surface_areas: Dict[str, Dict[str, float]]) -> float:
        """
        Calculate percentage of pervious surfaces.
        Includes grass, trees, and bare soil.
        """
        pervious_surfaces = ['grass', 'trees', 'bare_soil']
        total_pixels = sum(info['pixel_count'] for info in surface_areas.values())

        if total_pixels == 0:
            return 0.0

        pervious_pixels = sum(
            surface_areas[surface]['pixel_count']
            for surface in pervious_surfaces
            if surface in surface_areas
        )

        return (pervious_pixels / total_pixels) * 100

    def estimate_peak_runoff(
        self,
        composite_c: float,
        area_acres: float,
        rainfall_intensity_in_hr: float
    ) -> Dict[str, float]:
        """
        Estimate peak runoff using the Rational Method: Q = CiA

        Args:
            composite_c: Composite runoff coefficient
            area_acres: Drainage area in acres
            rainfall_intensity_in_hr: Rainfall intensity in inches per hour

        Returns:
            Dictionary with runoff estimates in different units
        """
        # Q (cubic feet per second) = C × i (in/hr) × A (acres)
        q_cfs = composite_c * rainfall_intensity_in_hr * area_acres

        return {
            'peak_runoff_cfs': q_cfs,
            'peak_runoff_gpm': q_cfs * 448.831,  # Convert cfs to gallons per minute
            'peak_runoff_m3s': q_cfs * 0.0283168,  # Convert cfs to cubic meters per second
            'peak_runoff_lps': q_cfs * 28.3168,  # Convert cfs to liters per second
            'composite_c': composite_c,
            'area_acres': area_acres,
            'rainfall_intensity_in_hr': rainfall_intensity_in_hr
        }
