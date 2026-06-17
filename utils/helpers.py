"""
SmartCafé AI - Tiện ích hỗ trợ chung
======================================
Các hàm helper dùng chung trong toàn bộ ứng dụng.
"""

import io
import logging
from datetime import datetime

import pandas as pd

from utils.constants import CLASS_DISPLAY_NAMES, WEEKDAY_NAMES_VI

logger = logging.getLogger(__name__)


def format_datetime_vi(dt_str: str) -> str:
    """Chuyển đổi datetime string sang định dạng tiếng Việt dễ đọc."""
    try:
        if isinstance(dt_str, str):
            dt = datetime.fromisoformat(dt_str)
        else:
            dt = dt_str
        weekday = WEEKDAY_NAMES_VI.get(dt.weekday(), "")
        return f"{weekday}, {dt.strftime('%d/%m/%Y %H:%M')}"
    except Exception:
        return str(dt_str)


def format_number_vi(number: int) -> str:
    """Format số theo kiểu Việt Nam (dấu chấm phân cách hàng nghìn)."""
    return f"{number:,}".replace(",", ".")


def format_currency_vi(amount: float) -> str:
    """Format tiền tệ VND."""
    return f"{amount:,.0f}đ".replace(",", ".")


def export_to_excel(data_dict: dict) -> bytes:
    """
    Xuất nhiều DataFrame ra file Excel với nhiều sheet.

    Args:
        data_dict: Dict {sheet_name: DataFrame}

    Returns:
        Bytes của file Excel
    """
    output = io.BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for sheet_name, df in data_dict.items():
            if not df.empty:
                # Đổi tên cột sang tiếng Việt nếu cần
                df_export = _translate_columns(df.copy())
                df_export.to_excel(writer, sheet_name=sheet_name, index=False)

    return output.getvalue()


def _translate_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Dịch tên cột sang tiếng Việt cho báo cáo Excel."""
    column_mapping = {
        "item_class": "Mã hàng",
        "display_name": "Tên hàng",
        "quantity": "Số lượng",
        "unit": "Đơn vị",
        "safety_threshold": "Ngưỡng an toàn",
        "last_updated": "Cập nhật lần cuối",
        "quantity_change": "Số lượng thay đổi",
        "change_type": "Loại thay đổi",
        "note": "Ghi chú",
        "timestamp": "Thời gian",
        "date": "Ngày",
        "day_of_week": "Thứ",
        "day_name": "Tên ngày",
        "total_cups_sold": "Số ly bán",
        "revenue": "Doanh thu",
    }
    df.rename(columns=column_mapping, inplace=True)
    return df


def get_current_weekday_info() -> dict:
    """Lấy thông tin ngày hiện tại."""
    now = datetime.now()
    return {
        "weekday": now.weekday(),
        "day_name": WEEKDAY_NAMES_VI.get(now.weekday(), ""),
        "date": now.strftime("%d/%m/%Y"),
        "time": now.strftime("%H:%M"),
        "is_weekend": now.weekday() >= 5,
    }


def create_empty_counts() -> dict:
    """Tạo dict counts rỗng với tất cả class = 0."""
    from utils.constants import YOLO_CLASSES
    return {cls: 0 for cls in YOLO_CLASSES}
