
import sqlite3

conn = sqlite3.connect("smartbite.db")
cursor = conn.cursor()

# Delete all previous order items first
cursor.execute("DELETE FROM order_items")

# Delete all previous orders
cursor.execute("DELETE FROM orders")

# Reset order numbering to start from 1
try:
    cursor.execute(
        "DELETE FROM sqlite_sequence WHERE name IN ('orders', 'order_items')"
    )
except sqlite3.OperationalError:
    pass

conn.commit()
conn.close()

print("All previous orders deleted successfully!")
print("Your next order will start from Order #1.")
