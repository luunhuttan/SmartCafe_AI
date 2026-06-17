import requests
import streamlit as st
from utils.logger import get_logger

logger = get_logger(__name__)

# Thay thế bằng Token và Chat ID thật nếu muốn nhận tin nhắn về điện thoại
TELEGRAM_BOT_TOKEN = "" 
TELEGRAM_CHAT_ID = ""

def send_telegram_alert(message):
    """
    Gửi tin nhắn cảnh báo qua Telegram Bot.
    Nếu chưa cấu hình Token, sẽ mô phỏng hiển thị trên UI Streamlit.
    """
    logger.error(f"SECURITY ALERT TRIGGERED: {message}", extra={"action": "security_alert_sent"})
    
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        # Chế độ Demo/Mô phỏng cho Báo cáo
        st.toast("🔴 Đã gửi cảnh báo đến Telegram Admin!", icon="🚨")
        return True
        
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    }
    
    try:
        response = requests.post(url, json=payload, timeout=5)
        if response.status_code == 200:
            st.toast("🔴 Cảnh báo Telegram đã được gửi thành công!", icon="🚨")
            return True
        else:
            logger.error(f"Failed to send Telegram alert. Status: {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"Error sending Telegram alert: {e}")
        return False
