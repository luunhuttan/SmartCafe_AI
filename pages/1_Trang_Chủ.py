"""
SmartCafé AI – 🏠 Trang chủ
==============================
Dashboard tổng quan:
  • Giới thiệu dự án
  • 3 metric cards
  • Danh sách nguyên liệu theo nhóm
"""

import streamlit as st

st.set_page_config(page_title="Trang chủ – SmartCafé AI", page_icon="☕", layout="wide")

try:
    from utils.theme import inject_custom_css
    inject_custom_css()
except ImportError:
    pass

# ====================== CATEGORIES ======================
CATEGORIES = {
    "🧪 Nguyên liệu pha chế": [
        "Mứt đào", "Mứt chanh dây", "Mứt dâu tằm", "Mứt việt quất", "Mứt mãng cầu",
        "Siro việt quất", "Siro đào", "Siro sâm dứa",
        "Bột cacao", "Bột kem trứng", "Muối", "Đường", "Bột béo",
        "Bột frappe", "Bột rau câu",
        "Oreo", "Mật ong", "Đào hộp", "Bơ đậu phộng",
        "Trà đá lài", "Bột milk foam phô mai", "Sữa chua", "B one",
        "Trà đen hoàng gia", "Thạch củ năng", "Trà gói gừng", "Trà cozy đào",
        "Lipton", "Bột matcha", "Trà nhân trần", "Trà thanh nhiệt",
        "Sữa tươi", "Sữa đặc", "Rich", "Top",
    ],
    "🍊 Trái cây": ["Cam", "Tắc", "Gừng tươi", "Chanh"],
    "☕ Cà phê": [
        "Cà phê xanh lá (phin)", "Cà phê pha máy (dương)",
        "Cà phê chồn", "Cà phê Trung Nguyên I", "Cà phê G7",
    ],
    "📦 Vật dụng": [
        "Giấy cuộn", "Giấy in bill", "Giấy ăn",
        "Nước rửa chén", "Nước rửa tay",
        "Nắp ly giấy", "Ly giấy", "Ly nhựa", "Nắp ly nhựa",
        "Ống hút nhỏ", "Ống hút to", "Nước lau sàn",
    ],
    "🥤 Nước ngọt & Khác": [
        "Bò húc", "Coca", "7up", "Nước suối", "Mì ly",
        "Sắn dây", "Dừa sấy", "Thạch dừa", "Cốt dừa", "Dừa",
        "Dừa sấy nhỏ", "Bơ", "Siro lựu",
    ],
}

# ====================== HEADER ======================
st.markdown(
    """
    <div class="hero-header">
        <h1>Tiệm Cà phê Hỷ</h1>
        <p>Hệ thống Quản trị & Dự báo Tồn kho Thông minh (SmartCafé AI)</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ====================== METRIC CARDS ======================
metrics = [
    ("⏱️", "Tiết kiệm thời gian", "90%", "Tự động đếm so với đếm tay", "#7A8948", "#F1F4EB"),
    ("🎯", "Độ chính xác", "92%+", "Công nghệ nhận diện YOLOv8", "#4A2E1B", "#F6F3E9"),
    ("📉", "Giảm lãng phí", "35%", "Tối ưu dự báo bằng AI Prophet", "#C9663B", "#FAF2EF"),
]

cols = st.columns(3)
for col, (icon, title, value, desc, color, bg) in zip(cols, metrics):
    with col:
        st.markdown(
            f"""
            <div class="flat-card metric-card" style="border-top: 4px solid {color}; padding: 1.5rem;">
                <div class="metric-icon" style="color: {color}; background-color: {bg}; border: none;">{icon}</div>
                <div class="metric-value" style="color: {color}; font-size: 2.2rem; margin-bottom: 0.2rem;">{value}</div>
                <div class="metric-title" style="color: #3A2318; font-weight: 600; font-size: 1.05rem;">{title}</div>
                <div class="metric-title" style="color: #795548; font-size: 0.9rem; margin-top: 0;">{desc}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown("<br>", unsafe_allow_html=True)

# ====================== THÔNG TIN & HƯỚNG DẪN ======================
col1, col2 = st.columns([1, 1], gap="large")

with col1:
    st.markdown("### Về Hệ thống")
    st.info("""
    **SmartCafé AI** biến quy trình bán lẻ truyền thống thành một luồng dữ liệu thông minh. 
    Hệ thống giúp quản lý kho hiệu quả, dự báo mức thiếu hụt, tự động hóa khâu kiểm kê và loại bỏ rủi ro thất thoát hàng hoá.
    """)
    st.markdown("""
    **Công nghệ cốt lõi:**
    - **YOLOv8/v11** – Xử lý ảnh và Computer Vision
    - **Prophet** – Time-series Forecasting (Dự báo chuỗi thời gian)
    - **Streamlit** – Giao diện tương tác tốc độ cao
    """)

with col2:
    st.markdown("### Hướng dẫn Cốt lõi")
    st.markdown(
        """
        <div class="info-alert success-alert" style="margin-bottom: 0.8rem;">
            <b>1. Nhập kho:</b> Sử dụng module Quét Ảnh hoặc nhập tay số lượng hàng ngày.
        </div>
        <div class="info-alert" style="margin-bottom: 0.8rem;">
            <b>2. Kho hiện tại:</b> Theo dõi trạng thái tồn kho thực tế, cảnh báo hàng sắp hết.
        </div>
        <div class="info-alert" style="margin-bottom: 0.8rem; background-color: #F1EFF7; border-color: #7C6992; color: #43335A;">
            <b>3. AI Tư Vấn:</b> Cung cấp dự báo lượng hàng cần thiết 7 ngày tới.
        </div>
        """,
        unsafe_allow_html=True
    )

st.markdown("---")

# ====================== BẢNG DANH MỤC ======================
st.markdown("### Danh mục Kế toán")
total = sum(len(v) for v in CATEGORIES.values())
st.caption(f"Hệ thống đang cấu hình theo dõi số lượng cho tổng cộng **{total} mặt hàng**.")

cat_cols = st.columns(2)
for idx, (cat_name, items) in enumerate(CATEGORIES.items()):
    with cat_cols[idx % 2]:
        with st.expander(f"{cat_name} ({len(items)} items)", expanded=False):
             st.markdown(", ".join([f"`{item}`" for item in items]))

# ── Footer ────────────────────────────────────────────────────────
st.markdown("<br><br>", unsafe_allow_html=True)
