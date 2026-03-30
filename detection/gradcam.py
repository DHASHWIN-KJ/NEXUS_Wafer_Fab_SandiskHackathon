"""
Part 2 -- Grad-CAM Engine with Bounding Box Extraction
Generates class activation heatmaps and draws bounding boxes
around high-activation regions to localize defects.
"""

import numpy as np
from typing import Dict, List, Optional, Tuple

try:
    import torch
    import torch.nn.functional as F
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

from PIL import Image, ImageDraw


class GradCAM:
    """
    Gradient-weighted Class Activation Mapping.
    Hooks into a target convolutional layer to produce attention heatmaps.
    """

    def __init__(self, model, target_layer):
        self.model = model
        self.target_layer = target_layer
        self.gradients = None
        self.activations = None
        self._hooks = []

        # Register hooks
        self._hooks.append(
            target_layer.register_forward_hook(self._forward_hook)
        )
        self._hooks.append(
            target_layer.register_full_backward_hook(self._backward_hook)
        )

    def _forward_hook(self, module, input, output):
        self.activations = output.detach()

    def _backward_hook(self, module, grad_input, grad_output):
        self.gradients = grad_output[0].detach()

    def generate(
        self,
        input_tensor: "torch.Tensor",
        class_idx: Optional[int] = None,
    ) -> np.ndarray:
        """
        Generate Grad-CAM heatmap.

        Args:
            input_tensor: Preprocessed image tensor [1, 3, H, W]
            class_idx: Target class. If None, uses predicted class.

        Returns:
            Heatmap as numpy array (H, W) normalized to [0, 1].
        """
        self.model.eval()

        # Need gradients for Grad-CAM
        input_tensor.requires_grad_(True)
        output = self.model(input_tensor)

        if class_idx is None:
            class_idx = output.argmax(dim=1).item()

        self.model.zero_grad()
        target = output[0, class_idx]
        target.backward()

        if self.gradients is None or self.activations is None:
            return np.zeros((7, 7))

        # Global average pooling of gradients
        weights = self.gradients.mean(dim=[2, 3], keepdim=True)
        cam = (weights * self.activations).sum(dim=1, keepdim=True)
        cam = F.relu(cam)
        cam = cam.squeeze().cpu().numpy()

        # Normalize
        cam_min, cam_max = cam.min(), cam.max()
        if cam_max - cam_min > 1e-8:
            cam = (cam - cam_min) / (cam_max - cam_min)
        else:
            cam = np.zeros_like(cam)

        return cam

    def cleanup(self):
        """Remove hooks."""
        for hook in self._hooks:
            hook.remove()
        self._hooks.clear()


def apply_heatmap_overlay(
    image: np.ndarray,
    heatmap: np.ndarray,
    alpha: float = 0.5,
) -> np.ndarray:
    """
    Overlay a Grad-CAM heatmap on the original image.

    Args:
        image: Original RGB image (H, W, 3), uint8
        heatmap: Activation map (any size), float [0, 1]
        alpha: Blending factor

    Returns:
        Overlaid image (H, W, 3), uint8
    """
    h, w = image.shape[:2]

    # Resize heatmap to image size
    if CV2_AVAILABLE:
        heatmap_resized = cv2.resize(heatmap, (w, h))
        heatmap_color = cv2.applyColorMap(
            np.uint8(255 * heatmap_resized), cv2.COLORMAP_JET
        )
        heatmap_color = cv2.cvtColor(heatmap_color, cv2.COLOR_BGR2RGB)
    else:
        # Manual resize using PIL
        hm_pil = Image.fromarray(np.uint8(255 * heatmap))
        hm_pil = hm_pil.resize((w, h), Image.BILINEAR)
        heatmap_resized = np.array(hm_pil).astype(np.float32) / 255.0
        heatmap_color = _manual_jet_colormap(heatmap_resized)

    overlay = (
        image.astype(np.float32) * (1 - alpha)
        + heatmap_color.astype(np.float32) * alpha
    )
    return np.clip(overlay, 0, 255).astype(np.uint8)


def extract_bounding_boxes(
    heatmap: np.ndarray,
    image_size: Tuple[int, int],
    threshold: float = 0.5,
    min_box_area: int = 100,
) -> List[Dict]:
    """
    Extract bounding boxes from a Grad-CAM heatmap by thresholding
    and finding contours.

    Args:
        heatmap: Activation map (any size), float [0, 1]
        image_size: (width, height) of the target image
        threshold: Activation threshold for region selection
        min_box_area: Minimum bounding box area in pixels

    Returns:
        List of dicts with x, y, w, h, confidence for each box.
    """
    w_target, h_target = image_size

    # Resize heatmap to image dimensions
    if CV2_AVAILABLE:
        heatmap_resized = cv2.resize(heatmap, (w_target, h_target))
    else:
        hm_pil = Image.fromarray(np.uint8(255 * heatmap))
        hm_pil = hm_pil.resize((w_target, h_target), Image.BILINEAR)
        heatmap_resized = np.array(hm_pil).astype(np.float32) / 255.0

    # Threshold
    binary = (heatmap_resized > threshold).astype(np.uint8) * 255

    boxes = []
    if CV2_AVAILABLE:
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            x, y, bw, bh = cv2.boundingRect(contour)
            area = bw * bh
            if area >= min_box_area:
                # Confidence = mean activation in the box region
                region = heatmap_resized[y:y + bh, x:x + bw]
                conf = float(region.mean())
                boxes.append({
                    "x": int(x), "y": int(y),
                    "w": int(bw), "h": int(bh),
                    "confidence": round(conf, 3),
                })
    else:
        # Fallback: find connected regions manually
        rows, cols = np.where(heatmap_resized > threshold)
        if len(rows) > 0:
            x_min, x_max = int(cols.min()), int(cols.max())
            y_min, y_max = int(rows.min()), int(rows.max())
            bw = x_max - x_min
            bh = y_max - y_min
            if bw * bh >= min_box_area:
                region = heatmap_resized[y_min:y_max, x_min:x_max]
                boxes.append({
                    "x": x_min, "y": y_min,
                    "w": bw, "h": bh,
                    "confidence": round(float(region.mean()), 3),
                })

    return boxes


def draw_bounding_boxes(
    image: np.ndarray,
    boxes: List[Dict],
    color: Tuple[int, int, int] = (255, 60, 60),
    thickness: int = 2,
    label: Optional[str] = None,
) -> np.ndarray:
    """
    Draw bounding boxes on an image.

    Args:
        image: RGB image (H, W, 3), uint8
        boxes: List of box dicts from extract_bounding_boxes()
        color: RGB color for the box outline
        thickness: Line thickness
        label: Optional text label to draw on each box

    Returns:
        Image with boxes drawn
    """
    result = image.copy()

    if CV2_AVAILABLE:
        for box in boxes:
            x, y, w, h = box["x"], box["y"], box["w"], box["h"]
            cv2.rectangle(result, (x, y), (x + w, y + h), color, thickness)
            if label:
                text = f"{label} ({box['confidence']:.0%})"
                font_scale = 0.4
                text_thick = 1
                (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, text_thick)
                cv2.rectangle(result, (x, y - th - 6), (x + tw + 4, y), color, -1)
                cv2.putText(
                    result, text, (x + 2, y - 4),
                    cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), text_thick,
                )
    else:
        pil_img = Image.fromarray(result)
        draw = ImageDraw.Draw(pil_img)
        for box in boxes:
            x, y, w, h = box["x"], box["y"], box["w"], box["h"]
            draw.rectangle([x, y, x + w, y + h], outline=color, width=thickness)
            if label:
                draw.text((x + 2, y + 2), f"{label}", fill=color)
        result = np.array(pil_img)

    return result


def generate_full_gradcam_output(
    model,
    target_layer,
    input_tensor: "torch.Tensor",
    original_image: np.ndarray,
    class_idx: Optional[int] = None,
    defect_label: Optional[str] = None,
    threshold: float = 0.4,
) -> Dict:
    """
    Full pipeline: generate Grad-CAM heatmap, overlay, bounding boxes, and annotated image.

    Returns dict with heatmap, overlay, boxes, and annotated_image.
    """
    if not TORCH_AVAILABLE:
        return {"error": "PyTorch not available"}

    gradcam = GradCAM(model, target_layer)
    try:
        heatmap = gradcam.generate(input_tensor, class_idx)
    finally:
        gradcam.cleanup()

    h, w = original_image.shape[:2]

    # Generate overlay
    overlay = apply_heatmap_overlay(original_image, heatmap, alpha=0.5)

    # Extract bounding boxes
    boxes = extract_bounding_boxes(heatmap, (w, h), threshold=threshold)

    # Draw boxes on overlay
    annotated = draw_bounding_boxes(
        overlay, boxes,
        color=(255, 60, 60),
        thickness=2,
        label=defect_label,
    )

    return {
        "heatmap": heatmap,
        "overlay": overlay,
        "bounding_boxes": boxes,
        "annotated_image": annotated,
        "num_regions": len(boxes),
    }


def _manual_jet_colormap(heatmap_normalized: np.ndarray) -> np.ndarray:
    """Create a Jet-like colormap without OpenCV."""
    h, w = heatmap_normalized.shape
    result = np.zeros((h, w, 3), dtype=np.uint8)
    val = heatmap_normalized

    result[:, :, 0] = np.clip(255 * np.minimum(4 * val - 1.5, -4 * val + 4.5), 0, 255).astype(np.uint8)
    result[:, :, 1] = np.clip(255 * np.minimum(4 * val - 0.5, -4 * val + 3.5), 0, 255).astype(np.uint8)
    result[:, :, 2] = np.clip(255 * np.minimum(4 * val + 0.5, -4 * val + 2.5), 0, 255).astype(np.uint8)

    return result
