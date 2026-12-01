#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synthesize cross-dialect Hakka overview, sound-law matrices, and exception summaries.

Reads `dialects.json`, `profiles/*.md`, and `eval/*.json` / `eval/*.exceptions.tsv`
to generate `synthesis/overview.md` and `synthesis/sound_laws.md`.
"""

import csv
import json
import re
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def compact_dist(dist_str: str, max_items: int = 2) -> str:
    """Shorten profile cell distribution (`1` 543 (86%), ...) into a compact cell string."""
    matches = re.findall(r"`([^`]+)`\s+(\d+)\s+\((\d+%)\)", dist_str)
    if not matches:
        return dist_str.strip()
    parts = [f"`{val}` {pct}" for val, _, pct in matches[:max_items]]
    return " / ".join(parts)


def parse_profile(path: Path) -> dict:
    """Extract metadata, tone/initial/16-she tables, and 文白 split counts from profile MD."""
    text = path.read_text(encoding="utf-8")
    data = {
        "rows_loaded": "",
        "em_aligned": "",
        "uniq_chars": "",
        "positions": "",
        "oracle1": "",
        "oracle2": "",
        "tone_reg": "",
        "n_initials": "",
        "n_tones": "",
        "n_finals": "",
        "stop_coda_note": "",
        "warnings": [],
        "tones": {},
        "initials": {},
        "finals": {},
        "splits": [],
    }

    m = re.search(r"\*\*Rows loaded\*\*:\s*([\d,]+)\s*\|\s*\*\*EM-aligned to Guangyun\*\*:\s*([\d,]+)\s*\(([\d,]+)\s+unique chars,\s*([\d,]+)", text)
    if m:
        data["rows_loaded"], data["em_aligned"], data["uniq_chars"], data["positions"] = m.groups()

    m = re.search(r"Top-1\s*=\s*\*\*([\d.]+%)\*\*,\s*Top-2\s*=\s*\*\*([\d.]+%)\*\*\s*\|\s*\*\*Tone regularity.*?:\s*\*\*([\d.]+%)\*\*", text)
    if m:
        data["oracle1"], data["oracle2"], data["tone_reg"] = m.groups()

    for key, label in (("n_initials", "Initials"), ("n_tones", "Tones"), ("n_finals", "Finals")):
        km = re.search(rf"\*\*{label}\s*\((\d+)\)\*\*:", text)
        if km:
            data[key] = km.group(1)

    m = re.search(r"\*\*Detected checked-coda pairing\*\*:\s*(.+)", text)
    if m:
        raw_pair = m.group(1).split("(")[0].strip().rstrip(".")
        data["stop_coda_note"] = "無（無入聲／未配對）" if raw_pair.startswith("None") else raw_pair

    for wm in re.finditer(r"^- \*\*(?:Data|Regularity) warning\*\*:\s*(.+)$", text, flags=re.M):
        data["warnings"].append(wm.group(1).strip())

    section = None
    cur_she = None
    last_fin_ctx = None
    for line in text.splitlines():
        if line.startswith("## 2. "):
            section = "tone"
            continue
        if line.startswith("## 3. "):
            section = "ini"
            continue
        if line.startswith("## 4. "):
            section = "fin"
            continue
        if line.startswith("## 5. "):
            section = "splits"
            continue
        if line.startswith("## "):
            section = None
            continue

        if section == "fin" and line.startswith("### "):
            cur_she = line[4:].strip().rstrip("攝")
            last_fin_ctx = None
            continue

        if not line.startswith("|") or line.startswith("|---") or line.startswith("| 聲 |") or line.startswith("| 組 |") or line.startswith("| 等 |") or line.startswith("| Dim |"):
            continue

        cols = [c.strip() for c in line.strip("|").split("|")]
        if section == "tone" and len(cols) == 4:
            diao, qz, n, dist = cols
            data["tones"][(diao, qz)] = (int(n), dist)
        elif section == "ini" and len(cols) == 5:
            _, mu, ctx, n, dist = cols
            mu_clean = mu.rstrip("母")
            data["initials"][(mu_clean, ctx)] = (int(n), dist)
        elif section == "fin" and len(cols) == 5 and cur_she:
            deng, hu, gcat, n, dist = cols
            if deng.startswith("↳"):
                sub = deng.lstrip("↳").strip().strip("`")
                if last_fin_ctx:
                    key = (cur_she, last_fin_ctx[0], last_fin_ctx[1], last_fin_ctx[2], sub)
                    data["finals"][key] = (int(n), dist)
            else:
                last_fin_ctx = (deng, hu, gcat)
                data["finals"][(cur_she, deng, hu, gcat, "")] = (int(n), dist)
        elif section == "splits" and len(cols) == 3:
            dim, ctx, desc = cols
            data["splits"].append((dim, ctx, desc))

    return data


def count_exception_types(exc_path: Path) -> tuple[int, Counter, Counter]:
    """Count exception rows by diff tag and 攝 from an exported exceptions TSV."""
    if not exc_path.exists():
        return 0, Counter(), Counter()
    total = 0
    diff_cnt = Counter()
    she_cnt = Counter()
    with exc_path.open(encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f, delimiter="\t")
        for row in rd:
            total += 1
            tag = (row.get("差異類型") or "").strip() or "文白交叉錯配"
            diff_cnt[tag] += 1
            she_cnt[(row.get("攝") or "").strip()] += 1
    return total, diff_cnt, she_cnt


def build_overview(reg: dict, profiles: dict, evals: dict) -> str:
    lines = [
        "# 客家十點《切韻》推導與實證全景總覽\n",
        "本報告由 `scripts/synthesize.py` 自動彙總 `profiles/*.md` 與 `eval/*.json` 產生，所有數字均取自對 [`Hakka-Char-Tables`](../Hakka-Char-Tables/) 的實測。\n",
        "## 1. 十點全景記分板\n",
        "| 方言點 | 片區 | 狀態 | EM對齊 / 字數 | 聲·韻·調 | Oracle Top-1 / 2 | 調類規律 | 推導LOC | 全字表 文 / 文∪白 (5折) | Strict 1對1 (聲 / 韻 / 調) | 例外數 |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for d in reg["dialects"]:
        slug = d["slug"]
        p = profiles.get(slug, {})
        ev = evals.get(slug)
        em_str = f"{p.get('em_aligned', '-')}/{p.get('uniq_chars', '-')}"
        inv_str = f"{p.get('n_initials', '-')}/{p.get('n_finals', '-')}/{p.get('n_tones', '-')}"
        ora_str = f"{p.get('oracle1', '-')} / {p.get('oracle2', '-')}"
        treg = p.get("tone_reg", "-")
        if ev:
            a = ev["eval"]["allChars"]
            s = ev["eval"]["strict1to1"]
            h = ev.get("heldoutFold0", {}).get("allChars", {})
            exc_n, _, _ = count_exception_types(REPO_ROOT / "eval" / f"{slug}.exceptions.tsv")
            status_badge = f"已建 (`{d['upstreamId'] or d['schemaId']}`)"
            loc = str(ev.get("effectiveLines", "-"))
            all_str = f"{a['layer1Pct']}% / **{a['unionPct']}%** ({h.get('unionPct', '-')}%)"
            s11_str = f"{s['iniPct']}% / {s['finPct']}% / {s['tonePct']}%"
            exc_str = str(exc_n)
        else:
            status_badge = "待建規則"
            loc = all_str = s11_str = exc_str = "—"

        lines.append(
            f"| **{d['name']}** (`{slug}`) | {d['subgroup']} | {status_badge} | {em_str} | {inv_str} | {ora_str} | {treg} | {loc} | {all_str} | {s11_str} | {exc_str} |"
        )

    lines.append("\n## 2. 已建推導器深度診斷與例外分佈\n")
    for d in reg["dialects"]:
        slug = d["slug"]
        ev = evals.get(slug)
        if not ev:
            continue
        exc_path = REPO_ROOT / "eval" / f"{slug}.exceptions.tsv"
        exc_n, diff_cnt, _ = count_exception_types(exc_path)
        lines.append(f"### {d['name']}（`schemas/{slug}.js`）\n")
        lines.append(f"- **評測選項**: `{json.dumps(ev.get('options', {}), ensure_ascii=False)}` | **Strict 1-to-1 樣本數**: {ev['eval']['strict1to1']['n']} | **例外字數**: {exc_n}")
        if diff_cnt:
            diff_summary = ", ".join(f"{k}:{v}" for k, v in diff_cnt.most_common())
            lines.append(f"- **例外差異類型分佈**: {diff_summary}")
        she_cells = [f"{x['she']} {x['finPct']}%/{x['wholePct']}%" for x in ev["eval"]["perShe"]]
        lines.append("- **分十六攝精度 (韻母% / 整音節%)**: " + " | ".join(she_cells))

        for label, key in (("Top 聲母殘差", "topInitialResiduals"), ("Top 韻母殘差", "topFinalResiduals"), ("Top 聲調殘差", "topToneResiduals")):
            items = ev["eval"].get(key, [])
            if items:
                formatted = "; ".join(f"[{cnt}] {desc}" for desc, cnt in items[:6])
                lines.append(f"- **{label}**: {formatted}")
        lines.append("")

    pending = [d for d in reg["dialects"] if d["slug"] not in evals and d["slug"] in profiles]
    if pending:
        lines.append("## 3. 待建方言點畫像預警與文白候選 Splits\n")
        for d in pending:
            slug = d["slug"]
            p = profiles[slug]
            lines.append(f"### {d['name']}（`{slug}`）\n")
            lines.append(f"- **入聲韻尾偵測**: {p.get('stop_coda_note', '-')}")
            for w in p.get("warnings", []):
                lines.append(f"- **預警**: {w}")
            splits = p.get("splits", [])
            if splits:
                top_splits = "; ".join(f"{dim}/{ctx}: {desc}" for dim, ctx, desc in splits[:8])
                lines.append(f"- **Top 候選層次／分叉點（共 {len(splits)} 處）**: {top_splits}")
            lines.append("")

    return "\n".join(lines)


def build_sound_laws(reg: dict, profiles: dict) -> str:
    dialects = reg["dialects"]
    hdr_names = " | ".join(d["name"].replace("（", "(").replace("）", ")") for d in dialects)
    sep = "|---" * (len(dialects) + 1) + "|"

    lines = [
        "# 客家十點中古→現代演變規律總矩陣\n",
        "本表直接由各點 [語音畫像](../profiles/) 自動抽取，橫向對照《廣韻》四聲清濁、代表聲母與核心韻攝在十個客家方言點（粵臺梅惠 9 點 ＋ 汀州長汀 1 點）的主反射。\n",
        "## A. 調類演變總矩陣（`聲 × 清濁`）\n",
        f"| 中古調類 | {hdr_names} |",
        sep,
    ]

    for diao in ("平", "上", "去", "入"):
        for qz in ("全清", "次清", "全濁", "次濁"):
            row = [f"**{diao}·{qz}**"]
            for d in dialects:
                cell = profiles.get(d["slug"], {}).get("tones", {}).get((diao, qz))
                row.append(compact_dist(cell[1], 2) if cell else "—")
            lines.append("| " + " | ".join(row) + " |")

    ini_probes = [
        ("幫母 Non-C (重脣)", ("幫", "非C類")),
        ("幫母 C 類 (輕脣化)", ("幫", "C類")),
        ("滂母 Non-C", ("滂", "非C類")),
        ("並母 Non-C (濁塞送氣)", ("並", "非C類")),
        ("並母 C 類", ("並", "C類")),
        ("明母 C 類 (微母)", ("明", "C類")),
        ("透母", ("透", "all")),
        ("定母", ("定", "all")),
        ("泥母一等", ("泥", "一等")),
        ("泥母四等", ("泥", "四等")),
        ("孃母三等", ("孃", "三等")),
        ("來母一二等", ("來", "一二等")),
        ("來母三四等", ("來", "三四等")),
        ("精母 / 清母", ("清", "all")),
        ("從母", ("從", "all")),
        ("邪母", ("邪", "all")),
        ("知母三等 / 莊母", ("知", "三等")),
        ("章母", ("章", "all")),
        ("昌母 / 書母", ("書", "all")),
        ("見母開一", ("見", "開一")),
        ("見母開三 (顎化)", ("見", "開三")),
        ("溪母開三", ("溪", "開三")),
        ("羣母開三", ("羣", "開三")),
        ("疑母開三", ("疑", "開三")),
        ("曉母開三", ("曉", "開三")),
        ("曉母合一", ("曉", "合一")),
        ("匣母開一", ("匣", "開一")),
        ("匣母合一", ("匣", "合一")),
        ("日母三四等", ("日", "三四等")),
        ("影母合三", ("影", "合三")),
    ]

    lines.extend([
        "\n## B. 關鍵聲母演變總矩陣\n",
        f"| 中古聲母條件 | {hdr_names} |",
        sep,
    ])
    for label, key in ini_probes:
        row = [f"**{label}**"]
        for d in dialects:
            cell = profiles.get(d["slug"], {}).get("initials", {}).get(key)
            row.append(compact_dist(cell[1], 2) if cell else "—")
        lines.append("| " + " | ".join(row) + " |")

    fin_probes = [
        ("通一 端精來泥", ("通", "一等", "中立", "端精來泥日以", "")),
        ("通三 知莊章", ("通", "三等", "中立", "知莊章", "")),
        ("通三 見影", ("通", "三等", "中立", "見影組", "")),
        ("江二 見影", ("江", "二等", "中立", "見影組", "")),
        ("止開三 知莊章", ("止", "三等", "開", "知莊章", "")),
        ("止開三 精組", ("止", "三等", "開", "端精來泥日以", "")),
        ("遇一 端精來", ("遇", "一等", "中立", "端精來泥日以", "")),
        ("遇三開 知莊章 (魚)", ("遇", "三等", "開", "知莊章", "")),
        ("遇三合 見影 (虞為主)", ("遇", "三等", "合", "見影組", "")),
        ("蟹開一 端精來", ("蟹", "一等", "開", "端精來泥日以", "")),
        ("蟹開二 見影", ("蟹", "二等", "開", "見影組", "")),
        ("臻開一 見影", ("臻", "一等", "開", "見影組", "")),
        ("臻合一 端精來", ("臻", "一等", "合", "端精來泥日以", "")),
        ("山開一 端精來", ("山", "一等", "開", "端精來泥日以", "")),
        ("山開四 端精來", ("山", "四等", "開", "端精來泥日以", "")),
        ("山合一 端精來", ("山", "一等", "合", "端精來泥日以", "")),
        ("效開一 端精來", ("效", "一等", "開", "端精來泥日以", "")),
        ("效開三 見影", ("效", "三等", "開", "見影組", "")),
        ("果開一 見影", ("果", "一等", "開", "見影組", "")),
        ("宕開一 端精來", ("宕", "一等", "開", "端精來泥日以", "")),
        ("宕開三 端精來", ("宕", "三等", "開", "端精來泥日以", "")),
        ("梗開二 見影", ("梗", "二等", "開", "見影組", "")),
        ("梗開三 見影", ("梗", "三等", "開", "見影組", "")),
        ("曾開一 端精來", ("曾", "一等", "開", "端精來泥日以", "")),
        ("流一 端精來", ("流", "一等", "中立", "端精來泥日以", "")),
        ("流三 見影", ("流", "三等", "中立", "見影組", "")),
        ("深開三 見影", ("深", "三等", "開", "見影組", "")),
        ("咸開一 端精來", ("咸", "一等", "開", "端精來泥日以", "")),
    ]

    lines.extend([
        "\n## C. 核心韻攝演變總矩陣（含舒／入正規化主元音對照）\n",
        "> 註：有 `-b/-d/-g` 塞音尾者已於 Section 4 還原為對應鼻尾；長汀無入聲塞尾，其「入聲」分流見 [changting.md](../profiles/changting.md)。\n",
        f"| 中古韻攝條件 | {hdr_names} |",
        sep,
    ])
    for label, key in fin_probes:
        row = [f"**{label}**"]
        for d in dialects:
            fmap = profiles.get(d["slug"], {}).get("finals", {})
            cell = fmap.get(key)
            if not cell and key[4]:
                # fallback without sub-rhyme filter
                cell = fmap.get((key[0], key[1], key[2], key[3], ""))
            row.append(compact_dist(cell[1], 2) if cell else "—")
        lines.append("| " + " | ".join(row) + " |")

    return "\n".join(lines) + "\n"


def main() -> None:
    reg = json.loads((REPO_ROOT / "dialects.json").read_text(encoding="utf-8"))
    profiles = {}
    evals = {}

    for d in reg["dialects"]:
        slug = d["slug"]
        p_path = REPO_ROOT / "profiles" / f"{slug}.md"
        if p_path.exists():
            profiles[slug] = parse_profile(p_path)
        e_path = REPO_ROOT / "eval" / f"{slug}.json"
        if e_path.exists():
            evals[slug] = json.loads(e_path.read_text(encoding="utf-8"))

    syn_dir = REPO_ROOT / "synthesis"
    syn_dir.mkdir(parents=True, exist_ok=True)
    (syn_dir / "overview.md").write_text(build_overview(reg, profiles, evals), encoding="utf-8", newline="\n")
    (syn_dir / "sound_laws.md").write_text(build_sound_laws(reg, profiles), encoding="utf-8", newline="\n")
    print(f"[ok] Generated synthesis/overview.md and synthesis/sound_laws.md ({len(profiles)} profiles, {len(evals)} evals).")


if __name__ == "__main__":
    main()
