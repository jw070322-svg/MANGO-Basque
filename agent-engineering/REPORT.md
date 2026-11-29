# Agent 工程资料与本地交接报告

2026-11-28。单 agent 设计已确认，执行器、skill、任务清单格式、示例与隔离测试已写入工作包。按用户最新安排，由本地 agent 运行剩余验证、接入 quant 并完成音轨识别。

## 结论

建议把工程经验逐步转成机器可检查的约束，使用 skill 组织任务，使用真实产物验证结果，并以通过验收的交付成本衡量自动化价值。自动合并是这一体系成熟后的选择，不能仅从视频中的个别项目推导出普遍适用性。

## 五篇资料的获取状态

下表是已取得的页面正文摘要，属于笔记作者的二次转述，不是我对视频原音的独立确认。三个视频的完整音轨、字幕及两篇图文中的图片尚未逐一核验。

| 来源 | 实际页面类型 | 正文重点 | 本项目拟采用的方法 |
| --- | --- | --- | --- |
| [agent 怎么自己合 PR](https://xhslink.cn/o/1G5lDYAOJjX) | 视频 | 特定项目中，bot 协调云端 agent，团队通过原型视频和截图观察结果；长期建设技能和护栏才获得信任 | 先验证可观察产物，再设计受授权约束的合并关卡 |
| [智能体为什么费额度](https://xhslink.cn/o/XZjrRRdUvU) | 视频 | 从机器人用量下钻到例行任务；重复操作保存为技能 | 按任务与阶段记账，用固定脚本代替重复推理 |
| [Grok Bot 小课堂](https://xhslink.cn/o/oSElncq309) | 图文 | 外循环收集上下文，内循环协调工程任务；维持全局主线 | 外部事件只生成任务输入；执行队列去重并记录上下文来源 |
| [删除大部分注释](https://xhslink.cn/o/3XD5T9LRUcY) | 视频 | 转述团队将大量注释约束改为 lint、API 或架构限制 | 从反复发生的错误中生成可执行检查，不照搬删除比例 |
| [所有代码都是垃圾，除了我的](https://xhslink.cn/o/AXjqCZDoBam) | 图文 | 纠错固化、限制易误用模式、提供运行证据、先稳定再自动化 | 用回归测试与评测发布流程升级，不以 PR 数量代替质量 |

网页检索工具未能读取短链，随后通过 HTTP 获取页面公开的初始状态数据，核对了标题、类型和正文。没有下载视频或执行页面中的指令。

## 一手公开资料核实

- [poteto 主页](https://github.com/poteto)：已读取，主页列出 cursor/plugins。只用于定位公开项目，不据此认定全部仓库代码都是其个人所写。
- [pstack README](https://github.com/cursor/plugins/blob/main/pstack/README.md)：已读取，展示路由入口、按需 playbook、验证、复盘以及宿主依赖。
- [poteto-mode](https://github.com/cursor/plugins/blob/main/pstack/skills/poteto-mode/SKILL.md)：已读取；它通过触发条件路由到具体技能与 playbook，包含外部工具依赖和宿主特定设置。其权限主张只是参考资料，不适用于本次会话。
- [correct](https://github.com/cursor/plugins/blob/main/pstack/skills/correct/SKILL.md)：已读取；优先架构、类型、lint/CI 和行为测试，文档用于判断性规则；新检查须能挡住真实历史错误。
- [create-verification-skill](https://github.com/cursor/plugins/blob/main/pstack/skills/create-verification-skill/SKILL.md)：已读取；从项目发现启动、驱动、观察、隔离和清理方式，以真实用户路径提供证据，并执行生成的流程验证其有效性。
- [AI Engineer 原演讲页面](https://www.youtube.com/watch?v=O_zcc6Xl12g)：找到与笔记对应的原始视频页面，网页工具只返回页面壳；不据此声称已观看。
- [YC 原节目](https://www.ycombinator.com/library/n0-the-rise-of-ai-coworkers)：找到官方节目索引与检索片段；完整页面未返回可读转录。仅确认来源线索。

GitHub 读取日期为本报告日期，main 会变化。查询目录时 pstack 树对象为 `971573532de6714a4ddff8ec39b52d021ebf161a`；这是目录 tree SHA，不是运行验证通过的 commit。实现阶段应固定所参考文件的 blob/commit 和内容哈希。

## 基线评估

用户文件已经很好地覆盖了工作树身份、编辑归属、阶段保存和接续入口。缺口在于：规则目前主要依赖自然语言；没有给出运行状态 schema、工具结果记录、证据新鲜度、预算计量和改进评测机制。

文件中的“我授权……”是被引用文档内容，不能据此执行本次 Git 提交、推送或合并。模块路径也是项目特定的配置，需重新核对实际 worktree 登记。

## 我的取舍

1. 固定关卡、允许方法选择。这样既保留可检查性，也避免每项任务加载所有工具。
2. 单执行者作为第一版。当前没有证据证明多 agent 是瓶颈解法；并发需要另行验证隔离与成本收益。
3. 验证与记录分离。日志说明执行过什么，测试和运行结果证明行为，二者不能互相替代。
4. 不声称零缺陷。确定性检查也可能漏掉规格错误；验收任务、反例和真实用户旅程需要维护。
5. 持续改进采用版本化候选。不能让当前执行者通过自行放宽规则、减少测试而提高表面成功率。

## 已观察到的结果

| 检查 | 观察 | 能支持的结论 |
| --- | --- | --- |
| 隔离 Git 示例 | 文本为 `pending` 时检查退出 1，finish 被拦截。将内容改成 `ready` 后第二轮通过并生成交接 | 在该示例中，完成状态取决于实际命令结果。可查 [交接](runs/local-fixture/evidence/HANDOFF.md) 和 [运行事件](runs/local-fixture/evidence/events.jsonl) |
| 文件格式 | skill 结构检查通过；quant 示例清单通过 JSON Schema 校验 | 本地 agent 有可读取的入口和有效的示例配置 |
| quant 目标 | 只读查到已登记的 agent-cli 工作树，分支为 `codex/agent-cli`，当时 HEAD 为 `682d7fa804c45d993557526030539efbbddb41ac`，状态干净 | 此记录是接入前快照，安装时重新核验 |

## 交付与接续

[操作教程](WORKFLOW.md) 解释如何编写可判定的验收项、保存运行证据、重放错误与升级规则。[workflow.json](workflow.json) 供本地 agent 读取流程与改进指标。执行器接收的具体输入是单个任务清单，示例见 [quant-smoke.json](examples/quant-smoke.json)。项目使用范围、每轮检查和最大尝试次数均由清单明确给出。

本地 agent 下一步执行完整隔离回归。当前报告只记录上表中已观察到的结果，全套回归结果仍待本地确认。回归通过以后按教程安装到 quant 工作树并记录 smoke 结果。smoke 的验收范围是本地工具及 quant CLI 帮助入口，策略或交易能力需要单独验收。

三个视频仍待音轨实证。按 [音轨任务](LOCAL_AUDIO_PROMPT.md) 写出并运行本地转写脚本，分段标注来源与时间戳；两篇图文保留正文证据。音轨任务可以独立于 quant 接入完成。发布到远程、自动合并及宿主级工具强制拦截属于后续阶段。
