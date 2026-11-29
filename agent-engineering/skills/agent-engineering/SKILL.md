---
name: agent-engineering
description: Run and resume a single-agent Git task with a pinned worktree, approved file scope, executable acceptance checks and a local evidence handoff. Use for reproducible engineering changes that require auditable verification.
---

# 单 agent 工作树任务

当用户指定可复现的工程验收时，先准备任务清单，再调用本 skill 同目录下的 `scripts/run.py`。执行器需要 Python 3.11+ 和 Git。每次调用都使用同一份清单和同一个运行目录的绝对路径。

1. 从用户请求确定目标、文件归属、可观察的行为和允许的工具。进入任务工作树，执行 `git worktree list --porcelain`、`git rev-parse --show-toplevel`、`git rev-parse --path-format=absolute --git-common-dir`、`git branch --show-current`、`git rev-parse HEAD` 和 `git status --short --branch --untracked-files=all`。遇到目录或分支冲突，先澄清归属。
2. 按 [任务清单 schema](references/task.schema.json) 在工作树外生成 UTF-8 JSON。将每项验收映射到有判别力的项目检查。每条 checks 项填写 id、criterion、argv。使用可信的本地程序、文件和参数。命令以工作树为 cwd，首参数可写 `{python}`。选择有界、可重复且在前台结束的检查。将测试缓存和输出写到临时目录或已有的忽略目录。逐项检查命令及其调用的脚本与任务授权相符，避免把凭据放入 argv 或日志。
3. 为任务建立唯一的外部运行目录，执行 `start`。成功后使用一个编辑者修改清单内的文件。检查之前已有的差异，保留其他工作。如果预期测试文件也是本次交付，另用独立反例或既有验收检验它能抓住错误。将规范实现与验收变更一起审阅。
4. 用同一组参数执行 `verify`。执行器按声明顺序自动调用检查。失败时读本次输出，针对具体原因修正，在 max_attempts 内重验。预算用尽时记录失败与剩余工作。超时或中断后检查遗留进程与副作用。
5. 用 `git diff`、`git diff --cached` 和状态输出审阅改动，执行 `finish` 生成 HANDOFF.md。对外汇报验收项、证据路径、未提交文件与实际工作树。把所有 Git 写入视作独立操作，按当前授权执行。一次 run 固定一个 HEAD，提交后以新任务重新建立验证基线。
6. 接续时先运行 `status`；核验任务路径、分支、SHA 和工作区后继续。对重复失败取出一组失败输入与一组正确输入，为两者建立回归检查；用同样的样本比较修订前后，保留能拦住错误且允许正确输入的版本。改进在下一任务启用。

PowerShell 调用格式，以填写好的三个绝对路径替换变量。启动与实现是两个步骤，start 后先完成任务范围内的编辑。

```powershell
python -B $runner start  --task $task --run-dir $run
# 在已核验的工作树实现需求
python -B $runner verify --task $task --run-dir $run
# 上一条成功且差异已审阅后交接
python -B $runner finish --task $task --run-dir $run
```

每条命令返回非零时停在该步。运行记录包含本地路径、命令和可能敏感的测试输出，仅在本机保留。执行器适用于受信任的本地项目和验收命令。宿主工具权限、远程 CI 和后台子进程的限制由宿主另行实施。
