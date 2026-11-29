r"""音频审查流水线:ffprobe 选轨 -> ffmpeg 抽取 -> faster-whisper 本地转写 -> 抽查 -> results.generated.json。

可重复运行:相同输入、音轨与模型配置复用已有 WAV 与转写结果。
所有媒体、原始转写与模型推理留在本机,不访问网络获取媒体。

用法 (在 audio-review 目录):
    ../audio-review/.venv/Scripts/python.exe run_audio_review.py            # 默认发现 input\V1.* 等
    ... run_audio_review.py --inputs dir                                    # 指定媒体目录
    ... run_audio_review.py --force                                         # 忽略缓存重新转写
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
VIDEO_IDS = ["V1", "V2", "V4"]
IMAGE_NOTE_IDS = ["N3", "N5"]
SOURCES = {
    "V1": {"title": "agent 怎么自己合 PR", "declared_type": "视频",
           "share_url": "https://xhslink.cn/o/1G5lDYAOJjX",
           "platform_item": "6b03dfba000000002203992d", "platform_type": "video"},
    "V2": {"title": "智能体为什么费额度", "declared_type": "视频",
           "share_url": "https://xhslink.cn/o/XZjrRRdUvU",
           "platform_item": "6b03d0fc000000002b03fd74", "platform_type": "video"},
    "N3": {"title": "Grok Bot 小课堂", "declared_type": "图文",
           "share_url": "https://xhslink.cn/o/oSElncq309",
           "platform_item": "6b006500000000001802df6a", "platform_type": "normal"},
    "V4": {"title": "删除大部分注释", "declared_type": "视频",
           "share_url": "https://xhslink.cn/o/3XD5T9LRUcY",
           "platform_item": "6b07eaff0000000023011805", "platform_type": "video"},
    "N5": {"title": "所有代码都是垃圾,除了我的", "declared_type": "图文",
           "share_url": "https://xhslink.cn/o/AXjqCZDoBam",
           "platform_item": "6af6ff16000000001603e04f", "platform_type": "normal"},
}
# 抽查目标:数字、否定词、工具名 (LOCAL_AUDIO_PROMPT.md 第 3 条);按转写语言选择词表
SPOTCHECK_TARGETS_ZH = {
    "numbers": ["1", "2", "3", "10", "100", "百分之", "一个", "两个", "三个", "几"],
    "negations": ["不", "没", "别", "无", "无法", "不要", "不会", "不能", "不应该"],
    "tool_names": ["PR", "agent", "bot", "lint", "CI", "Git", "API", "skill", "Claude",
                   "Cursor", "Codex", "Copilot", "review", "test", "prompt"],
}
SPOTCHECK_TARGETS_EN = {
    "numbers": ["1", "2", "3", "4", "5", "10", "99", "100", "2000", "%",
                "one", "two", "three", "four", "five", "six", "seven", "eight",
                "nine", "ten", "hundred", "thousand", "million", "percent"],
    "negations": ["not ", "n't", "never", "no ", "nothing", "without", "cannot", "can't"],
    "tool_names": ["PR", "agent", "bot", "lint", "CI", "Git", "API", "skill", "Claude",
                   "Cursor", "Codex", "Copilot", "review", "test", "prompt",
                   "Slack", "Grok", "VM", "code review", "cloud"],
}


def spotcheck_targets(language: str | None) -> dict:
    lang = (language or "").lower()
    if lang.startswith("en"):
        return SPOTCHECK_TARGETS_EN
    return SPOTCHECK_TARGETS_ZH


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def tool_version(argv: list[str]) -> str:
    if not argv or not argv[0] or not Path(argv[0]).is_file():
        return "not installed"
    try:
        out = subprocess.run(argv, capture_output=True, text=True, timeout=30)
        lines = (out.stdout + out.stderr).splitlines()
        return lines[0].strip() if lines else "unknown"
    except (OSError, subprocess.SubprocessError) as exc:
        return f"unavailable: {exc}"


def find_media(inputs_dir: Path, vid: str) -> Path | None:
    for ext in (".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".m4a", ".mp3", ".wav", ".flac", ".aac"):
        candidate = inputs_dir / f"{vid}{ext}"
        if candidate.is_file():
            return candidate
    matches = sorted(inputs_dir.glob(f"{vid}.*"))
    return matches[0] if matches else None


def probe_tracks(ffprobe: str, media: Path) -> dict:
    """枚举音轨索引、语言、时长、声道;文本轨(字幕)单独列出。"""
    cmd = [ffprobe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(media)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if proc.returncode:
        raise RuntimeError(f"ffprobe failed ({proc.returncode}): {proc.stderr[:400]}")
    data = json.loads(proc.stdout)
    audio, subtitles = [], []
    for stream in data.get("streams", []):
        entry = {"index": stream.get("index"), "codec": stream.get("codec_name"),
                 "language": (stream.get("tags") or {}).get("language", "und"),
                 "title": (stream.get("tags") or {}).get("title"),
                 "channels": stream.get("channels"), "duration_s": stream.get("duration")}
        if stream.get("codec_type") == "audio":
            audio.append(entry)
        elif stream.get("codec_type") == "subtitle":
            subtitles.append(entry)
    fmt_dur = data.get("format", {}).get("duration")
    for entry in audio:
        if entry["duration_s"] is None and fmt_dur is not None:
            entry["duration_s"] = fmt_dur
    return {"format_duration_s": fmt_dur, "audio_streams": audio, "subtitle_streams": subtitles}


def select_audio_stream(tracks: dict) -> tuple[int | None, str]:
    """选讲者原声:优先第一个声道数最高、语言为中文/und 的音轨;单轨直接取该轨。"""
    streams = tracks["audio_streams"]
    if not streams:
        return None, "no audio stream"
    if len(streams) == 1:
        return streams[0]["index"], "only audio stream"
    def score(s):
        lang = (s.get("language") or "und").lower()
        lang_bonus = 2 if lang in ("chi", "zho", "cmn", "zh") else (1 if lang == "und" else 0)
        return (lang_bonus, s.get("channels") or 1)
    best = max(streams, key=score)
    return best["index"], (f"best of {len(streams)} audio streams by language/channels "
                           f"(lang={best['language']}, ch={best['channels']})")


def extract_wav(ffmpeg: str, ffprobe: str, media: Path, stream_index: int, wav_path: Path,
                force: bool) -> str:
    """按 LOCAL_AUDIO_PROMPT.md 第 2 条: -map 0:<idx> -ac 1 -ar 16000 -c:a pcm_s16le

    复用已有 WAV 前核对时长与源音轨一致(±1s),防止用截断文件转写。
    """
    def wav_duration() -> float | None:
        if not wav_path.is_file():
            return None
        probe = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration",
                                "-of", "default=noprint_wrappers=1:nokey=1", str(wav_path)],
                               capture_output=True, text=True, timeout=60)
        try:
            return float(probe.stdout.strip())
        except ValueError:
            return None

    source = subprocess.run([ffprobe, "-v", "error", "-select_streams", f"{stream_index}",
                             "-show_entries", "stream=duration", "-of",
                             "default=noprint_wrappers=1:nokey=1", str(media)],
                            capture_output=True, text=True, timeout=60)
    try:
        source_duration = float(source.stdout.strip())
    except ValueError:
        source_duration = None
    existing = wav_duration()
    if existing is not None and not force:
        if source_duration is None or abs(existing - source_duration) <= 1.0:
            return f"reused existing {wav_path.name} ({existing:.1f}s)"
    cmd = [ffmpeg, "-y", "-v", "error", "-i", str(media), "-map", f"0:{stream_index}",
           "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav_path)]
    started = time.monotonic()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if proc.returncode or not wav_path.is_file():
        raise RuntimeError(f"ffmpeg extraction failed ({proc.returncode}): {proc.stderr[:400]}")
    final = wav_duration()
    if source_duration is not None and (final is None or abs(final - source_duration) > 1.0):
        raise RuntimeError(f"extracted wav duration {final}s != source {source_duration}s; "
                           "refusing to transcribe a truncated file")
    return f"extracted in {time.monotonic() - started:.1f}s ({final:.1f}s)"


def transcribe(wav_path: Path, work_dir: Path, model_size: str, force: bool) -> tuple[dict, str]:
    """faster-whisper 转写,缓存到 work_dir/segments-<sha16>.json。"""
    file_hash = sha256(wav_path)
    cache = work_dir / f"segments-{file_hash[:16]}-{model_size}.json"
    meta_cache = work_dir / f"transcribe-meta-{file_hash[:16]}-{model_size}.json"
    if cache.is_file() and meta_cache.is_file() and not force:
        return json.loads(cache.read_text(encoding="utf-8")), \
               json.loads(meta_cache.read_text(encoding="utf-8")) | {"cache": "reused"}
    import faster_whisper  # 仅在实际需要时导入
    started = time.monotonic()
    local_model = HERE / "models" / f"faster-whisper-{model_size}"
    if local_model.is_dir():
        model = faster_whisper.WhisperModel(str(local_model), device="cpu", compute_type="int8")
    else:  # 回退到 huggingface 缓存(可设 HF_ENDPOINT=https://hf-mirror.com)
        model = faster_whisper.WhisperModel(model_size, device="cpu", compute_type="int8")
    segments_iter, info = model.transcribe(str(wav_path), language=None, vad_filter=True)
    segments = [{"start": round(s.start, 3), "end": round(s.end, 3), "text": s.text.strip()}
                for s in segments_iter]
    elapsed = time.monotonic() - started
    result = {"language": info.language, "language_probability": round(info.language_probability, 4),
              "duration_s": round(info.duration, 3), "segments": segments}
    meta = {"tool": "faster-whisper", "model_size": model_size, "device": "cpu",
            "compute_type": "int8", "input_sha256": file_hash, "elapsed_s": round(elapsed, 1),
            "segment_count": len(segments)}
    cache.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    meta_cache.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return result, meta | {"cache": "fresh"}


def spotcheck(segments: list[dict], tracks: dict, model_language: str) -> dict:
    """开头/中间/结尾三个有语音片段 + 数字/否定词/工具名命中。

    自动匹配只提供候选时间点;"已复听"标记需要人工核对音轨后才能写,初始为 false。
    """
    spoken = [s for s in segments if s["text"]]
    picks = {}
    if spoken:
        picks = {"beginning": spoken[0], "middle": spoken[len(spoken) // 2], "end": spoken[-1]}
    hits = {}
    for category, terms in spotcheck_targets(model_language).items():
        found = []
        for s in spoken:
            for term in terms:
                if term.lower() in s["text"].lower():
                    found.append({"term": term, "start": s["start"], "end": s["end"],
                                  "text": s["text"]})
                    break
        hits[category] = found[:8]
    return {"picked_segments": picks, "term_hits": hits,
            "full_text_chars": sum(len(s["text"]) for s in spoken),
            "relistened": False,  # 需人工复听确认后才可改为 true
            "method": "自动关键词匹配(按转写语言选词表) + 三段位抽选;复听标记留空待人工",
            "doubts": [] if spoken else ["无语音分段"]}


def process_video(vid: str, inputs_dir: Path, work_dir: Path, model_size: str,
                  ffprobe: str, ffmpeg: str, force: bool) -> dict:
    media = find_media(inputs_dir, vid)
    src = SOURCES[vid]
    base = {"id": vid, "title": src["title"], "declared_type": src["declared_type"],
            "share_url": src["share_url"], "platform_item": src["platform_item"],
            "platform_type_verified": src["platform_type"]}
    if media is None:
        return base | {"status": "needs_input", "reason":
                       "平台媒体需登录才可保存,且本地无约定位置的副本;未合法取得媒体前不转写",
                       "expected_file": f"audio-review/input/{vid}.mp4 (或 .mov/.m4a 等音视频)",
                       "fill_command":
                           f"# 1) 在可保存的客户端取得 {vid} 原视频,放入 audio-review\\input\\{vid}.mp4\n"
                           f"# 2) Set-Location -LiteralPath 'F:\\Hackathon\\agent-engineering\\audio-review'; "
                           f".\\.venv\\Scripts\\python.exe run_audio_review.py",
                       "evidence_marker": "笔记正文(已有页面摘要);无音轨证据",
                       "tool_status": {"ffprobe": tool_version([ffprobe, "-version"]),
                                       "ffmpeg": tool_version([ffmpeg, "-version"])}}
    try:
        tracks = probe_tracks(ffprobe, media)
        stream_index, selection_reason = select_audio_stream(tracks)
        if stream_index is None:
            return base | {"status": "blocked_no_audio", "media": str(media),
                           "media_sha256": sha256(media), "tracks": tracks}
        wav = work_dir / f"{vid}.wav"
        extract_note = extract_wav(ffmpeg, ffprobe, media, stream_index, wav, force)
        segments_doc, meta = transcribe(wav, work_dir, model_size, force)
        segments_doc_path = work_dir / f"segments-{vid}.json"
        segments_doc_path.write_text(json.dumps(
            {"id": vid, "input_sha256": meta["input_sha256"], "language": segments_doc["language"],
             "segments": segments_doc["segments"]}, ensure_ascii=False, indent=1), encoding="utf-8")
        check = spotcheck(segments_doc["segments"], tracks, segments_doc["language"])
        return base | {"status": "transcribed", "media": str(media), "media_sha256": sha256(media),
                       "tracks": tracks, "selected_stream": stream_index,
                       "selection_reason": selection_reason,
                       "wav": str(wav), "extraction": extract_note,
                       "transcription": meta | {"language": segments_doc["language"],
                                                "segments_path": str(segments_doc_path),
                                                "segment_count": len(segments_doc["segments"])},
                       "spotcheck": check,
                       "evidence_marker": ("自动转写(已复听)" if check["relistened"]
                                           else "自动转写(未复听,待人工)")}
    except (RuntimeError, OSError) as exc:
        return base | {"status": "error", "error": str(exc), "media": str(media)}


def register_image_note(nid: str) -> dict:
    src = SOURCES[nid]
    return {"id": nid, "title": src["title"], "status": "registered_image_text",
            "declared_type": src["declared_type"], "share_url": src["share_url"],
            "platform_item": src["platform_item"],
            "platform_type_verified": src["platform_type"],
            "verification": f"分享链接公开重定向元数据 type={src['platform_type']},与登记一致",
            "note_body_evidence": "REPORT.md「五篇资料的获取状态」表(页面正文摘要,笔记作者二次转述)",
            "audio_task": "图文无音轨;保留正文证据,不转写",
            "evidence_marker": "笔记正文(已有摘要),未复验图片内容"}


def resolve_tools() -> tuple[str, str]:
    """解析 ffmpeg/ffprobe:venv Scripts -> static-ffmpeg 包内缓存 -> PATH。"""
    import site

    search_dirs: list[Path] = []
    venv_bin = HERE / ".venv" / "Scripts"
    search_dirs.append(venv_bin)
    for sp in site.getsitepackages():
        search_dirs.append(Path(sp) / "static_ffmpeg" / "binaries" / "win")
    tools_bin = sorted(HERE.glob("tools/ffmpeg*/bin"))
    search_dirs.extend(tools_bin)  # gyan 静态构建解压位置
    found = {}
    for tool in ("ffmpeg", "ffprobe"):
        exe = shutil.which(tool)
        found[tool] = str(exe) if exe else None
        for directory in search_dirs:
            candidate = directory / f"{tool}.exe"
            if candidate.is_file():
                found[tool] = str(candidate)
                break
    return found["ffmpeg"], found["ffprobe"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", default=str(HERE / "input"))
    parser.add_argument("--work", default=str(HERE / "work" / "generated"))
    parser.add_argument("--output", type=Path, default=HERE / "results.generated.json")
    parser.add_argument("--model", default="small")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    out = args.output.resolve()
    if out == (HERE / "results.json").resolve():
        parser.error("results.json is reserved for human review; choose a generated output path")
    work_dir = Path(args.work).resolve()
    if work_dir == (HERE / "work").resolve():
        parser.error("work/ holds reviewed evidence; choose a separate work directory")
    if out.is_file() and (HERE / "results.json").is_file() and out.samefile(HERE / "results.json"):
        parser.error("output aliases the human-reviewed results.json")
    ffmpeg, ffprobe = resolve_tools()  # 媒体缺失时可以为空,只影响 needs_input 条目的 tool_status
    work_dir.mkdir(parents=True, exist_ok=True)
    inputs_dir = Path(args.inputs)
    results = {"generated_at": dt.datetime.now().isoformat(timespec="seconds"),
               "model_size": args.model, "inputs_dir": str(inputs_dir), "items": []}
    for vid in VIDEO_IDS:
        print(f"[{vid}] processing...", file=sys.stderr)
        results["items"].append(process_video(vid, inputs_dir, work_dir, args.model,
                                              ffprobe, ffmpeg, args.force))
    for nid in IMAGE_NOTE_IDS:
        results["items"].append(register_image_note(nid))
    out.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"results -> {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
