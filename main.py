import json
import sys
import time
import threading
import queue
from dsl_engine.interpreter import Interpreter

def main():
    script_path = "scripts/telecom.json"
    with open(script_path, "r", encoding="utf-8") as f:
        spec = json.load(f)
    interpreter = Interpreter(spec)
    print("输入 再见/拜拜 退出。")
    while True:
        outputs = interpreter.step()
        for o in outputs:
            print(o)
        if not interpreter.needs_input():
            # 继续冲刷自动跳转产生的提示
            continue
        q = queue.Queue()
        def _reader():
            try:
                s = input().strip()
                q.put(s)
            except Exception:
                q.put("")
        t = threading.Thread(target=_reader, daemon=True)
        t.start()
        start = time.time()
        warned = False
        user = None
        while True:
            if not q.empty():
                user = q.get()
                break
            elapsed = time.time() - start
            if not warned and elapsed >= 20:
                print("请输入要执行的操作，否则10秒后将会自动退出")
                try:
                    interpreter._log("system", {"event": "timeout_warning"})
                except Exception:
                    pass
                warned = True
            if elapsed >= 30:
                print("[客服]：祝您生活愉快")
                try:
                    interpreter._log("system", {"event": "auto_exit"})
                except Exception:
                    pass
                sys.exit(0)
            time.sleep(0.2)
        if user.lower() in ("exit", "再见", "拜拜"):
            print("[客服]：祝您生活愉快")
            try:
                interpreter._log("system", {"event": "manual_exit"})
            except Exception:
                pass
            break
        interpreter.feed(user)

if __name__ == "__main__":
    main()

