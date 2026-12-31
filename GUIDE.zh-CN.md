# DSL-Service-Agent

通过 JSON 定义电信客服流程，由解释器管理多轮对话，使用 DashScope 识别意图并提取参数。

在 Python 3.11+ 环境设置环境变量 `DASHSCOPE_API_KEY`，从仓库根目录运行：

```sh
python -m scripts.seed_data
python main.py
```

使用图形界面时先安装 Gradio，再执行 `python -m scripts.gui_chat`。业务规则见 `scripts/telecom.json`。示例号码为合成数据，请勿输入真实个人信息。模型请求可能产生费用。
