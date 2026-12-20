# 预测skill

**给 Codex 的跨领域研究技能。** 面对十篇互相引用的报道、两个互相矛盾的版本，先找出真正能改变判断的证据。下一次有新消息，接着上次的判断往下做。等结果公布，再看当初到底猜对了什么。

[下载当前版本](https://github.com/zep1n/predict-skill/archive/refs/heads/main.zip) · [从复联推演到通用方法](docs/retrospective.md) · [完整样例](examples/museum/README.md) · [Token 实测](docs/benchmark.md) · [MITNC-1.0](LICENSE)

```text
/预测 这款产品本月会向普通用户开放吗？把官方公告和两份爆料分开看。
/预测 更新。今天能下载了，只说哪些判断需要改变。
/预测 复盘。对照最初那份预测，逐项说清哪些对了，哪些错了，哪些还没法核实。
```

## 试读一个结果

> **我改判为更可能按期开馆，但建议先预约。** 两篇开馆报道都来自同一份馆方简报。真正改变判断的是场地已通过复检，而且普通观众已经能订明天的票。预约页仍写着不接待现场散客。要确认正式开放，还要看明天有没有普通观众实际入场。

这是[虚构的青禾馆案例](examples/museum/README.md)。它把“通过复检”“可以买票”“实际入馆”“免预约入馆”分开验收。换成软件发布、体育阵容、项目交付或剧情推演，也能沿用同一套方法。

## 安装到 Codex

需要 Python 3.9 或更高版本。下载压缩包后解压，在含有 `install.py` 的目录运行下方最后两行。也可直接用 Git 安装。

```sh
git clone https://github.com/zep1n/predict-skill.git
cd predict-skill
python3 install.py --alias
python3 install.py --alias --check
```

新开一个 Codex 会话，输入 `/预测`，也可以在后面加空格和问题。上下文明确时它会接着已有问题做。没有主题时会问你要研究什么、看到什么时候。

- 技能安装在 `~/.agents/skills/predict`。只想使用 `$predict` 时执行 `python3 install.py` 即可。
- `--alias` 在 `$CODEX_HOME/AGENTS.md`（默认 `~/.codex/AGENTS.md`）加入一小段可撤销规则。`/预测` 是消息前缀，后接空白、冒号或结尾。它不会注册新的斜杠菜单项。若客户端在发送前拦截斜杠，直接输入 `$predict 你的问题`。
- 若全局已有非空的 `AGENTS.override.md`，安装器会跳过带前缀的安装。改用不带 `--alias` 的命令，再把下面这句加入当前生效的全局指令即可。详见 [Codex 技能发现与调用](https://learn.chatgpt.com/docs/build-skills) 和 [AGENTS.md 优先级](https://learn.chatgpt.com/docs/agent-configuration/agents-md)。

> 用户消息以独立的 /预测 开头（后接空白、冒号或结尾）时，读取并使用 $predict（~/.agents/skills/predict/SKILL.md），将余文作为请求。仅引用或讨论命令时除外。

## 怎么提问

| 你需要什么 | 可以直接复制的问法 |
| --- | --- |
| 找出版本差异 | `/预测 对比这两份研究报告。只列影响结论的分歧，追到首发，分别判断谁更可信。` |
| 推演一次事件 | `/预测 根据公开进度判断新展馆能否在 9 月底前开放。先说最可能结果，再说怎样会看错。` |
| 核查机制 | `/预测 为什么这个项目延期？比较审批、人员和需求变化三种解释，给出能区分它们的证据。` |
| 组织独立审查 | `/预测 请让没参与推演的审核者核查最有争议的两项，一人追来源，一人查必要条件。` |
| 接续与验收 | `/预测 把上次封存的版本和这次结果逐项核对，方向和细节分开算，别把待核当成错误。` |

写上“只分析，不保存”即可只在对话中处理。要跨会话跟进，可以明确要求“把判断封存到这个项目里”，下次给出记录位置。更新和复盘均由你发起，技能不会在后台监控或对外发布。

## 它怎样省下重复工作

1. **先定问题。** 明确截止时间和验收标准。事件已经发生就核实结果，模拟事前判断时隔离后来的消息。
2. **只查有分歧的地方。** 对齐对象和时间，追溯首发，比较关键条件及最强反例。重复转载按同一源头处理，保留相反解读。
3. **用短记录接续。** 小任务直接在对话里完成。多轮研究可按编号调出证据，更新时只传变化。审核时隐藏原判断，保留原件定位。
4. **把观点留在当时。** 先封存，再验收。可核对命中、落空和待核项，有事前概率的二元问题可以计算 Brier 分数。

在随附的虚构例子里，单项摘要从 479 降至 284 个 token，两版对比从 1,083 降至 291 个。数字只衡量传回模型的文本，完整研究的消耗会随任务变化。具体口径见[复测说明](docs/benchmark.md)。

## 工具与边界

```sh
python3 skills/predict/scripts/ledger.py brief examples/museum/before.json --claim C1
python3 skills/predict/scripts/ledger.py diff examples/museum/before.json examples/museum/update.json
python3 -m unittest discover -s tests
```

[记录工具](skills/predict/references/ledger.md)离线运行，无需 API 密钥。来源关系由研究者核对，脚本按记录分组，无法自动判定事实真伪。快照校验可发现意外改动，无法证明封存时间。实时信息依赖宿主允许的搜索能力，[独立审核](skills/predict/references/audit.md)依赖授权和可用的代理工具。

更新 Git 安装时先运行 `git pull --ff-only`，再运行原安装命令。卸载使用 `python3 install.py --uninstall`。脚本只管理自己安装的文件及前缀规则，遇到同名安装或手动修改会停止。自行加入的指令请自行移除。工作区里的研究记录不随卸载删除。

## 许可

本版本采用 [MIT + NO CLAUDE（MITNC-1.0）](LICENSE)。第 2 条列明了 Anthropic 等被排除的主体。历史版本的许可见各自随附的文件。

Copyright © 2026 zep1n
