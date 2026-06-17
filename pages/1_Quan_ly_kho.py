import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
from utils.logger import get_logger

logger = get_logger(__name__)

st.set_page_config(page_title="Quản lý kho", page_icon="📦", layout="wide")

from utils.theme import inject_custom_css
inject_custom_css()

st.markdown('<div class="hero-header"><h1>📦 Quản lý Kho Nguyên Liệu</h1><p>Hệ thống theo dõi và kiểm soát xuất nhập tồn thông minh</p></div>', unsafe_allow_html=True)

# Kiểm tra đăng nhập
if "username" not in st.session_state or not st.session_state["username"]:
    st.warning("Vui lòng đăng nhập ở trang chủ trước khi sử dụng chức năng này.")
    st.stop()

DB_PATH = "cafe_inventory.db"

# Import CATEGORIES từ app.py (nếu cần, nhưng tốt nhất lấy từ DB hoặc cứng)
from app import CATEGORIES, ALL_ITEMS, ITEM_CATEGORY

def get_inventory_data():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM inventory ORDER BY timestamp DESC", conn)
    conn.close()
    return df

def add_inventory(item, category, quantity, cost):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    now = datetime.now()
    c.execute(
        "INSERT INTO inventory (item, category, quantity, cost, date, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
        (item, category, quantity, cost, now.strftime("%Y-%m-%d"), now.isoformat())
    )
    conn.commit()
    conn.close()
    # Ghi log nhập kho để ELK stack có thể phân tích
    logger.info(
        f"Nhập kho: {quantity} {item} (Giá: {cost})", 
        extra={
            "action": "import_inventory", 
            "username": st.session_state["username"],
            "item": item,
            "category": category,
            "quantity": quantity,
            "cost": cost
        }
    )

st.subheader("➕ Nhập kho mới")
with st.form("add_inventory_form"):
    col1, col2 = st.columns(2)
    with col1:
        selected_category = st.selectbox("Chọn nhóm nguyên liệu", list(CATEGORIES.keys()))
        selected_item = st.selectbox("Chọn nguyên liệu", CATEGORIES[selected_category])
    with col2:
        quantity = st.number_input("Số lượng (kg/lít/hộp)", min_value=0.1, value=1.0, step=0.1)
        cost = st.number_input("Giá trị (VNĐ)", min_value=0, value=50000, step=5000)
    
    submitted = st.form_submit_button("Lưu vào kho")
    if submitted:
        add_inventory(selected_item, selected_category, quantity, cost)
        st.success(f"Đã thêm {quantity} x {selected_item} vào kho thành công!")
        st.rerun()

st.divider()

st.subheader("📊 Lịch sử nhập kho & Tồn kho hiện tại")
df = get_inventory_data()

if df.empty:
    st.info("Kho hiện tại đang trống. Hãy nhập nguyên liệu mới.")
else:
    # Tổng hợp tồn kho
    st.markdown("**Tổng hợp số lượng theo nguyên liệu:**")
    summary_df = df.groupby(["category", "item"])["quantity"].sum().reset_index()
    summary_df.columns = ["Nhóm", "Nguyên liệu", "Tổng số lượng"]
    st.dataframe(summary_df, use_container_width=True, hide_index=True)
    
    st.markdown("**Lịch sử các lần nhập:**")
    display_df = df[["id", "date", "category", "item", "quantity", "cost"]]
    display_df.columns = ["ID", "Ngày", "Nhóm", "Nguyên liệu", "Số lượng", "Giá trị"]
    st.dataframe(display_df, use_container_width=True, hide_index=True)
