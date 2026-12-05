import mysql.connector 
from mysql.connector import Error
from decimal import Decimal
from getpass import getpass
from contextlib import contextmanager

# 1. DATABASE CONFIGURATION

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

# 2. DATABASE SESSION MANAGEMENT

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


# 3. INPUT VALIDATION FUNCTIONS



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

# 4. ORDER TOTAL CALCULATION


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


# 5. CUSTOMER CRUD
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
        cursor.execute("select * from customers order by customer_id")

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
        if affected
        else
        "Customer not found."
    )
00

# 6. CATEGORY CRUD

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


# 7. PRODUCT CRUD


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