---
name: agent-engineering
description: Develop, fix, optimize, or resume a single-agent Git task with a pinned worktree, executable acceptance checks, and a local evidence trail. Use for reproducible engineering work and for evaluating improvements to its tools or skills.
---

# 单 agent 工作树任务

当用户指定可复现的工程验收时，先准备任务清单，再调用本 skill 同目录下的 `scripts/run.py`。执行器需要 Python 3.11+ 和 Git。每次调用都使用同一份清单和同一个运行目录的绝对路径。

开始前按目标选择开发、缺陷修复、优化、接续或流程评估的工作路径。缺陷先在原用户入口复现，优化先固定工作负载与基线，接续先读取原运行状态和相关证据。详细步骤、工具选择和上游来源见[工程任务手册](references/playbooks.md)。

跨项目的模型分工、能力与插件权限、变更文件 lint 限制和独立公式验算见[个人代理能力基线](references/personal-agent-baseline.md)。该基线不是安装清单或权限授予；需要时把验证作为现有清单的 `checks[]`，无需更换执行器。

1. 从用户请求确定目标、文件归属、可观察的行为和允许的工具。进入任务工作树，执行 `git worktree list --porcelain`、`git rev-parse --show-toplevel`、`git rev-parse --path-format=absolute --git-common-dir`、`git branch --show-current`、`git rev-parse HEAD` 和 `git status --short --branch --untracked-files=all`。遇到目录或分支冲突，先澄清归属。
2. 按 [任务清单 schema](references/task.schema.json) 在工作树外生成 UTF-8 JSON。将每项验收映射到有判别力的项目检查。每条 checks 项填写 id、criterion、argv。使用可信的本地程序、文件和参数。命令以工作树为 cwd，首参数可写 `{python}`。选择有界、可重复且在前台结束的检查。将测试缓存和输出写到临时目录或已有的忽略目录。逐项检查命令及其调用的脚本与任务授权相符，避免把凭据放入 argv 或日志。
3. 为任务建立唯一的外部运行目录，执行 `start`。成功后使用一个编辑者修改清单内的文件。检查之前已有的差异，保留其他工作。如果预期测试文件也是本次交付，另用独立反例或既有验收检验它能抓住错误。将规范实现与验收变更一起审阅。
4. 需要读取上下文时，按本轮要回答的问题从清单 `tools` 里选能力（每项的 `purpose_hint` 说明适用时机），用 `tool` 子命令调用。执行器核对阶段、输入与参数，把占位符替换为实际值后调用，并把目的、argv、工作目录、参数、退出码、耗时与证据哈希写入事件和 state。观察类工具的任何退出码都是有效观察：文本搜索无命中也是结论，不拦截流程。`{python}` 保留为 runner 解释器，无需登记；argv 内其他 `{name}` 序列都被当作占位符，嵌入脚本避免裸花括号对。编辑仍用宿主编码器在 allowed_paths 内完成，不经执行器。
5. 用同一组参数执行 `verify`。执行器按声明顺序自动调用检查。失败时引用本次输出写下原因假设，在允许范围内做一次修改，再跑原验收；工作树内容改变则重新验证当前版本。同一失败再次出现且没有新证据，或预算耗尽时，保存已排除的原因和下一项待查假设，并记录失败与剩余工作。工具未启动（缺失程序、超时）时记录缺失条件，从失败步骤恢复。超时或中断后检查遗留进程与副作用。
6. 用 `git diff`、`git diff --cached` 和状态输出审阅改动，执行 `finish` 生成 HANDOFF.md。对外汇报验收项、证据路径、未提交文件与实际工作树。把所有 Git 写入视作独立操作，按当前授权执行。一次 run 固定一个 HEAD，提交后以新任务重新建立验证基线。
7. 接续时先运行 `status`；核验任务路径、分支、SHA 和工作区后继续。对重复失败取出一组失败输入与一组正确输入，为两者建立回归检查；用同样的样本比较修订前后，保留能拦住错误且允许正确输入的版本。改进在下一任务启用。

PowerShell 调用格式，以填写好的三个绝对路径替换变量。启动与实现是两个步骤，start 后先完成任务范围内的编辑与工具调用。

```powershell
python -B $runner start  --task $task --run-dir $run
# 在已核验的工作树实现需求；读取上下文用登记的工具
python -B $runner tool --task $task --run-dir $run --tool context.search --purpose "定位配置声明的位置" --arg query="key ="
python -B $runner verify --task $task --run-dir $run
# 上一条成功且差异已审阅后交接
python -B $runner finish --task $task --run-dir $run
```

每条命令返回非零时停在该步。遇到会影响后续工作的重要决定，可用 `decision` 绑定已记录的工具或检查输出。生成的交接会列出该决定和证据。运行记录包含本地路径、命令和可能敏感的测试输出，仅在本机保留。执行器适用于受信任的本地项目和验收命令。宿主工具权限、远程 CI 和后台子进程的限制由宿主另行实施。
