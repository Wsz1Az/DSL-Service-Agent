import os, sys
sys.path.insert(0, os.path.abspath('.'))
from dsl_engine.storage import upsert_user, set_bill, get_user, list_orders
from dsl_engine.runtime import query_bill, query_balance, recharge_api

def main():
    upsert_user("13000000002", balance=0.0)
    set_bill("13000000002", 1, 10.0)
    set_bill("13000000002", 2, 0.0)
    print(query_bill("13000000002", 1))
    print(query_bill("13000000002", 2))
    print(query_balance("13000000002"))
    pre_orders = list_orders("13000000002")
    print(recharge_api("13000000002", 30))
    print(query_balance("13000000002"))
    post_orders = list_orders("13000000002")
    print(len(pre_orders), len(post_orders), post_orders[-1]["id"].startswith("ORD"))

if __name__ == "__main__":
    main()
