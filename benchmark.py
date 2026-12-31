from pathlib import Path
from timeit import repeat
from statistics import median
import ast, os, tempfile, sys
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
from dsl_engine.runtime import query_balance, recharge_api
from dsl_engine.storage import upsert_user
sandbox = tempfile.TemporaryDirectory()
os.chdir(sandbox.name)
phone = "13000000001"
upsert_user(phone, balance=68.5)
print("Opening balance     68.50")
assert recharge_api(phone, 30)["success"]
print("Recharge           +30.00")
def run():
    return query_balance(phone)["balance"]
assert run() == 98.5
print("Stored balance      98.50")
os.chdir(root)
os.chdir(sandbox.name)

samples = repeat(run, number=500, repeat=7)
print(f"Median of 7 batches {median(samples)*1e6/500:.3f} us/op")
os.chdir(root)
