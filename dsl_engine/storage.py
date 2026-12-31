import os
import json
from datetime import datetime

DATA_DIR = os.path.join(os.getcwd(), "data")
USERS_PATH = os.path.join(DATA_DIR, "users.json")
ORDERS_PATH = os.path.join(DATA_DIR, "orders.json")

def _ensure():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(USERS_PATH):
        with open(USERS_PATH, "w", encoding="utf-8") as f:
            json.dump({}, f, ensure_ascii=False)
    if not os.path.exists(ORDERS_PATH):
        with open(ORDERS_PATH, "w", encoding="utf-8") as f:
            json.dump([], f, ensure_ascii=False)

def load_users():
    _ensure()
    with open(USERS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def save_users(users):
    with open(USERS_PATH, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

def load_orders():
    _ensure()
    with open(ORDERS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def save_orders(orders):
    with open(ORDERS_PATH, "w", encoding="utf-8") as f:
        json.dump(orders, f, ensure_ascii=False, indent=2)

def get_user(phone):
    users = load_users()
    return users.get(str(phone))

def create_user(phone):
    users = load_users()
    key = str(phone)
    if key not in users:
        users[key] = {"phone": key, "name": None, "balance": 0.0, "bills": {}}
        save_users(users)
    return users[key]

def upsert_user(phone, **fields):
    users = load_users()
    key = str(phone)
    if key not in users:
        users[key] = {"phone": key, "name": None, "balance": 0.0, "bills": {}}
    users[key].update(fields)
    save_users(users)
    return users[key]

def set_bill(phone, month, amount):
    users = load_users()
    key = str(phone)
    if key not in users:
        users[key] = {"phone": key, "name": None, "balance": 0.0, "bills": {}}
    users[key].setdefault("bills", {})[int(month)] = float(amount)
    save_users(users)
    return users[key]["bills"][int(month)]

def add_order(phone, amount, type_="recharge"):
    orders = load_orders()
    oid = generate_order_id()
    order = {
        "id": oid,
        "phone": str(phone),
        "amount": float(amount),
        "type": type_,
        "ts": datetime.utcnow().isoformat()+"Z"
    }
    orders.append(order)
    save_orders(orders)
    return order

def list_orders(phone):
    orders = load_orders()
    return [o for o in orders if o.get("phone") == str(phone)]

def generate_order_id():
    now = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
    return f"ORD{now}"