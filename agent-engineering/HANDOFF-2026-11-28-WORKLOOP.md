# 交接:可重放的工具调用框架与 work loop(第一增量完成)

2026-11-28。按 [HANDOFF-2026-11-28-REVIEW.md](HANDOFF-2026-11-28-REVIEW.md) 的设计完成第一个开发增量:tools calling 的逻辑链(目的 → 能力选择 → 执行器门禁 → 解析调用 → 证据联动 → 失败处理)已落地,work loop 用独立样例的三个场景实跑验证。视频结论到工程实践的映射关系保持不变,见 [音轨报告](audio-review/REPORT.md)。

## 必填登记

- 任务目标:实现"让每次工具选择可以重放"(REVIEW 第一个开发增量)并搭建 work loop
- 所属仓库:F:/Hackathon(本阶段新建的本地 Git 仓库,只跟踪 agent-engineering)
- 工作树绝对路径:`F:\Hackathon\agent-engineering`
- 预期分支:`main`
- 接续提交号:`1cc15bee21b5af177bbf2658a0b609ef6cda18e9`
- 允许编辑范围(本次已用):skills/agent-engineering/{scripts/run.py, references/task.schema.json, SKILL.md}、tests/、examples/workloop/、workflow.json、WORKFLOW.md、F:/Hackathon/.gitignore

## 已完成

1. **仓库卫生**(初始提交 `cf7b728`):unborn main 上原有 33,646 个误暂存文件(模型/媒体/工具/证据/第三方 toolkit)。新增根级 `.gitignore` 白名单,只跟踪 agent-engineering 的 21 个源码与文档文件;`runs/`、`audio-review/{.venv,models,tools,work,input}` 按约定留在本机。注意:`audio-review/input/` 内媒体是唯一本机副本,git 无法恢复。
2. **工具调用框架**(提交 `e6b7c3b`,TDD 红线先行):
   - schema:可选 `tools[]`(观察类,stage=implement,argv 占位符,inputs,超时,成功条件);v1 清单完全兼容
   - run.py 1.1:`tool` 子命令——阶段门禁(started/blocked 可用,verified/complete 拒绝)、参数与占位符校验(`{python}` 保留)、`tool-<seq>-<id>.log` 证据、state.tools_used、tool_start/tool_result/tool_blocked 事件、proof() 连同工具证据哈希核对、status 报告调用数
   - SKILL.md:能力选择、命令格式、观察类语义、失败处理循环(假设 → 一次允许修改 → 原验收重跑;重复失败或预算耗尽 → 记录已排除原因与下一假设)
   - 测试 8 项(红线 5/7 初始失败);全套 25 项通过
3. **work loop 样例与三场景实跑**(提交 `b63729e`,证据在 runs/workloop/,本机保留):
   - 开发:3 次登记的工具调用(search + read_file×2)→ 宿主编码器写 inventory.json → verify/finish 一次通过;干净基线重放清单逐字节一致(SHA-256 `4588a577…afb1`)。runner 的 Content SHA-256 因包含工作树绝对路径与 git 目录而不同,属既定语义
   - 维护:字符数当字节数的错误实现 → verify 失败,日志精确指认 `notes.txt: expected 88 bytes (actual file size), got 32` → 新进程 `status` 恢复,只修错项 → attempts=2 完成,两轮证据保留
   - 优化:普通样例基线 3 次调用/296ms vs 候选 1 次/93ms;留出样例 4 次/414ms vs 1 次/131ms;四组验收全部通过,候选泛化到 beta.txt(64 字节)。compare_runs.py 输出为证
4. **文档同步**(提交 `d8cfe43` + `1cc15be`):workflow.json 1.1 的 tool_selection 改为事实描述;WORKFLOW.md 增补工具调用小节与样例演练;零输入工具(inputs 允许空对象)+ 测试

## 测试结果

`python -B -m unittest discover -s tests -p 'test_*.py'`:**25 项全部通过**(旧 17 + 新 8)。红线记录:tool 测试在 v1.0 执行器上 5/7 失败,实现后转绿。

## 已知限制与注意事项

- runner 升级到 1.1 后,旧运行目录(quant smoke、local fixture、音轨自测)的 `runner_sha256` 失配:`status`/续跑会报 "runner changed after start"。这些目录是已完成的历史证据,直接读文件即可;需要新验证时用新运行目录重新 start
- quant 工作树安装的仍是 runner 1.0(`F:/quant agent/worktrees/agent-cli/.agents/…`),按约定本阶段不同步;下阶段接入时按 WORKFLOW.md 流程比对哈希后安装 1.1
- 观察类工具 argv 内除 `{python}` 外的裸 `{name}` 花括号对都会被当作占位符,嵌入脚本避免 f-string(用字符串拼接)
- 工具信任模型与 checks 相同:调用者权限、范围声明 + 审计留痕,无沙箱

## 忽略文件与恢复方式

- `F:/Hackathon/.gitignore`:根级白名单(`/*` + `!/agent-engineering/`),根目录其他内容(工具包、zip、PDF)不入库;归属新增项目时在此显式解除忽略
- `agent-engineering/runs/`:运行证据(workloop 三场景、quant smoke、隔离回归),本机保留;删除后可用 examples/ 下的 replay 脚本重建
- `agent-engineering/audio-review/{.venv,models,tools,work}/`:可重建工件;`input/` 内媒体为唯一副本

## 待办(下一阶段)

1. 把 runner 1.1 按 WORKFLOW.md 流程同步安装到 quant agent-cli 工作树(哈希比对,新运行目录,quant smoke 重验)
2. 决定哪些工具值得扩展为通用适配器(REVIEW 第一版完成标志的后续判断)
3. 断言类工具(kind=assertive)与 implement 阶段以外的 stage 尚未开放,schema 已预留枚举位置

## 第一条接续命令

```powershell
Set-Location -LiteralPath 'F:\Hackathon\agent-engineering'
git rev-parse --show-toplevel          # 预期 F:/Hackathon
git branch --show-current              # 预期 main
git rev-parse HEAD                     # 预期 1cc15bee21b5af177bbf2658a0b609ef6cda18e9
git status --short --branch --untracked-files=all   # 预期仅 ## main,无其他条目
python -B -m unittest discover -s tests -p 'test_*.py'   # 预期 25 项通过
```
