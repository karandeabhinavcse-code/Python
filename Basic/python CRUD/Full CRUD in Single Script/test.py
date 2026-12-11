import mysql.connector
from mysql.connector import Error
from decimal import Decimal
from getpass import getpass
from contextlib import contextmanager


# =========================================================
# 1. DATABASE CONFIGURATION
# =========================================================

HOST = "localhost"
USER = "root"
DATABASE = "superstore_db"

# Password is entered securely when the application starts.
PASSWORD = getpass("Enter MySQL password: ")


def get_connection():
    return mysql.connector.connect(
        host=HOST,
        user=USER,
        password=PASSWORD,
        database=DATABASE,
        autocommit=False
    )


# =========================================================
# 2. DATABASE SESSION MANAGEMENT
# =========================================================

@contextmanager
def db_session():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        yield conn, cursor
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


# =========================================================
# 3. INPUT VALIDATION FUNCTIONS
# =========================================================

def get_int(message, minimum=None):

    while True:
        try:
            value = int(input(message))

            if minimum is not None and value < minimum:
                print("Value must be at least", minimum)
                continue

            return value

        except ValueError:
            print("Please enter a valid integer.")


def get_decimal(message, minimum=None, maximum=None):

    while True:
        try:
            value = Decimal(input(message))

            if not value.is_finite():
                print("Please enter a finite number.")
                continue

            if minimum is not None and value < minimum:
                print("Value is too small.")
                continue

            if maximum is not None and value > maximum:
                print("Value is too large.")
                continue

            return value

        except Exception:
            print("Please enter a valid number.")


def get_text(message):
    while True:
        value = input(message).strip()

        if value:
            return value

        print("This field cannot be empty.")


def display_rows(rows):

    if not rows:
        print("No records found.")
        return

    for row in rows:
        print("-" * 65)

        for key, value in row.items():
            print(f"{key}: {value}")

    print("-" * 65)


# =========================================================
# 4. ORDER TOTAL CALCULATION
# =========================================================

def refresh_order_totals(cursor, order_id):

    cursor.execute(
        """
        SELECT COALESCE(SUM(line_total), 0) AS subtotal
        FROM order_items
        WHERE order_id = %s
        """,
        (order_id,)
    )

    subtotal = Decimal(str(cursor.fetchone()["subtotal"]))

    cursor.execute(
        """
        SELECT discount_percent
        FROM orders
        WHERE order_id = %s
        """,
        (order_id,)
    )

    order = cursor.fetchone()

    if order is None:
        raise ValueError("Order does not exist.")

    discount_percent = Decimal(str(order["discount_percent"]))

    discount_amount = (
        subtotal * discount_percent / Decimal("100")
    ).quantize(Decimal("0.01"))

    total_amount = subtotal - discount_amount

    cursor.execute(
        """
        UPDATE orders
        SET subtotal = %s,
            discount_amount = %s,
            total_amount = %s
        WHERE order_id = %s
        """,
        (subtotal, discount_amount, total_amount, order_id)
    )


# =========================================================
# 5. CUSTOMER CRUD
# =========================================================

def add_customer():

    with db_session() as (conn, cursor):

        name = get_text("Customer Name: ")
        email = get_text("Email: ")
        phone = input("Phone: ").strip()
        city = input("City: ").strip()
        state = input("State: ").strip()

        cursor.execute(
            """
            INSERT INTO customers
            (customer_name, email, phone, city, state)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (name, email, phone, city, state)
        )

        customer_id = cursor.lastrowid

    print("Customer added successfully!")
    print("Customer ID:", customer_id)


def view_customers():

    with db_session() as (conn, cursor):

        cursor.execute("SELECT * FROM customers ORDER BY customer_id")

        rows = cursor.fetchall()

    display_rows(rows)


def update_customer():

    customer_id = get_int("Enter Customer ID: ", 1)

    with db_session() as (conn, cursor):

        cursor.execute(
            "SELECT * FROM customers WHERE customer_id = %s",
            (customer_id,)
        )

        customer = cursor.fetchone()

        if not customer:
            print("Customer not found.")
            return

        name = get_text("New Customer Name: ")
        email = get_text("New Email: ")
        phone = input("New Phone: ").strip()
        city = input("New City: ").strip()
        state = input("New State: ").strip()

        cursor.execute(
            """
            UPDATE customers
            SET customer_name = %s,
                email = %s,
                phone = %s,
                city = %s,
                state = %s
            WHERE customer_id = %s
            """,
            (name, email, phone, city, state, customer_id)
        )

    print("Customer updated successfully!")


def delete_customer():

    customer_id = get_int("Enter Customer ID: ", 1)

    confirm = input("Confirm deletion? Type YES: ")

    if confirm != "YES":
        print("Deletion cancelled.")
        return

    with db_session() as (conn, cursor):

        cursor.execute(
            "DELETE FROM customers WHERE customer_id = %s",
            (customer_id,)
        )

        affected = cursor.rowcount

    print(
        "Customer deleted successfully!"
        if affected else
        "Customer not found."
    )


# =========================================================
# 6. CATEGORY CRUD
# =========================================================

def add_category():

    with db_session() as (conn, cursor):

        name = get_text("Category Name: ")
        description = input("Description: ").strip()

        cursor.execute(
            """
            INSERT INTO categories
            (category_name, description)
            VALUES (%s, %s)
            """,
            (name, description)
        )

        category_id = cursor.lastrowid

    print("Category added successfully!")
    print("Category ID:", category_id)


def view_categories():

    with db_session() as (conn, cursor):

        cursor.execute("SELECT * FROM categories")

        rows = cursor.fetchall()

    display_rows(rows)


def update_category():

    category_id = get_int("Category ID: ", 1)

    with db_session() as (conn, cursor):

        cursor.execute(
            """
            UPDATE categories
            SET category_name = %s,
                description = %s
            WHERE category_id = %s
            """,
            (
                get_text("New Category Name: "),
                input("New Description: "),
                category_id
            )
        )

        affected = cursor.rowcount

    print("Category updated!" if affected else "No changes or ID not found.")


def delete_category():

    category_id = get_int("Category ID: ", 1)

    with db_session() as (conn, cursor):

        cursor.execute(
            "DELETE FROM categories WHERE category_id = %s",
            (category_id,)
        )

        affected = cursor.rowcount

    print(
        "Category deleted!"
        if affected else
        "Category not found."
    )


# =========================================================
# 7. PRODUCT CRUD
# =========================================================

def add_product():

    with db_session() as (conn, cursor):

        name = get_text("Product Name: ")
        sku = get_text("SKU: ")
        category_id = get_int("Category ID: ", 1)
        price = get_decimal("Unit Price: ", Decimal("0"))
        stock = get_int("Stock Quantity: ", 0)

        cursor.execute(
            """
            INSERT INTO products
            (category_id, product_name, sku, unit_price, stock_qty)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (category_id, name, sku, price, stock)
        )

        product_id = cursor.lastrowid

    print("Product added successfully!")
    print("Product ID:", product_id)


def view_products():

    with db_session() as (conn, cursor):

        cursor.execute(
            """
            SELECT p.product_id,
                   p.product_name,
                   p.sku,
                   c.category_name,
                   p.unit_price,
                   p.stock_qty,
                   p.is_active
            FROM products p
            JOIN categories c
            ON p.category_id = c.category_id
            ORDER BY p.product_id
            """
        )

        rows = cursor.fetchall()

    display_rows(rows)


def update_product():

    product_id = get_int("Product ID: ", 1)

    with db_session() as (conn, cursor):

        cursor.execute(
            "SELECT * FROM products WHERE product_id = %s",
            (product_id,)
        )

        product = cursor.fetchone()

        if not product:
            print("Product not found.")
            return

        name = get_text("New Product Name: ")
        sku = get_text("New SKU: ")
        category_id = get_int("New Category ID: ", 1)
        price = get_decimal("New Unit Price: ", Decimal("0"))
        stock = get_int("New Stock: ", 0)

        active_input = input("Active? (Y/N): ").strip().upper()

        if active_input not in ("Y", "N"):
            raise ValueError("Enter Y or N for product status.")

        is_active = active_input == "Y"

        cursor.execute(
            """
            UPDATE products
            SET product_name = %s,
                sku = %s,
                category_id = %s,
                unit_price = %s,
                stock_qty = %s,
                is_active = %s
            WHERE product_id = %s
            """,
            (
                name, sku, category_id,
                price, stock, is_active, product_id
            )
        )

    print("Product updated successfully!")


def delete_product():

    product_id = get_int("Product ID: ", 1)

    confirm = input("Confirm deletion? Type YES: ")

    if confirm != "YES":
        print("Deletion cancelled.")
        return

    with db_session() as (conn, cursor):

        cursor.execute(
            "DELETE FROM products WHERE product_id = %s",
            (product_id,)
        )

        affected = cursor.rowcount

    print(
        "Product deleted successfully!"
        if affected else
        "Product not found."
    )


# =========================================================
# 8. CREATE CUSTOMER ORDER
# =========================================================

def create_order():

    with db_session() as (conn, cursor):

        customer_id = get_int("Customer ID: ", 1)

        discount_percent = get_decimal(
            "Discount Percentage (0-100): ",
            Decimal("0"),
            Decimal("100")
        )

        cursor.execute(
            """
            INSERT INTO orders
            (customer_id, order_status, discount_percent)
            VALUES (%s, 'Pending', %s)
            """,
            (customer_id, discount_percent)
        )

        order_id = cursor.lastrowid

        seen_products = set()
        item_count = 0

        print("\nAdd products to this order.")
        print("Enter a blank Product ID to finish.")

        while True:

            raw_id = input("Product ID (blank to finish): ").strip()

            if raw_id == "":
                break

            try:
                product_id = int(raw_id)

                if product_id <= 0:
                    print("Enter a positive Product ID.")
                    continue

                if product_id in seen_products:
                    print("Product already added to this order.")
                    continue

                quantity = get_int("Quantity: ", 1)

                cursor.execute(
                    """
                    SELECT product_id, product_name,
                           unit_price, stock_qty, is_active
                    FROM products
                    WHERE product_id = %s
                    FOR UPDATE
                    """,
                    (product_id,)
                )

                product = cursor.fetchone()

                if not product:
                    print("Product not found.")
                    continue

                if not product["is_active"]:
                    print("This product is inactive.")
                    continue

                if product["stock_qty"] < quantity:
                    print("Insufficient stock.")
                    continue

                unit_price = Decimal(str(product["unit_price"]))
                line_total = unit_price * quantity

                cursor.execute(
                    """
                    INSERT INTO order_items
                    (order_id, product_id, quantity,
                     unit_price, line_total)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        order_id, product_id, quantity,
                        unit_price, line_total
                    )
                )

                cursor.execute(
                    """
                    UPDATE products
                    SET stock_qty = stock_qty - %s
                    WHERE product_id = %s
                    AND stock_qty >= %s
                    """,
                    (quantity, product_id, quantity)
                )

                if cursor.rowcount != 1:
                    raise ValueError("Stock changed. Please retry.")

                seen_products.add(product_id)
                item_count += 1

                print("Added:", product["product_name"])

            except ValueError as error:
                print("Input error:", error)
                continue

        if item_count == 0:
            raise ValueError(
                "Order cancelled because no products were added."
            )

        refresh_order_totals(cursor, order_id)

        cursor.execute(
            """
            SELECT subtotal, discount_amount, total_amount
            FROM orders
            WHERE order_id = %s
            """,
            (order_id,)
        )

        result = cursor.fetchone()

    print("\nORDER CREATED SUCCESSFULLY!")
    print("Order ID:", order_id)
    print("Subtotal:", result["subtotal"])
    print("Discount:", result["discount_amount"])
    print("Final Amount:", result["total_amount"])


# =========================================================
# 9. VIEW ORDERS
# =========================================================

def view_orders():

    with db_session() as (conn, cursor):

        cursor.execute(
            """
            SELECT o.order_id,
                   c.customer_name,
                   o.order_date,
                   o.order_status,
                   o.subtotal,
                   o.discount_amount,
                   o.total_amount
            FROM orders o
            JOIN customers c
            ON o.customer_id = c.customer_id
            ORDER BY o.order_id DESC
            """
        )

        rows = cursor.fetchall()

    display_rows(rows)


# =========================================================
# 10. VIEW ORDER DETAILS
# =========================================================

def view_order_details():

    order_id = get_int("Enter Order ID: ", 1)

    with db_session() as (conn, cursor):

        cursor.execute(
            """
            SELECT o.order_id,
                   c.customer_name,
                   o.order_date,
                   o.order_status,
                   o.subtotal,
                   o.discount_percent,
                   o.discount_amount,
                   o.total_amount
            FROM orders o
            JOIN customers c
            ON o.customer_id = c.customer_id
            WHERE o.order_id = %s
            """,
            (order_id,)
        )

        order = cursor.fetchone()

        if not order:
            print("Order not found.")
            return

        print("\nORDER INFORMATION")
        display_rows([order])

        cursor.execute(
            """
            SELECT oi.item_id,
                   p.product_name,
                   p.sku,
                   oi.quantity,
                   oi.unit_price,
                   oi.line_total
            FROM order_items oi
            JOIN products p
            ON oi.product_id = p.product_id
            WHERE oi.order_id = %s
            """,
            (order_id,)
        )

        items = cursor.fetchall()

    print("\nORDER ITEMS")
    display_rows(items)


# =========================================================
# 11. ADD ITEM TO EXISTING PENDING ORDER
# =========================================================

def add_order_item():

    order_id = get_int("Order ID: ", 1)
    product_id = get_int("Product ID: ", 1)
    quantity = get_int("Quantity: ", 1)

    with db_session() as (conn, cursor):

        cursor.execute(
            """
            SELECT order_status
            FROM orders
            WHERE order_id = %s
            FOR UPDATE
            """,
            (order_id,)
        )

        order = cursor.fetchone()

        if not order:
            raise ValueError("Order not found.")

        if order["order_status"] != "Pending":
            raise ValueError("Only Pending orders can be modified.")

        cursor.execute(
            """
            SELECT unit_price, stock_qty, is_active
            FROM products
            WHERE product_id = %s
            FOR UPDATE
            """,
            (product_id,)
        )

        product = cursor.fetchone()

        if not product or not product["is_active"]:
            raise ValueError("Product not found or inactive.")

        if product["stock_qty"] < quantity:
            raise ValueError("Insufficient stock.")

        unit_price = Decimal(str(product["unit_price"]))
        line_total = unit_price * quantity

        cursor.execute(
            """
            INSERT INTO order_items
            (order_id, product_id, quantity, unit_price, line_total)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (order_id, product_id, quantity, unit_price, line_total)
        )

        cursor.execute(
            """
            UPDATE products
            SET stock_qty = stock_qty - %s
            WHERE product_id = %s
            AND stock_qty >= %s
            """,
            (quantity, product_id, quantity)
        )

        if cursor.rowcount != 1:
            raise ValueError("Unable to reserve stock.")

        refresh_order_totals(cursor, order_id)

    print("Order item added successfully!")


# =========================================================
# 12. UPDATE ORDER ITEM QUANTITY
# =========================================================

def update_order_item():

    item_id = get_int("Enter Order Item ID: ", 1)
    new_quantity = get_int("Enter New Quantity: ", 1)

    with db_session() as (conn, cursor):

        cursor.execute(
            """
            SELECT oi.order_id, oi.product_id,
                   oi.quantity, oi.unit_price,
                   o.order_status
            FROM order_items oi
            JOIN orders o ON oi.order_id = o.order_id
            WHERE oi.item_id = %s
            FOR UPDATE
            """,
            (item_id,)
        )

        item = cursor.fetchone()

        if not item:
            raise ValueError("Order item not found.")

        if item["order_status"] != "Pending":
            raise ValueError("Only Pending orders can be modified.")

        old_quantity = item["quantity"]
        difference = new_quantity - old_quantity

        if difference > 0:

            cursor.execute(
                """
                UPDATE products
                SET stock_qty = stock_qty - %s
                WHERE product_id = %s
                AND stock_qty >= %s
                """,
                (difference, item["product_id"], difference)
            )

            if cursor.rowcount != 1:
                raise ValueError("Insufficient additional stock.")

        elif difference < 0:

            cursor.execute(
                """
                UPDATE products
                SET stock_qty = stock_qty + %s
                WHERE product_id = %s
                """,
                (-difference, item["product_id"])
            )

        unit_price = Decimal(str(item["unit_price"]))
        line_total = unit_price * new_quantity

        cursor.execute(
            """
            UPDATE order_items
            SET quantity = %s, line_total = %s
            WHERE item_id = %s
            """,
            (new_quantity, line_total, item_id)
        )

        refresh_order_totals(cursor, item["order_id"])

    print("Order item quantity updated!")


# =========================================================
# 13. DELETE ORDER ITEM
# =========================================================

def delete_order_item():

    item_id = get_int("Enter Item ID: ", 1)

    with db_session() as (conn, cursor):

        cursor.execute(
            """
            SELECT oi.order_id, oi.product_id, oi.quantity,
                   o.order_status
            FROM order_items oi
            JOIN orders o ON oi.order_id = o.order_id
            WHERE oi.item_id = %s
            FOR UPDATE
            """,
            (item_id,)
        )

        item = cursor.fetchone()

        if not item:
            raise ValueError("Order item not found.")

        if item["order_status"] != "Pending":
            raise ValueError("Only Pending orders can be modified.")

        cursor.execute(
            """
            UPDATE products
            SET stock_qty = stock_qty + %s
            WHERE product_id = %s
            """,
            (item["quantity"], item["product_id"])
        )

        cursor.execute(
            "DELETE FROM order_items WHERE item_id = %s",
            (item_id,)
        )

        refresh_order_totals(cursor, item["order_id"])

    print("Order item deleted and stock restored!")


# =========================================================
# 14. UPDATE ORDER STATUS
# =========================================================

def update_order_status():

    order_id = get_int("Enter Order ID: ", 1)

    allowed_statuses = [
        "Pending",
        "Processing",
        "Shipped",
        "Delivered",
        "Cancelled"
    ]

    print("Available Statuses:", ", ".join(allowed_statuses))

    new_status = get_text("Enter New Status: ").title()

    if new_status not in allowed_statuses:
        print("Invalid order status.")
        return

    with db_session() as (conn, cursor):

        cursor.execute(
            """
            SELECT order_status
            FROM orders
            WHERE order_id = %s
            FOR UPDATE
            """,
            (order_id,)
        )

        order = cursor.fetchone()

        if not order:
            raise ValueError("Order not found.")

        old_status = order["order_status"]

        if old_status == new_status:
            print("Order already has this status.")
            return

        if old_status != "Cancelled" and new_status == "Cancelled":

            cursor.execute(
                """
                SELECT product_id, quantity
                FROM order_items
                WHERE order_id = %s
                """,
                (order_id,)
            )

            for item in cursor.fetchall():

                cursor.execute(
                    """
                    UPDATE products
                    SET stock_qty = stock_qty + %s
                    WHERE product_id = %s
                    """,
                    (item["quantity"], item["product_id"])
                )

        elif old_status == "Cancelled" and new_status != "Cancelled":

            cursor.execute(
                """
                SELECT product_id, quantity
                FROM order_items
                WHERE order_id = %s
                """,
                (order_id,)
            )

            for item in cursor.fetchall():

                cursor.execute(
                    """
                    UPDATE products
                    SET stock_qty = stock_qty - %s
                    WHERE product_id = %s
                    AND stock_qty >= %s
                    """,
                    (
                        item["quantity"],
                        item["product_id"],
                        item["quantity"]
                    )
                )

                if cursor.rowcount != 1:
                    raise ValueError(
                        "Insufficient stock to reactivate cancelled order."
                    )

        cursor.execute(
            """
            UPDATE orders
            SET order_status = %s
            WHERE order_id = %s
            """,
            (new_status, order_id)
        )

    print("Order status updated successfully!")


# =========================================================
# 15. DELETE ORDER
# =========================================================

def delete_order():

    order_id = get_int("Enter Order ID: ", 1)

    confirm = input("Confirm order deletion? Type YES: ")

    if confirm != "YES":
        print("Deletion cancelled.")
        return

    with db_session() as (conn, cursor):

        cursor.execute(
            """
            SELECT order_status
            FROM orders
            WHERE order_id = %s
            FOR UPDATE
            """,
            (order_id,)
        )

        order = cursor.fetchone()

        if not order:
            raise ValueError("Order not found.")

        if order["order_status"] not in ("Pending", "Cancelled"):
            raise ValueError(
                "Only Pending or Cancelled orders can be deleted."
            )

        if order["order_status"] == "Pending":

            cursor.execute(
                """
                SELECT product_id, quantity
                FROM order_items
                WHERE order_id = %s
                """,
                (order_id,)
            )

            for item in cursor.fetchall():

                cursor.execute(
                    """
                    UPDATE products
                    SET stock_qty = stock_qty + %s
                    WHERE product_id = %s
                    """,
                    (item["quantity"], item["product_id"])
                )

        # FK ON DELETE CASCADE automatically removes order_items
        cursor.execute(
            "DELETE FROM orders WHERE order_id = %s",
            (order_id,)
        )

    print("Order and its order items deleted successfully!")


# =========================================================
# 16. MAIN APPLICATION MENU
# =========================================================

def main():

    menu = {
        "1": ("Add Customer", add_customer),
        "2": ("View Customers", view_customers),
        "3": ("Update Customer", update_customer),
        "4": ("Delete Customer", delete_customer),

        "5": ("Add Category", add_category),
        "6": ("View Categories", view_categories),
        "7": ("Update Category", update_category),
        "8": ("Delete Category", delete_category),

        "9": ("Add Product", add_product),
        "10": ("View Products", view_products),
        "11": ("Update Product", update_product),
        "12": ("Delete Product", delete_product),

        "13": ("Create Order", create_order),
        "14": ("View All Orders", view_orders),
        "15": ("View Order Details", view_order_details),
        "16": ("Add Order Item", add_order_item),
        "17": ("Update Order Item", update_order_item),
        "18": ("Delete Order Item", delete_order_item),
        "19": ("Update Order Status", update_order_status),
        "20": ("Delete Order", delete_order)
    }

    # Verify database connection before showing menu
    with db_session() as (conn, cursor):
        cursor.execute("SELECT DATABASE() AS database_name")
        print("\nConnected to:", cursor.fetchone()["database_name"])

    while True:

        print("\n" + "=" * 55)
        print("          SUPERSTORE MANAGEMENT SYSTEM")
        print("=" * 55)

        print("\nCUSTOMER MANAGEMENT")
        print("1. Add Customer")
        print("2. View Customers")
        print("3. Update Customer")
        print("4. Delete Customer")

        print("\nCATEGORY MANAGEMENT")
        print("5. Add Category")
        print("6. View Categories")
        print("7. Update Category")
        print("8. Delete Category")

        print("\nPRODUCT MANAGEMENT")
        print("9. Add Product")
        print("10. View Products")
        print("11. Update Product")
        print("12. Delete Product")

        print("\nORDER MANAGEMENT")
        print("13. Create Order")
        print("14. View All Orders")
        print("15. View Order Details")
        print("16. Add Order Item")
        print("17. Update Order Item Quantity")
        print("18. Delete Order Item")
        print("19. Update Order Status")
        print("20. Delete Order")

        print("\n0. Exit")

        choice = input("\nEnter Your Choice: ").strip()

        if choice == "0":
            print("Thank you for using Superstore Management System!")
            break

        if choice not in menu:
            print("Invalid choice. Please try again.")
            continue

        print("\nSelected:", menu[choice][0])

        try:
            menu[choice][1]()

        except Error as e:
            print("\nMYSQL DATABASE ERROR:", e)

            if getattr(e, "errno", None) == 1451:
                print(
                    "Deletion blocked because related records exist."
                )

            elif getattr(e, "errno", None) == 1062:
                print(
                    "Duplicate value. Check email, SKU or other unique fields."
                )

            elif getattr(e, "errno", None) == 1452:
                print(
                    "Related record not found. Check the foreign key ID."
                )

        except (ValueError, TypeError) as e:
            print("\nINPUT / OPERATION ERROR:", e)

        except Exception as e:
            print("\nUNEXPECTED ERROR:", e)


# =========================================================
# 17. PROGRAM ENTRY POINT
# =========================================================

if __name__ == "__main__":
    try:
        main()

    except Error as e:
        print("Could not connect to MySQL:", e)