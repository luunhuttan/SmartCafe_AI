"""
SmartCafé AI - Entry Point & Cấu hình chung
=============================================
• Khởi tạo database (inventory + sales_history)
• Định nghĩa danh sách nguyên liệu & nhóm hàng
• Sidebar + trang chào mừng
"""

import streamlit as st
import sqlite3
import numpy as np
from datetime import datetime, timedelta
from utils.logger import get_logger
from utils.alerting import send_telegram_alert

logger = get_logger(__name__)

# ====================== CẤU HÌNH TRANG ======================
st.set_page_config(
    page_title="SmartCafé AI",
    page_icon="☕",
    layout="wide",
    initial_sidebar_state="expanded",
)

try:
    from utils.theme import inject_custom_css
    inject_custom_css()
except ImportError:
    pass

DB_PATH = "cafe_inventory.db"

# ====================== DANH SÁCH NGUYÊN LIỆU ======================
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
    "🍊 Trái cây": [
        "Cam", "Tắc", "Gừng tươi", "Chanh",
    ],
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

# Danh sách phẳng tất cả nguyên liệu
ALL_ITEMS = []
ITEM_CATEGORY = {}
for cat, items in CATEGORIES.items():
    for item in items:
        ALL_ITEMS.append(item)
        ITEM_CATEGORY[item] = cat


# ====================== KHỞI TẠO DATABASE ======================
def init_database():
    """Tạo các bảng cần thiết nếu chưa tồn tại."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Bảng nhập kho – mỗi dòng = 1 nguyên liệu nhập trong 1 ngày
    c.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT '',
            quantity REAL NOT NULL DEFAULT 0,
            cost REAL NOT NULL DEFAULT 0,
            date TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)

    # Bảng lịch sử bán hàng – dữ liệu cho Prophet forecast
    c.execute("""
        CREATE TABLE IF NOT EXISTS sales_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            day_of_week INTEGER NOT NULL,
            day_name TEXT NOT NULL,
            total_cups_sold INTEGER DEFAULT 0,
            revenue REAL DEFAULT 0
        )
    """)

    # Tạo dữ liệu bán hàng mẫu 90 ngày nếu chưa có
    c.execute("SELECT COUNT(*) FROM sales_history")
    if c.fetchone()[0] == 0:
        _generate_sample_sales(c)

    conn.commit()
    conn.close()


def _generate_sample_sales(cursor):
    """
    Tạo dữ liệu bán hàng mẫu 90 ngày.
    Pattern quán cà phê: cuối tuần đông hơn, Thứ 6 tối đông.
    """
    np.random.seed(42)
    today = datetime.now().date()
    day_names = {
        0: "Thứ 2", 1: "Thứ 3", 2: "Thứ 4",
        3: "Thứ 5", 4: "Thứ 6", 5: "Thứ 7", 6: "Chủ Nhật",
    }
    base = {0: 120, 1: 110, 2: 115, 3: 125, 4: 160, 5: 200, 6: 180}

    for i in range(90, 0, -1):
        d = today - timedelta(days=i)
        dow = d.weekday()
        cups = max(50, int(base[dow] + np.random.normal(0, base[dow] * 0.15)))
        cursor.execute(
            "INSERT INTO sales_history "
            "(date, day_of_week, day_name, total_cups_sold, revenue) "
            "VALUES (?, ?, ?, ?, ?)",
            (d.isoformat(), dow, day_names[dow], cups, cups * 35000),
        )


# Chạy init khi app khởi động
try:
    init_database()
    logger.info("Database checked/initialized successfully", extra={"action": "system_startup"})
except Exception as e:
    logger.error(f"Database initialization failed: {e}", extra={"action": "system_startup", "error": str(e)})



# ====================== SIDEBAR ======================
# Lời khuyên: Đổi tên file ở thư mục "pages/" sẽ làm tự động thay đổi Text ở sidebar list.
st.sidebar.markdown("---")
st.sidebar.caption("SmartCafé AI © 2026 | Dự án AI quản lý kho")


# ====================== TRANG CHÀO MỪNG ======================

# --- Login System (ISO 27001 - A.12.4.1/A.12.4.3) ---
if "username" not in st.session_state:
    st.session_state["username"] = None

if "failed_attempts" not in st.session_state:
    st.session_state["failed_attempts"] = 0

if not st.session_state["username"]:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("## 🔐 Đăng nhập hệ thống")
        
        # Nếu đang bị khóa vì Brute-force
        if st.session_state["failed_attempts"] >= 3:
            st.error("🚨 TÀI KHOẢN TẠM KHÓA do nhập sai quá nhiều lần!")
            st.warning("Đã gửi cảnh báo khẩn cấp đến Quản trị viên (Telegram/Email).")
            st.stop()
            
        with st.form("login_form"):
            username_input = st.text_input("Tên đăng nhập (Username)", placeholder="Nhập tên đăng nhập của bạn (vd: admin)...")
            password_input = st.text_input("Mật khẩu (Password)", type="password", placeholder="Nhập mật khẩu...")
            submit = st.form_submit_button("Đăng nhập")
            
            if submit:
                # Giả lập database user: admin / admin
                if username_input.strip() == "admin" and password_input == "admin":
                    st.session_state["username"] = username_input.strip()
                    st.session_state["failed_attempts"] = 0
                    logger.info("User logged in successfully", extra={"username": username_input.strip(), "action": "user_login"})
                    st.rerun()
                else:
                    st.session_state["failed_attempts"] += 1
                    attempts = st.session_state["failed_attempts"]
                    
                    # GHI LOG CẢNH BÁO CHO KIBANA
                    logger.warning(
                        f"Failed login attempt ({attempts}/3)", 
                        extra={"username": username_input.strip(), "action": "login_failed", "failed_count": attempts}
                    )
                    
                    if attempts >= 3:
                        msg = f"<b>🚨 CẢNH BÁO BRUTE-FORCE</b>\nPhát hiện 3 lần đăng nhập sai liên tiếp!\n<b>User:</b> {username_input.strip()}\n<b>Thời gian:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                        send_telegram_alert(msg)
                        st.rerun()
                    else:
                        st.error(f"Sai tên đăng nhập hoặc mật khẩu! (Lần {attempts}/3)")
    st.stop()

st.sidebar.markdown(f"👤 **Đăng nhập với:** {st.session_state['username']}")
if st.sidebar.button("Đăng xuất"):
    logger.info("User logged out", extra={"username": st.session_state["username"], "action": "user_logout"})
    st.session_state["username"] = None
    st.rerun()

col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    st.image("assets/logo.jpg", use_container_width=True)

st.markdown(
    """
    <div class="hero-header" style="text-align: center; padding: 3rem 1rem;">
        <h1 style="font-size: 3.2rem; font-weight: 800; letter-spacing: -1px;">Tiệm Cà phê Hỷ</h1>
        <p style="font-size: 1.2rem; margin-top: 1rem; font-weight: 400;">
            Hệ thống quản lý kho cà phê thông minh bằng trí tuệ nhân tạo
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.info("👈 **Chọn trang từ menu bên trái** để bắt đầu sử dụng hệ thống.")

# ── Thống kê nhanh ───────────────────────────────────────────────
st.markdown("### 📋 Tổng quan hệ thống")
cols = st.columns(5)
cat_icons = ["🧪", "🍊", "☕", "📦", "🥤"]
for col, (cat_name, items), icon in zip(cols, CATEGORIES.items(), cat_icons):
    with col:
        st.markdown(
            f"""
            <div class="glass-card metric-card">
                <div class="metric-icon">{icon}</div>
                <div class="metric-title">{cat_name.split(' ', 1)[1]}</div>
                <div class="metric-value">{len(items)}</div>
                <div class="metric-desc">mặt hàng</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown(
    f"<p style='text-align:center; margin-top:1rem; color:#888;'>"
    f"Tổng cộng <strong>{len(ALL_ITEMS)} nguyên liệu</strong> được quản lý</p>",
    unsafe_allow_html=True,
)