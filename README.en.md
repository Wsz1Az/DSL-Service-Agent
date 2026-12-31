# DSL-Service-Agent

[简体中文](README.md)　·　`python`  ·  `llm`  ·  `gradio`  ·  `dsl`  ·  `state-machine`

A JSON interpreter runs telecom support conversations. A language model extracts intent and fields, while explicit transitions control billing queries and simulated top-ups.

<img src="media/demo.gif" alt="Benchmark output replay · module test" width="820">

*Benchmark output replay · module test* · [Still frame](media/run.png)

## Quick start

The first command runs offline. Set `DASHSCOPE_API_KEY` for chat. Install Gradio and run `python -m scripts.gui_chat` for the web UI. Use synthetic data only. Calls may incur charges.

```shell
python benchmark.py

python -m scripts.seed_data
python main.py
```

Source entry　[`dsl_engine/interpreter.py`](dsl_engine/interpreter.py)　·　[中文使用说明](GUIDE.zh-CN.md)

## Architecture

```mermaid
flowchart LR
UI[CLI / Gradio] --> I[Interpreter]
S[telecom.json] --> I
I <--> L[DashScope]
I --> R[Billing runtime] --> D[JSON files]
```

## Workflow

```mermaid
flowchart TD
A[Request] --> B{Intent}
B -->|Bill| C[Phone and month] --> D[Read bill]
B -->|Top up| E[Phone and amount] --> F{Confirmed?}
F -->|Yes| G[Update balance and order]
F -->|No| H[Cancel]
```

## Experiment and scope

Apply one top-up in a temporary directory, verify the balance and time 500 JSON reads per batch. No model calls.

**68.50 + 30.00 → 98.50 · 149.820 µs/read**

[benchmark.py](benchmark.py) ran on Windows with Python 3.13. Timing is the median of seven batch means. The animation reveals the captured results in order.


## Project background

I built this customer service agent independently for an undergraduate course at Beijing University of Posts and Telecommunications (BUPT). I used a domain-specific language to describe business rules and a state machine to manage multi-turn conversations.

I kept early versions locally. The commit history begins in December 2026, when I organised the code and documentation and published them on GitHub.
