import os, sys
sys.path.insert(0, os.path.abspath('.'))
from dsl_engine.llm import get_llm

def main():
    llm = get_llm()
    print(llm.analyze("充值 13000000001 50", {"extract": ["intent", "phone", "amount"]}, {}))
    print(llm.analyze("我想查余额", {"extract": "intent"}, {}))
    print(llm.analyze("手机号是13000000001", {"extract": "phone"}, {}))
    print(llm.analyze("充值 138-1122-3344 50", {"extract": ["phone", "amount"]}, {}))
    print(llm.analyze("充值 123", {"extract": ["phone", "amount"]}, {}))
    print(llm.analyze("充值 13000000001 三十元", {"extract": ["phone", "amount"]}, {}))

if __name__ == "__main__":
    main()
