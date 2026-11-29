# 音轨审查报告(音轨实证阶段)

2026-11-28,单 agent 本地执行。配套数据:[results.json](results.json)、脚本 [run_audio_review.py](run_audio_review.py)、终检 [validate_results.py](validate_results.py)。五条来源全部处理完毕:**三条视频已取得媒体并完成音轨转写与抽查,两条图文已登记并保存完整正文证据**。

## 当前一句话状态

V1、V2、V4 的英文分段已在本机生成。用户确认已人工复听，三条视频的 `spotcheck.relistened` 均为 `true`，严格验收通过。N3、N5 的图文正文已留存。人工复听记录按视频登记，现有文件未提供逐段勘误或人工校正稿。

## 工程方法

1. **登录会话取证**:用户在浏览器完成平台登录后,从三条视频页面的 `__INITIAL_STATE__` 与 performance 资源记录读取媒体地址(V1 是单文件 mp4;V2/V4 是 MSE 分轨,音轨 `.m4a` 与视频轨 `.m4s` 分开)。媒体经本机代理下载,只访问用户指定的五条笔记,媒体与转写全部留在本机。
2. **完整性防线**(本次新增,由一次真实事故驱动):V2 首次下载被 CDN 渐进加载截断,音频解码到 2784.8s/4671.4s 即报 partial;断点续传至 113MB 后整段解码零错误。此前由残缺轨合成的 V2.mp4 曾让管线提取出截断 WAV,脚本已加两道防线——ffmpeg 解码验证、**复用/生成 WAV 前核对时长与源音轨一致(±1s),不一致拒绝转写**。
3. **转写管线**:ffprobe 枚举音轨(索引/语言/时长/声道)→ 按语言与声道选原声轨并记录理由 → `ffmpeg -map 0:<轨> -ac 1 -ar 16000 -c:a pcm_s16le` 抽 WAV → faster-whisper-small(int8,CPU,语言自动检测,VAD)→ 分段写 `work/segments-V*.json`(相同输入哈希+模型配置命中缓存)。
4. **抽查**:开头/中间/结尾三个有语音片段 + 数字/否定词/工具名关键词命中(词表按转写语言选择:本次三段音轨均为英语,自动检测 en),每条命中附起止秒与原句。
5. **独立校验**:`validate_results.py` 复核 results.json 可解析、五条齐全、分段按时间排序且位于媒体时长内、证据文件可打开——当前输出 **VALIDATION_OK**。

## 音轨支持的工程结论

以下每条都有音轨分段支撑,时间范围为 `work/segments-V*.json` 中的起止秒。产品名拼写以疑点清单为准。

### V1「agent 怎么自己合 PR」(261.2s,英语访谈,50 段)

- **agent 自合 PR 本体**:[247.4-253.5] "I essentially have my agents merge their own pull requests";[253.5-258.0] "me not reading the PR";[259.0-261.0] 只看产出物("the artifacts that came out of it")。
- **Slack 线程完整交付一个功能**:[155.3-166.3] "I didn't even look at cursor for this project… it's got 200 messages… a lot of back and forth";[175.9-179.8] "the whole feature is built end to end in that one slack thread"。
- **bot 拉起云端 agent 做原型**:[64.5-83.0] "it went off and spawned a cursor cloud agent… has its own virtual machine as well as its own computer… prototype and come back with videos and screenshots"。
- **回 Cursor 的频率**:[135.2-139.2] "Occasionally… not that often… you basically can stay in grok bot"。
- **普及率与代价**:[186.1-197.1] "maybe like five or ten percent of engineers or maybe one percent… in the world are doing this";[206.9-215.4] "it took us actually quite a while… it's actually quite hard to get to that point overnight"。
- **护栏机制**:[215.4-231.8] 把人工 code review 要花的时间"encoded into your code base and your static analysis and your tooling"。
- **规模数字**(主持人提问中的转述,非本人主张):[11.7-16.5] "about 2,000 plus PRs per month and now you're like over 4,000"。

### V2「智能体为什么费额度」(4671.4s,英语工作坊,1915 段)

- **主题与排查路径**:[1.1-4.5] "We have gotten some questions about the usage limits";[16.5-31.2] settings → usage tab → "grok bot usage section… go by bot… see which bots are using most of your usage"。
- **例行任务是主因**:[139.5-168.5] "the two biggest things… they have a lot of routines running… six bots running 15 or 20 routines… once a day, but then it does like a ton of stuff… **the equivalent of** you chatting with bot for like 15, 20, 30 minutes"。
- **官方给出的优化数字**:[111.5-137.5] "7% more usage out of your plan and up to 15% more on routine runs"(harness 优化,转述同事 Sam 的发布说明)。
- **把重复操作固化为技能并版本控制**:[402.5-435.5] "tell your bot to create a skill for you… put it on Origin, which is our Gitforge, you can put it on GitHub… version control the skill… moved that out of the context window into its own truth"。
- **展会名片例**:[2378.5-2390.5] "get 20 to 30 business cards, I lay them out on a table, take a pic and have Grockbot generate a spreadsheet in a format uploadable to Salesforce"。
- **例行任务的其他用例**:[2410.5-2445.5] 帮女儿搜奖学金、找预约取消、查优惠("abide by the terms of service… do things the right way")。

### V4「删除大部分注释」(218.6s,英语演讲,75 段)

- **核心主张**:[140.8-150.7] "**ban 99% of comments** because they go stale easily, humans just really don't bother reading the comment slop anyway"。
- **为什么是注释**:[160.6-172.0] "the worst part about comments… is that they're not enforceable… never ends up actually being anything that you can trust"。
- **替代物**:[172.0-186.4] "we now have lint rules that give good and very helpful error messages telling the agent to fix the root cause"。
- **纠错固化原则**:[188.1-199.0] "every time we correct our agents, it turns out to one of these deterministic checks or… categorically eliminate that problem… through better API design, through better architecture";终点 [203.4-211.5] "you'll find that you have just less things to look out for in code review… there's nothing left to review"。
- **具体禁令证据**:[25.4-43.5] electron main/renderer 两个顶级目录,"imports between them are forbidden or banned by our dependency graph analyzer"。
- **agent 的 markdown 滥用**:[57.3-78.7] 文档/注释/规则/skills 被 agent 当作"write down their justifications for not doing the right thing"的地方,或把小纠正当"hard rule that can never be broken"。
- **定时器反模式**:[82.3-121.0] agent 用 setTimeout/requestAnimationFrame/requestIdleCallback 修补 VSCode 命令式与 React 声明式的架构冲突,大量定时器引发 GC 与卡顿。

### N3、N5(图文)

- N3「Grok Bot 小课堂」:item `6b006500…`,type=normal(公开元数据核实),作者 MORE AI,IP 北京,8 图。完整正文存 [n3-note-body.txt](n3-note-body.txt)(含"2,500 个对话""30 个问题"等数字)。
- N5「所有代码都是垃圾,除了我的」:item `6af6ff16…`,type=normal,作者 全力大心脏 plus,IP 上海,9 图。完整正文存 [n5-note-body.txt](n5-note-body.txt)(含"月合并约 1.1 万 PR、回滚率约 0.5%""禁用 useEffect""信任花了大约半年")。
- 图文无音轨,不转写;其数字与主张保持"笔记正文"证据级别。

## 与原笔记的差异

1. **V4 笔记说"在产品代码里禁用了 React 的 useEffect"**——本段音轨中没有这句话。音轨中的"禁用"证据是:electron main/renderer 进程间 import 禁令 [35.8-43.5] 和 99% 注释禁令 [140.8-144.5],外加 lint 规则 [172.0-186.4]。useEffect 禁令应出自同场演讲本片段之外的部分,笔记把整场演讲的内容压缩进了一篇。
2. **V2 笔记说每天一次的定时任务"比你手动聊半小时更耗额度"**——音轨原话是"**相当于**你跟 bot 聊 15、20、30 分钟"([162.5-168.5]),等价类比而非"更耗"的比较级。
3. **V2 笔记提到"分配主智能体与临时助手的工作"**——音轨转写中未找到直接对应表述,属笔记作者的压缩或来自片段之外。
4. **N5 的"1.1 万 PR/月、回滚率约 0.5%"**在 V4 音轨中不存在(应为同场演讲其他段落),且笔记自己也注明"没有公开数据可以核对"。
5. **V1 笔记正文与音轨一致**:200 条消息 [160.3-166.3]、没读 PR [253.5-258.0]、没看 Cursor [155.3-160.3]、原型视频与截图 [76.0-83.0]、护栏经验 [215.4-231.8]、agent 自合 PR [247.4-253.5]——笔记是忠实转述。
6. **跨视频互证**:N5"先把流程跑顺再自动化、信任花了大约半年"与 V1 [206.9-215.4]"took us actually quite a while… hard to get to that point overnight"一致;N5"看证据别只听解释"与 V1 [76.0-83.0] 原型视频/截图一致。

## 媒体与转写记录

| ID | 媒体 | 完整性 | 音轨 | 转写 |
| --- | --- | --- | --- | --- |
| V1 | `input/V1.mp4`,9,597,869 B,261.204s | 完整(与页面报告大小一致) | 唯一 AAC 立体声轨 | en,50 段,45.3s |
| V2 | `input/V2.m4a`,113,032,770 B,4671.445s | 音轨完整(整段解码零错误) | 唯一 AAC 立体声轨 | en,1915 段,999.3s |
| V4 | `input/V4.mp4`,11,500,620 B,218.616s(由 `.m4s`+`.m4a` 流复制合成) | 音视频轨均完整(218.60/218.62s) | 轨 0 HEVC 视频,轨 1 AAC 音频 | en,75 段,34.4s |

- V2 视频轨(`input/V2-video.m4s`,22.4MB)仅含前约 325s,系 CDN 渐进加载截断,**未用于转写**;音频轨已续传补全。
- 转写配置:faster-whisper 1.2.1,模型 faster-whisper-small(Systran,本机 `models/`,483,546,902 B 与源一致),CPU int8,语言自动检测,VAD 过滤。三段音轨检测语言均为英语。
- 输入 SHA-256、实际命令、耗时全部记录在 [results.json](results.json) 各条目(`media_sha256`、`transcription`、`extraction`)。

## 证据标记与复听状态

- 以 `spotcheck.relistened` 作为人工复听状态。旧版生成的 `method` 和 `evidence_marker` 仍带待复听字样，保留作原始记录。可用 `python -X utf8 -B validate_results.py --require-reviewed` 核对。
- 供追溯的原建议时间点为 V1 的 11.7–16.5、155.3–166.3、247.4–261.0 秒，V2 的 111.5–168.5、402.5–435.5、2378.5–2390.5 秒，以及 V4 的 140.8–150.7、188.1–211.5 秒。
- N3/N5 标记:**笔记正文**(完整正文已存证,图片内容未逐张复验)。

## 转写疑点(ASR 拼写,待人工核)

- Grok Bot 拼写多变:"grog bot"/"Gropot"/"Gropbot"/"Grockbot",V2 [32.1] 甚至出现 "Dr. Egg Bot"。
- V1 [47.8-54.6] "my bot Pateo" 疑为 "Potato"(笔记正文提到 bot 名 Potato)。
- V4 [118.1] "jang" 疑为 "jank";"DuneApps"/"Dune" 为产品名,拼写待核。
- V2 [409.5-414.5] "Origin, which is our Gitforge" 中 "Origin" 疑为 ASR 误拼,具体产品名待核。
- V1 [11.7-16.5] 的 "2,000+ → 4,000+" 出自主持人提问,是转述而非本人主张。

## 环境与依赖

| 组件 | 状态 | 位置 |
| --- | --- | --- |
| faster-whisper 1.2.1 | 已装 | `audio-review\.venv`(ctranslate2 4.9.1,av 固定 14.2.0) |
| whisper-small 模型 | 已下载校验 | `audio-review\models\faster-whisper-small` |
| ffmpeg / ffprobe 6.1.1 | 可用 | `audio-review\tools\ffmpeg-static-b6.1.1\bin\` |

重跑(缓存命中时只重算抽查,不重转写):

```powershell
Set-Location -LiteralPath 'F:\Hackathon\agent-engineering\audio-review'
.\.venv\Scripts\python.exe run_audio_review.py     # --force 强制重转写
.\.venv\Scripts\python.exe validate_results.py     # 终检
```

## 自检结果

- `validate_results.py` 输出 **VALIDATION_OK**:五条齐全;V1/V2/V4 分段按时间排序且全部位于媒体时长内;分段数与 results.json 一致;媒体与分段文件可打开。
- 三类抽查命中:V1 19 处、V2 24 处、V4 24 处(上限各 8/类)。
- 与原笔记的差异已逐条列出(第 5 节),无一遮掩。
