# pstack 与 agent-engineering 整合交接

本次更新在通用单 agent 工作流中加入 pstack 的任务路由、基于证据的技术决策和流程评估。上游参考固定为 `74dd2291e8e37b12fd6dc49b2acbd655c6bdaf12`。[pstack 源码](https://github.com/poteto/plugins/tree/74dd2291e8e37b12fd6dc49b2acbd655c6bdaf12/pstack)

- skill 按开发、缺陷修复、优化、接续和流程评估路由。原验收命令、文件范围和工作树身份继续来自任务清单。[技能入口](skills/agent-engineering/SKILL.md) · [任务手册](skills/agent-engineering/references/playbooks.md)
- runner 1.2 新增可选 `decision` 命令。将一个关键决定关联到已经记录的检查或工具输出，保存到运行事件和交接。验收完成时核对引用的日志。在旧版运行目录中，可直接读取历史证据。用 1.2 运行新任务时使用新的运行目录。
- 本次变更范围为 `agent-engineering/` 下 skill、runner、工作流配置、教程、工具测试和本交接。
- 完整回归 26 项通过，skill 结构校验通过。新增回归验证失败证据在重验成功后仍可查看，并验证篡改日志会阻止 `finish`。

在仓库根目录运行以下命令核对当前工作树。整合提交可用 `git log -1 -- agent-engineering/HANDOFF-PSTACK.md` 定位。

```powershell
git rev-parse --show-toplevel
git rev-parse --path-format=absolute --git-common-dir
git branch --show-current
git rev-parse HEAD
git status --short --branch
python -B -m unittest discover -s agent-engineering/tests -p 'test_*.py'
```
