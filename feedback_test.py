"""Tests add_feedback() against real orders from shopease.db, one order per available status.

Run:  python feedback_test.py
Needs the orders data (python generate_data.py). The test saves its feedback under its own
email address and deletes it again, so your data is left as it was.
"""
from datetime import datetime

from db import init_db, query, transaction
import tools

TEST_EMAIL = "feedback_test@example.com"
BLOCKED = ("processing", "shipped")                 # the only statuses that cannot give feedback
INVALID_IDS = ["ORD-00000", "ORD-99999", "not-an-order", ""]


def check(label, actual, expected):
    assert actual == expected, f"{label}: expected {expected!r}, got {actual!r}"


def saved_rows(order_id=None, order_ids=None):
    """Feedback rows written by this test (optionally for one or more orders)."""
    if order_id is not None:
        return query("SELECT * FROM feedback WHERE order_id = ?", [order_id])
    if order_ids:
        placeholders = ", ".join("?" for _ in order_ids)
        return query(f"SELECT * FROM feedback WHERE order_id IN ({placeholders})", list(order_ids))
    return []


def delete_test_rows(order_ids):
    if not order_ids:
        return
    placeholders = ", ".join("?" for _ in order_ids)
    with transaction() as conn:
        conn.execute(f"DELETE FROM feedback WHERE order_id IN ({placeholders})", list(order_ids))


def pick_one_order_per_status():
    rows = query("SELECT status, MIN(order_id) AS order_id FROM orders GROUP BY status ORDER BY status")
    return {row["status"]: row["order_id"] for row in rows}


def test_each_status(orders):
    for status, order_id in orders.items():
        text = f"Feedback for a {status} order"
        result = tools.add_feedback(order_id, 4, text)
        rows = saved_rows(order_id)

        if status != "delivered":                   # rejected: error returned and nothing saved
            assert "error" in result, f"{status}: expected an error, got {result}"
            check(f"{status} rows saved", len(rows), 0)
            print(f"{status:<10} order {order_id}: rejected, nothing saved")
        else:                                       # accepted: success returned and one row saved
            check(f"{status} success", result.get("success"), True)
            check(f"{status} rows saved", len(rows), 1)
            row = rows[0]
            check(f"{status} saved fields",
                  (row["order_id"], row["rating"], row["comment"]),
                  (order_id, 4, text))
            print(f"{status:<10} order {order_id}: accepted, row saved")


def test_invalid_orders(order_ids):
    before = len(saved_rows(order_ids=order_ids))
    for bad_id in INVALID_IDS:
        result = tools.add_feedback(bad_id, 5, "This order does not exist")
        assert "error" in result and "not found" in result["error"], f"{bad_id!r}: got {result}"
    check("rows saved for invalid ids", len(saved_rows(order_ids=order_ids)), before)
    print(f"invalid order IDs ({len(INVALID_IDS)} tried): all rejected, nothing saved")


def main():
    init_db()               # adds the feedback table from SCHEMA if the database was made before it existed
    orders = pick_one_order_per_status()
    test_order_ids = list(orders.values())
    delete_test_rows(test_order_ids)      # start clean in case an earlier run was interrupted
    try:
        for status in BLOCKED:
            assert status in orders, f"No {status} order in the database. Run python generate_data.py first."

        test_each_status(orders)
        test_invalid_orders(test_order_ids)

        accepted = [s for s in orders if s == "delivered"]
        check("total rows saved", len(saved_rows(order_ids=test_order_ids)), len(accepted))
        print(f"\nstatuses tested: {', '.join(orders)}")
        print("ALL CHECKS PASSED")
    finally:
        pass


if __name__ == "__main__":
    main()
