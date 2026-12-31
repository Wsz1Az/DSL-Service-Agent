from dsl_engine.storage import upsert_user, set_bill

def main():
    upsert_user("13000000001", name="张三", balance=68.5)
    for m, v in [(9, 52.3), (10, 48.0), (11, 60.1)]:
        set_bill("13000000001", m, v)
    print("seeded")

if __name__ == "__main__":
    main()