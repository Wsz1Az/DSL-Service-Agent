# DSL-Service-Agent

[English](README.en.md)　·　`python`  ·  `llm`  ·  `gradio`  ·  `dsl`  ·  `state-machine`

用 JSON 定义电信客服对话。模型提取意图和参数，解释器决定何时查账、追问或执行模拟充值。

<img src="media/demo.gif" alt="实测输出回放 · 模块测试" width="820">

*实测输出回放 · 模块测试* · [静态截图](media/run.png)

## 快速开始

第一条命令可离线运行。完整会话需设置环境变量 `DASHSCOPE_API_KEY`。安装 Gradio 后可运行 `python -m scripts.gui_chat`。仅使用合成数据，调用可能产生费用。

```shell
python benchmark.py

python -m scripts.seed_data
python main.py
```

代码入口　[`dsl_engine/interpreter.py`](dsl_engine/interpreter.py)　·　[中文使用说明](GUIDE.zh-CN.md)

## 架构

```mermaid
flowchart LR
UI[CLI / Gradio] --> I[Interpreter]
S[telecom.json] --> I
I <--> L[DashScope]
I --> R[Billing runtime] --> D[JSON files]
```

## 业务流程

```mermaid
flowchart TD
A[Request] --> B{Intent}
B -->|Bill| C[Phone and month] --> D[Read bill]
B -->|Top up| E[Phone and amount] --> F{Confirmed?}
F -->|Yes| G[Update balance and order]
F -->|No| H[Cancel]
```

## 实验与边界

临时目录中充值一次，验证余额后每批读取 500 次。只计本地 JSON 查询，未调用模型。

**68.50 + 30.00 → 98.50 · 149.820 µs/read**

在 Windows、Python 3.13 下运行 [benchmark.py](benchmark.py)，取 7 批平均单次耗时的中位数。GIF 依次展示同一次实验的输出。


## 项目背景

我在北京邮电大学本科期间独立完成了这个客服系统课程项目，用自定义语言描述业务规则，用状态机管理多轮对话。

早期版本保存在本地。我于 2026 年 12 月整理并发布了代码和文档，仓库的提交记录从那时开始。
