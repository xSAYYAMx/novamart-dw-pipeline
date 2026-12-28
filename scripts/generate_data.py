
import os
import random
import logging

import mysql.connector
from faker import Faker
from dotenv import load_dotenv

# --------------------------------------------------
# 1. Configuration
# --------------------------------------------------

load_dotenv()

fake = Faker()
Faker.seed(42)
random.seed(42)

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": int(os.getenv("DB_PORT", 3306)),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME")
}

logging.basicConfig(
    filename="logs/data_generation.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# --------------------------------------------------
# 2. Database Connection
# --------------------------------------------------

def get_connection():
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except mysql.connector.Error as error:
        logging.error(f"Database connection failed: {error}")
        raise


# --------------------------------------------------
# 3. Helper: Introduce casing anomalies
# --------------------------------------------------

def dirty_text(value):
    if random.random() < 0.10:
        return f"  {value.lower()}  "
    return value


# --------------------------------------------------
# 4. Main Data Generation
# --------------------------------------------------

def generate_data():

    connection = get_connection()
    cursor = connection.cursor()

    try:
        # Prevent accidental duplicate data on reruns
        cursor.execute("""
            SELECT
                (SELECT COUNT(*) FROM Categories) +
                (SELECT COUNT(*) FROM Stores) +
                (SELECT COUNT(*) FROM Products) +
                (SELECT COUNT(*) FROM Customers) +
                (SELECT COUNT(*) FROM Orders) +
                (SELECT COUNT(*) FROM Order_Items)
        """)

        if cursor.fetchone()[0] > 0:
            raise ValueError(
                "Tables are not empty. Use a fresh database "
                "or clear existing data before running again."
            )

        # ==========================================
        # 5. Generate Categories
        # ==========================================

        print("Generating categories...")

        category_names = [
            "Electronics",
            "Apparel",
            "Home & Kitchen",
            "Groceries",
            "Sports",
            "Beauty",
            "Books",
            "Toys"
        ]

        category_ids = []

        for name in category_names:
            cursor.execute("""
                INSERT INTO Categories
                (category_name, description)
                VALUES (%s, %s)
            """, (name, f"{name} retail products"))

            category_ids.append(cursor.lastrowid)

        # ==========================================
        # 6. Generate Stores
        # ==========================================

        print("Generating stores...")

        regions = ["North", "South", "East", "West"]
        store_types = ["Flagship", "Express", "Online"]

        cities = [
            "Delhi", "Mumbai", "Bangalore",
            "Chennai", "Kolkata", "Hyderabad",
            "Pune", "Jaipur", "Lucknow",
            "Ahmedabad", "Indore", "Bhopal"
        ]

        store_ids = []

        for i in range(12):
            cursor.execute("""
                INSERT INTO Stores
                (store_name, region, city, store_type, manager_name)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                f"NovaMart Store {i + 1}",
                regions[i % 4],
                cities[i],
                store_types[i % 3],
                fake.name()
            ))

            store_ids.append(cursor.lastrowid)

        # ==========================================
        # 7. Generate Products
        # ==========================================

        print("Generating products...")

        product_ids = []

        for i in range(60):

            product_name = f"{fake.word().title()} {fake.word().title()}"

            product_name = dirty_text(product_name)

            cursor.execute("""
                INSERT INTO Products
                (product_name, category_id, unit_price, stock_quantity)
                VALUES (%s, %s, %s, %s)
            """, (
                product_name,
                random.choice(category_ids),
                round(random.uniform(5, 1200), 2),
                random.randint(10, 500)
            ))

            product_ids.append(cursor.lastrowid)

        # ==========================================
        # 8. Generate Customers
        # ==========================================

        print("Generating customers...")

        customers = []

        for i in range(250):

            name = dirty_text(fake.name())

            # Approximately 8% missing emails
            email = (
                None if random.random() < 0.08
                else fake.unique.email()
            )

            customers.append({
                "name": name,
                "email": email,
                "city": fake.city(),
                "tier": random.choice(
                    ["Standard", "Silver", "Gold"]
                ),
                "signup_date": fake.date_between(
                    start_date="-3y",
                    end_date="today"
                )
            })

        # Approximately 3% duplicate customer records
        duplicate_count = int(len(customers) * 0.03)

        duplicate_customers = random.sample(
            customers, duplicate_count
        )

        customers.extend([
            customer.copy()
            for customer in duplicate_customers
        ])

        customer_ids = []

        for customer in customers:

            cursor.execute("""
                INSERT INTO Customers
                (full_name, email, city, loyalty_tier, signup_date)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                customer["name"],
                customer["email"],
                customer["city"],
                customer["tier"],
                customer["signup_date"]
            ))

            customer_ids.append(cursor.lastrowid)

        # ==========================================
        # 9. Generate Orders
        # ==========================================

        print("Generating orders...")

        order_ids = []

        for i in range(600):

            cursor.execute("""
                INSERT INTO Orders
                (customer_id, store_id, order_date, order_status)
                VALUES (%s, %s, %s, %s)
            """, (
                random.choice(customer_ids),
                random.choice(store_ids),
                fake.date_time_between(
                    start_date="-18m",
                    end_date="now"
                ),
                random.choices(
                    ["Completed", "Pending", "Cancelled", "Returned"],
                    weights=[80, 10, 5, 5]
                )[0]
            ))

            order_ids.append(cursor.lastrowid)

        # ==========================================
        # 10. Generate Order Items
        # ==========================================

        print("Generating order items...")

        item_count = 0
        negative_discount_count = 0

        for order_id in order_ids:

            # Exactly 3 items per order = 1,800 items
            selected_products = random.sample(product_ids, 3)

            for product_id in selected_products:

                quantity = random.randint(1, 10)
                unit_price = round(
                    random.uniform(5, 1200), 2
                )

                discount = round(
                    random.uniform(0, unit_price * quantity * 0.20),
                    2
                )

                # Approximately 2% negative discounts
                if random.random() < 0.02:
                    discount = -round(
                        random.uniform(1, 50), 2
                    )
                    negative_discount_count += 1

                cursor.execute("""
                    INSERT INTO Order_Items
                    (order_id, product_id, quantity,
                     unit_price, discount_amount)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    order_id,
                    product_id,
                    quantity,
                    unit_price,
                    discount
                ))

                item_count += 1

        # ==========================================
        # 11. Commit Transaction
        # ==========================================

        connection.commit()

        logging.info("Synthetic data generation successful")
        logging.info(f"Customers: {len(customer_ids)}")
        logging.info(f"Orders: {len(order_ids)}")
        logging.info(f"Order items: {item_count}")
        logging.info(
            f"Negative discounts: {negative_discount_count}"
        )

        print("\nData generation completed successfully!")

        print(f"Categories: {len(category_ids)}")
        print(f"Stores: {len(store_ids)}")
        print(f"Products: {len(product_ids)}")
        print(f"Customers: {len(customer_ids)}")
        print(f"Orders: {len(order_ids)}")
        print(f"Order Items: {item_count}")
        print(f"Negative Discounts: {negative_discount_count}")

    except Exception as error:

        connection.rollback()
        logging.exception("Data generation failed")
        print(f"Error: {error}")
        raise

    finally:
        cursor.close()
        connection.close()


# --------------------------------------------------
# 12. Script Entry Point
# --------------------------------------------------

if __name__ == "__main__":
    generate_data()
