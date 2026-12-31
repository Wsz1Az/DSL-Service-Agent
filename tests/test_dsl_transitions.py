import os, sys, json
sys.path.insert(0, os.path.abspath('.'))
from dsl_engine.interpreter import Interpreter

def flush(interpreter):
    outs = []
    while True:
        o = interpreter.step()
        outs.extend(o)
        if interpreter.needs_input():
            break
    return outs

def run_case(inputs):
    with open("scripts/telecom.json", "r", encoding="utf-8") as f:
        spec = json.load(f)
    itp = Interpreter(spec)
    res = []
    res.extend(flush(itp))
    for s in inputs:
        itp.feed(s)
        res.extend(flush(itp))
    for line in res:
        print(line)

if __name__ == "__main__":
    print("=== 测试：余额查询流程 ===")
    run_case(["查询余额","13000000001"])
    print("=== 测试：充值流程 ===")
    run_case(["充值", "13000000001", "50", "确认"]) 
    print("=== 测试：账单查询流程 ===")
    run_case(["查询账单", "1", "13000000001"])
    print("=== 测试：中途改为充值（全局意图切换） ===")
    run_case(["查询账单", "改为充值", "13000000001", "50", "确认"]) 
    print("=== 测试：手机号本地识别与兜底 ===")
    run_case(["充值", "123", "13000000001", "50", "确认"]) 
