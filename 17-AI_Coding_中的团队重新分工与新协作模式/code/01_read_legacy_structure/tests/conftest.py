"""pytest 公共 fixture：临时 SQLite + reset，隔离全局状态。"""

import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GOD_DIR = os.path.join(ROOT, "god_file_order_system")
MOD_DIR = os.path.join(ROOT, "advanced_modular_coupling")

for path in (GOD_DIR, MOD_DIR):
    if path not in sys.path:
        sys.path.insert(0, path)


def _close_god_conn(order_system):
    if order_system._db_state["conn"] is not None:
        order_system._db_state["conn"].close()
        order_system._db_state["conn"] = None


def _close_mod_conn(db_module):
    if db_module._state["conn"] is not None:
        db_module._state["conn"].close()
        db_module._state["conn"] = None


@pytest.fixture
def god_isolated(tmp_path):
    """上帝文件：configure_db(临时库) + reset_state()。"""
    import order_system as osys

    db_path = str(tmp_path / "god_test.db")
    _close_god_conn(osys)
    osys.configure_db(db_path)
    osys.reset_state()
    yield osys
    _close_god_conn(osys)


@pytest.fixture
def mod_isolated(tmp_path):
    """结构耦合：db.configure(临时库) + reset_all()。"""
    import order_engine as oe
    from order_engine import db

    db_path = str(tmp_path / "mod_test.db")
    _close_mod_conn(db)
    db.configure(db_path)
    oe.reset_all()
    yield oe
    _close_mod_conn(db)


# 演示 cart / user，与 runner.py、spec 一致
@pytest.fixture
def sample_cart():
    return [
        {"sku": "SKU-FRESH-1", "price": 20, "qty": 3, "cat": "fresh", "weight": 1.0},
        {"sku": "SKU-BOOK-1", "price": 30, "qty": 5, "cat": "book", "weight": 0.4},
    ]


@pytest.fixture
def sample_vip_user():
    return {"id": "u1", "vip": True, "vip_level": 2, "loyalty_points": 500}


@pytest.fixture
def elec_item():
    return {"sku": "SKU-ELEC-2", "price": 100, "qty": 2, "cat": "electronics", "weight": 2.0}


@pytest.fixture
def blacklist_user():
    return {"id": "bad", "blacklist": True, "loyalty_points": 0}
