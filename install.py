#!/usr/bin/env python3
"""Local Codex installer. No network calls, dependencies or telemetry."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

SOURCE = Path(__file__).resolve().parent / "skills" / "predict"
TARGET = Path.home() / ".agents" / "skills" / "predict"
HOME = Path(os.getenv("CODEX_HOME") or (Path.home() / ".codex")).expanduser()
DOC = HOME / "AGENTS.md"
FILES = ("SKILL.md", "agents/openai.yaml", "references/ledger.md",
         "references/audit.md", "scripts/ledger.py")
RECEIPT = ".predict-install.json"
START = "<!-- predict-skill:begin -->"
END = "<!-- predict-skill:end -->"
RULE = ("用户消息以独立的 /预测 开头（后接空白、冒号或结尾）时，"
        "读取并使用 $predict（~/.agents/skills/predict/SKILL.md），"
        "将余文作为请求。仅引用或讨论命令时除外。")
BLOCK = ("\n\n" + START + "\n" + RULE + "\n" + END + "\n").encode("utf-8")


def check(test, error):
    if not test:
        raise ValueError(error)


def manifest(base):
    result = {}
    for name in FILES:
        p = base / name
        check(p.is_file() and not p.is_symlink(), f"缺少常规文件 {p}")
        result[name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return result


def installed():
    check(not TARGET.is_symlink(), f"请先检查符号链接 {TARGET}")
    if not TARGET.exists():
        return None
    receipt = TARGET / RECEIPT
    check(receipt.is_file() and not receipt.is_symlink(), f"已有其他安装，已保留 {TARGET}")
    paths = set()
    for name in (*FILES, RECEIPT):
        paths.add(Path(name))
        paths.update(Path(name).parents)
    for p in TARGET.rglob("*"):
        check(not p.is_symlink() and p.relative_to(TARGET) in paths, f"发现额外文件，已保留 {p}")
    info = json.loads(receipt.read_text(encoding="utf-8"))
    check(isinstance(info, dict) and info.get("files") == manifest(TARGET),
          "安装内容有改动，停止以保护你的修改")
    return info


def alias_text():
    check(not DOC.is_symlink(), f"请先检查符号链接 {DOC}")
    raw = DOC.read_bytes() if DOC.exists() else b""
    text = raw.decode("utf-8")
    if START in text or END in text:
        check(raw.count(BLOCK) == text.count(START) == text.count(END) == 1,
              "已有 /预测 规则被改动，请手动检查后重试")
    return raw


def write_doc(before, after):
    if before == after:
        return
    DOC.parent.mkdir(parents=True, exist_ok=True)
    check(alias_text() == before, "AGENTS.md 同时被修改，请重试")
    with tempfile.TemporaryDirectory(dir=DOC.parent) as folder:
        staged = Path(folder) / "AGENTS.md"
        staged.write_bytes(after)
        if DOC.exists():
            shutil.copymode(DOC, staged)
        staged.replace(DOC)


def run(args):
    current = installed()
    if args.uninstall and not current:
        print("没有本脚本安装的预测skill")
        return
    use_alias = args.alias or bool(current and current.get("alias"))
    if use_alias and not args.uninstall:
        override = HOME / "AGENTS.override.md"
        check(not override.is_file() or not override.read_bytes().strip(),
              "全局 AGENTS.override.md 已启用。请不带 --alias 安装，再手动加入 README 的规则")
    before = alias_text() if use_alias else b""
    if args.uninstall:
        if current.get("alias"):
            after = before.replace(BLOCK, b"")
            if not after and current.get("created_doc") and before:
                DOC.unlink()
            else:
                write_doc(before, after)
        shutil.rmtree(TARGET)
        print("已移除预测skill 及本脚本添加的规则")
        return
    expected = manifest(SOURCE)
    if args.check:
        check(current and current["files"] == expected, "尚未安装此版本")
        check(not use_alias or BLOCK in before, "未检测到前缀规则")
        print("文件校验通过", TARGET, "含 /预测 规则" if use_alias else "")
        return
    alternate = HOME / "skills" / "predict"
    check(not alternate.exists() or alternate.resolve() == TARGET.resolve(),
          f"另有同名技能 {alternate}，未重复安装")
    after = before
    if use_alias and BLOCK not in before:
        check("/预测".encode() not in before, "已有 /预测 相关指令，请核对或不带 --alias 安装")
        after += BLOCK
    info = {"files": expected, "alias": use_alias,
            "created_doc": use_alias and ((current or {}).get("created_doc") or not DOC.exists())}
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    if current != info:
        with tempfile.TemporaryDirectory(dir=TARGET.parent) as folder:
            stage = Path(folder) / "predict"
            backup = Path(folder) / "previous"
            for name in FILES:
                (stage / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(SOURCE / name, stage / name)
            (stage / RECEIPT).write_text(json.dumps(info, sort_keys=True), encoding="utf-8")
            if current:
                TARGET.rename(backup)
            try:
                stage.rename(TARGET)
                write_doc(before, after)
            except Exception:
                if TARGET.exists() and not stage.exists():
                    shutil.rmtree(TARGET)
                if current:
                    backup.rename(TARGET)
                raise
    else:
        write_doc(before, after)
    print("已安装", TARGET)
    if use_alias:
        print("/预测 规则", DOC)
    print("请在新会话使用。也可显式调用 $predict。")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--alias", action="store_true", help="在全局 AGENTS.md 增加 /预测 前缀规则")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--uninstall", action="store_true", help="移除由本安装器管理的文件")
    group.add_argument("--check", action="store_true", help="检查文件与可选前缀，不写入")
    try:
        run(p.parse_args())
    except (OSError, ValueError) as exc:
        p.error(str(exc))
