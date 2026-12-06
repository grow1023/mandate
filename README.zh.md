# mandate

把一项任务交给另一个智能体程序，得到可以信任的状态：对方声明状态，你检查结果，委托书写明的操作由人批准。

[English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | **简体中文**

![mandate: 说明示意图，并非实际应用截图](assets/zh/hero.png)

0.1.0 · MIT

## 为什么使用

| | |
| --- | --- |
| 状态由对方声明 | 每条指令都带有随机代码。回复中必须恰好有一个报告块，包含该代码和四个状态词之一。没有报告块、有两个，或写成“not completed”时，状态为 unknown。不根据沉默来猜测。 |
| 无法撤销的操作由人批准 | 委托书中写明需要批准的操作（如付款）。这时 answer 命令会拒绝智能体，approve 命令需要终端和确认码。它用来阻止转达批准，不是安全边界。 |
| 宣称不等于结果 | 收到“已完成”的报告后，状态是 claimed。只有你自己的 shell 检查通过的 mandate verify 才会把状态变为 verified。没有检查的委托书无法变为 verified。 |

## 快速开始

需要 macOS 或 Linux、Python 3.9 及以上版本（已在 3.9.6 和 3.13.7 上运行），以及一个从标准输入读取指令并输出回复的智能体程序。示例使用 Claude Code CLI（已在 2.1.337 版本上确认）。智能体程序的费用另计。命令在 shell 中输入。测试在 macOS 上运行，并在 CI 的 Ubuntu 上运行。

```text
git clone https://github.com/grow1023/mandate.git && cd mandate
python3 -m unittest discover -s tests
bin/mandate agent add reader --card "Text only. No tools." -- claude -p --safe-mode --model haiku --tools "" --no-session-persistence
echo '{"goal": "Write one haiku about an append-only ledger.", "report": "The haiku in three lines.", "evidence": ["lines: number of lines"]}' | bin/mandate new --file - --id first-task
bin/mandate run first-task --to reader
```

测试以 OK 结束。最后一条命令输出一行 JSON，其中包含 "state": "claimed" 和对方给出的依据。这份委托书没有检查，所以状态停留在 claimed。

## 工作原理

由命令行程序和 Claude Code 技能组成。技能说明如何填写委托书，程序负责不能依赖提示词的部分。

![工作原理: 说明示意图，并非实际应用截图](assets/zh/architecture.png)

### 填写并发送

mandate new 检查委托书。mandate run 先把发送意图写入账本，再启动智能体命令，并从回复中读取一个报告块。同一回合不能发送两次。

### 回答或批准

对方提问时，任务进入等待。无需批准的委托书可以由智能体回答，但该回答不批准任何操作。需要批准时，只有终端中的 mandate approve 才会记录决定。

### 检查这一宣称

收到“已完成”的报告后，任务变为 claimed。mandate verify 运行你的 shell 检查：全部通过为 verified，有一项失败为 refuted。检查绝不来自对方的回复。

## 使用场景

### 把只读评审交给另一个智能体

向只有只读工具的对方发送一份委托书，其中写明报告格式和“已读文件”依据项。本仓库在首次发布前也用这种方式评审了两次。

### 让智能体生成文件，再用自己的检查确认

委托书中写明文件名和类似 test -s report.md 的检查。对方宣称完成，由 mandate verify 判定。

### 可能花钱的任务

在 needs_approval 中写上 "payment"。对方在付款前必须停下来询问。发送任务的智能体不能替你回答。由你在终端中用 mandate approve 做出决定。

![状态由对方声明: 说明示意图，并非实际应用截图](assets/zh/gallery-1.png)

![无法撤销的操作由人批准: 说明示意图，并非实际应用截图](assets/zh/gallery-2.png)

![宣称不等于结果: 说明示意图，并非实际应用截图](assets/zh/gallery-3.png)

## 限制与隐私

- mandate 无法阻止不询问就行动的对方。请减少这类对方的权限：只读工具、沙箱、无法付款的账户。

- 人工批准机制可以阻止从没有终端的 shell 转达批准。自己创建伪终端的程序可以通过。它不是安全边界。

- 仅支持 macOS 和 Linux：程序使用文件锁、进程组、控制终端和 ps。测试在 macOS 和 CI 的 Ubuntu 上通过。只在 macOS 上以真实的智能体程序作为对方运行过。不支持 Windows。

- 账本把每份委托书、每条完整回复和每个回答以明文保存在 ~/.mandate（或 MANDATE_HOME）中，权限为 0700 和 0600。mandate 本身不通过网络发送任何内容。你注册的智能体程序会把指令发送到它自己的服务。

- 没有 needs_approval 列表的委托书没有人工批准这一步。任务文字中出现风险词时，风险检查会要求写明限制。它通过匹配韩语和英语关键词来工作，会漏掉换一种说法的表达。漏掉时仍然生效的规则写在指令里：无法撤销的操作，除非 needs_approval 中写明，否则禁止。这条规则只有在对方遵守指令时才有效。

- 没有面板，没有后台服务，也没有托管助手的适配器。智能体可以是任何从标准输入读取指令并输出回复的命令。每次 run 会启动该命令一次，费用由你承担。

## 验证状态

- **已验证运行**: 在 macOS 上，56 个测试在 Python 3.9.6 和 Python 3.13.7 下通过。在 CI 中，它们在 Ubuntu 的 Python 3.9 和 3.13 以及 macOS 的 Python 3.13 下通过。
- **已验证运行**: 在代码副本中逐一关闭 41 个防护，每次都有指定的测试失败。运行 python3 tests/check_guards.py 可以重复这一检查。
- **已验证运行**: 以 Claude Code CLI 作为对方运行了三个流程：提问与回答、文件与检查，以及智能体的回答和批准都被拒绝的需批准任务。上面的快速开始也在全新克隆的副本中运行过。
- **文档说明**: 发布前进行了一次独立评审和两次通过 mandate 自身进行的评审。已修复的项目都有测试，未解决的项目列为已知限制。
- **文档说明**: 尚未验证：在 Linux 上以真实的智能体程序作为对方运行、由人在真实终端窗口中输入 mandate approve 的情况、Claude Code CLI 以外的对方、在交互式 Claude Code 会话中从头到尾使用技能的情况，以及日语和中文文本的母语者审读。

## 下一步

状态机、报告块以及人工批准机制的局限见 docs/DESIGN.md。在 Claude Code 中，用 claude --plugin-dir 加上本仓库的路径来加载技能。报告缺陷时，请原样写出执行的命令和它输出的那一行 JSON。mandate 起源于对 fivetaku 的 oheasy（MIT）的研究。本仓库不包含 oheasy 的代码。

<details>
<summary>依据列表</summary>

[JSON](docs/showcase/sources.json)

- `ev-problem`: `docs/DESIGN.md`, L3–L15 (文档说明)
- `ev-sources`: `docs/DESIGN.md`, L17–L25 (文档说明)
- `ev-states`: `docs/DESIGN.md`, L27–L61 (文档说明)
- `ev-report-block`: `docs/DESIGN.md`, L63–L72 (文档说明)
- `ev-gate-design`: `docs/DESIGN.md`, L74–L84 (文档说明)
- `ev-claims`: `docs/DESIGN.md`, L86–L90 (文档说明)
- `ev-stop`: `docs/DESIGN.md`, L92–L98 (文档说明)
- `ev-review`: `docs/DESIGN.md`, L144–L146 (文档说明)
- `ev-limits`: `docs/DESIGN.md`, L148–L159 (文档说明)
- `ev-lint`: `mandate/contract.py`, L76–L107 (已验证运行)
- `ev-render`: `mandate/contract.py`, L124–L175 (已验证运行)
- `ev-parse`: `mandate/contract.py`, L182–L218 (已验证运行)
- `ev-gate-code`: `mandate/gate.py`, L14–L45 (已验证运行)
- `ev-answer-refusal`: `mandate/cli.py`, L59–L71 (已验证运行)
- `ev-run`: `mandate/runner.py`, L118–L193 (已验证运行)
- `ev-verify`: `mandate/runner.py`, L213–L237 (已验证运行)
- `ev-ledger`: `mandate/ledger.py`, L61–L106 (已验证运行)
- `ev-tests`: `tests/test_mandate.py`, L1–L5 (已验证运行)
- `ev-guards`: `tests/check_guards.py`, L2–L7 (已验证运行)
- `ev-verification`: `docs/VERIFICATION.md`, L10–L36 (已验证运行)
- `ev-not-verified`: `docs/VERIFICATION.md`, L42–L48 (文档说明)
- `ev-skill`: `skills/mandate/SKILL.md`, L6–L17 (文档说明)
- `ev-version`: `mandate/__init__.py`, L2–L2 (已检查代码)
- `ev-license`: `LICENSE`, L1–L3 (已检查代码)
- `ev-ci`: `docs/VERIFICATION.md`, L18–L22 (已验证运行)

- `declared-state` → `ev-parse`, `ev-report-block`, `ev-tests`
- `human-gate` → `ev-gate-code`, `ev-answer-refusal`, `ev-gate-design`
- `claim-not-result` → `ev-verify`, `ev-claims`, `ev-tests`
- `send` → `ev-lint`, `ev-run`, `ev-ledger`
- `answer` → `ev-answer-refusal`, `ev-gate-code`, `ev-render`
- `verify` → `ev-verify`, `ev-claims`, `ev-states`
- `review` → `ev-verification`, `ev-review`
- `file` → `ev-verification`, `ev-verify`
- `money` → `ev-verification`, `ev-gate-design`
- `cooperative` → `ev-gate-design`, `ev-limits`
- `gate-scope` → `ev-gate-design`
- `platform` → `ev-ci`, `ev-not-verified`
- `privacy` → `ev-ledger`
- `lint` → `ev-lint`, `ev-gate-design`
- `scope` → `ev-limits`
- `tests` → `ev-tests`, `ev-verification`, `ev-ci`
- `guards` → `ev-guards`, `ev-verification`
- `real-runs` → `ev-verification`
- `reviews` → `ev-review`, `ev-limits`
- `not-verified` → `ev-not-verified`
- `quickstart` → `ev-verification`, `ev-tests`

</details>
