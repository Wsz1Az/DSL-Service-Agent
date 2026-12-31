# scripts/gradio_chat.py
import os, sys, json, threading
sys.path.insert(0, os.path.abspath('.'))
import gradio as gr
from dsl_engine.interpreter import Interpreter
from dsl_engine.storage import list_orders

def load_spec():
    with open("scripts/telecom.json", "r", encoding="utf-8") as f:
        return json.load(f)

def make_interpreter():
    spec = load_spec()
    return Interpreter(spec)

def flush(interpreter):
    outs = []
    while True:
        o = interpreter.step()
        outs.extend(o)
        if interpreter.needs_input():
            break
    return outs

def init_chat():
    interpreter = make_interpreter()
    outs = flush(interpreter)
    msg = "\n".join(outs) if outs else ""
    messages = ([{"role": "assistant", "content": msg}] if msg else [])
    return messages, interpreter

def handle_send(msg, messages, interpreter):
    if not msg:
        return messages, gr.update(value=""), interpreter
    messages.append({"role": "user", "content": msg})
    if msg.lower() in ("exit", "再见", "拜拜"):
        messages.append({"role": "assistant", "content": "[客服]：祝您生活愉快"})
        return messages, gr.update(value="", interactive=False), interpreter
    interpreter.feed(msg)
    outs = flush(interpreter)
    bot = "\n".join(outs) if outs else ""
    if bot:
        messages.append({"role": "assistant", "content": bot})
    return messages, gr.update(value=""), interpreter

def handle_orders(messages, interpreter):
    phone = interpreter.context.get("phone")
    if not phone:
        messages.append({"role": "assistant", "content": "[客服]：请先提供手机号"})
        return messages, interpreter
    orders = list_orders(phone)
    if not orders:
        messages.append({"role": "assistant", "content": "[客服]：暂无订单记录"})
        return messages, interpreter
    rows = sorted(orders, key=lambda o: o.get("ts",""), reverse=True)[:5]
    lines = []
    for o in rows:
        lines.append(f"{o.get('id','')} {o.get('type','')} {o.get('amount','')}元 {o.get('ts','')}")
    messages.append({"role": "assistant", "content": "[客服]：最近订单：\n" + "\n".join(lines)})
    return messages, interpreter

def handle_clear(messages, interpreter):
    interpreter.context = {"phone": None, "last_intent": None, "month": None, "amount": None}
    interpreter.state = interpreter.spec.get("start_state", "START")
    outs = flush(interpreter)
    msg = "\n".join(outs) if outs else ""
    messages.append({"role": "assistant", "content": "[客服]：已清空上下文" + ("\n" + msg if msg else "")})
    return messages, interpreter

def handle_stop(messages, interpreter, txt=None, send_btn=None, orders_btn=None, clear_btn=None):
    messages.append({"role": "assistant", "content": "[客服]：服务已关闭，感谢使用"})
    txt_upd = gr.update(interactive=False, placeholder="服务已关闭") if txt is not None else None
    send_upd = gr.update(interactive=False) if send_btn is not None else None
    orders_upd = gr.update(interactive=False) if orders_btn is not None else None
    clear_upd = gr.update(interactive=False) if clear_btn is not None else None
    return messages, interpreter, txt_upd, send_upd, orders_upd, clear_upd

def build_app():
    with gr.Blocks(title="话费客服对话") as demo:
        gr.Markdown("""
        <div style='padding:10px 16px; font-size:20px; font-weight:600; border-bottom:1px solid #eee;'>话费客服 · DSL 对话系统</div>
        <style>
        .toolbar-row {padding: 6px 8px; gap: 10px}
        .chat-wrap .gradio-chatbot {border: 1px solid #e5e7eb; box-shadow: 0 1px 2px rgba(0,0,0,0.06)}
        #send_btn { margin-top: 6px }
        .footer {color:#666; font-size:12px; padding:8px 12px}
        </style>
        """)
        chatbot = gr.Chatbot(
            height=560,
            elem_classes=["chat-wrap"],
            avatar_images=(
                os.path.join(os.getcwd(), "data", "Image_resources", "User_Avatar.png"),
                os.path.join(os.getcwd(), "data", "Image_resources", "Customer_Service_Avatar.png")
            )
        )

        with gr.Row(elem_classes=["toolbar-row"]):
            txt = gr.Textbox(placeholder="请输入…", scale=9, lines=1, show_label=False, elem_id="chat_input")
            send_btn = gr.Button("发送", scale=1, elem_id="send_btn")

        with gr.Row(elem_classes=["toolbar-row"]):
            orders_btn = gr.Button("最近订单", scale=1)
            clear_btn = gr.Button("清空上下文", scale=1)
            stop_btn = gr.Button("关闭服务", scale=1)

        gr.Markdown("<div class='footer'>提示：输入“再见/拜拜/exit”可结束本次对话。</div>")

        interp_state = gr.State()
        demo.load(lambda: init_chat(), None, [chatbot, interp_state])

        send_btn.click(handle_send, [txt, chatbot, interp_state], [chatbot, txt, interp_state])
        txt.submit(handle_send, [txt, chatbot, interp_state], [chatbot, txt, interp_state])

        orders_btn.click(handle_orders, [chatbot, interp_state], [chatbot, interp_state])
        clear_btn.click(handle_clear, [chatbot, interp_state], [chatbot, interp_state])
        stop_btn.click(
            handle_stop,
            [chatbot, interp_state, txt, send_btn, orders_btn, clear_btn],
            [chatbot, interp_state, txt, send_btn, orders_btn, clear_btn]
        )
        demo.queue(False)
    return demo

if __name__ == "__main__":
    app = build_app()
    app.launch(server_name="127.0.0.1", server_port=7863)
