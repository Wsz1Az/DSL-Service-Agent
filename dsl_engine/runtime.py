from dsl_engine.storage import get_user, create_user, set_bill, add_order, upsert_user

def query_balance(phone):
    user = get_user(phone)
    if not user:
        user = create_user(phone)
    return {"balance": round(float(user.get("balance", 0.0)), 2)}

def query_bill(phone, month):
    user = get_user(phone)
    if not user:
        user = create_user(phone)
    bills = user.get("bills", {})
    key = str(int(month))
    val = bills.get(key)
    if val is None:
        val = bills.get(int(month))
    amt = float(val or 0.0)
    return {"bill": amt}

def recharge_api(phone, amount):
    user = get_user(phone)
    if not user:
        user = create_user(phone)
    new_balance = float(user.get("balance", 0.0)) + float(amount)
    upsert_user(phone, balance=new_balance)
    order = add_order(phone, amount, type_="recharge")
    return {"success": True, "order_id": order["id"]}