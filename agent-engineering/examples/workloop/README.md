# work loop 样例:开发、维护、优化三场景

任务:在样例仓库生成 `inventory.json`——路径按名称排序,每项包含相对路径与字节数。
验收由 [validate_inventory.py](validate_inventory.py) 独立完成(直接读文件系统算字节数并与清单比对)。
`notes.txt` 含中文字符,使"字符数"与"字节数"的差异可观察。只依赖本地文件、Git 和 Python。

工具登记在清单 `tools` 字段:`--toolset baseline`(context.search + context.read_file)
或 `--toolset candidate`(context.search + context.read_inputs,一次调用列出全部输入与字节大小)。

## 场景一:开发

```powershell
Set-Location -LiteralPath 'F:\Hackathon\agent-engineering'
python -B examples\workloop\replay_sample.py runs\workloop\dev
python -B skills\agent-engineering\scripts\run.py start  --task runs\workloop\dev\task.json --run-dir runs\workloop\dev\run
# 用登记的观察类工具定位输入(目的写清本轮要回答的问题):
python -B skills\agent-engineering\scripts\run.py tool --task runs\workloop\dev\task.json --run-dir runs\workloop\dev\run --tool context.search --purpose "确认输入文件清单" --arg query=sample
python -B skills\agent-engineering\scripts\run.py tool --task runs\workloop\dev\task.json --run-dir runs\workloop\dev\run --tool context.read_file --purpose "读取 alpha.txt" --arg path=alpha.txt
python -B skills\agent-engineering\scripts\run.py tool --task runs\workloop\dev\task.json --run-dir runs\workloop\dev\run --tool context.read_file --purpose "读取 notes.txt,注意字节数不是字符数" --arg path=notes.txt
# 用宿主编码器在工作树写 inventory.json(allowed_paths 内),然后:
python -B skills\agent-engineering\scripts\run.py verify --task runs\workloop\dev\task.json --run-dir runs\workloop\dev\run
python -B skills\agent-engineering\scripts\run.py finish --task runs\workloop\dev\task.json --run-dir runs\workloop\dev\run
```

重放:换一个全新目录再跑一次 replay_sample.py + 同样的工具调用序列与相同清单内容,
verify 通过且清单逐字节相同(HANDOFF 记录 Content SHA-256)。

## 场景二:维护(中断恢复)

1. 在干净样例上,故意把字符数当字节数写 inventory.json(如对 notes.txt 写
   `len(text)` 而非 UTF-8 字节数)。
2. `verify` 失败中断;日志 `attempt-001-check-001.log` 指明
   `notes.txt: expected N bytes (actual file size), got M`。
3. 由新进程接手:`status` 读状态 → 读失败日志 → 只修正错的那一项 →
   `verify` 通过 → `finish`。前后两轮证据都保留在运行目录。

## 场景三:优化(旧版 vs 候选版)

```powershell
python -B examples\workloop\replay_sample.py runs\workloop\opt\baseline --toolset baseline
python -B examples\workloop\replay_sample.py runs\workloop\opt\candidate --toolset candidate
# 各自 start → 用各自登记的工具完成任务 → verify → finish,然后:
python -B examples\workloop\compare_runs.py runs\workloop\opt\baseline\run runs\workloop\opt\candidate\run
# 留出样例(带 beta.txt 的变体)重复两个清单,确认候选不是只对已知输入有效:
python -B examples\workloop\replay_sample.py runs\workloop\opt\baseline-heldout --toolset baseline --heldout
python -B examples\workloop\replay_sample.py runs\workloop\opt\candidate-heldout --toolset candidate --heldout
```

对比 `tool_calls`、`tool_ms` 与验收结果;只有测得的收益才写进结论。

## 已知限制

- 观察类工具的 argv 内除 `{python}` 外的裸 `{name}` 花括号对都会被当作占位符,
  嵌入脚本请用字符串拼接代替 f-string。
- 运行证据(run 目录)按 AGENT.md 第 5 条保留在本机,不入库。
