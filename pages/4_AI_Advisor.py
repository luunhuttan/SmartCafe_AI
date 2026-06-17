"""
SmartCafé AI – 🧠 AI Advisor - Gợi ý thông minh
==================================================
  • Tồn kho hiện tại (tóm tắt)
  • Dự báo bán hàng 7 ngày tới (Prophet)
  • Gợi ý nhập kho thông minh bằng tiếng Việt
  • Biểu đồ actual vs forecast
  • Chatbot trợ lý ảo (Mock-up)
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sqlite3
import io
import sys
from datetime import datetime

# ====================== CẤU HÌNH TRANG ======================
st.set_page_config(page_title="AI Advisor – SmartCafé AI", page_icon="🧠", layout="wide")

try:
    from utils.theme import inject_custom_css
    inject_custom_css()
except ImportError:
    pass

# ====================== HẰNG SỐ ======================
DB_PATH = "cafe_inventory.db"
FORECAST_DAYS = 7
SAFETY_BUFFER = 0.15  # Buffer an toàn 15%

DAY_NAMES = {
    0: "Thứ 2", 1: "Thứ 3", 2: "Thứ 4",
    3: "Thứ 5", 4: "Thứ 6", 5: "Thứ 7", 6: "Chủ Nhật",
}

# Nguyên liệu quan trọng – ngưỡng an toàn tối thiểu
CRITICAL_ITEMS = {
    "Cà phê xanh lá (phin)": 5,
    "Cà phê pha máy (dương)": 5,
    "Cà phê G7": 3,
    "Sữa tươi": 5,
    "Sữa đặc": 3,
    "Ly nhựa": 30,
    "Ly giấy": 20,
    "Nắp ly nhựa": 30,
    "Nắp ly giấy": 20,
    "Ống hút nhỏ": 20,
    "Ống hút to": 20,
    "Đường": 3,
    "Bột béo": 3,
    "Chanh": 5,
    "Cam": 3,
    "Nước suối": 5,
}


# ====================== HÀM HỖ TRỢ ======================
def get_stock():
    """Lấy tồn kho tổng hợp theo nguyên liệu."""
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(
        "SELECT item, category, SUM(quantity) as qty "
        "FROM inventory GROUP BY item, category ORDER BY category, item",
        conn,
    )
    conn.close()
    return df


def get_sales_data():
    """Lấy dữ liệu bán hàng cho Prophet."""
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM sales_history ORDER BY date ASC", conn)
    conn.close()
    return df


def fmt(n):
    """Format số kiểu VN: 1.234"""
    return f"{int(n):,}".replace(",", ".")


# ====================== HEADER ======================
st.markdown(
    """
    <div class="hero-header">
        <h1>🧠 AI Advisor – Gợi ý thông minh</h1>
        <p>Dự báo nhu cầu bán hàng & gợi ý quản lý tồn kho bằng AI</p>
    </div>
    """,
    unsafe_allow_html=True,
)

today = datetime.now()
dow = today.weekday()
day_name = DAY_NAMES.get(dow, "")
st.markdown(
    f"📅 Hôm nay: **{day_name}, {today.strftime('%d/%m/%Y')}** • "
    f"⏰ {today.strftime('%H:%M')}"
)


# ====================== TỒN KHO HIỆN TẠI ======================
st.markdown("---")
st.markdown("### 📦 Tồn kho hiện tại")

stock_df = get_stock()

if stock_df.empty:
    st.warning("⚠️ Chưa có dữ liệu tồn kho. Hãy nhập kho trước!")
else:
    # Hiển thị theo nhóm – dạng card nhỏ gọn
    for cat in stock_df["category"].unique():
        cat_df = stock_df[stock_df["category"] == cat]
        st.markdown(f"**{cat}**")
        cols = st.columns(5)
        for i, (_, row) in enumerate(cat_df.iterrows()):
            qty = int(row["qty"])
            item = row["item"]
            threshold = CRITICAL_ITEMS.get(item, 0)

            # Phân loại trạng thái
            if threshold > 0 and qty <= 0:
                border, emoji = "#A43922", "🔴"
            elif threshold > 0 and qty < threshold:
                border, emoji = "#C9663B", "🟡"
            else:
                border, emoji = "#7A8948", "🟢"

            with cols[i % 5]:
                st.markdown(
                    f"""
                    <div class="flat-card" style="border-top: 4px solid {border}; padding: 1rem; margin-bottom: 0.8rem; text-align: center;">
                        <div style="font-size: 1.4rem; margin-bottom: 0.3rem;">{emoji}</div>
                        <div style="font-size: 0.85rem; font-weight: 600; color: #3A2318;">{item}</div>
                        <div style="font-size: 1.8rem; font-weight: 600; color: {border}; margin-top: 0.2rem;">{qty}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


# ====================== DỰ BÁO BÁN HÀNG (PROPHET) ======================
st.markdown("---")
st.markdown(f"### 📈 Dự báo bán hàng {FORECAST_DAYS} ngày tới")

sales_df = get_sales_data()
forecast_df = None

if sales_df.empty or len(sales_df) < 14:
    st.info("📊 Chưa đủ dữ liệu bán hàng để dự báo (cần ≥ 14 ngày).")
else:
    with st.spinner("🔮 AI đang phân tích xu hướng và dự báo..."):
        try:
            from prophet import Prophet

            prophet_df = pd.DataFrame({
                "ds": pd.to_datetime(sales_df["date"]),
                "y": sales_df["total_cups_sold"].astype(float),
            })

            model = Prophet(
                daily_seasonality=False,
                weekly_seasonality=True,
                yearly_seasonality=False,
                changepoint_prior_scale=0.05,
                seasonality_prior_scale=10.0,
            )
            model.add_seasonality(name="monthly", period=30.5, fourier_order=3)

            # Tắt output spam của Prophet
            old_stdout = sys.stdout
            sys.stdout = io.StringIO()
            model.fit(prophet_df)
            sys.stdout = old_stdout

            future = model.make_future_dataframe(periods=FORECAST_DAYS)
            forecast = model.predict(future)

            forecast_df = forecast[forecast["ds"] > prophet_df["ds"].max()].copy()
            forecast_df = forecast_df[["ds", "yhat", "yhat_lower", "yhat_upper"]]

            for col in ["yhat", "yhat_lower", "yhat_upper"]:
                forecast_df[col] = forecast_df[col].clip(lower=0).round(0).astype(int)

            forecast_df["Thứ"] = forecast_df["ds"].dt.weekday.map(DAY_NAMES)

            # ── Bảng dự báo ──────────────────────────────────────
            disp = forecast_df.copy()
            disp.columns = ["Ngày", "Dự báo (ly)", "Thấp nhất", "Cao nhất", "Thứ"]
            disp["Ngày"] = pd.to_datetime(disp["Ngày"]).dt.strftime("%d/%m/%Y")
            st.dataframe(
                disp[["Ngày", "Thứ", "Dự báo (ly)", "Thấp nhất", "Cao nhất"]],
                hide_index=True, use_container_width=True,
            )

            total_forecast = int(forecast_df["yhat"].sum())
            total_buffer = int(total_forecast * (1 + SAFETY_BUFFER))

            c1, c2, c3 = st.columns(3)
            c1.metric("📊 Tổng dự báo", f"{fmt(total_forecast)} ly")
            c2.metric("🛡️ Buffer an toàn 15%", f"{fmt(total_buffer)} ly")
            c3.metric("📈 Trung bình/ngày", f"{fmt(total_forecast // FORECAST_DAYS)} ly")

            # ── Biểu đồ Actual vs Forecast ────────────────────────
            st.markdown("### 📉 Biểu đồ xu hướng & dự báo")
            fig = go.Figure()

            # Dữ liệu thực tế (30 ngày gần nhất)
            actual = sales_df.tail(30).copy()
            actual["date"] = pd.to_datetime(actual["date"])

            fig.add_trace(go.Scatter(
                x=actual["date"], y=actual["total_cups_sold"],
                mode="lines+markers", name="Thực tế",
                line=dict(color="#5E270A", width=2.5),
                marker=dict(size=5),
                fill="tozeroy", fillcolor="rgba(94,39,10,0.06)",
            ))

            fig.add_trace(go.Scatter(
                x=forecast_df["ds"], y=forecast_df["yhat"],
                mode="lines+markers", name="Dự báo AI",
                line=dict(color="#C9663B", width=2.5, dash="dash"),
                marker=dict(size=8, symbol="star", color="#C9663B"),
            ))

            # Khoảng tin cậy
            fig.add_trace(go.Scatter(
                x=pd.concat([forecast_df["ds"], forecast_df["ds"][::-1]]),
                y=pd.concat([forecast_df["yhat_upper"], forecast_df["yhat_lower"][::-1]]),
                fill="toself", fillcolor="rgba(201,102,59,0.1)",
                line=dict(color="rgba(0,0,0,0)"),
                name="Khoảng tin cậy", hoverinfo="skip",
            ))

            fig.update_layout(
                height=400, margin=dict(l=20, r=20, t=20, b=40),
                plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(title="Ngày", tickformat="%d/%m"),
                yaxis=dict(title="Số ly bán", gridcolor="rgba(0,0,0,0.04)"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(fig, use_container_width=True)

        except ImportError:
            st.error("❌ Chưa cài Prophet. Chạy: `pip install prophet`")
        except Exception as e:
            st.error(f"❌ Lỗi dự báo: {e}")


# ====================== GỢI Ý THÔNG MINH ======================
st.markdown("---")
st.markdown("### 💡 Gợi ý thông minh từ AI")
st.caption(f"_Phân tích cho **{day_name}, {today.strftime('%d/%m/%Y')}**_")

suggestions = []

# ── 1. Gợi ý theo ngày trong tuần ────────────────────────────────
if dow == 4:  # Thứ 6
    suggestions.append({
        "type": "info", "icon": "📅",
        "msg": (
            f"Hôm nay **{day_name}** → Buổi tối thường đông khách. "
            "Nên chuẩn bị thêm **cà phê pha máy**, **sữa tươi**, "
            "**siro** và **ly nhựa** để đủ phục vụ."
        ),
    })
elif dow in (5, 6):  # Cuối tuần
    suggestions.append({
        "type": "info", "icon": "🎉",
        "msg": (
            f"Hôm nay **{day_name}** → Cuối tuần lượng khách tăng **30–50%**. "
            "Đảm bảo đủ trái cây tươi (cam, chanh), sữa, ly và ống hút!"
        ),
    })

# ── 2. Kiểm tra nguyên liệu quan trọng ──────────────────────────
if not stock_df.empty:
    stock_dict = dict(zip(stock_df["item"], stock_df["qty"]))

    for item, threshold in CRITICAL_ITEMS.items():
        qty = stock_dict.get(item, 0)
        if qty <= 0:
            suggestions.append({
                "type": "error", "icon": "🚨",
                "msg": f"**{item}** đã **HẾT HÀNG**! Cần nhập kho ngay lập tức.",
            })
        elif qty < threshold:
            need = threshold * 2 - int(qty)
            suggestions.append({
                "type": "warning", "icon": "⚠️",
                "msg": (
                    f"**{item}** còn **{int(qty)}** "
                    f"(dưới ngưỡng an toàn {threshold}). "
                    f"→ Nên nhập thêm **{need}** để đủ qua cuối tuần."
                ),
            })

# ── 3. Gợi ý từ kết quả dự báo ──────────────────────────────────
if forecast_df is not None and not forecast_df.empty:
    total_forecast = int(forecast_df["yhat"].sum())
    total_buffer = int(total_forecast * (1 + SAFETY_BUFFER))

    # Kiểm tra ly đủ không
    if not stock_df.empty:
        ly_nhua = stock_dict.get("Ly nhựa", 0)
        ly_giay = stock_dict.get("Ly giấy", 0)
        total_ly = int(ly_nhua + ly_giay)

        if total_ly < total_buffer:
            deficit = total_buffer - total_ly
            pct = round(total_ly / max(total_buffer, 1) * 100)
            suggestions.append({
                "type": "warning", "icon": "🥤",
                "msg": (
                    f"Tổng ly hiện có: **{total_ly} ly** — "
                    f"đủ **{pct}%** nhu cầu dự báo. "
                    f"→ Cần nhập thêm **{deficit} ly** trước cuối tuần."
                ),
            })
        else:
            pct = round(total_ly / max(total_buffer, 1) * 100)
            suggestions.append({
                "type": "success", "icon": "✅",
                "msg": (
                    f"Tổng ly: **{total_ly}** — "
                    f"đủ **{pct}%** nhu cầu dự báo. Yên tâm!"
                ),
            })

    # Tổng kết dự báo
    weekend_forecast = forecast_df[
        forecast_df["ds"].dt.weekday.isin([5, 6])
    ]["yhat"].sum()

    suggestions.append({
        "type": "info", "icon": "📊",
        "msg": (
            f"Dự báo **{FORECAST_DAYS} ngày** tới: ~**{fmt(total_forecast)} ly** "
            f"(buffer 15%: **{fmt(total_buffer)} ly**). "
            f"Cuối tuần: ~**{fmt(int(weekend_forecast))} ly**."
        ),
    })

    # Nhắc chuẩn bị cuối tuần
    days_to_weekend = (5 - dow) % 7
    if 0 < days_to_weekend <= 2:
        suggestions.append({
            "type": "info", "icon": "📋",
            "msg": (
                f"Còn **{days_to_weekend} ngày** nữa là cuối tuần. "
                f"Dự báo cuối tuần bán ~**{int(weekend_forecast)} ly**. "
                "Khuyến nghị kiểm kê và nhập hàng trước **Thứ 7**."
            ),
        })

# ── Hiển thị gợi ý ───────────────────────────────────────────────
if not suggestions:
    st.success("✅ Mọi thứ đều ổn! Không có gợi ý đặc biệt hôm nay.")
else:
    type_classes = {
        "error": "info-alert warning-alert",
        "warning": "info-alert warning-alert",
        "success": "info-alert success-alert",
        "info": "info-alert",
    }
    for s in suggestions:
        css_class = type_classes.get(s["type"], "info-alert")
        st.markdown(
            f"""
            <div class="{css_class}">
                <div style="font-size: 1.4rem;">{s['icon']}</div>
                <div>{s['msg']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ====================== PHÂN TÍCH THEO NGÀY TRONG TUẦN ===========
st.markdown("---")
st.markdown("### 📅 Phân tích bán hàng theo ngày trong tuần")

if not sales_df.empty:
    recent = sales_df.tail(60).copy()
    avg_by_day = (
        recent.groupby("day_name")["total_cups_sold"]
        .mean().round(0).astype(int)
    )
    order = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ Nhật"]
    avg_by_day = avg_by_day.reindex(order)

    fig2 = go.Figure(go.Bar(
        x=avg_by_day.index, y=avg_by_day.values,
        marker_color=["#795548"] * 5 + ["#C9663B"] * 2,
        text=avg_by_day.values, textposition="outside",
        textfont=dict(size=14, color="#2D1A11"),
    ))
    fig2.update_layout(
        height=350, margin=dict(l=20, r=20, t=20, b=40),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(title="Số ly TB", gridcolor="rgba(0,0,0,0.04)"),
    )
    st.plotly_chart(fig2, use_container_width=True)
    st.caption("📌 _TB số ly bán theo ngày (60 ngày gần nhất). Cuối tuần = cam._")
else:
    st.info("Chưa có dữ liệu bán hàng.")


# ====================== TRỢ LÝ ẢO CHATBOT (MOCK-UP) =============
st.markdown("---")
st.markdown("### 💬 Chat với Trợ lý Quản lý Kho")
st.caption("Trợ lý ảo tích hợp dữ liệu kho thời gian thực.")

# Khởi tạo lịch sử chat
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "☕ Chào chủ quán! Tôi là Trợ lý AI của **Tiệm Cà phê Hỷ**.\n\n"
                "Bạn có thể hỏi tôi về:\n"
                "- 📦 Tồn kho hiện tại (VD: *\"Kho còn ly nhựa không?\"*)\n"
                "- ⚠️ Hàng sắp hết (VD: *\"Hàng nào đang thiếu?\"*)\n"
                "- 📈 Dự báo & Gợi ý (VD: *\"Gợi ý nhập hàng cuối tuần\"*)\n"
                "- ☕ Cà phê (VD: *\"Cà phê còn đủ không?\"*)"
            ),
        }
    ]

# Hiển thị lịch sử chat
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Xử lý input
if prompt := st.chat_input("Hỏi trợ lý AI về tình hình kho..."):
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Logic trả lời dựa trên keyword + dữ liệu thật
    prompt_lower = prompt.lower()
    response = ""

    if any(kw in prompt_lower for kw in ["ly", "nhựa", "giấy", "ống hút", "nắp"]):
        total_ly = 0
        if not stock_df.empty:
            ly_nhua = stock_df[stock_df["item"] == "Ly nhựa"]["qty"].sum() if "Ly nhựa" in stock_df["item"].values else 0
            ly_giay = stock_df[stock_df["item"] == "Ly giấy"]["qty"].sum() if "Ly giấy" in stock_df["item"].values else 0
            total_ly = int(ly_nhua + ly_giay)
        response = (
            f"📦 Hiện tại kho đang có tổng cộng **{total_ly} ly** "
            f"(ly nhựa + ly giấy).\n\n"
            "Dựa theo dự báo, cuối tuần sẽ cần nhiều hơn bình thường. "
            "Nên kiểm tra lại và đặt thêm nếu cần trước **Thứ 6** anh nhé!"
        )

    elif any(kw in prompt_lower for kw in ["cà phê", "cafe", "coffee", "phin", "máy"]):
        cf_info = []
        if not stock_df.empty:
            cf_items = stock_df[stock_df["category"] == "☕ Cà phê"]
            for _, r in cf_items.iterrows():
                cf_info.append(f"• **{r['item']}**: {int(r['qty'])} đơn vị")
        if cf_info:
            response = "☕ **Tồn kho Cà phê hiện tại:**\n\n" + "\n".join(cf_info)
            response += "\n\nKho cà phê đang ở mức ổn. Nên kiểm kê lại vào **Thứ 5** hàng tuần."
        else:
            response = "☕ Chưa có dữ liệu tồn kho cà phê. Hãy nhập kho trước nhé!"

    elif any(kw in prompt_lower for kw in ["gợi ý", "khuyên", "dự báo", "nhập hàng", "order"]):
        response = (
            "📊 **Gợi ý nhập hàng thông minh:**\n\n"
            "Dựa vào thuật toán Prophet dự báo **7 ngày tới**, "
            "nhu cầu sẽ tăng **30–50%** vào Thứ Bảy & Chủ Nhật.\n\n"
            "**Khuyến nghị:**\n"
            "1. 🥤 Đặt thêm **ly nhựa + nắp + ống hút** (ít nhất 50 bộ)\n"
            "2. 🍊 Nhập **trái cây tươi** (cam, chanh) sáng Thứ 6\n"
            "3. ☕ Kiểm tra **cà phê pha máy** và **sữa tươi**\n"
            "4. 🧊 Chuẩn bị đá viên đầy đủ\n\n"
            "⏰ Thời điểm tốt nhất để order: **sáng Thứ 6**."
        )

    elif any(kw in prompt_lower for kw in ["hết", "thiếu", "hụt", "cảnh báo", "warning"]):
        empty_items = []
        low_items = []
        if not stock_df.empty:
            stock_dict_local = dict(zip(stock_df["item"], stock_df["qty"]))
            for item, thresh in CRITICAL_ITEMS.items():
                qty = stock_dict_local.get(item, 0)
                if qty <= 0:
                    empty_items.append(f"🔴 **{item}** — HẾT HÀNG")
                elif qty < thresh:
                    low_items.append(f"🟡 **{item}** — Còn {int(qty)} (ngưỡng: {thresh})")

        if empty_items or low_items:
            response = "🚨 **Báo cáo nguyên liệu cần chú ý:**\n\n"
            if empty_items:
                response += "\n".join(empty_items) + "\n\n"
            if low_items:
                response += "\n".join(low_items)
            response += "\n\n→ Anh cần lên đơn đặt gấp cho các mục trên!"
        else:
            response = "✅ Tuyệt vời! Tất cả nguyên liệu thiết yếu đều trên ngưỡng an toàn. Không có gì đáng lo!"

    elif any(kw in prompt_lower for kw in ["tồn kho", "kho", "còn gì", "tổng"]):
        if not stock_df.empty:
            total = int(stock_df["qty"].sum())
            n_items = len(stock_df)
            response = (
                f"📦 **Tổng quan kho:**\n\n"
                f"• Tổng tồn kho: **{fmt(total)}** đơn vị\n"
                f"• Số mặt hàng: **{n_items}**\n"
                f"• Số nhóm: **{stock_df['category'].nunique()}**\n\n"
                "Xem chi tiết ở bảng tồn kho phía trên hoặc trang **📦 Tồn kho** nhé!"
            )
        else:
            response = "📭 Kho hiện chưa có dữ liệu. Hãy nhập kho trước!"

    elif any(kw in prompt_lower for kw in ["xin chào", "hello", "hi", "chào"]):
        response = (
            f"☕ Chào chủ quán! Hôm nay là **{day_name}**.\n\n"
            "Tôi sẵn sàng hỗ trợ bạn quản lý kho. Hãy hỏi tôi bất cứ điều gì!"
        )

    else:
        response = (
            "🤔 Dạ, em chưa hiểu rõ câu hỏi. Chủ quán có thể thử hỏi:\n\n"
            "• *\"Kho còn ly nhựa không?\"*\n"
            "• *\"Hàng nào đang thiếu?\"*\n"
            "• *\"Gợi ý nhập hàng cuối tuần\"*\n"
            "• *\"Tồn kho hiện tại thế nào?\"*\n"
            "• *\"Cà phê còn đủ không?\"*"
        )

    with st.chat_message("assistant"):
        st.markdown(response)
    st.session_state.messages.append({"role": "assistant", "content": response})

st.markdown("<br>", unsafe_allow_html=True)
