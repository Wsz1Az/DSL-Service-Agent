import os
import json
from datetime import datetime
from dsl_engine.llm import get_llm
from dsl_engine.runtime import query_balance, query_bill, recharge_api
from dsl_engine.storage import get_user, create_user

class Interpreter:
    def __init__(self, spec):
        self.spec = spec
        self.states = spec.get("states", {})
        self.state = spec.get("start_state", "START")
        self.end_state = spec.get("end_state", "END")
        self.llm = get_llm()
        self.context = {"phone": None, "last_intent": None, "month": None, "amount": None}
        self.buffer = []
        self.extraction = {}
        self.pending_output = []
        self.log_path = os.path.join(os.getcwd(), "data", "logs", "conversation.log")
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)

    def needs_input(self):
        st = self.states.get(self.state, {})
        return bool(st.get("llm"))

    def feed(self, user_input):
        self.buffer.append(user_input)
        self._log("user", {"text": user_input})

    def step(self):
        outputs = []
        consumed = False
        loop_guard = 0
        self.extraction = {}
        while True:
            st = self.states.get(self.state, {})
            is_llm = bool(st.get("llm"))
            msg = st.get("message")
            if msg and not (is_llm and self.buffer):
                outputs.append(self._render(msg, {}))
                self._log("message", {"text": msg})
            if is_llm and self.buffer and not consumed:
                user_input = self.buffer.pop(0)
                need = st.get("llm")
                req = need.get("extract")
                fields = req if isinstance(req, list) else [req]
                if "intent" not in fields:
                    fields.append("intent")
                phone = self._detect_phone(user_input)
                if phone:
                    self.context["phone"] = phone
                    self.extraction["phone"] = phone
                    try:
                        if not get_user(phone):
                            create_user(phone)
                    except Exception:
                        pass
                    fields = [f for f in fields if f != "phone"]
                month_val = self._detect_month(user_input)
                local_month_detected = month_val is not None
                if local_month_detected:
                    self.context["month"] = month_val
                    self.extraction["month"] = month_val
                    fields = [f for f in fields if f != "month"]
                augmented_need = {"extract": fields} if fields else None
                if augmented_need:
                    llm_out = self.llm.analyze(user_input, augmented_need, self.context)
                    if isinstance(llm_out, dict):
                        self.extraction.update(llm_out)
                consumed = True
                self._log("extract", {"input": user_input, "need": augmented_need or {"extract": []}, "extraction": self.extraction})
                intent = self.extraction.get("intent")
                needs_confirm = False
                try:
                    orig_fields = req if isinstance(req, list) else [req]
                    needs_confirm = ("confirm" in orig_fields)
                except Exception:
                    needs_confirm = False
                suppress_intent_jump = False
                if local_month_detected and self.state in ("WAIT_FOR_MONTH", "BILL_QUERY", "WAIT_FOR_PHONE_BILL"):
                    suppress_intent_jump = True
                if intent and not needs_confirm and self.state != "RECHARGE_CONFIRM" and not suppress_intent_jump:
                    self.context["last_intent"] = intent
                    if intent == "query_bill":
                        # 仅在非账单链路时清空并切换
                        if self.state not in ("WAIT_FOR_MONTH", "BILL_QUERY", "WAIT_FOR_PHONE_BILL"):
                            self.context["month"] = None
                        self.state = "BILL_QUERY"
                        self._log("goto", {"to": self.state})
                        continue
                    if intent == "recharge":
                        # 仅在非充值链路时清空并切换
                        if self.state not in ("RECHARGE_BEGIN", "WAIT_FOR_AMOUNT", "RECHARGE_CONFIRM"):
                            self.context["amount"] = None
                        self.state = "RECHARGE_BEGIN"
                        self._log("goto", {"to": self.state})
                        continue
                    if intent == "query_balance":
                        self.state = "BALANCE_QUERY"
                        self._log("goto", {"to": self.state})
                        continue
            transitions = st.get("transitions", [])
            jumped = False
            matched = False
            result = None
            for tr in transitions:
                cond = tr.get("match", {})
                if cond.get("otherwise") and is_llm and not consumed:
                    continue
                if self._match(cond):
                    matched = True
                    acts = tr.get("actions", [])
                    for a in acts:
                        if "set_context" in a:
                            for k, v in a["set_context"].items():
                                if isinstance(v, str) and v.startswith("$extraction."):
                                    key = v.split(".", 1)[1]
                                    self.context[k] = self.extraction.get(key)
                                elif isinstance(v, str) and v.startswith("$context."):
                                    key = v.split(".", 1)[1]
                                    self.context[k] = self.context.get(key)
                                else:
                                    self.context[k] = v
                        if "say" in a:
                            outputs.append(self._render(a["say"], {"result": result}))
                            self._log("say", {"text": a["say"], "result": result})
                        if "call" in a:
                            call = a["call"]
                            name = call.get("name")
                            args = []
                            for arg in call.get("args", []):
                                if isinstance(arg, str) and arg.startswith("$context."):
                                    args.append(self.context.get(arg.split(".", 1)[1]))
                                elif isinstance(arg, str) and arg.startswith("$extraction."):
                                    args.append(self.extraction.get(arg.split(".", 1)[1]))
                                else:
                                    args.append(arg)
                            if name == "query_balance":
                                result = query_balance(*args)
                            elif name == "query_bill":
                                result = query_bill(*args)
                            elif name == "recharge_api":
                                result = recharge_api(*args)
                            self._log("call", {"name": name, "args": args, "result": result})
                        if "goto" in a:
                            self.state = a["goto"]
                            jumped = True
                            self._log("goto", {"to": self.state})
                        if "end" in a and a["end"]:
                            self.state = self.end_state
                            jumped = True
                            self._log("end", {})
                    break
            if not jumped and self.state == self.end_state:
                self.state = self.spec.get("start_state", "START")
                break
            if matched and jumped:
                loop_guard += 1
                if loop_guard > 10:
                    break
                # 清空抽取，避免下一状态误匹配上一次的抽取槽位
                self.extraction = {}
                consumed = False
                continue
            break
        return outputs

    def _render(self, template, extra):
        def replace(t):
            out = t
            for k, v in {"context": self.context, "extraction": self.extraction, "result": extra.get("result")}.items():
                if isinstance(v, dict):
                    for kk, vv in v.items():
                        out = out.replace(f"${{{k}.{kk}}}", str(vv) if vv is not None else "")
                else:
                    out = out.replace(f"${{{k}}}", str(v) if v is not None else "")
            return out
        return replace(template)

    def _match(self, cond):
        if not cond:
            return False
        if cond.get("intent_is") is not None:
            return self.extraction.get("intent") == cond.get("intent_is")
        if cond.get("slot_defined"):
            key = cond.get("slot_defined")
            if key == "phone":
                return bool(self.context.get("phone"))
            if key == "month":
                return self.context.get("month") is not None
            if key == "amount":
                return self.context.get("amount") is not None
            if key == "phone_and_month":
                return bool(self.context.get("phone")) and self.context.get("month") is not None
            if key == "phone_and_amount":
                return bool(self.context.get("phone")) and self.context.get("amount") is not None
        if cond.get("slot_extracted"):
            k = cond.get("slot_extracted")
            return self.extraction.get(k) is not None
        if cond.get("slots_extracted_all"):
            keys = cond.get("slots_extracted_all")
            return all(self.extraction.get(k) is not None for k in keys)
        if cond.get("confirm_is") is not None:
            return self.extraction.get("confirm") == cond.get("confirm_is")
        if cond.get("slots_defined_all"):
            keys = cond.get("slots_defined_all")
            return all((self.context.get(k) is not None and self.context.get(k) != "") for k in keys)
        if cond.get("otherwise"):
            return True
        return False

    def _log(self, kind, payload):
        try:
            rec = {
                "ts": datetime.utcnow().isoformat() + "Z",
                "state": self.state,
                "kind": kind,
                "payload": payload,
                "context": {
                    "phone": self.context.get("phone"),
                    "month": self.context.get("month"),
                    "amount": self.context.get("amount"),
                    "last_intent": self.context.get("last_intent")
                }
            }
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except Exception:
            pass

    def _detect_phone(self, text):
        s = "".join(ch for ch in str(text) if ch.isdigit())
        if len(s) == 11 and s.startswith("1"):
            return s
        return None

    def _detect_month(self, text):
        t = str(text).strip()
        nums = "".join(ch for ch in t if ch.isdigit())
        if nums:
            try:
                n = int(nums)
                if 1 <= n <= 12:
                    return n
            except Exception:
                pass
        m = t.lower()
        now = datetime.utcnow()
        if "本月" in m or "这个月" in m:
            return now.month
        if "上个月" in m or "上月" in m:
            return 12 if now.month == 1 else now.month - 1
        if "下个月" in m or "下月" in m:
            return 1 if now.month == 12 else now.month + 1
        cn = {
            "一月": 1, "二月": 2, "三月": 3, "四月": 4, "五月": 5, "六月": 6,
            "七月": 7, "八月": 8, "九月": 9, "十月": 10, "十一月": 11, "十二月": 12
        }
        for k, v in cn.items():
            if k in t:
                return v
        return None
