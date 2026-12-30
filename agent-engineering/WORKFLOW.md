# 本地执行与持续改进

适用于能用一组本地命令判定结果的 Git 任务。一个 agent 负责一个工作树。使用项目中已有的测试、CLI 或 UI 驱动来观察实际结果。行为证据的强弱由验收命令决定。例如 CLI 参数缺失的回归，应观察缺参调用是否返回预期错误；编译成功只证明程序可以构建。

## 开始和验收

1. 读取 [skill](skills/agent-engineering/SKILL.md)，从 Git 的实际输出填写 [清单格式](skills/agent-engineering/references/task.schema.json)。检查所选程序及脚本可以在本机执行，按参数数组写入 checks。清单存到工作树外。每个验收项至少有一个检查，返回 0 表示该项通过。对脚本式测试增加一个能抓住原始错误的反例。
2. 创建外部运行目录，或选择此前未使用的路径。调用 start，读成功状态后才开始编辑。已有未提交改动属于基线，进入工作树前确认其归属。运行过程保持分支和 HEAD 固定。
3. 修改允许的文件，运行 verify。检查按声明顺序执行，首项失败即停止。在同一清单、同一运行目录修正并重试。max_attempts 是验证轮次数，timeout_seconds 是单条检查的超时秒数。这个本地版本依靠检查次数与耗时控制工作量。模型 token 和金额由宿主计量，缺值记 null。
4. 复核改动和验证输出，成功后运行 finish。工作树内容、清单或证据发生变化时读失败原因再处理。复用同一已完成运行目录时保留原始证据。恢复时从 status 开始。每个新任务用独立运行目录。
5. 阶段提交按本次会话授权执行。先分辨暂存、未暂存、未跟踪文件，以明确路径暂存，审阅差异。阶段提交以后记录新 SHA 与状态，新阶段重新 start。交接还要说明忽略文件的恢复方法、其他任务文件归属以及下一项未完成工作。

## Cross-project stage gates and handoffs

These gates supplement the existing runner without changing its state machine or default budgets. See the [capability and engineering baseline](skills/agent-engineering/references/personal-agent-baseline.md) for details.

| Stage | Verifiable exit condition |
| --- | --- |
| Scope | Repository, branch, scope, non-goals, risks, acceptance criteria and necessary authorization are explicit |
| Implementation | Original error or requirement is pinned; changes stay within the approved scope; existing work is preserved |
| Verification | Relevant empirical checks and counterexamples pass; critical-invariant verification scope is clear; independent review challenges the evidence |
| Handoff | Commit or checkpoint, evidence, pending items and resume entry are recorded; recipient restates task boundaries |
| Adoption and release | Appropriate approval obtained; launchers, commands and README match the approved version; rollback verified |

Start routine maintenance with read-only diagnosis; distinguish external dependency failures, reproducible defects and unverified states. Do not duplicate normally progressing work; resume from a verified checkpoint after interruption. Candidates not approved for adoption or publication must not replace the default version.

## 跨项目阶段门与交接

以下阶段门补充现有 runner，不改变其状态机或默认预算。具体规则见[能力与工程基线](skills/agent-engineering/references/personal-agent-baseline.md)。

| 阶段 | 可核验的退出条件 |
| --- | --- |
| 定界 | 仓库、分支、范围、非目标、风险、验收及必要授权明确 |
| 实现 | 原始错误或需求已固定；差异仅含授权范围；既有工作保留 |
| 验证 | 相关实测与反例通过；关键不变量的验证范围明确；独立复核挑战证据 |
| 交接 | 提交或检查点、证据、未完成项和恢复入口明确；接收者复述任务边界 |
| 采用与发布 | 获得对应授权；启动脚本、命令和 README 与已批准版本一致，并验证回退 |

常规维护以只读诊断为起点；将外部依赖失败、真实缺陷及未验证状态分开记录。正常执行的任务不重复启动；中断时从已验证检查点继续。未获准采用或发布的候选不得替换默认版本。

## 教学练习：从失败证据读懂一次运行

假设用户要求 CLI 生成一个值为 `ready` 的文本。把“文件存在”作为验收条件时，旧值 `pending` 也可能通过。示例清单用真正的读取操作检查文本内容，退出码反映用户可见结果。可以先打开第一次的 [输出](runs/local-fixture/evidence/attempt-001-check-001.log)、修正后的 [输出](runs/local-fixture/evidence/attempt-002-check-001.log) 与 [事件流](runs/local-fixture/evidence/events.jsonl)。在事件流里按 attempt 和 id 对应同一项检查，比较实际 argv、cwd、returncode、耗时和内容摘要。第一次 verify 失败后，即使调用 finish 也得不到完成状态。第二轮通过以后，交接文件才包含这个结果的哈希。

若要复现实验，由本地 agent 运行下面的命令。脚本在新目录创建一个独立 Git 仓库并提交演示数据，保留两轮结果。完整隔离回归命令见文末。

```powershell
Set-Location -LiteralPath 'F:/Hackathon/agent-engineering'
$fixture = Join-Path "$PWD/runs" ("demo-" + [guid]::NewGuid())
python -B examples/replay.py $fixture
```

## 工具调用：从任务需要到可重放的调用记录

清单可以登记观察类工具（`tools[]`：稳定 ID、适用阶段、`purpose_hint`、argv 占位符、`inputs`、超时、成功条件）。agent 按本轮要回答的问题选能力并写明目的，用 `tool` 子命令调用；执行器核对阶段与输入，解析占位符（`{python}` 保留为 runner 解释器）后调用，把任务、轮次、目的、工具 ID、argv、工作目录、参数、退出码、耗时与证据哈希写入 events.jsonl 和 state.tools_used。观察类工具的任何退出码都是有效观察，不拦截流程；断言类仍是 checks[]，失败阻止完成。失败处理：工具未启动则记录缺失条件，从失败步骤恢复；断言失败则引用输出写下原因假设，在允许范围内做一次修改，重跑原验收；同一失败再现且无新证据或预算耗尽，保存已排除的原因与下一项待查假设。

## work loop 样例：开发、维护、优化

先在工程任务手册选择开发、缺陷修复、优化、接续或流程评估路径。对影响后续操作的决定，用 runner 的 `decision` 引用当前运行的工具或检查日志。失败日志可作为下一轮修正的依据，并会和决定一起出现在生成的交接里。[工程任务手册](skills/agent-engineering/references/playbooks.md)

[examples/workloop](examples/workloop) 用一个独立样例把三个场景串成循环：任务是在样例仓库生成 `inventory.json`（路径按名称排序，每项含相对路径与字节数），验收由独立读取程序完成；`notes.txt` 含中文字符，使字符数与字节数的差异可观察。

- 开发：用登记的工具定位输入，宿主编码器实现清单，跑原验收；换干净基线重放得到逐字节相同的清单。
- 维护：故意把字符数当字节数，第一次验收失败中断；新进程读 `status` 与失败日志（指认文件与期望字节数），只修正错项后重验通过，前后两轮证据保留。
- 优化：旧版（分散调用）与候选版（合并为一次脚本调用）在相同基线对比，另用 `--heldout` 留出样例检验候选不是只对已知输入有效；[compare_runs.py](examples/workloop/compare_runs.py) 记录验收结果、调用次数与耗时，只有测得的收益写进结论。

命令与完成标志见 [样例 README](examples/workloop/README.md)。首次实跑记录（本机 runs/workloop/）：普通样例工具调用 3→1 次（296→93ms），留出样例 4→1 次（414→131ms），两版验收均通过。

## 通过隔离回归后接入 quant

本节由本地 agent 执行。先在文末列出的隔离回归命令取得退出码 0，记录测试数量与耗时。若有失败，先定位失败的测试，再重新验证。即使 quant 目录暂时不可用，独立的音轨任务仍可继续。

1. 从实际 worktree 登记核对 agent-cli 根目录、共享 Git 目录、分支和 HEAD。检查现有暂存、未暂存、未跟踪文件，读取目标中适用的项目规则。示例清单固定到接入前只读核对的 SHA。HEAD 有变化时确认任务归属，复制清单到工作树外，填写实际 SHA 并使用新的运行目录。
2. 将经过验证的 skill 按下列对应关系安装到工作树。目标已有同名文件时先比较哈希；相同可复用，不同则保留现有版本，展示差异并记录待处理项。三个文件全部齐备且副本哈希与源文件一致才进行 smoke。

| 工作包内的源文件 | 相对于 quant 的 agent-cli 工作树的目标文件 |
| --- | --- |
| `skills/agent-engineering/SKILL.md` | `.agents/skills/agent-engineering/SKILL.md` |
| `skills/agent-engineering/scripts/run.py` | `.agents/skills/agent-engineering/scripts/run.py` |
| `skills/agent-engineering/references/task.schema.json` | `.agents/skills/agent-engineering/references/task.schema.json` |

3. 在 Windows PowerShell 中执行下面的 smoke。每次新验证实例使用新的 run 路径。用首次安装后生成的 HANDOFF.md 和两个检查输出作为接入证据，记录当前分支和所有未提交文件。宿主支持项目 skill 发现时可通过名称调用，直接执行 runner 同样可以复验。

```powershell
$runner = 'F:/quant agent/worktrees/agent-cli/.agents/skills/agent-engineering/scripts/run.py'
$task = 'F:/Hackathon/agent-engineering/examples/quant-smoke.json'
$run = Join-Path 'F:/Hackathon/agent-engineering/runs' ([guid]::NewGuid().ToString())
python -B $runner start --task $task --run-dir $run
if ($LASTEXITCODE -ne 0) { throw 'start failed' }
python -B $runner verify --task $task --run-dir $run
if ($LASTEXITCODE -ne 0) { throw 'verification failed' }
python -B $runner finish --task $task --run-dir $run
if ($LASTEXITCODE -ne 0) { throw 'handoff failed' }
```

## 如何检查一次交付

从运行目录的 HANDOFF.md 找到工作树及验收结果，实际命令见 events.jsonl。state.json 给出运行状态和尝试次数。status 返回最近保存的状态，finish 会重新检查当前内容与证据。runner 和任务清单均按文件内容固定，升级版本应创建新运行。每个运行目录有独立锁，请为同一可写工作树安排一个活动任务。

测试记录是本机生成的可复核材料。同一账户能写入记录和程序，审计独立性需要由外部只读存储或 CI 提供。允许路径限制的是执行器可以接受的最终 Git 可见更改。可信检查仍使用调用者的系统权限。将影响验收的输入纳入 Git 或 allowed_paths；忽略文件、外部服务和模型费用另行观测。

## 如何持续改进

从一次具体失败开始，例如 agent 在错误分支上把测试跑绿。保存旧版的任务清单、实际分支、退出码和期望行为。在隔离仓库重放错误分支，再重放正确分支。一个新的分支检查应拦住前者并允许后者。再用另一种合法工作树（如共享同一 Git 目录的第二个 worktree）运行一次，以发现过宽的限制。

在同一组固定任务上比较旧版和候选版。记录任务数、通过验收的唯一任务数、误拦、漏检、耗时、返工与可得费用。每个已验收任务的平均成本用全部尝试费用除以验收任务数；费用不完整或分母为零时记 null。吞吐量以观察窗口内通过验收的唯一任务数计算。小样本保留原始计数。

候选改动附失败证据、根因假设、规则或测试的最小变更、正反样本、留出任务结果和回退版本。按 [workflow.json](workflow.json) 的 `improve` 字段准备记录。只在新运行中启用通过复核的版本。项目工作树发现新类别失败时，先修复任务并保留记录，再判断是否值得添加通用规则。

## 在隔离仓库复验执行器

```powershell
Set-Location -LiteralPath 'F:/Hackathon/agent-engineering'
python -B -m unittest discover -s tests -p 'test_workflow.py' -v
```

本机接入 smoke 使用安装后的 runner 和 quant CLI 的帮助入口。该结果只覆盖工具接入。数据更新、模型训练、策略验收和交易路径需要各自的任务清单与行为检查。
