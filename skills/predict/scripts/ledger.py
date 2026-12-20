#!/usr/bin/env python3
"""Small, offline evidence ledger. Uses only Python 3.9+ standard library."""
import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(row, required, optional=""):
    require(isinstance(row, dict), "需要一个 JSON 对象")
    missing = set(required.split()) - row.keys()
    extra = row.keys() - set((required + " " + optional).split())
    require(not missing and not extra, f"缺字段 {sorted(missing)}，多字段 {sorted(extra)}")


def string(value):
    require(isinstance(value, str) and value and value.strip() == value
            and len(value.splitlines()) == 1, f"请使用非空单行文本 {str(value)[:60]}")
    return value


def instant(value):
    stamp = dt.datetime.fromisoformat(string(value).replace("Z", "+00:00"))
    require(stamp.tzinfo is not None, f"时间须带时区 {value}")
    return stamp


def index(rows):
    require(isinstance(rows, list), "需要记录数组")
    items = {}
    for row in rows:
        require(isinstance(row, dict), "记录须为对象")
        key = string(row.get("id"))
        require(re.fullmatch(r"[A-Za-z0-9_-]+", key), "编号只用字母、数字、连字符、下划线")
        require(key not in items, f"编号重复 {key}")
        items[key] = row
    return items


def validate(case):
    fields(case, "question as_of due evidence claims")
    string(case["question"])
    cutoff = instant(case["as_of"])
    require(cutoff < instant(case["due"]), "预测的信息截止时间必须早于验收期限")
    evidence, claims = index(case["evidence"]), index(case["claims"])
    require(claims, "至少需要一个可核验命题")
    require(not evidence.keys() & claims.keys(), "证据和命题编号不能重名")
    for key, item in evidence.items():
        fields(item, "id origin known where fact")
        for k in ("origin", "where", "fact"):
            string(item[k])
        require(instant(item["known"]) <= cutoff, f"{key} 晚于信息截止时间，请另存为更新")
    for key, claim in claims.items():
        fields(claim, "id test pro con call change", "p")
        for k in ("test", "call", "change"):
            string(claim[k])
        for side in ("pro", "con"):
            require(isinstance(claim[side], list) and all(isinstance(i, str) for i in claim[side]),
                    f"{key} {side} 应是证据编号数组")
        refs = claim["pro"] + claim["con"]
        require(len(refs) == len(set(refs)), f"{key} 证据重复或正反冲突，请拆分观察")
        require(set(refs) <= evidence.keys(), f"{key} 无效引用 {sorted(set(refs)-evidence.keys())}")
        if "p" in claim:
            p = claim["p"]
            require(type(p) in (int, float) and 0 <= p <= 1, f"{key} p 取 0 至 1")
            require(refs, f"{key} 缺少估计依据")
    return evidence, claims


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def load(path):
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), "JSON 中有重复字段")
        return dict(pairs)
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def read_case(path, frozen=False):
    data = load(path)
    if isinstance(data, dict) and "snapshot" in data:
        fields(data, "snapshot sha256")
        require(digest(data["snapshot"]) == data["sha256"], "快照校验失败")
        data = data["snapshot"]
    else:
        require(not frozen, "复盘须使用 freeze 封存的旧版")
    validate(data)
    return data


def freeze(case, path):
    validate(case)
    obj = {"snapshot": case, "sha256": digest(case)}
    raw = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
    with Path(path).open("x", encoding="utf-8") as out:
        out.write(raw)
    return "已另存快照 " + obj["sha256"]


def lookup(case, ids):
    evidence, _ = validate(case)
    missing = set(ids) - evidence.keys()
    require(not missing, f"找不到证据 {sorted(missing)}")
    return "\n".join(f'{k} [{e["origin"]}] {e["fact"]} · {e["known"]} · {e["where"]}'
                     for k in dict.fromkeys(ids) for e in [evidence[k]])


def brief(case, claim=None, blind=False):
    evidence, claims = validate(case)
    require(claim is None or claim in claims, f"找不到命题 {claim}")
    chosen = [claims[claim]] if claim else claims.values()
    out = [case["question"], f'{case["as_of"]} → {case["due"]}']
    used = set()
    for c in chosen:
        out.append(f'{c["id"]} {c["test"]}')
        used.update(c["pro"] + c["con"])
        if not blind:
            prob = f' P(成立)={c["p"]}' if "p" in c else ""
            out.append("判断 " + c["call"] + prob + "｜改判 " + c["change"])
            by_side = []
            for side, label in [("pro", "支持"), ("con", "反证")]:
                refs = c[side]
                origins = {evidence[k]["origin"] for k in refs}
                by_side.append(origins)
                out.append(f'{label} {len(origins)} 组 ' + (",".join(refs) or "缺记录"))
            overlap = by_side[0] & by_side[1]
            if overlap:
                out.append("正反同源，须核对原件 " + "、".join(sorted(overlap)))
    # Compress exact repeated observations only. Keep every conflicting fact.
    groups = {}
    for k in sorted(used):
        e = evidence[k]
        groups.setdefault((e["origin"], e["fact"]), []).append(k)
    out.append(f"相关证据 {len(used)}/{len(evidence)}，同组同文合并，仅列最早可知的一处定位")
    if not claim and not blind:
        missing = sorted(evidence.keys() - used)
        if missing:
            out.append("未引用，请核对 " + ",".join(missing))
    for (origin, fact), ids in groups.items():
        first = min((evidence[k] for k in ids), key=lambda e: instant(e["known"]))
        out.append(f'{",".join(ids)} [{origin}] {fact} · {first["known"]} · {first["where"]}')
    return "\n".join(out)


def diff(old, new):
    before, prev = validate(old)
    after, nxt = validate(new)
    require(old["question"] == new["question"] and instant(old["due"]) == instant(new["due"]),
            "问题或期限不同，须另立预测")
    require(instant(new["as_of"]) >= instant(old["as_of"]), "更新早于旧版")
    for k, e in before.items():
        require(after.get(k) == e, f"旧证据 {k} 被删改，请保留并用新编号记载修订")
    out = [f'{old["as_of"]} → {new["as_of"]}']
    for k, e in after.items():
        if k not in before:
            out.append(f'+ {k} [{e["origin"]}] {e["fact"]} · {e["known"]} · {e["where"]}')
    for k in sorted(prev.keys() | nxt.keys()):
        a, b = prev.get(k), nxt.get(k)
        if not a or not b:
            if b:
                out.append("新增命题 " + brief(new, k))
            else:
                out.append(k + " 移除 " + a["test"])
            continue
        require(a["test"] == b["test"], f"{k} 判定标准变化，请改用新编号")
        for field in ("call", "p", "pro", "con", "change"):
            if a.get(field) != b.get(field):
                if field in ("pro", "con"):
                    added, removed = set(b[field]) - set(a[field]), set(a[field]) - set(b[field])
                    if not (added or removed):
                        continue
                    delta = ["+" + i for i in sorted(added)] + ["-" + i for i in sorted(removed)]
                    out.append(f'{k} {field} ' + " ".join(delta))
                else:
                    out.append(f'{k} {field} {a.get(field, "—")} → {b.get(field, "—")}')
    return "\n".join(out if len(out) > 1 else out + ["没有实质变化"])


def review(case, outcome):
    _, claims = validate(case)
    fields(outcome, "question due as_of results")
    require(outcome["question"] == case["question"] and instant(outcome["due"]) == instant(case["due"]),
            "结果与原问题或期限不匹配")
    require(instant(outcome["as_of"]) >= instant(case["due"]), "未到验收期限，先做更新")
    results = index(outcome["results"])
    require(results.keys() <= claims.keys(), "结果含未知命题")
    out, scores = [], []
    for key, c in claims.items():
        row = results.get(key)
        out.append(f'{key} {c["test"]}｜原判断 {c["call"]}')
        if not row:
            out.append("待核（缺结果）")
            continue
        fields(row, "id outcome where fact")
        labels = {"yes": "成立", "no": "未成立", "pending": "待核", "void": "不可判定"}
        status = string(row["outcome"])
        require(status in labels, "outcome 限 yes / no / pending / void")
        line = f'{labels[status]} · {string(row["fact"])} · {string(row["where"])}'
        if status in ("yes", "no") and "p" in c:
            score = (c["p"] - int(status == "yes")) ** 2
            scores.append(score)
            line += f'｜p={c["p"]} Brier={score:.4f}'
        out.append(line)
    out.append(f"可计分 {len(scores)}/{len(claims)}" +
               (f"｜平均 Brier={sum(scores)/len(scores):.4f}" if scores else ""))
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("check", "brief", "lookup", "freeze", "diff", "review"):
        command = sub.add_parser(name)
        command.add_argument("case")
        if name == "lookup":
            command.add_argument("ids", nargs="+")
        if name == "brief":
            command.add_argument("--claim")
            command.add_argument("--blind", action="store_true")
        if name in ("freeze", "diff", "review"):
            command.add_argument({"freeze": "file", "diff": "new", "review": "outcome"}[name])
    args = parser.parse_args()
    try:
        case = read_case(args.case, frozen=args.action == "review")
        if args.action == "check":
            print(f'通过，{len(case["claims"])} 个命题，{len(case["evidence"])} 条证据')
        elif args.action == "brief":
            print(brief(case, args.claim, args.blind))
        elif args.action == "lookup":
            print(lookup(case, args.ids))
        elif args.action == "freeze":
            print(freeze(case, args.file))
        elif args.action == "diff":
            print(diff(case, read_case(args.new)))
        elif args.action == "review":
            print(review(case, load(args.outcome)))
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
