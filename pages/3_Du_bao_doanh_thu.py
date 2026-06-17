import streamlit as st
import sqlite3
import pandas as pd
import plotly.graph_objects as go
from prophet import Prophet
import os

st.set_page_config(page_title="Dự báo doanh thu", page_icon="📈", layout="wide")

try:
    from utils.theme import inject_custom_css
    inject_custom_css()
except ImportError:
    pass

st.markdown('<div class="hero-header"><h1>📈 Dự báo Doanh Thu AI</h1><p>Phân tích xu hướng và dự đoán kinh doanh bằng công nghệ Prophet (Meta)</p></div>', unsafe_allow_html=True)

if "username" not in st.session_state or not st.session_state["username"]:
    st.warning("Vui lòng đăng nhập ở trang chủ trước khi sử dụng chức năng này.")
    st.stop()

DB_PATH = "cafe_inventory.db"

def get_sales_data():
    if not os.path.exists(DB_PATH):
        return pd.DataFrame()
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT date, revenue FROM sales_history ORDER BY date ASC", conn)
    conn.close()
    return df

st.markdown("""
<div class="info-alert">
Trang này sử dụng thuật toán <strong>Prophet</strong> của Meta để phân tích xu hướng lịch sử bán hàng (90 ngày) và dự báo doanh thu cho <strong>14 ngày tiếp theo</strong>. Giúp chủ tiệm cà phê chuẩn bị trước nguyên liệu nhập kho.
</div>
""", unsafe_allow_html=True)

df = get_sales_data()

if df.empty or len(df) < 10:
    st.warning("Không có đủ dữ liệu lịch sử bán hàng để dự báo. Hãy chờ thêm vài ngày!")
else:
    # Xử lý dữ liệu cho Prophet
    prophet_df = df.rename(columns={'date': 'ds', 'revenue': 'y'})
    
    with st.spinner("AI đang huấn luyện mô hình dự báo..."):
        # Khởi tạo và train model Prophet
        m = Prophet(yearly_seasonality=False, daily_seasonality=False)
        m.fit(prophet_df)
        
        # Tạo dataframe cho 14 ngày tới
        future = m.make_future_dataframe(periods=14)
        forecast = m.predict(future)
    
    # Chuẩn bị dữ liệu vẽ biểu đồ bằng Plotly
    historical = forecast[forecast['ds'] <= prophet_df['ds'].max()]
    predicted = forecast[forecast['ds'] > prophet_df['ds'].max()]
    
    fig = go.Figure()
    
    # Biểu đồ Doanh thu thực tế
    fig.add_trace(go.Scatter(
        x=df['date'], y=df['revenue'],
        mode='lines+markers',
        name='Doanh thu thực tế (VNĐ)',
        line=dict(color='blue')
    ))
    
    # Biểu đồ Dự báo
    fig.add_trace(go.Scatter(
        x=predicted['ds'], y=predicted['yhat'],
        mode='lines+markers',
        name='Doanh thu dự báo',
        line=dict(color='orange', dash='dot')
    ))
    
    # Khoảng tin cậy (Confidence Interval)
    fig.add_trace(go.Scatter(
        x=predicted['ds'].tolist() + predicted['ds'].tolist()[::-1],
        y=predicted['yhat_upper'].tolist() + predicted['yhat_lower'].tolist()[::-1],
        fill='toself',
        fillcolor='rgba(255,165,0,0.2)',
        line=dict(color='rgba(255,255,255,0)'),
        hoverinfo="skip",
        showlegend=False,
        name='Khoảng sai số'
    ))

    fig.update_layout(
        title="Biểu đồ Thực tế và Dự báo Doanh thu (14 ngày tới)",
        xaxis_title="Ngày",
        yaxis_title="Doanh thu (VNĐ)",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(showgrid=False, linecolor='#EAE0D5'),
        yaxis=dict(showgrid=True, gridcolor='#EAE0D5', gridwidth=1, linecolor='#EAE0D5')
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.divider()
    
    # Hiển thị số liệu chi tiết
    st.subheader("Bảng chi tiết dự báo 7 ngày tới")
    next_7_days = predicted.head(7)[['ds', 'yhat', 'yhat_lower', 'yhat_upper']]
    next_7_days['ds'] = next_7_days['ds'].dt.strftime('%d/%m/%Y')
    next_7_days.columns = ['Ngày', 'Dự báo (VNĐ)', 'Tối thiểu (VNĐ)', 'Tối đa (VNĐ)']
    
    # Format tiền tệ
    for col in ['Dự báo (VNĐ)', 'Tối thiểu (VNĐ)', 'Tối đa (VNĐ)']:
        next_7_days[col] = next_7_days[col].apply(lambda x: f"{int(x):,}")
        
    st.dataframe(next_7_days, hide_index=True, use_container_width=True)
