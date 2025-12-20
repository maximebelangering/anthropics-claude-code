#!/bin/bash
# Simple launcher script for the Aerial Runoff Calculator

echo "Starting Aerial Runoff Calculator..."
echo ""

# Check if venv exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run:"
    echo "   python3 -m venv venv"
    echo "   venv/bin/pip install -r requirements.txt"
    exit 1
fi

# Launch the app
echo "🚀 Launching app at http://localhost:8501"
echo ""
echo "Instructions:"
echo "  1. Upload an aerial image in the sidebar"
echo "  2. Set the pixel size (e.g., 0.5 meters)"
echo "  3. View your runoff analysis results!"
echo ""
echo "Press Ctrl+C to stop the app"
echo ""

venv/bin/streamlit run app.py
