import os
import telebot
from telebot import types
import json

import database as db

# Initialize Database
db.init_db()

# Load bot token from environment or use a placeholder
BOT_TOKEN = os.environ.get("BOT_TOKEN") or "YOUR_TELEGRAM_BOT_TOKEN_HERE"
bot = telebot.TeleBot(BOT_TOKEN)

# Keyboards
def get_main_menu_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row("📦 Каталог", "🛒 Корзина")
    markup.row("🤖 Спросить AI", "📋 Мои Заказы")
    markup.row("📞 Контакты")
    return markup

@bot.message_handler(commands=['start'])
def send_welcome(message):
    db.register_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name
    )

    bot_name = db.get_setting("bot_name", "AI Магазин")
    welcome_text = db.get_setting("welcome_message", "Добро пожаловать в наш автоматизированный магазин!")

    welcome_msg = f"Привет, {message.from_user.first_name}! 👋\n\nДобро пожаловать в *{bot_name}*!\n\n{welcome_text}"
    bot.send_message(message.chat.id, welcome_msg, parse_mode="Markdown", reply_markup=get_main_menu_keyboard())

# Catalog Handlers
@bot.message_handler(func=lambda msg: msg.text == "📦 Каталог")
def show_categories(message):
    categories = db.get_categories()
    if not categories:
        bot.send_message(message.chat.id, "К сожалению, каталог товаров пуст. Зайдите позже!")
        return

    markup = types.InlineKeyboardMarkup(row_width=2)
    for cat in categories:
        markup.add(types.InlineKeyboardButton(cat, callback_data=f"cat_{cat}"))

    bot.send_message(message.chat.id, "Выберите категорию товаров:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("cat_"))
def show_products_by_category(call):
    category_name = call.data[4:]
    products = db.get_products(category=category_name)

    if not products:
        bot.answer_callback_query(call.id, "Товары в этой категории не найдены.")
        return

    markup = types.InlineKeyboardMarkup(row_width=1)
    for prod in products:
        markup.add(types.InlineKeyboardButton(f"{prod['name']} — {prod['price']} руб.", callback_data=f"prod_{prod['id']}"))

    markup.add(types.InlineKeyboardButton("⬅️ Назад к категориям", callback_data="back_to_categories"))
    bot.edit_message_text(f"Товары в категории *{category_name}*:", call.message.chat.id, call.message.message_id, parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "back_to_categories")
def back_to_categories_callback(call):
    categories = db.get_categories()
    if not categories:
        bot.edit_message_text("Каталог пуст.", call.message.chat.id, call.message.message_id)
        return
    markup = types.InlineKeyboardMarkup(row_width=2)
    for cat in categories:
        markup.add(types.InlineKeyboardButton(cat, callback_data=f"cat_{cat}"))
    bot.edit_message_text("Выберите категорию товаров:", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("prod_"))
def show_product_details(call):
    product_id = int(call.data[5:])
    prod = db.get_product_by_id(product_id)
    if not prod:
        bot.answer_callback_query(call.id, "Товар не найден.")
        return

    text = f"📦 *{prod['name']}*\n\n"
    text += f"📝 Описание: {prod['description'] or 'Без описания'}\n\n"
    text += f"💰 Цена: *{prod['price']} руб.*\n"
    text += f"📂 Категория: {prod['category']}"

    markup = types.InlineKeyboardMarkup()
    markup.row(
        types.InlineKeyboardButton("➕ Добавить в корзину", callback_data=f"add_{prod['id']}"),
        types.InlineKeyboardButton("⬅️ Назад к категории", callback_data=f"cat_{prod['category']}")
    )

    if prod['image_url']:
        try:
            bot.send_photo(call.message.chat.id, prod['image_url'], caption=text, parse_mode="Markdown", reply_markup=markup)
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except Exception:
            bot.send_message(call.message.chat.id, text, parse_mode="Markdown", reply_markup=markup)
    else:
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("add_"))
def add_to_cart_handler(call):
    product_id = int(call.data[4:])
    prod = db.get_product_by_id(product_id)
    if not prod:
        bot.answer_callback_query(call.id, "Товар не найден.")
        return

    db.add_to_cart(call.from_user.id, product_id, 1)
    bot.answer_callback_query(call.id, f"✅ {prod['name']} добавлен в корзину!")

# Cart Handlers
@bot.message_handler(func=lambda msg: msg.text == "🛒 Корзина")
def show_cart(message, user_id=None):
    target_user_id = user_id if user_id is not None else message.from_user.id
    cart_items = db.get_cart(target_user_id)
    if not cart_items:
        bot.send_message(message.chat.id, "Ваша корзина пуста. Начните добавлять товары из каталога! 📦")
        return

    text = "🛒 *Ваша корзина:*\n\n"
    total = 0.0
    markup = types.InlineKeyboardMarkup()

    for item in cart_items:
        subtotal = item['price'] * item['quantity']
        total += subtotal
        text += f"▪️ *{item['name']}*\n   {item['quantity']} шт. x {item['price']} руб. = {subtotal} руб.\n\n"
        markup.add(
            types.InlineKeyboardButton(f"❌ {item['name']}", callback_data=f"del_{item['product_id']}"),
            types.InlineKeyboardButton(f"✏️ {item['quantity']} шт.", callback_data=f"edit_{item['product_id']}")
        )

    text += f"🏁 *Итого: {total} руб.*"

    markup.add(types.InlineKeyboardButton("✅ Оформить заказ", callback_data="checkout"))
    markup.add(types.InlineKeyboardButton("🗑 Очистить корзину", callback_data="clear_cart"))

    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("del_"))
def delete_from_cart_handler(call):
    product_id = int(call.data[4:])
    db.remove_from_cart(call.from_user.id, product_id)
    bot.answer_callback_query(call.id, "Товар удален из корзины.")
    # Refresh cart
    cart_items = db.get_cart(call.from_user.id)
    if not cart_items:
        bot.edit_message_text("Ваша корзина пуста.", call.message.chat.id, call.message.message_id)
        return
    show_cart(call.message, user_id=call.from_user.id)

@bot.callback_query_handler(func=lambda call: call.data == "clear_cart")
def clear_cart_handler(call):
    db.clear_cart(call.from_user.id)
    bot.answer_callback_query(call.id, "Корзина очищена.")
    bot.edit_message_text("Ваша корзина пуста.", call.message.chat.id, call.message.message_id)

@bot.callback_query_handler(func=lambda call: call.data.startswith("edit_"))
def edit_cart_qty_handler(call):
    product_id = int(call.data[5:])
    msg = bot.send_message(call.message.chat.id, "Введите новое количество товара:")
    bot.register_next_step_handler(msg, process_edit_qty, product_id)

def process_edit_qty(message, product_id):
    try:
        qty = int(message.text)
        if qty <= 0:
            db.remove_from_cart(message.from_user.id, product_id)
            bot.send_message(message.chat.id, "Товар удален из корзины.")
        else:
            db.update_cart_quantity(message.from_user.id, product_id, qty)
            bot.send_message(message.chat.id, f"Количество обновлено до {qty}.")
    except ValueError:
        bot.send_message(message.chat.id, "Пожалуйста, введите корректное целое число.")
    show_cart(message)

# Checkout Flow
@bot.callback_query_handler(func=lambda call: call.data == "checkout")
def start_checkout(call):
    cart_items = db.get_cart(call.from_user.id)
    if not cart_items:
        bot.answer_callback_query(call.id, "Ваша корзина пуста.")
        return

    msg = bot.send_message(call.message.chat.id, "👤 Как вас зовут? (ФИО):")
    bot.register_next_step_handler(msg, checkout_name)

def checkout_name(message):
    name = message.text
    msg = bot.send_message(message.chat.id, "📞 Введите ваш номер телефона для связи:")
    bot.register_next_step_handler(msg, checkout_phone, name)

def checkout_phone(message, name):
    phone = message.text
    msg = bot.send_message(message.chat.id, "🏠 Введите адрес доставки:")
    bot.register_next_step_handler(msg, checkout_address, name, phone)

def checkout_address(message, name, phone):
    address = message.text
    user_id = message.from_user.id
    cart_items = db.get_cart(user_id)

    if not cart_items:
        bot.send_message(message.chat.id, "Ошибка: ваша корзина пуста.")
        return

    total_price = sum(item['price'] * item['quantity'] for item in cart_items)

    # Save order
    order_id = db.create_order(user_id, cart_items, total_price, name, phone, address)

    # Clear cart
    db.clear_cart(user_id)

    success_text = f"🎉 *Заказ №{order_id} успешно оформлен!*\n\n"
    success_text += f"👤 Покупатель: {name}\n"
    success_text += f"📞 Телефон: {phone}\n"
    success_text += f"🏠 Адрес: {address}\n\n"
    success_text += "Скоро с вами свяжется наш менеджер для подтверждения заказа. Спасибо, что выбрали нас! 🙌"

    bot.send_message(message.chat.id, success_text, parse_mode="Markdown", reply_markup=get_main_menu_keyboard())

    # Notify Admin if configured
    admin_id = db.get_setting("admin_id")
    if admin_id:
        try:
            admin_msg = f"🔔 *Новый заказ №{order_id}!*\n\n"
            admin_msg += f"👤 Покупатель: {name} (ID: {user_id})\n"
            admin_msg += f"📞 Телефон: {phone}\n"
            admin_msg += f"🏠 Адрес: {address}\n\n"
            admin_msg += "*Состав заказа:*\n"
            for item in cart_items:
                admin_msg += f"- {item['name']} x {item['quantity']} ({item['price']} руб.)\n"
            admin_msg += f"\n💰 *Сумма: {total_price} руб.*"
            bot.send_message(admin_id, admin_msg, parse_mode="Markdown")
        except Exception as e:
            print(f"Failed to notify admin: {e}")

# My Orders
@bot.message_handler(func=lambda msg: msg.text == "📋 Мои Заказы")
def show_my_orders(message):
    orders = db.get_orders(message.from_user.id)
    if not orders:
        bot.send_message(message.chat.id, "Вы еще не совершали заказов.")
        return

    text = "📋 *История ваших заказов:*\n\n"
    for o in orders[:5]: # Show last 5
        status_ru = {
            "new": "🆕 Новый (обрабатывается)",
            "paid": "💳 Оплачен",
            "completed": "✅ Выполнен",
            "cancelled": "❌ Отменен"
        }.get(o['status'], o['status'])

        text += f"📦 *Заказ №{o['id']}* от {o['created_at']}\n"
        text += f"Статус: {status_ru}\n"
        text += f"Сумма: {o['total_price']} руб.\n"
        text += "Товары:\n"
        try:
            items = json.loads(o['items'])
            for item in items:
                text += f"  - {item['name']} x {item['quantity']}\n"
        except Exception:
            pass
        text += "—" * 15 + "\n\n"

    bot.send_message(message.chat.id, text, parse_mode="Markdown")

# Contacts
@bot.message_handler(func=lambda msg: msg.text == "📞 Контакты")
def show_contacts(message):
    admin_id = db.get_setting("admin_id")
    contact_text = "📞 *Наши контакты:*\n\n"
    contact_text += "Для вопросов и предложений пишите менеджеру.\n"
    if admin_id:
        contact_text += f"Telegram ID Администратора: `{admin_id}`\n"
    contact_text += "\nВы можете изменить этот текст в настройках панели администратора."
    bot.send_message(message.chat.id, contact_text, parse_mode="Markdown")

# --- AI Assistant Integration ---
@bot.message_handler(func=lambda msg: msg.text == "🤖 Спросить AI")
def ask_ai_prompt(message):
    msg = bot.send_message(message.chat.id, "🤖 Задайте мне любой вопрос по поводу товаров в магазине, их цены или наличия. Я постараюсь помочь!")
    bot.register_next_step_handler(msg, process_ai_question)

def process_ai_question(message):
    question = message.text
    if question in ["📦 Каталог", "🛒 Корзина", "🤖 Спросить AI", "📋 Мои Заказы", "📞 Контакты"]:
        # User selected another keyboard button, redirect to standard text handler
        return

    # Build catalog context
    products = db.get_products()
    catalog_context = "Доступные товары в магазине:\n"
    for p in products:
        catalog_context += f"- Название: {p['name']}, Категория: {p['category']}, Цена: {p['price']} руб., Описание: {p['description'] or 'Нет описания'}\n"

    api_key = db.get_setting("openai_api_key")
    ai_prompt = db.get_setting("ai_prompt", "Ты — вежливый AI-ассистент.")

    if api_key and api_key.strip() != "" and api_key != "None":
        try:
            import openai
            openai.api_key = api_key
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": f"{ai_prompt}\n\nКонтекст магазина:\n{catalog_context}"},
                    {"role": "user", "content": question}
                ]
            )
            ai_reply = response.choices[0].message.content
            bot.send_message(message.chat.id, ai_reply, reply_markup=get_main_menu_keyboard())
            return
        except Exception as e:
            print(f"OpenAI error: {e}")
            # Fallback to local matching below

    # --- Local Match Fallback ---
    # Smart keyword matcher to answer basic questions without OpenAI
    question_lower = question.lower()
    matched_prods = []

    for p in products:
        name_lower = p['name'].lower()
        desc_lower = (p['description'] or "").lower()
        cat_lower = p['category'].lower()

        # Match keywords
        if name_lower in question_lower or any(word in question_lower for word in name_lower.split()):
            matched_prods.append(p)
        elif any(word in question_lower for word in desc_lower.split()) and len(desc_lower) > 2:
            matched_prods.append(p)
        elif cat_lower in question_lower:
            matched_prods.append(p)

    if matched_prods:
        reply = "🤖 *Вот что мне удалось найти по вашему запросу:*\n\n"
        for p in matched_prods[:3]: # Limit to top 3
            reply += f"📦 *{p['name']}* ({p['category']})\n"
            reply += f"💰 Цена: {p['price']} руб.\n"
            reply += f"📝 Описание: {p['description'] or 'Без описания'}\n\n"
        reply += "Вы можете найти эти товары в разделе *📦 Каталог* и добавить их в корзину!"
    else:
        reply = "🤖 К сожалению, я не смог найти подходящих товаров по вашему запросу.\n\n"
        reply += "Пожалуйста, попробуйте написать название товара точнее или посмотрите в разделе *📦 Каталог*. "
        reply += "Если у вас возникли вопросы, вы всегда можете написать администратору в разделе *📞 Контакты*."

    bot.send_message(message.chat.id, reply, parse_mode="Markdown", reply_markup=get_main_menu_keyboard())


# --- Admin Interface ---
def is_admin(user_id):
    admin_id_setting = db.get_setting("admin_id")
    if admin_id_setting and admin_id_setting.strip() != "":
        try:
            return user_id == int(admin_id_setting)
        except ValueError:
            return False
    return False

@bot.message_handler(commands=['admin'])
def admin_panel(message):
    user_id = message.from_user.id

    # Auto-assign first user as admin if admin_id is empty
    current_admin = db.get_setting("admin_id")
    if not current_admin or current_admin.strip() == "":
        db.set_setting("admin_id", user_id)
        bot.send_message(message.chat.id, f"👑 Вы автоматически назначены Администратором бота! (ID: {user_id})")

    if not is_admin(user_id):
        bot.send_message(message.chat.id, "❌ Доступ запрещен. Вы не являетесь администратором.")
        return

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("➕ Добавить товар", callback_data="adm_add_prod"),
        types.InlineKeyboardButton("❌ Удалить товар", callback_data="adm_del_prod"),
        types.InlineKeyboardButton("⚙️ Настройки бота", callback_data="adm_settings"),
        types.InlineKeyboardButton("📋 Все заказы", callback_data="adm_orders"),
        types.InlineKeyboardButton("📣 Рассылка", callback_data="adm_broadcast")
    )
    bot.send_message(message.chat.id, "⚙️ *Панель администратора:*", parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("adm_"))
def admin_callbacks(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        bot.answer_callback_query(call.id, "Доступ запрещен.")
        return

    action = call.data[4:]

    if action == "add_prod":
        msg = bot.send_message(call.message.chat.id, "Введите название нового товара:")
        bot.register_next_step_handler(msg, adm_add_prod_name)

    elif action == "del_prod":
        products = db.get_products()
        if not products:
            bot.send_message(call.message.chat.id, "Каталог пуст.")
            return
        markup = types.InlineKeyboardMarkup()
        for p in products:
            markup.add(types.InlineKeyboardButton(f"Удалить {p['name']}", callback_data=f"adm_confirm_del_{p['id']}"))
        bot.send_message(call.message.chat.id, "Выберите товар для удаления:", reply_markup=markup)

    elif action.startswith("confirm_del_"):
        prod_id = int(action[12:])
        prod = db.get_product_by_id(prod_id)
        if prod:
            db.delete_product(prod_id)
            bot.answer_callback_query(call.id, f"Товар {prod['name']} удален!")
            bot.edit_message_text(f"Товар {prod['name']} успешно удален из каталога.", call.message.chat.id, call.message.message_id)
        else:
            bot.answer_callback_query(call.id, "Товар уже удален или не существует.")

    elif action == "settings":
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("✏️ Изменить название бота", callback_data="set_bot_name"),
            types.InlineKeyboardButton("✏️ Изменить приветствие", callback_data="set_welcome"),
            types.InlineKeyboardButton("✏️ OpenAI API Ключ", callback_data="set_openai_key"),
            types.InlineKeyboardButton("✏️ Системный промпт AI", callback_data="set_ai_prompt")
        )
        bot.send_message(call.message.chat.id, "⚙️ *Что вы хотите настроить?*", parse_mode="Markdown", reply_markup=markup)

    elif action == "orders":
        orders = db.get_orders()
        if not orders:
            bot.send_message(call.message.chat.id, "Заказов еще нет.")
            return

        bot.send_message(call.message.chat.id, f"📋 Всего заказов в базе: {len(orders)}")
        # Show last 10 orders
        for o in orders[:10]:
            items = json.loads(o['items'])
            items_str = ""
            for it in items:
                items_str += f"- {it['name']} x {it['quantity']}\n"

            markup = types.InlineKeyboardMarkup()
            markup.add(
                types.InlineKeyboardButton("✅ Выполнен", callback_data=f"ord_status_{o['id']}_completed"),
                types.InlineKeyboardButton("💳 Оплачен", callback_data=f"ord_status_{o['id']}_paid"),
                types.InlineKeyboardButton("❌ Отменен", callback_data=f"ord_status_{o['id']}_cancelled")
            )

            text = f"📦 *Заказ №{o['id']}* — {o['total_price']} руб.\n"
            text += f"Статус: *{o['status']}*\n"
            text += f"👤 ФИО: {o['customer_name']}\n"
            text += f"📞 Тел: {o['customer_phone']}\n"
            text += f"🏠 Адрес: {o['customer_address']}\n\n"
            text += f"*Товары:*\n{items_str}"

            bot.send_message(call.message.chat.id, text, parse_mode="Markdown", reply_markup=markup)

    elif action == "broadcast":
        msg = bot.send_message(call.message.chat.id, "✍️ Введите рекламный текст рассылки для всех пользователей бота:")
        bot.register_next_step_handler(msg, adm_process_broadcast)

# Add Product Steps
def adm_add_prod_name(message):
    name = message.text
    msg = bot.send_message(message.chat.id, "Введите категорию для товара:")
    bot.register_next_step_handler(msg, adm_add_prod_category, name)

def adm_add_prod_category(message, name):
    category = message.text
    msg = bot.send_message(message.chat.id, "Введите описание товара:")
    bot.register_next_step_handler(msg, adm_add_prod_desc, name, category)

def adm_add_prod_desc(message, name, category):
    desc = message.text
    msg = bot.send_message(message.chat.id, "Введите цену товара (число):")
    bot.register_next_step_handler(msg, adm_add_prod_price, name, category, desc)

def adm_add_prod_price(message, name, category, desc):
    try:
        price = float(message.text)
    except ValueError:
        msg = bot.send_message(message.chat.id, "❌ Ошибка: Цена должна быть числом. Введите цену еще раз:")
        bot.register_next_step_handler(msg, adm_add_prod_price, name, category, desc)
        return

    msg = bot.send_message(message.chat.id, "Отправьте ссылку на картинку товара (или напишите 'нет' если картинки нет):")
    bot.register_next_step_handler(msg, adm_add_prod_img, name, category, desc, price)

def adm_add_prod_img(message, name, category, desc, price):
    img_url = message.text
    if img_url.lower() == 'нет' or not img_url.startswith('http'):
        img_url = None

    db.add_product(name, desc, price, category, img_url)
    bot.send_message(message.chat.id, f"✅ Товар *{name}* успешно добавлен в каталог!", parse_mode="Markdown")

# Broadcaster
def adm_process_broadcast(message):
    text = message.text
    users = db.get_all_users()
    count = 0
    for u in users:
        try:
            bot.send_message(u['user_id'], text)
            count += 1
        except Exception:
            pass
    bot.send_message(message.chat.id, f"📣 Рассылка завершена. Успешно отправлено {count} из {len(users)} пользователей.")

# Order status updater from Callbacks
@bot.callback_query_handler(func=lambda call: call.data.startswith("ord_status_"))
def order_status_updater(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "Доступ запрещен.")
        return

    parts = call.data.split("_")
    order_id = int(parts[2])
    status = parts[3]

    db.update_order_status(order_id, status)
    bot.answer_callback_query(call.id, f"Статус заказа №{order_id} обновлен!")

    # Notify user about order status change
    order = db.get_order_by_id(order_id)
    if order:
        status_ru = {
            "completed": "✅ Выполнен (доставлен)",
            "paid": "💳 Оплачен (готовится к отправке)",
            "cancelled": "❌ Отменен"
        }.get(status, status)

        try:
            bot.send_message(order['user_id'], f"🔔 Статус вашего заказа *№{order_id}* был изменен администратором на:\n\n*{status_ru}*", parse_mode="Markdown")
        except Exception:
            pass

    bot.edit_message_text(f"Статус заказа №{order_id} успешно обновлен на: *{status}*", call.message.chat.id, call.message.message_id, parse_mode="Markdown")

# Global Settings Steps
@bot.callback_query_handler(func=lambda call: call.data in ["set_bot_name", "set_welcome", "set_openai_key", "set_ai_prompt"])
def settings_callback_handlers(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "Доступ запрещен.")
        return

    setting_key = call.data

    prompts = {
        "set_bot_name": ("bot_name", "Введите новое название магазина:"),
        "set_welcome": ("welcome_message", "Введите приветственное сообщение магазина:"),
        "set_openai_key": ("openai_api_key", "Отправьте ваш OpenAI API Ключ:"),
        "set_ai_prompt": ("ai_prompt", "Введите системную инструкцию (промпт) для AI-ассистента:")
    }

    db_key, prompt_text = prompts[setting_key]
    msg = bot.send_message(call.message.chat.id, prompt_text)
    bot.register_next_step_handler(msg, process_save_setting, db_key)

def process_save_setting(message, key):
    db.set_setting(key, message.text)
    bot.send_message(message.chat.id, f"✅ Настройка успешно обновлена!")

if __name__ == "__main__":
    print("Бот запускается... Нажмите Ctrl+C для выхода.")
    bot.infinity_polling()
