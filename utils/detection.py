"""
SmartCafé AI - Module phát hiện và đếm vật thể bằng YOLO
==========================================================
Xử lý inference, vẽ bounding box, và đếm số lượng từng class.
"""

import os
import logging
from collections import Counter
from typing import Tuple, Optional

import cv2
import numpy as np
from PIL import Image

from utils.constants import (
    YOLO_MODEL_PATH,
    YOLO_CONFIDENCE_THRESHOLD,
    YOLO_IOU_THRESHOLD,
    YOLO_CLASSES,
    CLASS_DISPLAY_NAMES,
    CHART_COLORS,
)

logger = logging.getLogger(__name__)

# Cache model để không load lại mỗi lần inference
_model_cache = {}


def load_yolo_model():
    """
    Load model YOLO và cache lại trong memory.
    Trả về model object hoặc None nếu không tìm thấy file weights.
    """
    if "model" in _model_cache:
        return _model_cache["model"]

    if not os.path.exists(YOLO_MODEL_PATH):
        logger.warning(
            f"Không tìm thấy model tại: {YOLO_MODEL_PATH}. "
            "Vui lòng đặt file best.pt vào thư mục models/"
        )
        return None

    try:
        from ultralytics import YOLO

        model = YOLO(YOLO_MODEL_PATH)
        _model_cache["model"] = model
        logger.info(f"Đã load model YOLO từ: {YOLO_MODEL_PATH}")
        return model
    except Exception as e:
        logger.error(f"Lỗi khi load model YOLO: {e}")
        return None


def run_detection(
    image: np.ndarray,
    confidence: float = YOLO_CONFIDENCE_THRESHOLD,
    iou: float = YOLO_IOU_THRESHOLD,
) -> Tuple[Optional[np.ndarray], dict, list]:
    """
    Chạy YOLO inference trên ảnh.

    Args:
        image: Ảnh đầu vào dạng numpy array (BGR hoặc RGB)
        confidence: Ngưỡng confidence tối thiểu
        iou: Ngưỡng IoU cho NMS

    Returns:
        Tuple gồm:
        - annotated_image: Ảnh đã vẽ bounding box (RGB)
        - counts: Dict {class_name: count}
        - detections: List các detection chi tiết
    """
    model = load_yolo_model()

    if model is None:
        logger.error("Model chưa được load. Không thể chạy detection.")
        return None, {}, []

    try:
        # Chạy inference
        results = model.predict(
            source=image,
            conf=confidence,
            iou=iou,
            verbose=False,
        )

        if not results or len(results) == 0:
            return image, {cls: 0 for cls in YOLO_CLASSES}, []

        result = results[0]

        # ── Đếm số lượng từng class ───────────────────────────────────────
        class_names = result.names  # Dict {id: class_name}
        boxes = result.boxes

        detections = []
        class_counter = Counter()

        if boxes is not None and len(boxes) > 0:
            for box in boxes:
                cls_id = int(box.cls[0])
                conf = float(box.conf[0])
                cls_name = class_names.get(cls_id, f"class_{cls_id}")
                xyxy = box.xyxy[0].cpu().numpy()

                class_counter[cls_name] += 1
                detections.append({
                    "class": cls_name,
                    "confidence": round(conf, 3),
                    "bbox": xyxy.tolist(),
                    "display_name": CLASS_DISPLAY_NAMES.get(cls_name, cls_name),
                })

        # Đảm bảo tất cả class đều có trong counts (kể cả = 0)
        counts = {cls: class_counter.get(cls, 0) for cls in YOLO_CLASSES}

        # ── Vẽ annotated image ─────────────────────────────────────────────
        annotated_image = _draw_detections(image.copy(), detections)

        logger.info(f"Detection hoàn tất: {dict(class_counter)}")
        return annotated_image, counts, detections

    except Exception as e:
        logger.error(f"Lỗi khi chạy detection: {e}")
        return None, {}, []


def _draw_detections(image: np.ndarray, detections: list) -> np.ndarray:
    """
    Vẽ bounding box, label, và confidence lên ảnh.
    Sử dụng màu riêng cho từng class để dễ phân biệt.
    """
    for det in detections:
        x1, y1, x2, y2 = [int(c) for c in det["bbox"]]
        cls_name = det["class"]
        conf = det["confidence"]
        display_name = det["display_name"]

        # Lấy màu từ config, mặc định xanh lá
        hex_color = CHART_COLORS.get(cls_name, "#00FF00")
        # Chuyển hex → BGR cho OpenCV
        color = _hex_to_bgr(hex_color)

        # Vẽ bounding box
        cv2.rectangle(image, (x1, y1), (x2, y2), color, 2)

        # Vẽ nhãn với nền
        label = f"{display_name} {conf:.0%}"
        font_scale = 0.5
        thickness = 1
        (w, h), baseline = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness
        )

        # Nền cho text
        cv2.rectangle(
            image, (x1, y1 - h - 10), (x1 + w + 4, y1), color, -1
        )
        # Text
        cv2.putText(
            image, label, (x1 + 2, y1 - 5),
            cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thickness,
        )

    return image


def _hex_to_bgr(hex_color: str) -> tuple:
    """Chuyển mã hex sang BGR cho OpenCV."""
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    return (b, g, r)


def preprocess_image(uploaded_file) -> Optional[np.ndarray]:
    """
    Đọc và tiền xử lý ảnh từ Streamlit upload.
    
    Args:
        uploaded_file: File từ st.file_uploader hoặc st.camera_input
        
    Returns:
        Ảnh dạng numpy array (RGB) hoặc None nếu lỗi
    """
    try:
        image = Image.open(uploaded_file)
        image = image.convert("RGB")
        image_array = np.array(image)
        return image_array
    except Exception as e:
        logger.error(f"Lỗi khi đọc ảnh: {e}")
        return None


def is_model_available() -> bool:
    """Kiểm tra xem model weights có tồn tại không."""
    return os.path.exists(YOLO_MODEL_PATH)
