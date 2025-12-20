"""
Streamlit web application for aerial image semantic segmentation
and runoff coefficient calculation.
"""

import streamlit as st
import numpy as np
from PIL import Image
import cv2
import matplotlib.pyplot as plt
import plotly.graph_objects as go
from io import BytesIO
import os

from segmentation_model import (
    AerialSegmentationModel,
    create_overlay_visualization,
    get_simple_predictions
)
from runoff_calculator import RunoffCalculator
from config import SURFACE_CLASSES, SURFACE_COLORS, RUNOFF_COEFFICIENTS


# Page configuration
st.set_page_config(
    page_title="Aerial Runoff Calculator",
    page_icon="🌧️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-container {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    </style>
""", unsafe_allow_html=True)


@st.cache_resource
def load_model():
    """Load the segmentation model (cached)."""
    try:
        model = AerialSegmentationModel()
        # Try to load pre-trained weights if available
        weights_path = "models/aerial_segmentation.pth"
        if os.path.exists(weights_path):
            model.load_weights(weights_path)
            return model, True
        return model, False
    except Exception as e:
        st.warning(f"Could not load deep learning model: {e}")
        return None, False


def process_image(image: np.ndarray, use_simple_method: bool = False):
    """
    Process uploaded image and generate segmentation results.

    Args:
        image: Input RGB image
        use_simple_method: If True, use simple rule-based segmentation

    Returns:
        Tuple of (segmentation_mask, overlay_image)
    """
    if use_simple_method:
        # Use simple color-based segmentation
        mask = get_simple_predictions(image)
    else:
        # Try to use deep learning model
        model, model_loaded = load_model()
        if model and model_loaded:
            mask, _ = model.predict(image)
        else:
            # Fallback to simple method
            mask = get_simple_predictions(image)

    # Create visualization overlay
    overlay = create_overlay_visualization(image, mask, alpha=0.5)

    return mask, overlay


def create_legend_figure():
    """Create a legend showing surface types and their colors."""
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.axis('off')

    y_pos = len(SURFACE_CLASSES) - 1
    for class_id, surface_name in SURFACE_CLASSES.items():
        color = np.array(SURFACE_COLORS[surface_name]) / 255.0
        runoff_c = RUNOFF_COEFFICIENTS[surface_name]

        # Draw color patch
        rect = plt.Rectangle((0, y_pos), 0.3, 0.8, facecolor=color, edgecolor='black')
        ax.add_patch(rect)

        # Add text
        label = f"{surface_name.replace('_', ' ').title()}"
        ax.text(0.4, y_pos + 0.4, label, fontsize=12, va='center')
        ax.text(2.0, y_pos + 0.4, f"C = {runoff_c:.2f}", fontsize=11, va='center', color='gray')

        y_pos -= 1

    ax.set_xlim(0, 3)
    ax.set_ylim(-0.5, len(SURFACE_CLASSES))

    return fig


def create_pie_chart(surface_areas):
    """Create an interactive pie chart of surface distribution."""
    labels = []
    values = []
    colors_rgb = []

    for surface_name, info in surface_areas.items():
        if info['percentage'] > 0.1:  # Only show surfaces with > 0.1% coverage
            labels.append(surface_name.replace('_', ' ').title())
            values.append(info['percentage'])
            color = SURFACE_COLORS[surface_name]
            colors_rgb.append(f'rgb({color[0]},{color[1]},{color[2]})')

    fig = go.Figure(data=[go.Pie(
        labels=labels,
        values=values,
        marker=dict(colors=colors_rgb),
        textinfo='label+percent',
        textposition='auto',
        hovertemplate='<b>%{label}</b><br>%{percent}<br>%{value:.2f}%<extra></extra>'
    )])

    fig.update_layout(
        title="Surface Type Distribution",
        showlegend=True,
        height=400
    )

    return fig


def main():
    """Main Streamlit application."""

    # Header
    st.markdown('<div class="main-header">🌧️ Aerial Runoff Coefficient Calculator</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-header">Upload an aerial image to calculate stormwater runoff coefficients</div>',
        unsafe_allow_html=True
    )

    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")

        # Image upload
        uploaded_file = st.file_uploader(
            "Upload Aerial Image",
            type=["jpg", "jpeg", "png", "tiff", "tif"],
            help="Upload an aerial or satellite image of your site"
        )

        st.divider()

        # Site information
        st.subheader("Site Information")
        site_name = st.text_input("Site Name", value="Development Site")

        pixel_size = st.number_input(
            "Pixel Size (meters)",
            min_value=0.01,
            max_value=10.0,
            value=0.5,
            step=0.1,
            help="Physical size of each pixel in meters (affects area calculations)"
        )

        st.divider()

        # Runoff calculation parameters
        st.subheader("Runoff Estimation (Optional)")
        enable_runoff_calc = st.checkbox("Calculate Peak Runoff", value=False)

        if enable_runoff_calc:
            rainfall_intensity = st.number_input(
                "Rainfall Intensity (in/hr)",
                min_value=0.1,
                max_value=10.0,
                value=2.0,
                step=0.1,
                help="Design storm rainfall intensity"
            )

        st.divider()

        # Segmentation method
        use_simple = st.checkbox(
            "Use Simple Segmentation",
            value=True,
            help="Use rule-based color segmentation (faster, works without trained model)"
        )

        st.divider()

        # Legend
        st.subheader("Surface Type Legend")
        legend_fig = create_legend_figure()
        st.pyplot(legend_fig)

    # Main content
    if uploaded_file is not None:
        # Load and display original image
        image = Image.open(uploaded_file).convert('RGB')
        image_np = np.array(image)

        # Process image
        with st.spinner("Analyzing image and detecting surface types..."):
            mask, overlay = process_image(image_np, use_simple_method=use_simple)

        # Calculate runoff statistics
        calculator = RunoffCalculator()
        df_results, summary = calculator.generate_report(
            mask,
            pixel_size_m=pixel_size,
            site_name=site_name
        )

        # Display results in tabs
        tab1, tab2, tab3, tab4 = st.tabs([
            "📊 Overview",
            "🗺️ Segmentation Map",
            "📈 Detailed Analysis",
            "💧 Runoff Calculation"
        ])

        with tab1:
            st.header("Analysis Overview")

            # Key metrics
            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric(
                    "Composite Runoff Coefficient",
                    f"{summary['composite_runoff_coefficient']:.3f}",
                    help="Weighted average C value for the entire site"
                )

            with col2:
                st.metric(
                    "Imperviousness",
                    f"{summary['imperviousness_percentage']:.1f}%",
                    help="Percentage of impervious surfaces (buildings, pavement, water)"
                )

            with col3:
                st.metric(
                    "Pervious Coverage",
                    f"{summary['pervious_percentage']:.1f}%",
                    help="Percentage of pervious surfaces (grass, trees, soil)"
                )

            st.divider()

            # Area information
            if 'total_area_m2' in summary:
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Total Area", f"{summary['total_area_m2']:.2f} m²")
                with col2:
                    st.metric("Total Area", f"{summary['total_area_acres']:.4f} acres")

            st.divider()

            # Surface distribution table
            st.subheader("Surface Type Distribution")
            st.dataframe(df_results, use_container_width=True)

            # Pie chart
            surface_areas = calculator.calculate_surface_areas(mask, pixel_size)
            pie_chart = create_pie_chart(surface_areas)
            st.plotly_chart(pie_chart, use_container_width=True)

        with tab2:
            st.header("Segmentation Visualization")

            col1, col2 = st.columns(2)

            with col1:
                st.subheader("Original Image")
                st.image(image_np, use_container_width=True)

            with col2:
                st.subheader("Segmented Overlay")
                st.image(overlay, use_container_width=True)

            # Download button for overlay
            overlay_pil = Image.fromarray(overlay)
            buf = BytesIO()
            overlay_pil.save(buf, format="PNG")
            st.download_button(
                label="📥 Download Segmentation Map",
                data=buf.getvalue(),
                file_name=f"{site_name.replace(' ', '_')}_segmentation.png",
                mime="image/png"
            )

        with tab3:
            st.header("Detailed Surface Analysis")

            # Detailed breakdown
            surface_areas = calculator.calculate_surface_areas(mask, pixel_size)

            for surface_name, info in sorted(
                surface_areas.items(),
                key=lambda x: x[1]['percentage'],
                reverse=True
            ):
                if info['percentage'] > 0.1:
                    with st.expander(f"{surface_name.replace('_', ' ').title()} - {info['percentage']:.2f}%"):
                        col1, col2 = st.columns(2)

                        with col1:
                            st.write(f"**Runoff Coefficient (C):** {info['runoff_coefficient']:.2f}")
                            st.write(f"**Pixel Count:** {info['pixel_count']:,}")
                            st.write(f"**Coverage:** {info['percentage']:.2f}%")

                        with col2:
                            if 'area_m2' in info:
                                st.write(f"**Area:** {info['area_m2']:.2f} m²")
                                st.write(f"**Area:** {info['area_acres']:.4f} acres")

                        # Color indicator
                        color = SURFACE_COLORS[surface_name]
                        st.markdown(
                            f'<div style="background-color: rgb({color[0]},{color[1]},{color[2]}); '
                            f'height: 30px; border-radius: 5px; margin-top: 10px;"></div>',
                            unsafe_allow_html=True
                        )

        with tab4:
            st.header("Peak Runoff Calculation")

            if enable_runoff_calc and 'total_area_acres' in summary:
                # Calculate runoff
                runoff_results = calculator.estimate_peak_runoff(
                    summary['composite_runoff_coefficient'],
                    summary['total_area_acres'],
                    rainfall_intensity
                )

                st.success("✅ Runoff calculation complete!")

                # Display runoff metrics
                st.subheader("Estimated Peak Runoff (Rational Method)")

                col1, col2 = st.columns(2)

                with col1:
                    st.metric(
                        "Peak Runoff",
                        f"{runoff_results['peak_runoff_cfs']:.2f} cfs",
                        help="Cubic feet per second"
                    )
                    st.metric(
                        "Peak Runoff",
                        f"{runoff_results['peak_runoff_gpm']:.1f} gpm",
                        help="Gallons per minute"
                    )

                with col2:
                    st.metric(
                        "Peak Runoff",
                        f"{runoff_results['peak_runoff_m3s']:.3f} m³/s",
                        help="Cubic meters per second"
                    )
                    st.metric(
                        "Peak Runoff",
                        f"{runoff_results['peak_runoff_lps']:.2f} L/s",
                        help="Liters per second"
                    )

                st.divider()

                # Calculation details
                with st.expander("📋 Calculation Details"):
                    st.markdown("**Rational Method Formula:** Q = C × i × A")
                    st.write(f"- **C** (Composite Runoff Coefficient): {runoff_results['composite_c']:.3f}")
                    st.write(f"- **i** (Rainfall Intensity): {runoff_results['rainfall_intensity_in_hr']:.2f} in/hr")
                    st.write(f"- **A** (Drainage Area): {runoff_results['area_acres']:.4f} acres")
                    st.write(f"- **Q** (Peak Runoff): {runoff_results['peak_runoff_cfs']:.2f} cfs")

            else:
                st.info("👈 Enable 'Calculate Peak Runoff' in the sidebar to estimate stormwater runoff.")

                st.markdown("""
                ### About the Rational Method

                The Rational Method is used to estimate peak stormwater runoff:

                **Q = C × i × A**

                Where:
                - **Q** = Peak runoff rate (cubic feet per second)
                - **C** = Runoff coefficient (dimensionless)
                - **i** = Rainfall intensity (inches per hour)
                - **A** = Drainage area (acres)

                The composite runoff coefficient (C) is calculated as a weighted average
                based on the distribution of surface types in your site.
                """)

    else:
        # Welcome screen
        st.info("👈 Upload an aerial image in the sidebar to begin analysis")

        st.markdown("""
        ## How to Use This Tool

        1. **Upload Image**: Select an aerial or satellite image of your development site
        2. **Configure Settings**: Set the pixel size and site information
        3. **View Results**: The app will automatically:
           - Detect different surface types (buildings, pavement, grass, trees, etc.)
           - Calculate the composite runoff coefficient
           - Provide detailed area breakdowns
           - Estimate peak runoff (optional)

        ## Surface Types Detected

        - **Buildings/Roofs** - Impervious (C = 0.95)
        - **Pavement/Asphalt** - Impervious (C = 0.90)
        - **Grass/Lawn** - Pervious (C = 0.25)
        - **Trees/Vegetation** - Pervious (C = 0.15)
        - **Bare Soil** - Semi-pervious (C = 0.40)
        - **Water Bodies** - Impervious (C = 1.00)
        - **Gravel** - Semi-pervious (C = 0.60)

        ## Applications

        - Stormwater management planning
        - Drainage system design
        - Environmental impact assessments
        - Site development analysis
        - Hydrological studies
        """)


if __name__ == "__main__":
    main()
