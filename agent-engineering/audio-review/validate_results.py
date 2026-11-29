"""results.json 终检:可解析、五条齐全、分段排序且在媒体时长内、证据文件可打开。"""
import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--results", type=Path, default=HERE / "results.json")
parser.add_argument("--require-reviewed", action="store_true")
args = parser.parse_args()
data = json.loads(args.results.read_text(encoding="utf-8"))
items = data["items"]
problems = []
expected = {"V1": "transcribed", "V2": "transcribed", "V4": "transcribed",
            "N3": "registered_image_text", "N5": "registered_image_text"}
if len(items) != len(expected) or {item["id"] for item in items} != set(expected):
    sys.exit("Expected exactly one of each source: V1, V2, V4, N3, N5")

for it in items:
    vid = it["id"]
    status = it["status"]
    print(f"[{vid}] status={status}")
    if status != expected[vid]:
        problems.append(f"{vid}: expected {expected[vid]}, got {status}")
    if status == "transcribed":
        trans = it["transcription"]
        segs_path = Path(trans["segments_path"])
        assert segs_path.is_file(), f"{vid}: segments file missing"
        segs = json.loads(segs_path.read_text(encoding="utf-8"))["segments"]
        assert trans["segment_count"] == len(segs), f"{vid}: segment_count mismatch"
        # 分段按时间排序且位于媒体时长内
        media_dur = float(it["tracks"]["format_duration_s"])
        prev_end = -1.0
        for s in segs:
            if s["start"] < prev_end:
                problems.append(f"{vid}: segments not sorted at {s['start']}")
            if (not all(math.isfinite(v) for v in (media_dur, s["start"], s["end"]))
                    or not 0 <= s["start"] < s["end"] <= media_dur + 0.5):
                problems.append(f"{vid}: segment [{s['start']},{s['end']}] outside media {media_dur}s")
            prev_end = s["end"]
        sc = it["spotcheck"]
        if args.require_reviewed and sc["relistened"] is not True:
            problems.append(f"{vid}: human relistening is required")
        if sc["relistened"] is True and "未复听" in it.get("evidence_marker", ""):
            print("  legacy label disagrees with spotcheck.relistened; using the review flag")
        n_hits = sum(len(v) for v in sc["term_hits"].values())
        print(f"  lang={trans['language']} segments={len(segs)} duration={media_dur}s "
              f"term_hits={n_hits} relistened={sc['relistened']}")
        print(f"  evidence: {it['media']} sha={it['media_sha256'][:16]}...")
        assert Path(it["media"]).is_file(), f"{vid}: media file missing"
        assert Path(trans["segments_path"]).is_file(), f"{vid}: segments_path missing"
    elif status == "registered_image_text":
        marker = it.get("evidence_marker", "")
        print(f"  {marker}; platform_type={it.get('platform_type_verified')}")
    elif status == "needs_input":
        print(f"  expected_file={it.get('expected_file')}")
        problems.append(f"{vid}: still needs_input")
    else:
        problems.append(f"{vid}: unexpected status {status}")

# 图文证据文件可打开
for note in ("n3-note-body.txt", "n5-note-body.txt"):
    p = HERE / note
    assert p.is_file() and p.stat().st_size > 1000, f"{note}: missing or too small"
    print(f"[{note}] openable, {p.stat().st_size} bytes")

if problems:
    print("\nPROBLEMS:")
    for p in problems:
        print(" -", p)
    sys.exit(1)
print("\nVALIDATION_OK")
