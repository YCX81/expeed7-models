# SPDX-License-Identifier: GPL-3.0-only
"""Render the same reviewed evidence in both languages, without inferring missing tests."""
from .metadata import ROOT, CAPS, check_id, directory, https, read, text
from .targets import coverage
from .zsp import MODELS, require
import re

STAGES = ("offline", "simulation", "load_rollback", "field_tracking")
SWITCH = ("hot_switch", "cold_attach", "bad_input_clean", "exclusive_gate", "removal", "format")
AF = ("manual_eye", "occlusion", "cold_detection")
HUD = ("menu", "hot_hud", "cold_hud")
FIELDS = STAGES + SWITCH + AF + HUD
STATUS = {
    "pass": ("Pass", "通过"),
    "partial": ("Partial", "部分"),
    "fail": ("Fail", "失败"),
    "untested": ("—", "—"),
    "na": ("N/A", "不适用"),
}
SUPPORT = {"bh02d", "min_eye_px_2", "rank_sidecar"}


def validate_record(r, targets):
    require(
        set(r)
        == {
            "target",
            "subject",
            "layout",
            "revision",
            "runtime",
            "slot",
            "media",
            "features",
            "results",
            "source",
            "en",
            "zh",
        },
        "unknown or missing record field",
    )
    require(r["target"] in targets, "unregistered target")
    check_id(r["subject"])
    require(
        r["layout"] in MODELS and r["layout"] in targets[r["target"]]["layouts"], "unknown layout"
    )
    for key in ("runtime", "revision", "slot", "media", "en", "zh"):
        require(
            text(r[key]) and not any(x in r[key] for x in ("|", "\n", "\r", "<", ">")),
            "invalid table cell",
        )
    https(r["source"])
    require(
        isinstance(r["results"], dict)
        and set(r["results"]) <= set(FIELDS)
        and r["results"]
        and set(r["results"].values()) <= STATUS.keys(),
        "invalid evidence field or status",
    )
    features = r["features"]
    require(
        isinstance(features, dict)
        and features.keys() <= CAPS
        and set(features.values()) <= {"present", "absent", "unknown"},
        "invalid feature",
    )
    if r["results"].get("field_tracking") == "pass":
        require(r["revision"] != "pending", "field evidence requires version")


def level(r):
    # This floor only applies to the FurryKON 754 profile.
    if (r["subject"], r["layout"]) != ("ye602a.furrykon", "pcnnp754-v1"):
        return "—"
    f = r["features"]
    if any(f.get(k) == "absent" for k in SUPPORT):
        return "Load-only / Degraded"
    have = {k for k in f if f[k] == "present"}
    if not SUPPORT <= have:
        return "—"
    return coverage(SUPPORT, CAPS - SUPPORT, have)


def records(targets, root=ROOT / "records"):
    rows, seen = [], set()
    for file in sorted(directory(root)):
        require(re.fullmatch("[a-z0-9-]+[.]json", file), "invalid evidence filename")
        r = read(root / file)
        validate_record(r, targets)
        key = tuple(
            r[k] for k in ("target", "subject", "layout", "revision", "runtime", "slot", "media")
        )
        require(key not in seen, "duplicate evidence row")
        seen.add(key)
        rows.append((file, r))
    return rows


def render(targets, rows, zh=False):
    def tr(en, cn):
        return cn if zh else en

    def table(header, data):
        lines.extend(["", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)])
        for cells in data:
            lines.append("| " + " | ".join(cells) + " |")

    lines = [
        tr("# Camera compatibility", "# 机型兼容性"),
        "",
        tr(
            "[简体中文](MATRIX.zh-CN.md) · [Submission guide](CONTRIBUTING.md)",
            "[English](MATRIX.md) · [投稿规范](CONTRIBUTING.zh-CN.md)",
        ),
        "",
        tr(
            "Generated from target profiles and individual reports. A dash means unverified. "
            "Tests on another loader do not establish ZSP2 support. No camera is cleared for deployment here.",
            "由机型配置与单项记录生成。横线表示尚未验证。其他加载器的实测结果不能证明 ZSP2 兼容性。当前没有开放实机部署。",
        ),
        "",
        tr("## SDK export", "## SDK 导出范围"),
        "",
        tr(
            "Recovery describes the loader mechanism. On-camera load + rollback records hardware tests for each revision.",
            "恢复方式描述加载器的设计。各版本的“实机加载与回退”只记录机身测试，模拟器结果单列。",
        ),
    ]
    table(
        tr(
            ["Target", "Camera", "Firmware", "Runtime", "Output", "Recovery", "Evidence"],
            ["机型配置", "机身", "固件", "运行环境", "输出", "恢复方式", "证据"],
        ),
        (
            [
                f"[{key}](targets/{key}.json)",
                t["camera"],
                t["firmware"],
                t["runtime"],
                tr("Lab only", "仅实验目录") if t["status"] == "lab" else tr("Report only", "仅记录"),
                (
                    {"cold-boot": "冷启", "unknown": "未核实", "runtime": "运行时"}[t["recovery"]]
                    if zh
                    else t["recovery"]
                ),
                f"[{tr('Source', '来源')}]({t['evidence']})",
            ]
            for key, t in sorted(targets.items())
        ),
    )
    lines.extend(
        [
            "",
            tr("## Evidence by revision", "## 按版本核对验证结果"),
            "",
            tr(
                "Feature tiers describe the declared AF stack only. Open each row for its original scope. "
                "Field results never transfer between versions.",
                "能力档只说明配套功能。每条记录均链接原始证据，实拍结论不跨版本继承。",
            ),
        ]
    )

    def checks(row, fields):
        return [STATUS[row["results"].get(k, "untested")][zh] for k in fields]

    def link(i, f):
        return f"[{i}](records/{f})"

    table(
        tr(
            [
                "ID",
                "Target",
                "Subject · layout",
                "Revision",
                "Runtime",
                "Features",
                "Offline",
                "Simulation",
                "On-camera load + rollback",
                "Field AF",
            ],
            ["编号", "机型", "主体 · 布局", "版本", "运行环境", "功能覆盖", "离线", "仿真", "实机加载与回退", "实拍追焦"],
        ),
        (
            [
                link(i, f),
                r["target"],
                r["subject"] + " · " + r["layout"],
                r["revision"],
                r["runtime"],
                level(r),
                *checks(r, STAGES),
            ]
            for i, (f, r) in enumerate(rows, 1)
        ),
    )
    lines.extend(
        [
            "",
            tr(
                "Only rows with reported details are shown below. Feature flags describe the specific runtime above.",
                "以下分表仅显示有细项记录的行。功能按上表中的具体运行环境记录。",
            ),
            "",
            tr("## AF feature reports", "## AF 功能记录"),
        ]
    )
    features = ("bh02d", "min_eye_px_2", "rank_sidecar", "coproc_top32", "dynamic_roi", "hud_icon")
    labels = {"present": tr("Yes", "有"), "absent": tr("No", "无"), "unknown": "—"}
    table(
        ["ID", "BH-02d", "2 px", "RANK", "Top-32", "ROI", "HUD"],
        (
            [str(i), *[labels[r["features"].get(k, "unknown")] for k in features]]
            for i, (_, r) in enumerate(rows, 1)
            if r["features"]
        ),
    )
    lines.extend(["", tr("## Switching and media", "## 切换与介质")])
    table(
        tr(
            [
                "ID",
                "Slot · card",
                "Hot",
                "Cold",
                "Bad input clean",
                "Exclusive gate",
                "Removal",
                "Format",
            ],
            ["编号", "卡槽 · 介质", "热切", "冷启挂载", "坏输入无污染", "独占门控", "拔卡", "格式化"],
        ),
        (
            [str(i), r["slot"] + " · " + r["media"], *checks(r, SWITCH)]
            for i, (_, r) in enumerate(rows, 1)
            if set(r["results"]).intersection(SWITCH)
        ),
    )
    lines.extend(["", tr("## Eye tracking and display", "## 眼部追踪与显示")])
    table(
        tr(
            ["ID", "Manual eyes", "Occlusion", "Cold AF", "Menu", "Hot HUD", "Cold HUD"],
            ["编号", "手动切眼", "遮挡防重叠", "冷启侦测", "菜单", "热切图标", "冷启图标"],
        ),
        (
            [str(i), *checks(r, AF + HUD)]
            for i, (_, r) in enumerate(rows, 1)
            if set(r["results"]).intersection(AF + HUD)
        ),
    )
    lines.extend(["", tr("## What was tested", "## 证据与边界"), ""])
    for i, (_, r) in enumerate(rows, 1):
        lines.append(f"{i}. [{r['runtime']}]({r['source']}) · {r['zh' if zh else 'en']}")
    return "\n".join(lines) + "\n"
