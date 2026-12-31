import sys
import time
import threading
import subprocess
import re

buf = []
lock = threading.Lock()

def read_output(proc):
    for line in proc.stdout:
        line = line.rstrip()
        with lock:
            buf.append(line)
        print(line)

def send(proc, s, delay=0.5):
    time.sleep(delay)
    print(f">>> {s}")
    proc.stdin.write(s + "\n")
    proc.stdin.flush()

def main():
    proc = subprocess.Popen([sys.executable, "-u", "main.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=1, text=True)
    t = threading.Thread(target=read_output, args=(proc,), daemon=True)
    t.start()

    send(proc, "查询账单", 3.0)
    send(proc, "1", 3.0)
    send(proc, "13000000001", 3.0)

    send(proc, "查询余额", 3.0)
    pre = wait_balance(10, start_idx=cursor())

    send(proc, "充值", 3.0)
    send(proc, "123", 2.0)
    send(proc, "13000000001 30", 3.0)
    send(proc, "确认", 5.0)

    send(proc, "查询余额", 5.0)
    post = wait_balance(10, start_idx=cursor())
    if pre is not None and post is not None and abs((post - 30) - pre) < 1e-6:
        print("检测成功")
    else:
        print(f"检测失败: 充值前余额={pre}, 充值后余额={post}")

    send(proc, "拜拜", 3.0)

    proc.wait(timeout=30)

def wait_balance(timeout_s=10, start_idx=None):
    start = time.time()
    pat = re.compile(r"余额为\s*([0-9.]+)\s*元")
    idx = 0 if start_idx is None else start_idx
    while time.time() - start < timeout_s:
        time.sleep(0.2)
        with lock:
            lines = buf[idx:]
            idx = len(buf)
        for ln in lines:
            m = pat.search(ln)
            if m:
                try:
                    return float(m.group(1))
                except Exception:
                    pass
    return None

def cursor():
    with lock:
        return len(buf)

if __name__ == "__main__":
    main()
