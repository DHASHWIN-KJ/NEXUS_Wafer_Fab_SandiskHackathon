"""
Part 2 -- Wafer Defect Classifier
Loads a pre-trained EfficientNet-V2-M model and classifies wafer defect images.
"""

import os
import numpy as np
from typing import Dict, List, Optional, Tuple

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    from torchvision import models
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    import albumentations as A
    from albumentations.pytorch import ToTensorV2
    ALBUM_AVAILABLE = True
except ImportError:
    ALBUM_AVAILABLE = False

from PIL import Image


CLASS_MAPPING = {
    "Center": 0,
    "Donut": 1,
    "Edge-Loc": 2,
    "Edge-Ring": 3,
    "Loc": 4,
    "Random": 5,
    "Scratch": 6,
    "Near-full": 7,
}

IDX_TO_CLASS = {v: k for k, v in CLASS_MAPPING.items()}

INPUT_SIZE = 160
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def _get_transform():
    """Build the inference transform pipeline matching training."""
    if ALBUM_AVAILABLE:
        return A.Compose([
            A.Resize(INPUT_SIZE, INPUT_SIZE),
            A.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
            ToTensorV2(),
        ])
    else:
        # Fallback without albumentations
        from torchvision import transforms
        return transforms.Compose([
            transforms.Resize((INPUT_SIZE, INPUT_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ])


def _build_model(num_classes: int = 8):
    """
    Try building EfficientNet architectures in cascade order:
    V2-M -> V2-S -> B4 -> B3 -> B0
    Returns (model, arch_name) tuple.
    """
    architectures = [
        ("EfficientNet-V2-M", lambda: models.efficientnet_v2_m(weights=None)),
        ("EfficientNet-V2-S", lambda: models.efficientnet_v2_s(weights=None)),
        ("EfficientNet-B4", lambda: models.efficientnet_b4(weights=None)),
        ("EfficientNet-B3", lambda: models.efficientnet_b3(weights=None)),
        ("EfficientNet-B0", lambda: models.efficientnet_b0(weights=None)),
    ]

    for arch_name, builder in architectures:
        try:
            model = builder()
            # Modify classifier head for num_classes
            in_features = model.classifier[-1].in_features
            model.classifier[-1] = nn.Linear(in_features, num_classes)
            return model, arch_name
        except Exception:
            continue

    return None, None


class WaferDefectClassifier:
    """
    Loads and runs inference with the pre-trained EfficientNet model.
    """

    def __init__(self, model_path: Optional[str] = None):
        self.model = None
        self.arch_name = None
        self.device = torch.device("cpu") if TORCH_AVAILABLE else None
        self.transform = None
        self.loaded = False
        self.error_message = None

        if not TORCH_AVAILABLE:
            self.error_message = "PyTorch is not installed."
            return

        self.transform = _get_transform()

        if model_path and os.path.exists(model_path):
            self._load_model(model_path)
        elif model_path:
            self.error_message = f"Model file not found: {model_path}"

    def _load_model(self, model_path: str) -> None:
        """Load the pre-trained model from checkpoint."""
        try:
            checkpoint = torch.load(model_path, map_location=self.device, weights_only=False)

            # Handle different checkpoint formats
            if isinstance(checkpoint, dict):
                state_dict = checkpoint.get(
                    "model_state_dict",
                    checkpoint.get("state_dict", checkpoint),
                )
            else:
                # If it is the model itself
                self.model = checkpoint
                self.model.eval()
                self.loaded = True
                self.arch_name = "Pre-saved model"
                return

            # Try each architecture until state_dict fits
            architectures = [
                ("EfficientNet-V2-M", lambda: models.efficientnet_v2_m(weights=None)),
                ("EfficientNet-V2-S", lambda: models.efficientnet_v2_s(weights=None)),
                ("EfficientNet-B4", lambda: models.efficientnet_b4(weights=None)),
                ("EfficientNet-B3", lambda: models.efficientnet_b3(weights=None)),
                ("EfficientNet-B0", lambda: models.efficientnet_b0(weights=None)),
            ]

            for arch_name, builder in architectures:
                try:
                    model = builder()
                    in_features = model.classifier[-1].in_features
                    model.classifier[-1] = nn.Linear(in_features, len(CLASS_MAPPING))
                    model.load_state_dict(state_dict, strict=True)
                    model.to(self.device)
                    model.eval()
                    self.model = model
                    self.arch_name = arch_name
                    self.loaded = True
                    return
                except (RuntimeError, KeyError):
                    continue

            # If strict loading failed, try non-strict with the first model
            try:
                model, arch_name = _build_model(len(CLASS_MAPPING))
                if model is not None:
                    model.load_state_dict(state_dict, strict=False)
                    model.to(self.device)
                    model.eval()
                    self.model = model
                    self.arch_name = f"{arch_name} (partial load)"
                    self.loaded = True
                    return
            except Exception:
                pass

            self.error_message = "Could not match state_dict to any EfficientNet architecture."

        except Exception as e:
            self.error_message = f"Failed to load model: {str(e)}"

    def classify(self, image: np.ndarray) -> Dict:
        """
        Classify a wafer image.

        Args:
            image: RGB numpy array (H, W, 3)

        Returns:
            Dict with predicted class, confidence, and all probabilities.
        """
        if not self.loaded or self.model is None:
            return {
                "error": self.error_message or "Model not loaded",
                "predicted_class": "Unknown",
                "confidence": 0.0,
                "probabilities": {},
            }

        try:
            # Preprocess
            if ALBUM_AVAILABLE:
                transformed = self.transform(image=image)
                tensor = transformed["image"].unsqueeze(0).to(self.device)
            else:
                pil_img = Image.fromarray(image)
                tensor = self.transform(pil_img).unsqueeze(0).to(self.device)

            # Inference
            with torch.no_grad():
                output = self.model(tensor)
                probs = F.softmax(output, dim=1).squeeze()

            # Results
            class_idx = probs.argmax().item()
            predicted_class = IDX_TO_CLASS.get(class_idx, f"Class_{class_idx}")
            confidence = probs[class_idx].item()

            all_probs = {
                IDX_TO_CLASS.get(i, f"Class_{i}"): round(probs[i].item(), 4)
                for i in range(len(probs))
            }

            return {
                "predicted_class": predicted_class,
                "confidence": round(confidence, 4),
                "class_index": class_idx,
                "probabilities": all_probs,
                "architecture": self.arch_name,
            }

        except Exception as e:
            return {
                "error": str(e),
                "predicted_class": "Error",
                "confidence": 0.0,
                "probabilities": {},
            }

    def get_model_for_gradcam(self):
        """Return the model and target layer for Grad-CAM."""
        if self.model is None:
            return None, None

        # For EfficientNet, the last conv features are in model.features[-1]
        try:
            target_layer = self.model.features[-1]
            return self.model, target_layer
        except (AttributeError, IndexError):
            return self.model, None
