"""
Page 3 -- Wafer Defect Detection
Upload image, classify with EfficientNet, Grad-CAM with bounding boxes,
root cause analysis. Dark theme.
"""

import sys
import os
import numpy as np
import streamlit as st
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from detection.classifier import WaferDefectClassifier, CLASS_MAPPING, INPUT_SIZE, IMAGENET_MEAN, IMAGENET_STD
from detection.explainer import explain_defect
from ui.theme import inject_css

inject_css()

try:
    import torch
    import albumentations as A
    from albumentations.pytorch import ToTensorV2
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False


@st.cache_resource
def load_model():
    workspace = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    model_path = os.path.join(workspace, "efficientnet_wm811k_directory_best.pth")
    if not os.path.exists(model_path):
        return None, f"Model file not found at: {model_path}"
    classifier = WaferDefectClassifier(model_path)
    if classifier.loaded:
        return classifier, None
    else:
        return None, classifier.error_message


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------

st.markdown("""
<div class="page-title">Wafer Defect Detection</div>
<div class="page-subtitle">AI-Powered Classification & Heatmap Localization</div>
""", unsafe_allow_html=True)

classifier, model_error = load_model()

if model_error:
    st.markdown(f"""
    <div class="glass-card" style="border-color: rgba(251,191,36,0.3);">
        <div class="metric-label">Model Status</div>
        <div style="color:#fbbf24; font-size:13px; margin-top:6px;">{model_error}</div>
        <div style="color:#475569; font-size:12px; margin-top:4px;">
            Place <code style="color:#38bdf8;">efficientnet_wm811k_directory_best.pth</code> in the project root.
        </div>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown(f"""
    <div class="glass-card" style="border-color: rgba(52,211,153,0.3);">
        <div class="metric-label">Model Status</div>
        <div style="color:#34d399; font-size:13px; margin-top:4px;">
            Loaded: {classifier.arch_name}
        </div>
        <div style="color:#475569; font-size:11px;">
            8 classes | {INPUT_SIZE}x{INPUT_SIZE} px | ImageNet normalization
        </div>
    </div>
    """, unsafe_allow_html=True)

# -- Upload --
st.markdown('<div class="section-title">Upload Wafer Image</div>', unsafe_allow_html=True)

uploaded_file = st.file_uploader(
    "Choose a wafer image", type=["png", "jpg", "jpeg", "bmp", "tif", "tiff"],
    key="wafer_upload",
)

if uploaded_file is not None:
    pil_image = Image.open(uploaded_file).convert("RGB")
    image_np = np.array(pil_image)

    img_col, result_col = st.columns([1, 1])

    with img_col:
        st.markdown('<div class="section-title">Original Image</div>', unsafe_allow_html=True)
        st.image(pil_image, caption=f"Uploaded: {uploaded_file.name}", use_container_width=True)

    if classifier is not None:
        result = classifier.classify(image_np)

        with result_col:
            st.markdown('<div class="section-title">Classification Result</div>', unsafe_allow_html=True)

            pred_class = result.get("predicted_class", "Unknown")
            confidence = result.get("confidence", 0.0)
            error = result.get("error")

            if error:
                st.error(f"Classification error: {error}")
            else:
                from mcp.root_cause_db import DEFECT_ROOT_CAUSES
                severity = DEFECT_ROOT_CAUSES.get(pred_class, {}).get("severity", "unknown")
                badge_css = "badge-crit" if severity == "critical" else "badge-warn" if severity == "high" else "badge-ok"
                sev_color = "text-red" if severity == "critical" else "text-amber" if severity == "high" else "text-green"

                st.markdown(f"""
                <div class="glass-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <div>
                            <div class="metric-label">Predicted Defect</div>
                            <div class="metric-value text-cyan glow-cyan">{pred_class}</div>
                        </div>
                        <div>
                            <span class="badge {badge_css}" style="font-size:11px;">{severity.upper()}</span>
                        </div>
                    </div>
                    <div style="margin-top:12px;">
                        <div class="metric-label">Confidence</div>
                        <div style="background:rgba(30,41,59,0.8); border-radius:8px; height:12px; margin-top:4px; overflow:hidden; border:1px solid rgba(56,189,248,0.1);">
                            <div style="width:{confidence*100:.0f}%; height:100%; background:linear-gradient(90deg, #22d3ee, #3b82f6); border-radius:8px; transition: width 0.5s ease;"></div>
                        </div>
                        <div style="color:#94a3b8; font-size:12px; margin-top:2px; font-family:JetBrains Mono;">{confidence:.1%}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                # Probability bars
                probs = result.get("probabilities", {})
                if probs:
                    st.markdown('<div class="metric-label" style="margin-top:14px;">Class Probabilities</div>', unsafe_allow_html=True)
                    sorted_probs = sorted(probs.items(), key=lambda x: -x[1])
                    for cls, prob in sorted_probs:
                        bar_color = "linear-gradient(90deg, #22d3ee, #3b82f6)" if cls == pred_class else "rgba(71,85,105,0.5)"
                        text_color = "#e2e8f0" if cls == pred_class else "#64748b"
                        st.markdown(f"""
                        <div style="display:flex; align-items:center; margin:4px 0;">
                            <div style="width:80px; font-size:11px; color:{text_color}; font-family:Inter;">{cls}</div>
                            <div style="flex:1; background:rgba(15,23,42,0.5); border-radius:6px; height:8px; overflow:hidden; border:1px solid rgba(56,189,248,0.05);">
                                <div style="width:{prob*100:.0f}%; height:100%; background:{bar_color}; border-radius:6px;"></div>
                            </div>
                            <div style="width:55px; text-align:right; font-size:11px; color:#94a3b8; font-family:JetBrains Mono;">
                                {prob:.1%}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

        # -- Grad-CAM --
        st.markdown('<div class="section-title">Defect Localization (Grad-CAM)</div>', unsafe_allow_html=True)

        if not error and TORCH_AVAILABLE and classifier is not None:
            model, target_layer = classifier.get_model_for_gradcam()
            if model is not None and target_layer is not None:
                try:
                    from detection.gradcam import generate_full_gradcam_output
                    transform = A.Compose([
                        A.Resize(INPUT_SIZE, INPUT_SIZE),
                        A.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
                        ToTensorV2(),
                    ])
                    transformed = transform(image=image_np)
                    input_tensor = transformed["image"].unsqueeze(0)

                    gradcam_result = generate_full_gradcam_output(
                        model=model, target_layer=target_layer,
                        input_tensor=input_tensor,
                        original_image=np.array(pil_image.resize((INPUT_SIZE, INPUT_SIZE))),
                        class_idx=result.get("class_index"),
                        defect_label=pred_class, threshold=0.4,
                    )

                    if "error" not in gradcam_result:
                        gc1, gc2 = st.columns(2)
                        with gc1:
                            st.markdown("**Heatmap Overlay**")
                            st.image(Image.fromarray(gradcam_result["overlay"]),
                                     caption="Grad-CAM activation", use_container_width=True)
                        with gc2:
                            st.markdown("**Defect Localization + Bounding Boxes**")
                            st.image(Image.fromarray(gradcam_result["annotated_image"]),
                                     caption=f"{gradcam_result['num_regions']} region(s)", use_container_width=True)

                        boxes = gradcam_result.get("bounding_boxes", [])
                        if boxes:
                            for i, box in enumerate(boxes):
                                st.markdown(f"""
                                <div class="glass-card" style="padding:8px 14px; font-family:JetBrains Mono; font-size:12px;">
                                    Region {i+1}: x={box['x']}, y={box['y']}, size={box['w']}x{box['h']}px,
                                    activation={box['confidence']:.1%}
                                </div>
                                """, unsafe_allow_html=True)
                    else:
                        st.warning(f"Grad-CAM error: {gradcam_result['error']}")
                except Exception as e:
                    st.warning(f"Grad-CAM failed: {str(e)}")
            else:
                st.info("Grad-CAM requires accessible convolutional layers.")
        elif not TORCH_AVAILABLE:
            st.info("Grad-CAM requires PyTorch.")

        # -- Root cause --
        if not error:
            st.markdown('<div class="section-title">Root Cause Analysis</div>', unsafe_allow_html=True)
            explanation = explain_defect(pred_class, confidence)

            exp_left, exp_right = st.columns(2)

            with exp_left:
                st.markdown(f"""
                <div class="glass-card">
                    <div class="metric-label">Description</div>
                    <p style="color:#cbd5e1; font-size:13px; line-height:1.6; margin-top:6px;">{explanation['description']}</p>
                    <div class="metric-label" style="margin-top:14px;">Confidence Assessment</div>
                    <p style="color:#94a3b8; font-size:13px; margin-top:4px;">{explanation['confidence_note']}</p>
                </div>
                """, unsafe_allow_html=True)

                stages_html = ''.join(f'<li>{s}</li>' for s in explanation['process_stages'])
                st.markdown(f"""
                <div class="glass-card">
                    <div class="metric-label">Affected Process Stages</div>
                    <ul style="color:#cbd5e1; font-size:13px; margin-top:6px;">{stages_html}</ul>
                </div>
                """, unsafe_allow_html=True)

            with exp_right:
                causes_html = ''.join(f'<li style="margin-bottom:6px;">{c}</li>' for c in explanation['root_causes'])
                st.markdown(f"""
                <div class="glass-card">
                    <div class="metric-label">Likely Root Causes</div>
                    <ol style="color:#cbd5e1; font-size:13px; margin-top:6px; line-height:1.6;">{causes_html}</ol>
                </div>
                """, unsafe_allow_html=True)

                actions_html = ''.join(f'<li style="margin-bottom:6px;">{a}</li>' for a in explanation['corrective_actions'])
                st.markdown(f"""
                <div class="glass-card">
                    <div class="metric-label">Recommended Corrective Actions</div>
                    <ol style="color:#cbd5e1; font-size:13px; margin-top:6px; line-height:1.6;">{actions_html}</ol>
                </div>
                """, unsafe_allow_html=True)

            impact = explanation.get("impact", {})
            salvage = impact.get("wafer_salvageable")
            salvage_color = "#34d399" if salvage else "#f87171"
            salvage_text = "Yes (with rework)" if salvage else "No (scrap)"
            border_color = "rgba(248,113,113,0.3)" if not salvage else "rgba(56,189,248,0.1)"

            st.markdown(f"""
            <div class="glass-card" style="border-color:{border_color};">
                <div class="metric-label">Impact Assessment</div>
                <div style="display:grid; grid-template-columns:1fr 1fr 1fr 1fr; gap:16px; margin-top:10px;">
                    <div>
                        <div style="color:#475569; font-size:10px; text-transform:uppercase; letter-spacing:1px;">Yield Impact</div>
                        <div style="color:#e2e8f0; font-size:13px; font-weight:500; margin-top:2px;">{impact.get('yield_impact', 'N/A')}</div>
                    </div>
                    <div>
                        <div style="color:#475569; font-size:10px; text-transform:uppercase; letter-spacing:1px;">Estimated Cost</div>
                        <div style="color:#f87171; font-size:13px; font-weight:500; margin-top:2px;">{impact.get('estimated_cost', 'N/A')}</div>
                    </div>
                    <div>
                        <div style="color:#475569; font-size:10px; text-transform:uppercase; letter-spacing:1px;">Urgency</div>
                        <div style="color:#fbbf24; font-size:13px; font-weight:500; margin-top:2px;">{impact.get('urgency', 'N/A')}</div>
                    </div>
                    <div>
                        <div style="color:#475569; font-size:10px; text-transform:uppercase; letter-spacing:1px;">Salvageable</div>
                        <div style="color:{salvage_color}; font-size:13px; font-weight:500; margin-top:2px;">{salvage_text}</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

    else:
        with result_col:
            st.info("Model not loaded. Classification unavailable.")

else:
    st.markdown("""
    <div class="glass-card" style="text-align:center; padding:50px;">
        <p style="color:#64748b; font-size:14px;">Upload a wafer image above to begin defect classification.</p>
        <p style="color:#475569; font-size:12px;">Supported: PNG, JPG, JPEG, BMP, TIF, TIFF</p>
    </div>
    """, unsafe_allow_html=True)
