import os
import json
import re
from urllib import request

def get_llm():
    return QwenOpenAICompatLLM()


class QwenOpenAICompatLLM:
    def analyze(self, text, need, context):
        import json
        from urllib import request

        api_key = os.environ["DASHSCOPE_API_KEY"]
        base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
        model = "qwen3-max"

        req = need.get("extract")
        fields = req if isinstance(req, list) else [req]

        schema = {
            "type": "object",
            "properties": {
                "intent": {"type": "string", "enum": ["query_balance", "query_bill", "recharge"]},
                "phone": {"type": "string"},
                "month": {"type": "integer", "minimum": 1, "maximum": 12},
                "amount": {"type": "integer", "enum": [10,20,30,50,100]},
                "confirm": {"type": "boolean"}
            },
            "additionalProperties": False
        }

        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content":
                    "你是一个中文意图与槽位抽取器。仅以JSON输出。意图取值query_balance|query_bill|recharge。"},
                {"role": "user", "content": json.dumps({
                    "input": text,
                    "need": fields,
                    "context": context
                }, ensure_ascii=False)}
            ],
            # Qwen 需要这个：函数参数定义写在 request body 最外层
            "tools": [{
                "type": "function",
                "function": {"name": "extract", "parameters": schema}
            }],
            "tool_choice": {"type": "function", "function": {"name": "extract"}},
            "temperature": 0
        }

        url = base_url + "/chat/completions"
        req_http = request.Request(url, data=json.dumps(payload).encode("utf-8"))
        req_http.add_header("Content-Type", "application/json")
        req_http.add_header("Authorization", f"Bearer {api_key}")

        try:
            with request.urlopen(req_http, timeout=15) as resp:
                body = json.loads(resp.read().decode("utf-8"))

            msg = body["choices"][0]["message"]

            # Qwen compatible-mode 返回逻辑：
            # 1）优先 tool_calls
            if "tool_calls" in msg and msg["tool_calls"]:
                raw = msg["tool_calls"][0]["function"]["arguments"]
                parsed = json.loads(raw)
            else:
                content = msg.get("content", "{}")
                parsed = _parse_json_content(content)

            phone = parsed.get("phone")
            if phone is not None:
                digits = "".join(ch for ch in str(phone) if ch.isdigit())
                if len(digits) == 11 and digits.startswith("1"):
                    parsed["phone"] = digits
                else:
                    parsed.pop("phone", None)
            amt = parsed.get("amount")
            if amt is not None:
                nums = re.findall(r"\d+", str(text))
                if str(amt) not in nums:
                    parsed.pop("amount", None)
            out = {k: parsed.get(k) for k in fields}
            return out

        except Exception:
            return {}


def load_local_secrets():
    path = os.path.join(os.getcwd(), "secrets.local.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def _parse_json_content(content: str):
    try:
        return json.loads(content)
    except Exception:
        pass
    # Try to extract JSON object from text with code fences or extra text
    try:
        start = content.find('{')
        end = content.rfind('}')
        if start != -1 and end != -1 and end > start:
            snippet = content[start:end+1]
            return json.loads(snippet)
    except Exception:
        pass
    return {}
