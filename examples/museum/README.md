# 青禾馆能在 9 月底前开放吗？

这是一个虚构练习。所有数据和文档定位都为演示而写，时间为 UTC+8。先读[首次记录](before.json)，再读[更新记录](update.json)，最后打开[验收记录](outcome.json)。

## 9 月 15 日

**我略倾向赶不上。** 馆方说计划 28 日开馆，晚报也这么写，但晚报引用的是馆方简报。场地必须通过复检，而复检暂定 27 日。只要有一项需要整改，原定开馆日就可能落空。月底还有两天余量，所以仍有机会。

9 月 20 日那场试开只邀请员工家属，不满足“普通观众按公开规则实际进入场馆”的标准。另一个更实用的问题是能否不预约直接去。馆方计划首周实名预约，我会建议先等预约细则。

## 9 月 27 日

**改判为更可能按期开馆。** 复检通过，普通观众已经可以预订 28 日场次。此前担心的复检障碍解除，实际入场仍要等到开门才能确认。现场散客的判断维持不变，预约页明确暂不接待。

## 10 月 1 日

| 验收项 | 初版 | 更新版 | 结果 | 复盘 |
| --- | --- | --- | --- | --- |
| 普通观众能否按规则入馆 | 略偏否，成立概率 0.40 | 偏是，成立概率 0.75 | 28 日普通观众已验票入馆 | 初版方向错，更新版方向对 |
| 能否免预约入场 | 倾向不能 | 仍倾向不能 | 月末前未开现场散客通道 | 两版定性判断都对 |

概率是用于演示的主观估计。初版主要考虑复检时间紧，更新后复检通过且出现可订场次，仍预留临时取消的可能。这些数字没有经过历史频率校准。第一个命题的 Brier 分数从 0.3600 变为 0.0625。第二个没有事前概率，不纳入分数。

## 在仓库根目录重现

使用 Python 3.9+。下面的命令适用于 macOS 和 Linux。快照写在新建的临时目录，重复执行整段不会覆盖旧文件。

```sh
L=skills/predict/scripts/ledger.py
D=examples/museum
T="$(mktemp -d)"
python3 "$L" check "$D/before.json"
python3 "$L" brief "$D/before.json" --claim C1
python3 "$L" lookup "$D/before.json" E2 E4
python3 "$L" brief "$D/before.json" --claim C1 --blind
python3 "$L" freeze "$D/before.json" "$T/first.json"
python3 "$L" diff "$T/first.json" "$D/update.json"
python3 "$L" freeze "$D/update.json" "$T/second.json"
python3 "$L" review "$T/first.json" "$D/outcome.json"
python3 "$L" review "$T/second.json" "$D/outcome.json"
```

想换成自己的问题，可以从[记录格式与复盘说明](../../skills/predict/references/ledger.md)复制最小示例。若只需要在对话中分析，无需运行脚本。
