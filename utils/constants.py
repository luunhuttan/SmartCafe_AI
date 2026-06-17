"""
SmartCafé AI - Hằng số và cấu hình chung
==========================================
Tập trung toàn bộ cấu hình để dễ bảo trì và thay đổi.
"""

# ── Danh sách class YOLO ──────────────────────────────────────────────────────
# Thứ tự phải khớp với file data.yaml khi train model
YOLO_CLASSES = [
    "chai_cf_size_M",
    "chai_cf_size_L",
    "bich_cf_1kg",
    "siro_vani",
    "siro_socola",
    "ly_nhua_size_M",
    "ly_nhua_size_L",
]

# ── Tên hiển thị tiếng Việt cho từng class ────────────────────────────────────
CLASS_DISPLAY_NAMES = {
    "chai_cf_size_M": "Chai cà phê Size M",
    "chai_cf_size_L": "Chai cà phê Size L",
    "bich_cf_1kg": "Bịch cà phê 1kg",
    "siro_vani": "Siro Vani",
    "siro_socola": "Siro Socola",
    "ly_nhua_size_M": "Ly nhựa Size M",
    "ly_nhua_size_L": "Ly nhựa Size L",
}

# ── Đơn vị tính ───────────────────────────────────────────────────────────────
CLASS_UNITS = {
    "chai_cf_size_M": "chai",
    "chai_cf_size_L": "chai",
    "bich_cf_1kg": "bịch",
    "siro_vani": "chai",
    "siro_socola": "chai",
    "ly_nhua_size_M": "ly",
    "ly_nhua_size_L": "ly",
}

# ── Ngưỡng tồn kho an toàn (cảnh báo khi dưới mức này) ──────────────────────
SAFETY_THRESHOLDS = {
    "chai_cf_size_M": 10,
    "chai_cf_size_L": 8,
    "bich_cf_1kg": 5,
    "siro_vani": 3,
    "siro_socola": 3,
    "ly_nhua_size_M": 50,
    "ly_nhua_size_L": 50,
}

# ── Màu sắc cho biểu đồ ──────────────────────────────────────────────────────
CHART_COLORS = {
    "chai_cf_size_M": "#8B4513",
    "chai_cf_size_L": "#A0522D",
    "bich_cf_1kg": "#D2691E",
    "siro_vani": "#FFD700",
    "siro_socola": "#6B3A2A",
    "ly_nhua_size_M": "#4FC3F7",
    "ly_nhua_size_L": "#0288D1",
}

# ── Cấu hình YOLO ─────────────────────────────────────────────────────────────
YOLO_MODEL_PATH = "models/best.pt"
YOLO_CONFIDENCE_THRESHOLD = 0.25
YOLO_IOU_THRESHOLD = 0.45

# ── Cấu hình Database ─────────────────────────────────────────────────────────
DATABASE_PATH = "cafe_inventory.db"

# ── Cấu hình Prophet ──────────────────────────────────────────────────────────
FORECAST_DAYS = 7
SAFETY_BUFFER_PERCENT = 0.15  # Buffer an toàn 15%

# ── Cấu hình giao diện ────────────────────────────────────────────────────────
APP_TITLE = "☕ SmartCafé AI"
APP_ICON = "☕"
APP_DESCRIPTION = "Quản lý tồn kho thông minh bằng AI"

# ── Tên các ngày trong tuần (tiếng Việt) ──────────────────────────────────────
WEEKDAY_NAMES_VI = {
    0: "Thứ 2",
    1: "Thứ 3",
    2: "Thứ 4",
    3: "Thứ 5",
    4: "Thứ 6",
    5: "Thứ 7",
    6: "Chủ Nhật",
}
