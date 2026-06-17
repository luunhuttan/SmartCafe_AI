"""
SmartCafé AI – 📸 Kiểm kê kho bằng AI (Computer Vision)
=========================================================
Sử dụng YOLOv8 + Supervision để:
  • Nhận diện nguyên liệu/hàng hoá từ ảnh chụp camera hoặc upload
  • Vẽ bounding box + đếm số lượng tự động
  • Lưu kết quả vào bảng inventory (SQLite)
"""

import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime, date

# ====================== CẤU HÌNH TRANG ======================
st.set_page_config(
    page_title="Kiểm kê kho – SmartCafé AI",
    page_icon="📸",
    layout="wide",
)

try:
    from utils.theme import inject_custom_css
    inject_custom_css()
except ImportError:
    pass

# ====================== HẰNG SỐ ======================
DB_PATH = "cafe_inventory.db"

# Mapping tên class YOLO → tên nguyên liệu tiếng Việt (tuỳ chỉnh theo model)
# Nếu dùng yolov8n.pt (COCO), class sẽ là: bottle, cup, bowl...
# Nếu dùng model custom đã train, class sẽ là tên nguyên liệu thực tế
YOLO_CLASS_MAP = {
    "bottle": "Chai nước/Siro",
    "cup": "Ly",
    "bowl": "Tô/Chén",
    "banana": "Chuối",
    "orange": "Cam",
    "apple": "Táo",
    "cell phone": "Điện thoại",
    "laptop": "Laptop",
    "book": "Sổ sách",
    "scissors": "Kéo",
    "knife": "Dao",
    "spoon": "Muỗng",
    "fork": "Nĩa",
}


def fmt_vnd(n):
    """Format tiền VND: 1.234.000đ"""
    return f"{int(n):,}đ".replace(",", ".")


# ====================== HEADER ======================
st.markdown(
    """
    <div class="hero-header">
        <h1>📸 Kiểm kê kho bằng AI</h1>
        <p>Chụp ảnh hoặc upload hình kệ hàng → AI tự động nhận diện & đếm số lượng</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ====================== LOAD MODEL YOLO ======================
@st.cache_resource
def load_yolo_model():
    """Load model YOLO. Ưu tiên model custom, fallback về yolov8n.pt."""
    try:
        from ultralytics import YOLO

        # Thử model custom trước
        try:
            model = YOLO("models/best.pt")
            return model, "models/best.pt (Custom)"
        except Exception:
            pass

        # Fallback – model COCO pretrained
        model = YOLO("yolov8n.pt")
        return model, "yolov8n.pt (COCO pretrained)"

    except ImportError:
        return None, "⚠️ Chưa cài ultralytics"


model, model_info = load_yolo_model()

if model is None:
    st.error(
        f"❌ **{model_info}**\n\n"
        "Vui lòng cài đặt:\n```\npip install ultralytics supervision\n```"
    )
    st.stop()

st.markdown(
    f"""
    <div class="info-alert success-alert">
        🤖 <b>Model đã sẵn sàng:</b> {model_info}
    </div>
    """,
    unsafe_allow_html=True,
)


# ====================== CHỌN NGUỒN ẢNH ======================
st.markdown("### 📷 Chọn nguồn ảnh")

tab_upload, tab_camera = st.tabs(["📁 Tải ảnh lên", "📱 Chụp từ camera"])

image_file = None

with tab_upload:
    uploaded = st.file_uploader(
        "Chọn ảnh kệ hàng, nguyên liệu...",
        type=["jpg", "jpeg", "png", "webp"],
        key="img_upload",
    )
    if uploaded:
        image_file = uploaded

with tab_camera:
    camera = st.camera_input("Chụp ảnh kệ hàng", key="img_camera")
    if camera:
        image_file = camera


# ====================== XỬ LÝ AI ======================
if image_file is None:
    st.markdown(
        """
        <div class="info-alert">
            💡 <b>Hướng dẫn:</b> Upload hoặc chụp ảnh kệ hàng, quầy bar, hoặc kho nguyên liệu.
            AI sẽ tự nhận diện và đếm số lượng từng loại hàng hoá.
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    import cv2
    import numpy as np
    from PIL import Image

    # Đọc ảnh
    image = Image.open(image_file)
    image_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)

    # Chạy YOLO inference
    with st.spinner("🤖 AI đang phân tích ảnh... Vui lòng chờ"):
        results = model(image_cv, conf=0.25)[0]

        # Vẽ bounding box bằng supervision (nếu có)
        try:
            import supervision as sv

            detections = sv.Detections.from_ultralytics(results)

            # Tạo labels
            labels = []
            for i in range(len(detections)):
                cls_id = int(detections.class_id[i])
                conf = float(detections.confidence[i])
                raw_name = results.names.get(cls_id, f"class_{cls_id}")
                vn_name = YOLO_CLASS_MAP.get(raw_name, raw_name)
                labels.append(f"{vn_name} {conf:.0%}")

            # Annotate
            box_annotator = sv.BoxAnnotator(thickness=2)
            label_annotator = sv.LabelAnnotator(text_scale=0.5, text_padding=4)
            annotated = box_annotator.annotate(image_cv.copy(), detections)
            annotated = label_annotator.annotate(annotated, detections, labels=labels)

        except ImportError:
            # Fallback: dùng plot() của ultralytics
            annotated = results.plot()

        # Đếm số lượng theo class
        class_counts = {}
        if results.boxes is not None:
            for box in results.boxes:
                cls_id = int(box.cls[0])
                raw_name = results.names.get(cls_id, f"class_{cls_id}")
                vn_name = YOLO_CLASS_MAP.get(raw_name, raw_name)
                class_counts[vn_name] = class_counts.get(vn_name, 0) + 1

    # ── Hiển thị kết quả: 2 cột ──────────────────────────────────
    st.markdown("---")
    st.markdown("### 🎯 Kết quả nhận diện")

    col_img, col_result = st.columns([1.2, 1])

    with col_img:
        st.markdown("**📷 Ảnh gốc**")
        st.image(image, use_container_width=True)

        st.markdown("**🔍 Ảnh đã phân tích**")
        annotated_rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
        st.image(annotated_rgb, use_container_width=True)

    with col_result:
        if class_counts:
            total_detected = sum(class_counts.values())

            st.markdown(
                f"""
                <div class="info-alert success-alert">
                    ✅ Phát hiện <b>{total_detected} vật thể</b> thuộc <b>{len(class_counts)} loại</b>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Bảng kết quả
            df_result = pd.DataFrame([
                {"Loại hàng hoá": k, "Số lượng": v}
                for k, v in sorted(class_counts.items(), key=lambda x: -x[1])
            ])
            st.dataframe(df_result, hide_index=True, use_container_width=True)

            # Metric
            c1, c2 = st.columns(2)
            c1.metric("📦 Tổng vật thể", str(total_detected))
            c2.metric("🏷️ Số loại", str(len(class_counts)))

            # ── Nhập chi phí ──────────────────────────────────────
            st.markdown("---")
            st.markdown("#### 💰 Chi phí nhập kho")
            ai_cost = st.number_input(
                "Tổng chi phí lô hàng (VNĐ)",
                min_value=0, value=0, step=10000,
                key="ai_scan_cost",
                help="Nhập tổng chi phí cho lô hàng vừa quét",
            )

            # ── Nút xác nhận nhập kho ─────────────────────────────
            st.markdown("---")
            if st.button(
                "✅ Xác nhận nhập kho",
                type="primary",
                use_container_width=True,
                key="btn_ai_confirm",
            ):
                try:
                    conn = sqlite3.connect(DB_PATH)
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    today_str = date.today().isoformat()

                    # Chia đều chi phí
                    n_types = len(class_counts)
                    cost_per = ai_cost / n_types if n_types > 0 else 0

                    for item_name, qty in class_counts.items():
                        conn.execute(
                            "INSERT INTO inventory "
                            "(item, category, quantity, cost, date, timestamp) "
                            "VALUES (?, ?, ?, ?, ?, ?)",
                            (item_name, "📸 Quét AI", qty, cost_per, today_str, timestamp),
                        )
                    conn.commit()
                    conn.close()

                    st.success(
                        f"🎉 Đã nhập kho thành công **{total_detected} vật thể** "
                        f"({len(class_counts)} loại) "
                        f"vào ngày **{date.today().strftime('%d/%m/%Y')}**!"
                    )
                    if ai_cost > 0:
                        st.info(f"💰 Tổng chi phí: **{fmt_vnd(ai_cost)}**")
                    st.balloons()

                except Exception as e:
                    st.error(f"❌ Lỗi khi lưu vào database: {e}")

        else:
            st.markdown(
                """
                <div class="info-alert warning-alert">
                    ⚠️ <b>Không phát hiện vật thể nào.</b><br>
                    Thử chụp lại ảnh rõ hơn, hoặc đặt hàng hoá ở vị trí sáng hơn.
                </div>
                """,
                unsafe_allow_html=True,
            )


# ── Footer ────────────────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
