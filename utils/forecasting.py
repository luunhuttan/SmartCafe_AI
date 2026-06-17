"""
SmartCafé AI - Module dự báo bán hàng bằng Prophet
====================================================
Sử dụng Facebook Prophet để dự báo nhu cầu bán hàng
và tạo các gợi ý thông minh cho quán cà phê.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional

import pandas as pd
import numpy as np

from utils.constants import (
    FORECAST_DAYS,
    SAFETY_BUFFER_PERCENT,
    SAFETY_THRESHOLDS,
    CLASS_DISPLAY_NAMES,
    WEEKDAY_NAMES_VI,
)
from utils.database import get_sales_history, get_current_inventory

logger = logging.getLogger(__name__)


def run_sales_forecast(periods: int = FORECAST_DAYS) -> Optional[pd.DataFrame]:
    """
    Chạy Prophet forecast cho số ly bán trong N ngày tới.

    Args:
        periods: Số ngày cần dự báo (mặc định 7 ngày)

    Returns:
        DataFrame với cột: ds, yhat, yhat_lower, yhat_upper
        hoặc None nếu không đủ dữ liệu
    """
    try:
        from prophet import Prophet

        # Lấy dữ liệu bán hàng
        sales_df = get_sales_history()

        if sales_df.empty or len(sales_df) < 14:
            logger.warning("Không đủ dữ liệu bán hàng để dự báo (cần ≥ 14 ngày).")
            return None

        # Chuẩn bị dữ liệu cho Prophet (cột ds và y)
        prophet_df = pd.DataFrame({
            "ds": pd.to_datetime(sales_df["date"]),
            "y": sales_df["total_cups_sold"].astype(float),
        })

        # ── Cấu hình Prophet ──────────────────────────────────────────────
        model = Prophet(
            daily_seasonality=False,
            weekly_seasonality=True,
            yearly_seasonality=False,
            changepoint_prior_scale=0.05,
            seasonality_prior_scale=10.0,
        )

        # Thêm seasonality tùy chỉnh cho quán cà phê
        model.add_seasonality(
            name="monthly", period=30.5, fourier_order=3
        )

        # Fit model (tắt logging của Prophet)
        import io
        import sys
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        model.fit(prophet_df)
        sys.stdout = old_stdout

        # Tạo dự báo
        future = model.make_future_dataframe(periods=periods)
        forecast = model.predict(future)

        # Chỉ lấy phần dự báo tương lai
        forecast_future = forecast[forecast["ds"] > prophet_df["ds"].max()]
        forecast_future = forecast_future[["ds", "yhat", "yhat_lower", "yhat_upper"]].copy()

        # Làm tròn và đảm bảo không âm
        for col in ["yhat", "yhat_lower", "yhat_upper"]:
            forecast_future[col] = forecast_future[col].clip(lower=0).round(0).astype(int)

        # Thêm tên ngày tiếng Việt
        forecast_future["day_name"] = forecast_future["ds"].dt.weekday.map(WEEKDAY_NAMES_VI)

        logger.info(f"Dự báo {periods} ngày thành công.")
        return forecast_future.reset_index(drop=True)

    except ImportError:
        logger.error("Chưa cài đặt thư viện Prophet. Chạy: pip install prophet")
        return None
    except Exception as e:
        logger.error(f"Lỗi khi chạy forecast: {e}")
        return None


def generate_ai_suggestions() -> list:
    """
    Tạo danh sách gợi ý thông minh dựa trên tồn kho hiện tại
    và dự báo nhu cầu.

    Returns:
        List các dict gợi ý: {type, icon, message, priority}
    """
    suggestions = []
    today = datetime.now()
    weekday = today.weekday()
    day_name = WEEKDAY_NAMES_VI.get(weekday, "")

    # ── Lấy dữ liệu ──────────────────────────────────────────────────────
    inventory_df = get_current_inventory()
    forecast_df = run_sales_forecast()

    if inventory_df.empty:
        suggestions.append({
            "type": "warning",
            "icon": "⚠️",
            "message": "Chưa có dữ liệu tồn kho. Hãy kiểm kê kho trước!",
            "priority": 0,
        })
        return suggestions

    # ── Gợi ý dựa trên ngày trong tuần ────────────────────────────────────
    if weekday == 4:  # Thứ 6
        suggestions.append({
            "type": "info",
            "icon": "📅",
            "message": (
                f"Hôm nay là **{day_name}** → Buổi tối thường đông khách. "
                "Nên chuẩn bị thêm **4 chai cà phê Size L** và **20 ly nhựa** "
                "để đủ phục vụ."
            ),
            "priority": 1,
        })
    elif weekday in (5, 6):  # Cuối tuần
        suggestions.append({
            "type": "info",
            "icon": "🎉",
            "message": (
                f"Hôm nay là **{day_name}** → Cuối tuần lượng khách tăng 30-50%. "
                "Đảm bảo đủ nguyên liệu cho cả ngày!"
            ),
            "priority": 1,
        })

    # ── Kiểm tra cảnh báo tồn kho thấp ────────────────────────────────────
    for _, row in inventory_df.iterrows():
        item = row["item_class"]
        qty = row["quantity"]
        threshold = SAFETY_THRESHOLDS.get(item, 5)
        display = CLASS_DISPLAY_NAMES.get(item, item)

        if qty <= 0:
            suggestions.append({
                "type": "error",
                "icon": "🚨",
                "message": f"**{display}** đã **HẾT HÀNG**! Cần nhập kho ngay lập tức.",
                "priority": 0,
            })
        elif qty <= threshold:
            need = threshold * 2 - qty  # Đề xuất nhập gấp đôi ngưỡng an toàn
            suggestions.append({
                "type": "warning",
                "icon": "⚠️",
                "message": (
                    f"Còn **{qty} {row['unit']}** {display} "
                    f"(dưới ngưỡng an toàn {threshold}). "
                    f"→ Nên nhập thêm **{need} {row['unit']}**."
                ),
                "priority": 1,
            })

    # ── Gợi ý dựa trên forecast ───────────────────────────────────────────
    if forecast_df is not None and not forecast_df.empty:
        total_forecast = int(forecast_df["yhat"].sum())
        total_with_buffer = int(total_forecast * (1 + SAFETY_BUFFER_PERCENT))
        weekend_forecast = forecast_df[
            forecast_df["ds"].dt.weekday.isin([5, 6])
        ]["yhat"].sum()

        suggestions.append({
            "type": "info",
            "icon": "📊",
            "message": (
                f"Dự báo **{FORECAST_DAYS} ngày** tới sẽ bán khoảng "
                f"**{total_forecast} ly** (với buffer 15%: **{total_with_buffer} ly**). "
                f"Trong đó cuối tuần: ~**{int(weekend_forecast)} ly**."
            ),
            "priority": 2,
        })

        # ── Kiểm tra ly nhựa có đủ không ──────────────────────────────────
        ly_m = inventory_df[inventory_df["item_class"] == "ly_nhua_size_M"]
        ly_l = inventory_df[inventory_df["item_class"] == "ly_nhua_size_L"]
        total_ly = 0
        if not ly_m.empty:
            total_ly += int(ly_m.iloc[0]["quantity"])
        if not ly_l.empty:
            total_ly += int(ly_l.iloc[0]["quantity"])

        if total_ly < total_with_buffer:
            deficit = total_with_buffer - total_ly
            pct = round(total_ly / max(total_with_buffer, 1) * 100)
            suggestions.append({
                "type": "warning",
                "icon": "🥤",
                "message": (
                    f"Tổng ly nhựa hiện có: **{total_ly} ly** — "
                    f"đủ **{pct}%** nhu cầu dự báo. "
                    f"→ Cần nhập thêm **{deficit} ly** trước cuối tuần."
                ),
                "priority": 1,
            })
        else:
            pct = round(total_ly / max(total_with_buffer, 1) * 100)
            suggestions.append({
                "type": "success",
                "icon": "✅",
                "message": (
                    f"Tổng ly nhựa hiện có: **{total_ly} ly** — "
                    f"đủ **{pct}%** nhu cầu dự báo. Số lượng đảm bảo!"
                ),
                "priority": 3,
            })

        # ── Gợi ý chuẩn bị cuối tuần ──────────────────────────────────────
        days_to_weekend = (5 - weekday) % 7
        if 0 < days_to_weekend <= 2:
            suggestions.append({
                "type": "info",
                "icon": "📋",
                "message": (
                    f"Còn **{days_to_weekend} ngày** nữa là cuối tuần. "
                    f"Dự báo cuối tuần bán ~**{int(weekend_forecast)} ly**. "
                    "Khuyến nghị kiểm kê và nhập hàng trước **Thứ 7**."
                ),
                "priority": 1,
            })

    # Sắp xếp theo priority (0 = quan trọng nhất)
    suggestions.sort(key=lambda x: x["priority"])

    return suggestions


def get_forecast_chart_data() -> Optional[pd.DataFrame]:
    """
    Lấy dữ liệu để vẽ biểu đồ forecast.
    Kết hợp dữ liệu thực tế (30 ngày gần nhất) + dự báo.
    """
    try:
        # Dữ liệu thực tế 30 ngày gần nhất
        sales_df = get_sales_history(days=30)
        if sales_df.empty:
            return None

        actual = pd.DataFrame({
            "ds": pd.to_datetime(sales_df["date"]),
            "value": sales_df["total_cups_sold"],
            "type": "Thực tế",
        })

        # Dữ liệu dự báo
        forecast_df = run_sales_forecast()
        if forecast_df is not None and not forecast_df.empty:
            predicted = pd.DataFrame({
                "ds": forecast_df["ds"],
                "value": forecast_df["yhat"],
                "type": "Dự báo",
            })
            return pd.concat([actual, predicted], ignore_index=True)

        return actual

    except Exception as e:
        logger.error(f"Lỗi khi tạo dữ liệu biểu đồ forecast: {e}")
        return None
