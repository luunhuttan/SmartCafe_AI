"""
SmartCafé AI – 📦 Tồn kho hiện tại
=====================================
Hiển thị:
  • Tổng quan nhanh (metrics)
  • Bảng tồn kho group by item
  • Biểu đồ cột Plotly top 10 nguyên liệu
  • Cảnh báo nguyên liệu dưới ngưỡng an toàn
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import sqlite3

# ====================== CẤU HÌNH TRANG ======================
st.set_page_config(page_title="Tồn kho – SmartCafé AI", page_icon="📦", layout="wide")

try:
    from utils.theme import inject_custom_css
    inject_custom_css()
except ImportError:
    pass

DB_PATH = "cafe_inventory.db"

# Màu sắc cho từng nhóm (tone cà phê)
CATEGORY_COLORS = {
    "🧪 Nguyên liệu pha chế": "#8B6914",
    "🍊 Trái cây": "#C9663B",
    "☕ Cà phê": "#5E270A",
    "📦 Vật dụng": "#7A8948",
    "🥤 Nước ngọt & Khác": "#795548",
    "📸 Quét AI": "#4A2E1B",
    "📌 Khác": "#999",
}

# Ngưỡng cảnh báo hàng sắp hết
LOW_STOCK_THRESHOLD = 5


def fmt_vnd(n):
    """Format tiền VND."""
    return f"{int(n):,}đ".replace(",", ".")


# ====================== HEADER ======================
st.markdown(
    """
    <div class="hero-header">
        <h1>📦 Tồn kho hiện tại</h1>
        <p>Tổng quan số liệu tồn kho theo nhóm hàng</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ====================== TRUY VẤN DỮ LIỆU ======================
conn = sqlite3.connect(DB_PATH)
df = pd.read_sql_query("SELECT * FROM inventory ORDER BY timestamp DESC", conn)
conn.close()

if df.empty:
    st.markdown(
        """
        <div class="info-alert warning-alert">
            📭 <b>Chưa có dữ liệu tồn kho.</b><br>
            Hãy vào trang <b>Kiểm kê kho bằng AI</b> để nhập dữ liệu đầu tiên.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

# Tổng hợp theo nguyên liệu
summary = df.groupby(["item", "category"]).agg(
    quantity=("quantity", "sum"),
    cost=("cost", "sum"),
).reset_index()
summary.columns = ["Nguyên liệu", "Nhóm", "Tồn kho", "Chi phí"]
summary = summary.sort_values(["Nhóm", "Nguyên liệu"])


# ====================== TỔNG QUAN NHANH (METRICS) ======================
total_qty = int(summary["Tồn kho"].sum())
total_items = len(summary)
total_categories = summary["Nhóm"].nunique()
total_cost = summary["Chi phí"].sum()
latest_date = df["date"].max()

cols_m = st.columns(5)
cols_m[0].metric("📦 Tổng tồn kho", f"{total_qty:,}".replace(",", "."))
cols_m[1].metric("🏷️ Mặt hàng", str(total_items))
cols_m[2].metric("📂 Nhóm hàng", str(total_categories))
cols_m[3].metric("💰 Tổng chi phí", fmt_vnd(total_cost))
cols_m[4].metric("📅 Nhập gần nhất", latest_date)

st.markdown("<br>", unsafe_allow_html=True)


# ====================== CẢNH BÁO HÀNG SẮP HẾT ======================
low_stock = summary[summary["Tồn kho"] < LOW_STOCK_THRESHOLD]

if not low_stock.empty:
    st.markdown("### ⚠️ Cảnh báo hàng sắp hết")
    for _, row in low_stock.iterrows():
        qty = int(row["Tồn kho"])
        if qty <= 0:
            st.error(f"🚨 **{row['Nguyên liệu']}** — ĐÃ HẾT HÀNG!")
        else:
            st.warning(
                f"⚠️ **{row['Nguyên liệu']}** — Còn **{qty}** "
                f"(dưới ngưỡng an toàn {LOW_STOCK_THRESHOLD})"
            )
    st.markdown("---")


# ====================== BẢNG TỒN KHO THEO NHÓM ======================
st.markdown("### 📋 Bảng tồn kho theo nhóm")

for group_name in summary["Nhóm"].unique():
    group_df = summary[summary["Nhóm"] == group_name].copy()
    group_total = int(group_df["Tồn kho"].sum())
    group_cost = group_df["Chi phí"].sum()
    color = CATEGORY_COLORS.get(group_name, "#795548")

    st.markdown(
        f"""
        <div class="flat-card" style="border-left: 5px solid {color}; padding: 1rem 1.2rem; margin-bottom: 0.8rem;">
            <span style="font-size: 1.1rem; font-weight: 600; color: #2D1A11;">{group_name}</span>
            <span style="float: right; font-weight: 500; color: #795548;">
                Tồn: <span style="color: {color}; font-size: 1.1rem; font-weight: 600;">{group_total}</span>
                &nbsp;|&nbsp; Chi phí: <span style="color: #C9663B;">{fmt_vnd(group_cost)}</span>
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    display_df = group_df[["Nguyên liệu", "Tồn kho", "Chi phí"]].reset_index(drop=True)
    display_df["Chi phí"] = display_df["Chi phí"].apply(
        lambda x: fmt_vnd(x) if x > 0 else "—"
    )
    st.dataframe(
        display_df,
        hide_index=True,
        use_container_width=True,
        height=min(len(group_df) * 36 + 38, 400),
    )


# ====================== BIỂU ĐỒ TOP 10 TỒN KHO ======================
st.markdown("### 📊 Top nguyên liệu tồn kho nhiều nhất")

top_n = min(10, len(summary))
top_items = summary.nlargest(top_n, "Tồn kho")
colors = [CATEGORY_COLORS.get(cat, "#795548") for cat in top_items["Nhóm"]]

fig = go.Figure()
fig.add_trace(go.Bar(
    x=top_items["Nguyên liệu"],
    y=top_items["Tồn kho"],
    marker=dict(color=colors, line=dict(color="rgba(0,0,0,0.08)", width=1)),
    text=top_items["Tồn kho"].astype(int),
    textposition="outside",
    textfont=dict(size=13, color="#2D1A11"),
    hovertemplate="<b>%{x}</b><br>Tồn kho: %{y}<br>%{customdata}<extra></extra>",
    customdata=top_items["Nhóm"],
))

fig.update_layout(
    xaxis_tickangle=-35,
    height=420,
    margin=dict(l=20, r=20, t=30, b=120),
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    yaxis=dict(title="Số lượng", gridcolor="rgba(0,0,0,0.04)"),
    bargap=0.3,
)

st.plotly_chart(fig, use_container_width=True)


# ====================== BIỂU ĐỒ TRÒN THEO NHÓM ======================
st.markdown("### 📈 Phân bổ tồn kho theo nhóm")

group_summary = summary.groupby("Nhóm")["Tồn kho"].sum().reset_index()
group_colors = [CATEGORY_COLORS.get(g, "#795548") for g in group_summary["Nhóm"]]

fig2 = go.Figure(go.Pie(
    labels=group_summary["Nhóm"],
    values=group_summary["Tồn kho"],
    marker=dict(colors=group_colors),
    textinfo="label+value",
    textfont=dict(size=12),
    hole=0.45,
))

fig2.update_layout(
    height=380,
    margin=dict(l=20, r=20, t=20, b=20),
    showlegend=False,
)

st.plotly_chart(fig2, use_container_width=True)


# ====================== LỊCH SỬ NHẬP GẦN NHẤT ======================
st.markdown("### 📜 Lịch sử nhập kho gần nhất")

recent = df.head(20)
cols_show = ["item", "category", "quantity", "date", "timestamp"]
col_rename = {
    "item": "Nguyên liệu", "category": "Nhóm",
    "quantity": "Số lượng", "date": "Ngày", "timestamp": "Thời gian",
}
if "cost" in recent.columns:
    cols_show.insert(3, "cost")
    col_rename["cost"] = "Chi phí (VNĐ)"

recent_display = recent[cols_show].rename(columns=col_rename)
if "Chi phí (VNĐ)" in recent_display.columns:
    recent_display["Chi phí (VNĐ)"] = recent_display["Chi phí (VNĐ)"].apply(
        lambda x: fmt_vnd(x) if x > 0 else "—"
    )
st.dataframe(recent_display, hide_index=True, use_container_width=True)

st.markdown("<br>", unsafe_allow_html=True)
