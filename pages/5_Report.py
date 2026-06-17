"""
SmartCafé AI – 📊 Báo cáo & Xuất file
========================================
  • Xuất Excel (lịch sử nhập kho + bán hàng)
  • Lịch sử nhập kho (lọc theo thời gian)
  • Biểu đồ xu hướng nhập kho & bán hàng
  • Thống kê doanh thu
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import sqlite3
import io
from datetime import datetime

# ====================== CẤU HÌNH TRANG ======================
st.set_page_config(page_title="Báo cáo – SmartCafé AI", page_icon="📊", layout="wide")

try:
    from utils.theme import inject_custom_css
    inject_custom_css()
except ImportError:
    pass

DB_PATH = "cafe_inventory.db"

CATEGORY_COLORS = {
    "🧪 Nguyên liệu pha chế": "#8B6914",
    "🍊 Trái cây": "#C9663B",
    "☕ Cà phê": "#5E270A",
    "📦 Vật dụng": "#7A8948",
    "🥤 Nước ngọt & Khác": "#795548",
    "📸 Quét AI": "#4A2E1B",
}


def fmt_vnd(n):
    """Format tiền VND."""
    return f"{int(n):,}đ".replace(",", ".")


# ====================== HEADER ======================
st.markdown(
    """
    <div class="hero-header">
        <h1>📊 Báo cáo & Xuất dữ liệu</h1>
        <p>Xuất Excel, xem xu hướng tồn kho và thống kê doanh thu</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ====================== XUẤT EXCEL ======================
st.markdown("### 📥 Xuất báo cáo Excel")

col_desc, col_btn = st.columns([2, 1])
with col_desc:
    st.markdown(
        "Xuất toàn bộ **lịch sử nhập kho** và **lịch sử bán hàng** "
        "ra file Excel (nhiều sheet)."
    )
with col_btn:
    if st.button("📥 Tạo file Excel", type="primary", use_container_width=True):
        with st.spinner("📝 Đang tạo báo cáo..."):
            try:
                conn = sqlite3.connect(DB_PATH)
                inv_df = pd.read_sql_query(
                    "SELECT * FROM inventory ORDER BY date DESC, timestamp DESC", conn
                )
                sales_df_export = pd.read_sql_query(
                    "SELECT * FROM sales_history ORDER BY date DESC", conn
                )
                conn.close()

                # Đổi tên cột tiếng Việt
                rename_inv = {
                    "item": "Nguyên liệu", "category": "Nhóm",
                    "quantity": "Số lượng", "date": "Ngày",
                    "timestamp": "Thời gian",
                }
                if "cost" in inv_df.columns:
                    rename_inv["cost"] = "Chi phí (VNĐ)"
                inv_export = inv_df.rename(columns=rename_inv)

                sales_export = sales_df_export.rename(columns={
                    "date": "Ngày", "day_name": "Thứ",
                    "total_cups_sold": "Số ly bán", "revenue": "Doanh thu (VNĐ)",
                })

                # Tạo tổng hợp tồn kho
                summary = None
                if not inv_df.empty:
                    agg_cols = {"quantity": "sum"}
                    col_names = ["Nguyên liệu", "Nhóm", "Tổng tồn kho"]
                    if "cost" in inv_df.columns:
                        agg_cols["cost"] = "sum"
                        col_names.append("Tổng chi phí (VNĐ)")
                    summary = inv_df.groupby(["item", "category"]).agg(agg_cols).reset_index()
                    summary.columns = col_names

                # Ghi Excel
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine="openpyxl") as writer:
                    if summary is not None:
                        summary.to_excel(writer, sheet_name="Tổng hợp tồn kho", index=False)
                    inv_export.to_excel(writer, sheet_name="Lịch sử nhập kho", index=False)
                    sales_export.to_excel(writer, sheet_name="Lịch sử bán hàng", index=False)

                st.session_state["excel_data"] = output.getvalue()
                st.success("✅ Đã tạo file Excel thành công!")

            except Exception as e:
                st.error(f"❌ Lỗi: {e}")

if "excel_data" in st.session_state:
    filename = f"SmartCafe_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    st.download_button(
        label="⬇️ Tải xuống Excel",
        data=st.session_state["excel_data"],
        file_name=filename,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

st.markdown("---")


# ====================== LỊCH SỬ NHẬP KHO ======================
st.markdown("### 📜 Lịch sử nhập kho")

# Bộ lọc
col_f1, col_f2 = st.columns(2)
with col_f1:
    days_filter = st.selectbox(
        "Lọc theo thời gian", [7, 14, 30, 90], index=2,
        format_func=lambda x: f"{x} ngày gần nhất",
    )
with col_f2:
    conn = sqlite3.connect(DB_PATH)
    categories = pd.read_sql_query("SELECT DISTINCT category FROM inventory", conn)
    conn.close()
    cat_options = ["Tất cả"] + (categories["category"].tolist() if not categories.empty else [])
    cat_filter = st.selectbox("Lọc theo nhóm", cat_options)

# Query lịch sử
conn = sqlite3.connect(DB_PATH)
query = (
    f"SELECT * FROM inventory "
    f"WHERE date >= date('now', '-{days_filter} days') "
)
if cat_filter != "Tất cả":
    query += f"AND category = '{cat_filter}' "
query += "ORDER BY date DESC, timestamp DESC"
history_df = pd.read_sql_query(query, conn)
conn.close()

if not history_df.empty:
    hist_cols = ["item", "category", "quantity"]
    hist_rename = {
        "item": "Nguyên liệu", "category": "Nhóm",
        "quantity": "Số lượng",
    }
    if "cost" in history_df.columns:
        hist_cols.append("cost")
        hist_rename["cost"] = "Chi phí (VNĐ)"
    hist_cols += ["date", "timestamp"]
    hist_rename.update({"date": "Ngày", "timestamp": "Thời gian"})

    hist_display = history_df[hist_cols].rename(columns=hist_rename)
    if "Chi phí (VNĐ)" in hist_display.columns:
        hist_display["Chi phí (VNĐ)"] = hist_display["Chi phí (VNĐ)"].apply(
            lambda x: fmt_vnd(x) if x > 0 else "—"
        )

    # Metric tổng chi phí
    total_inv_cost = history_df["cost"].sum() if "cost" in history_df.columns else 0
    if total_inv_cost > 0:
        st.metric("💰 Tổng chi phí nhập kho", fmt_vnd(total_inv_cost))

    st.dataframe(hist_display, hide_index=True, use_container_width=True)

    # ── Biểu đồ nhập kho theo ngày ───────────────────────────────
    st.markdown("### 📈 Xu hướng nhập kho theo ngày")

    history_df["date_dt"] = pd.to_datetime(history_df["date"])
    daily_total = history_df.groupby("date_dt")["quantity"].sum().reset_index()
    daily_total = daily_total.sort_values("date_dt")

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=daily_total["date_dt"], y=daily_total["quantity"],
        mode="lines+markers+text",
        text=daily_total["quantity"].astype(int),
        textposition="top center",
        line=dict(color="#5E270A", width=2.5),
        marker=dict(size=7, color="#C9663B"),
        fill="tozeroy", fillcolor="rgba(94,39,10,0.06)",
    ))

    fig.update_layout(
        height=350, margin=dict(l=20, r=20, t=20, b=40),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(title="Ngày", tickformat="%d/%m"),
        yaxis=dict(title="Số lượng nhập", gridcolor="rgba(0,0,0,0.04)"),
    )
    st.plotly_chart(fig, use_container_width=True)

    # ── Biểu đồ nhập kho theo nhóm ───────────────────────────────
    st.markdown("### 📊 Nhập kho theo nhóm")

    by_cat = history_df.groupby("category")["quantity"].sum().reset_index()
    by_cat.columns = ["Nhóm", "Tổng"]
    colors = [CATEGORY_COLORS.get(c, "#795548") for c in by_cat["Nhóm"]]

    fig_pie = go.Figure(go.Pie(
        labels=by_cat["Nhóm"], values=by_cat["Tổng"],
        marker=dict(colors=colors),
        textinfo="label+value", hole=0.45,
    ))
    fig_pie.update_layout(
        height=350, margin=dict(l=20, r=20, t=20, b=20), showlegend=False,
    )
    st.plotly_chart(fig_pie, use_container_width=True)

else:
    st.info("📭 Chưa có lịch sử nhập kho trong khoảng thời gian này.")

st.markdown("---")


# ====================== THỐNG KÊ BÁN HÀNG ======================
st.markdown("### ☕ Thống kê bán hàng")

conn = sqlite3.connect(DB_PATH)
sales_df = pd.read_sql_query(
    f"SELECT * FROM sales_history "
    f"WHERE date >= date('now', '-{days_filter} days') ORDER BY date ASC",
    conn,
)
conn.close()

if not sales_df.empty:
    total_cups = int(sales_df["total_cups_sold"].sum())
    total_revenue = sales_df["revenue"].sum()
    avg_cups = int(sales_df["total_cups_sold"].mean())

    c1, c2, c3 = st.columns(3)
    c1.metric("☕ Tổng ly bán", f"{total_cups:,}".replace(",", "."))
    c2.metric("💰 Doanh thu", fmt_vnd(total_revenue))
    c3.metric("📊 TB ly/ngày", str(avg_cups))

    # Biểu đồ doanh thu
    sales_df["date"] = pd.to_datetime(sales_df["date"])

    fig2 = go.Figure()
    fig2.add_trace(go.Bar(
        x=sales_df["date"], y=sales_df["revenue"],
        marker_color="#5E270A", name="Doanh thu",
        hovertemplate="<b>%{x|%d/%m}</b><br>%{y:,.0f}đ<extra></extra>",
    ))
    fig2.add_trace(go.Scatter(
        x=sales_df["date"], y=sales_df["total_cups_sold"] * 35000,
        mode="lines", name="Xu hướng",
        line=dict(color="#C9663B", width=2, dash="dot"),
    ))
    fig2.update_layout(
        height=350, margin=dict(l=20, r=20, t=20, b=40),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(tickformat="%d/%m"),
        yaxis=dict(title="VNĐ", gridcolor="rgba(0,0,0,0.04)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig2, use_container_width=True)

    # Biểu đồ theo ngày trong tuần
    st.markdown("### 📅 Bán hàng theo ngày trong tuần")
    avg_by_day = (
        sales_df.groupby("day_name")["total_cups_sold"]
        .mean().round(0).astype(int)
    )
    order = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ Nhật"]
    avg_by_day = avg_by_day.reindex(order)

    fig3 = go.Figure(go.Bar(
        x=avg_by_day.index, y=avg_by_day.values,
        marker_color=["#795548"] * 5 + ["#C9663B"] * 2,
        text=avg_by_day.values, textposition="outside",
        textfont=dict(size=14, color="#2D1A11"),
    ))
    fig3.update_layout(
        height=320, margin=dict(l=20, r=20, t=20, b=40),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(title="Số ly TB", gridcolor="rgba(0,0,0,0.04)"),
    )
    st.plotly_chart(fig3, use_container_width=True)
    st.caption("📌 _Cuối tuần (cam) thường có doanh số cao hơn ngày thường._")

else:
    st.info("📭 Chưa có dữ liệu bán hàng.")

st.markdown("---")
st.caption(f"📋 Báo cáo tạo lúc: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
