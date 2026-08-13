import unittest
import sqlite3
import os
import json
import sys

# Ensure sales_bot directory is in sys.path so we can import database
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../sales_bot')))

import database as db

class TestSalesBotDatabase(unittest.TestCase):

    def setUp(self):
        # Create a clean, temporary database for each test
        self.db_path = 'test_sales.db'
        db.init_db(self.db_path)

    def tearDown(self):
        # Delete the temporary database after each test
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_default_settings(self):
        # Verify default settings are initialized
        bot_name = db.get_setting("bot_name", db_path=self.db_path)
        self.assertEqual(bot_name, "AI Магазин")

        # Verify modifying settings
        db.set_setting("bot_name", "My New Shop", db_path=self.db_path)
        bot_name_new = db.get_setting("bot_name", db_path=self.db_path)
        self.assertEqual(bot_name_new, "My New Shop")

    def test_product_crud(self):
        # Add products
        p1 = db.add_product("Футболка", "Хлопковая белая", 1500, "Одежда", db_path=self.db_path)
        p2 = db.add_product("Джинсы", "Синие классические", 3000, "Одежда", "http://image.com/jeans.png", db_path=self.db_path)

        # Test categories retrieval
        categories = db.get_categories(db_path=self.db_path)
        self.assertIn("Одежда", categories)

        # Test products retrieval
        products = db.get_products(db_path=self.db_path)
        self.assertEqual(len(products), 2)

        # Test single product retrieval
        jeans = db.get_product_by_id(p2, db_path=self.db_path)
        self.assertIsNotNone(jeans)
        self.assertEqual(jeans['name'], "Джинсы")
        self.assertEqual(jeans['image_url'], "http://image.com/jeans.png")

        # Test delete product
        db.delete_product(p1, db_path=self.db_path)
        products_after_delete = db.get_products(db_path=self.db_path)
        self.assertEqual(len(products_after_delete), 1)
        self.assertEqual(products_after_delete[0]['name'], "Джинсы")

    def test_users_registration(self):
        db.register_user(12345, "ivan_test", "Иван", "Иванов", db_path=self.db_path)

        # Try to register same user again (should be ignored due to UNIQUE/IGNORE rule)
        db.register_user(12345, "ivan_test", "Иван", "Иванов", db_path=self.db_path)

        users = db.get_all_users(db_path=self.db_path)
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0]['user_id'], 12345)
        self.assertEqual(users[0]['username'], "ivan_test")

    def test_cart_operations(self):
        p1 = db.add_product("Носки", "Теплые носки", 200, "Одежда", db_path=self.db_path)
        user_id = 99999

        # Add to cart
        db.add_to_cart(user_id, p1, 2, db_path=self.db_path)
        cart = db.get_cart(user_id, db_path=self.db_path)
        self.assertEqual(len(cart), 1)
        self.assertEqual(cart[0]['name'], "Носки")
        self.assertEqual(cart[0]['quantity'], 2)

        # Increment quantity
        db.add_to_cart(user_id, p1, 3, db_path=self.db_path)
        cart = db.get_cart(user_id, db_path=self.db_path)
        self.assertEqual(cart[0]['quantity'], 5)

        # Update quantity directly
        db.update_cart_quantity(user_id, p1, 1, db_path=self.db_path)
        cart = db.get_cart(user_id, db_path=self.db_path)
        self.assertEqual(cart[0]['quantity'], 1)

        # Clear cart
        db.clear_cart(user_id, db_path=self.db_path)
        cart = db.get_cart(user_id, db_path=self.db_path)
        self.assertEqual(len(cart), 0)

    def test_order_creation_and_status(self):
        user_id = 11111
        items = [{"product_id": 1, "name": "Кепка", "price": 1000.0, "quantity": 1}]

        order_id = db.create_order(
            user_id=user_id,
            items_list=items,
            total_price=1000.0,
            customer_name="Петр",
            customer_phone="+712345",
            customer_address="Ул. Тестовая 1",
            db_path=self.db_path
        )

        # Retrieve orders
        orders = db.get_orders(user_id=user_id, db_path=self.db_path)
        self.assertEqual(len(orders), 1)
        self.assertEqual(orders[0]['id'], order_id)
        self.assertEqual(orders[0]['customer_name'], "Петр")

        # Verify JSON decoding
        decoded_items = json.loads(orders[0]['items'])
        self.assertEqual(decoded_items[0]['name'], "Кепка")

        # Update order status
        db.update_order_status(order_id, "paid", db_path=self.db_path)
        order_updated = db.get_order_by_id(order_id, db_path=self.db_path)
        self.assertEqual(order_updated['status'], "paid")

if __name__ == '__main__':
    unittest.main()
