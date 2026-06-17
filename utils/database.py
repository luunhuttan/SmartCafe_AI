"""
SmartCafé AI - Module quản lý cơ sở dữ liệu SQLite
=====================================================
Quản lý toàn bộ CRUD cho bảng tồn kho, lịch sử nhập kho,
và lịch sử bán hàng.
"""

import sqlite3
import os
import logging
from datetime import datetime, timedelta
from contextlib import contextmanager
from typing import Optional

import pandas as pd
import numpy as np

from utils.constants import (
    DATABASE_PATH,
    YOLO_CLASSES,
    CLASS_DISPLAY_NAMES,
    CLASS_UNITS,
    SAFETY_THRESHOLDS,
)

logger = logging.getLogger(__name__)


@contextmanager
def get_db_connection():
    """Context manager để quản lý kết nối SQLite an toàn."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(f"Lỗi database: {e}")
        raise
    finally:
        conn.close()


def init_database():
    """
    Khởi tạo database và tạo các bảng cần thiết.
    Gọi hàm này khi ứng dụng khởi động.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # ── Bảng tồn kho hiện tại ─────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_class TEXT UNIQUE NOT NULL,
                display_name TEXT NOT NULL,
                quantity INTEGER DEFAULT 0,
                unit TEXT NOT NULL,
                safety_threshold INTEGER DEFAULT 0,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── Bảng lịch sử nhập kho ─────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_class TEXT NOT NULL,
                quantity_change INTEGER NOT NULL,
                change_type TEXT NOT NULL DEFAULT 'import',
                note TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── Bảng lịch sử bán hàng (cho Prophet forecast) ──────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sales_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                day_of_week INTEGER NOT NULL,
                day_name TEXT NOT NULL,
                total_cups_sold INTEGER DEFAULT 0,
                revenue REAL DEFAULT 0,
                note TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── Khởi tạo dữ liệu tồn kho ban đầu (nếu bảng trống) ──────────
        cursor.execute("SELECT COUNT(*) FROM inventory")
        if cursor.fetchone()[0] == 0:
            for cls in YOLO_CLASSES:
                cursor.execute(
                    """
                    INSERT INTO inventory (item_class, display_name, quantity, unit, safety_threshold)
                    VALUES (?, ?, 0, ?, ?)
                    """,
                    (
                        cls,
                        CLASS_DISPLAY_NAMES.get(cls, cls),
                        CLASS_UNITS.get(cls, "cái"),
                        SAFETY_THRESHOLDS.get(cls, 5),
                    ),
                )
            logger.info("Đã khởi tạo dữ liệu tồn kho ban đầu.")

        # ── Tạo dữ liệu bán hàng mẫu nếu chưa có ────────────────────────
        cursor.execute("SELECT COUNT(*) FROM sales_history")
        if cursor.fetchone()[0] == 0:
            _generate_sample_sales_data(cursor)
            logger.info("Đã tạo dữ liệu bán hàng mẫu.")

    logger.info("Database đã được khởi tạo thành công.")


def _generate_sample_sales_data(cursor):
    """
    Tạo dữ liệu bán hàng mẫu 90 ngày gần nhất.
    Dữ liệu giả lập theo pattern thực tế quán cà phê:
    - Cuối tuần bán nhiều hơn ngày thường
    - Thứ 6 tối đông khách
    - Có yếu tố ngẫu nhiên
    """
    np.random.seed(42)
    today = datetime.now().date()
    weekday_names = {
        0: "Thứ 2", 1: "Thứ 3", 2: "Thứ 4",
        3: "Thứ 5", 4: "Thứ 6", 5: "Thứ 7", 6: "Chủ Nhật",
    }

    # Số ly bán cơ bản theo ngày trong tuần
    base_sales = {
        0: 120, 1: 110, 2: 115, 3: 125, 4: 160,
        5: 200, 6: 180,
    }

    for i in range(90, 0, -1):
        date = today - timedelta(days=i)
        dow = date.weekday()
        base = base_sales[dow]

        # Thêm biến động ngẫu nhiên ±15%
        noise = np.random.normal(0, base * 0.15)
        cups = max(50, int(base + noise))

        # Giả sử trung bình mỗi ly 35.000đ
        revenue = cups * 35000

        cursor.execute(
            """
            INSERT INTO sales_history (date, day_of_week, day_name, total_cups_sold, revenue)
            VALUES (?, ?, ?, ?, ?)
            """,
            (date.isoformat(), dow, weekday_names[dow], cups, revenue),
        )


# ══════════════════════════════════════════════════════════════════════════════
# CRUD Operations - Tồn kho
# ══════════════════════════════════════════════════════════════════════════════

def get_current_inventory() -> pd.DataFrame:
    """Lấy toàn bộ tồn kho hiện tại dưới dạng DataFrame."""
    with get_db_connection() as conn:
        df = pd.read_sql_query(
            """
            SELECT item_class, display_name, quantity, unit, 
                   safety_threshold, last_updated
            FROM inventory
            ORDER BY item_class
            """,
            conn,
        )
    return df


def update_inventory_from_detection(detection_counts: dict, note: str = ""):
    """
    Cập nhật tồn kho từ kết quả detect YOLO.
    
    Args:
        detection_counts: Dict {class_name: quantity}
        note: Ghi chú nhập kho
    """
    timestamp = datetime.now().isoformat()

    with get_db_connection() as conn:
        cursor = conn.cursor()

        for item_class, quantity in detection_counts.items():
            if quantity <= 0:
                continue

            # Cộng dồn vào tồn kho hiện tại
            cursor.execute(
                """
                UPDATE inventory 
                SET quantity = quantity + ?, last_updated = ?
                WHERE item_class = ?
                """,
                (quantity, timestamp, item_class),
            )

            # Ghi lịch sử nhập kho
            cursor.execute(
                """
                INSERT INTO inventory_history 
                    (item_class, quantity_change, change_type, note, timestamp)
                VALUES (?, ?, 'import', ?, ?)
                """,
                (item_class, quantity, note, timestamp),
            )

    logger.info(f"Đã nhập kho: {detection_counts}")


def adjust_inventory(item_class: str, new_quantity: int, note: str = ""):
    """Điều chỉnh trực tiếp số lượng tồn kho cho một mặt hàng."""
    timestamp = datetime.now().isoformat()

    with get_db_connection() as conn:
        cursor = conn.cursor()

        # Lấy số lượng cũ
        cursor.execute(
            "SELECT quantity FROM inventory WHERE item_class = ?",
            (item_class,),
        )
        row = cursor.fetchone()
        old_qty = row["quantity"] if row else 0
        change = new_quantity - old_qty

        # Cập nhật
        cursor.execute(
            """
            UPDATE inventory 
            SET quantity = ?, last_updated = ?
            WHERE item_class = ?
            """,
            (new_quantity, timestamp, item_class),
        )

        # Ghi lịch sử
        change_type = "adjust_increase" if change >= 0 else "adjust_decrease"
        cursor.execute(
            """
            INSERT INTO inventory_history 
                (item_class, quantity_change, change_type, note, timestamp)
            VALUES (?, ?, ?, ?, ?)
            """,
            (item_class, change, change_type, note, timestamp),
        )


# ══════════════════════════════════════════════════════════════════════════════
# Lịch sử và Báo cáo
# ══════════════════════════════════════════════════════════════════════════════

def get_inventory_history(days: Optional[int] = None) -> pd.DataFrame:
    """Lấy lịch sử nhập/xuất kho."""
    query = """
        SELECT ih.id, ih.item_class, i.display_name, ih.quantity_change,
               ih.change_type, ih.note, ih.timestamp
        FROM inventory_history ih
        LEFT JOIN inventory i ON ih.item_class = i.item_class
    """
    params = []

    if days:
        query += " WHERE ih.timestamp >= datetime('now', ?)"
        params.append(f"-{days} days")

    query += " ORDER BY ih.timestamp DESC"

    with get_db_connection() as conn:
        df = pd.read_sql_query(query, conn, params=params)
    return df


def get_sales_history(days: Optional[int] = None) -> pd.DataFrame:
    """Lấy lịch sử bán hàng cho forecast."""
    query = "SELECT * FROM sales_history"
    params = []

    if days:
        query += " WHERE date >= date('now', ?)"
        params.append(f"-{days} days")

    query += " ORDER BY date ASC"

    with get_db_connection() as conn:
        df = pd.read_sql_query(query, conn, params=params)
    return df


def get_inventory_summary_for_export() -> dict:
    """Tạo dict summary để xuất Excel báo cáo."""
    return {
        "inventory": get_current_inventory(),
        "history": get_inventory_history(),
        "sales": get_sales_history(),
    }
