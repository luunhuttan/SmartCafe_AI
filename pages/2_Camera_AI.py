import streamlit as st
import cv2
import numpy as np
from ultralytics import YOLO
import tempfile
import os
import pandas as pd
import sqlite3
from datetime import datetime
from utils.logger import get_logger
from app import ITEM_CATEGORY

logger = get_logger(__name__)
DB_PATH = "cafe_inventory.db"

st.set_page_config(page_title="Camera AI", page_icon="👁️", layout="wide")

try:
    from utils.theme import inject_custom_css
    inject_custom_css()
except ImportError:
    pass

st.markdown('<div class="hero-header"><h1>👁️ Nhận diện AI tại Quán</h1><p>Ứng dụng Computer Vision (YOLOv8) để phân tích hình ảnh thực tế tự động</p></div>', unsafe_allow_html=True)

if "username" not in st.session_state or not st.session_state["username"]:
    st.warning("Vui lòng đăng nhập ở trang chủ trước khi sử dụng chức năng này.")
    st.stop()

# Load mô hình YOLO
@st.cache_resource
def load_model():
    # Kiểm tra xem có file best.pt không
    model_path = "best.pt"
    if not os.path.exists(model_path):
        model_path = "models/best.pt" # Tìm thử trong thư mục models
        
    if os.path.exists(model_path):
        return YOLO(model_path)
    else:
        st.error("Chưa tìm thấy file `best.pt`. Tạm thời dùng model mặc định `yolov8n.pt`.")
        return YOLO("yolov8n.pt")

model = load_model()

col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("Tùy chọn Đầu vào")
    input_type = st.radio("Chọn nguồn hình ảnh:", ["Tải ảnh lên", "Webcam"])
    
    if input_type == "Tải ảnh lên":
        uploaded_file = st.file_uploader("Chọn một bức ảnh...", type=["jpg", "jpeg", "png"])
        
with col2:
    st.subheader("Kết quả Phân tích")
    
    if input_type == "Tải ảnh lên" and uploaded_file is not None:
        # Đọc ảnh từ file upload
        file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
        image = cv2.imdecode(file_bytes, 1)
        
        # Nhận diện với YOLO (dùng cho model tự train nên không cần lọc classes)
        with st.spinner("Đang phân tích hình ảnh..."):
            results = model.predict(image)
            
            # Lấy ảnh kết quả
            res_plotted = results[0].plot()
            # Chuyển đổi màu BGR (OpenCV) sang RGB (Streamlit)
            res_rgb = cv2.cvtColor(res_plotted, cv2.COLOR_BGR2RGB)
            
            # Đếm số lượng
            counts = {}
            for box in results[0].boxes:
                cls_id = int(box.cls[0])
                cls_name = model.names[cls_id]
                counts[cls_name] = counts.get(cls_name, 0) + 1
                
        st.image(res_rgb, caption="Ảnh sau khi nhận diện", use_container_width=True)
        
        # Hiển thị thống kê
        st.markdown("### 📊 Thống kê trên khung hình")
        if counts:
            for name, count in counts.items():
                st.markdown(f'<div class="info-alert">🎯 Phát hiện <strong>{count}</strong> {name}</div>', unsafe_allow_html=True)
                
            st.markdown("---")
            st.markdown("### 📝 Xác nhận Nhập Kho")
            st.caption("Bạn có thể điều chỉnh lại số lượng hoặc thêm/xóa bớt các mục trước khi lưu vào kho:")
            
            # Chuẩn bị dữ liệu cho bảng
            initial_data = [{"Mặt hàng": name, "Số lượng": count, "Giá trị (VNĐ/đơn vị)": 30000} for name, count in counts.items()]
            df_counts = pd.DataFrame(initial_data)
            
            # Bảng cho phép chỉnh sửa
            edited_df = st.data_editor(
                df_counts, 
                num_rows="dynamic",
                use_container_width=True,
                key="inventory_editor"
            )
            
            if st.button("Lưu tất cả vào kho", type="primary"):
                conn = sqlite3.connect(DB_PATH)
                c = conn.cursor()
                now = datetime.now()
                added_count = 0
                
                for _, row in edited_df.iterrows():
                    item_name = str(row["Mặt hàng"]).strip()
                    try:
                        item_qty = float(row["Số lượng"])
                        item_cost = float(row["Giá trị (VNĐ/đơn vị)"])
                    except:
                        continue
                        
                    if item_name != "" and item_qty > 0 and item_name != "nan":
                        # Tìm category (nếu có trong app.py)
                        category = ITEM_CATEGORY.get(item_name, "📦 Khác")
                        
                        c.execute(
                            "INSERT INTO inventory (item, category, quantity, cost, date, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
                            (item_name, category, item_qty, item_cost, now.strftime("%Y-%m-%d"), now.isoformat())
                        )
                        added_count += 1
                        
                        # Ghi log để đẩy lên ELK
                        logger.info(
                            f"AI Nhập kho: {item_qty} {item_name} (Giá: {item_cost})", 
                            extra={
                                "action": "import_inventory_ai", 
                                "username": st.session_state["username"],
                                "item": item_name,
                                "category": category,
                                "quantity": item_qty,
                                "cost": item_cost
                            }
                        )
                
                conn.commit()
                conn.close()
                if added_count > 0:
                    st.markdown(f'<div class="success-alert">✅ Đã lưu thành công <strong>{added_count}</strong> mặt hàng vào kho!</div>', unsafe_allow_html=True)
                else:
                    st.markdown('<div class="warning-alert">⚠️ Không có mặt hàng nào hợp lệ để lưu.</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="warning-alert">⚠️ Không phát hiện đối tượng mục tiêu nào trong ảnh.</div>', unsafe_allow_html=True)
            
    elif input_type == "Webcam":
        st.info("Tính năng Webcam đang được bảo trì hoặc cần chạy trên môi trường local với quyền truy cập Camera.")
        st.markdown("*(Gợi ý: Mở terminal chạy `streamlit run app.py` trên máy cá nhân để sử dụng tốt nhất)*")
