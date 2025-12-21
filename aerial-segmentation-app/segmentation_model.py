"""
Semantic segmentation model for aerial imagery.
Uses U-Net architecture with pre-trained encoder.
"""

import torch
import torch.nn as nn
import numpy as np
from PIL import Image
import cv2
import segmentation_models_pytorch as smp
from typing import Tuple, Dict
import albumentations as A
from albumentations.pytorch import ToTensorV2

from config import (
    MODEL_INPUT_SIZE,
    MODEL_ENCODER,
    MODEL_ENCODER_WEIGHTS,
    SURFACE_CLASSES,
    SURFACE_COLORS
)


class AerialSegmentationModel:
    """
    Semantic segmentation model for aerial/satellite imagery.
    Uses U-Net with ResNet encoder for multi-class segmentation.
    """

    def __init__(self, num_classes: int = 7, device: str = None):
        """
        Initialize the segmentation model.

        Args:
            num_classes: Number of surface type classes
            device: Device to run model on ('cuda' or 'cpu')
        """
        self.num_classes = num_classes
        self.device = device or ('cuda' if torch.cuda.is_available() else 'cpu')

        # Initialize U-Net model with pre-trained encoder
        self.model = smp.UnetPlusPlus(
            encoder_name=MODEL_ENCODER,
            encoder_weights=MODEL_ENCODER_WEIGHTS,
            in_channels=3,
            classes=num_classes,
            activation=None  # We'll apply softmax during inference
        )

        self.model = self.model.to(self.device)
        self.model.eval()

        # Image preprocessing pipeline
        self.transform = A.Compose([
            A.Resize(*MODEL_INPUT_SIZE),
            A.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            ),
            ToTensorV2()
        ])

    def preprocess_image(self, image: np.ndarray) -> torch.Tensor:
        """
        Preprocess input image for model inference.

        Args:
            image: Input image as numpy array (H, W, C) in RGB

        Returns:
            Preprocessed tensor ready for model
        """
        # Apply transformations
        transformed = self.transform(image=image)
        image_tensor = transformed['image'].unsqueeze(0)

        return image_tensor.to(self.device)

    def predict(self, image: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Perform semantic segmentation on input image.

        Args:
            image: Input aerial image as numpy array (H, W, C) in RGB

        Returns:
            Tuple of (segmentation_mask, probabilities)
            - segmentation_mask: Class predictions (H, W)
            - probabilities: Class probabilities (H, W, num_classes)
        """
        original_size = image.shape[:2]

        # Preprocess image
        image_tensor = self.preprocess_image(image)

        # Run inference
        with torch.no_grad():
            logits = self.model(image_tensor)
            probabilities = torch.softmax(logits, dim=1)
            predictions = torch.argmax(probabilities, dim=1)

        # Convert to numpy and resize to original size
        mask = predictions.squeeze().cpu().numpy()
        probs = probabilities.squeeze().cpu().numpy().transpose(1, 2, 0)

        # Resize back to original dimensions
        mask = cv2.resize(
            mask.astype(np.uint8),
            (original_size[1], original_size[0]),
            interpolation=cv2.INTER_NEAREST
        )
        probs = cv2.resize(
            probs,
            (original_size[1], original_size[0]),
            interpolation=cv2.INTER_LINEAR
        )

        return mask, probs

    def load_weights(self, weights_path: str):
        """
        Load pre-trained model weights.

        Args:
            weights_path: Path to model weights file
        """
        checkpoint = torch.load(weights_path, map_location=self.device)
        self.model.load_state_dict(checkpoint)
        self.model.eval()
        print(f"Loaded model weights from {weights_path}")

    def save_weights(self, weights_path: str):
        """
        Save model weights.

        Args:
            weights_path: Path to save model weights
        """
        torch.save(self.model.state_dict(), weights_path)
        print(f"Saved model weights to {weights_path}")


def create_overlay_visualization(
    original_image: np.ndarray,
    segmentation_mask: np.ndarray,
    alpha: float = 0.5
) -> np.ndarray:
    """
    Create visualization overlay of segmentation on original image.

    Args:
        original_image: Original RGB image
        segmentation_mask: Segmentation mask with class labels
        alpha: Transparency factor for overlay (0-1)

    Returns:
        Overlaid visualization image
    """
    # Create colored segmentation map
    h, w = segmentation_mask.shape
    colored_mask = np.zeros((h, w, 3), dtype=np.uint8)

    for class_id, class_name in SURFACE_CLASSES.items():
        color = SURFACE_COLORS[class_name]
        colored_mask[segmentation_mask == class_id] = color

    # Resize original image if needed
    if original_image.shape[:2] != segmentation_mask.shape:
        original_image = cv2.resize(
            original_image,
            (w, h),
            interpolation=cv2.INTER_LINEAR
        )

    # Blend images
    overlay = cv2.addWeighted(original_image, 1 - alpha, colored_mask, alpha, 0)

    return overlay


def get_simple_predictions(image: np.ndarray) -> np.ndarray:
    """
    Fallback method: Simple rule-based segmentation for demonstration.
    Uses color-based classification when trained model is not available.

    Args:
        image: Input RGB image

    Returns:
        Segmentation mask
    """
    # Convert to HSV for better color segmentation
    hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
    h, w = image.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)

    # Green vegetation (grass and trees)
    green_mask = cv2.inRange(hsv, np.array([30, 40, 40]), np.array([90, 255, 255]))

    # Distinguish trees (darker green) from grass (lighter green)
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    dark_green = (green_mask > 0) & (gray < 100)
    light_green = (green_mask > 0) & (gray >= 100)

    mask[dark_green] = 3  # trees
    mask[light_green] = 2  # grass

    # Water (blue)
    water_mask = cv2.inRange(hsv, np.array([90, 50, 50]), np.array([130, 255, 255]))
    mask[water_mask > 0] = 5  # water

    # Gray surfaces (pavement)
    gray_mask = cv2.inRange(hsv, np.array([0, 0, 40]), np.array([180, 50, 140]))
    mask[(gray_mask > 0) & (mask == 0)] = 1  # pavement

    # Brown/tan (bare soil or gravel)
    brown_mask = cv2.inRange(hsv, np.array([10, 20, 40]), np.array([30, 200, 200]))
    soil_pixels = (brown_mask > 0) & (mask == 0)

    # Distinguish gravel (lighter) from soil (darker)
    mask[soil_pixels & (gray < 100)] = 4  # bare_soil
    mask[soil_pixels & (gray >= 100)] = 6  # gravel

    # Buildings (very dark or very bright, with low saturation)
    building_mask = cv2.inRange(hsv, np.array([0, 0, 0]), np.array([180, 40, 255]))
    roof_candidates = (building_mask > 0) & (mask == 0) & ((gray < 50) | (gray > 180))
    mask[roof_candidates] = 0  # buildings

    return mask
