# AGENTS.md - PM4 简体汉化工程协作规则

## 项目概述

Princess Maker 4（PSP `ULJM05169`）繁体底稿转简体 + 润色工程。工作底表为 `tsv/PM4_全量中日对照_去重工作表.tsv`（11,190 条），每条含日文原文 `jp_source`、繁体现状 `zh_current_tc`、简体回填列 `zh_sc_new`（目标列）。

## 编辑边界

- **只允许修改** `tsv/PM4_全量中日对照_去重工作表.tsv` 的 `zh_sc_new` 列（以及 `notes` 列中批次追加的备注，如需）。
- **严禁修改**：`id`、`scope`、`status`、`files`、`occurrences`、`min_byte_budget`、`sample_loc`、`jp_source`、`zh_current_tc`。
- `inputs/`、`analysis/` 为只读证据，不得编辑；新增分析产物写入 `analysis/`。
- 不得在根目录堆放临时文件：临时产物一律放 `tmp/`（git 忽略）。
- 图片资源（`.SPD`）不在本工程范围内。

## 批次与完成标准

批次划分见 `tsv/pm4_batch_index.tsv`（T01 试点、M01-M30 主线、U01-U02 界面、E01 系统弹窗、D01 可选调试）。T01 的 ID 清单见 `tsv/t01_mustfix_ids.txt`，其条目已从 M/U/E 批次中排除。

一个批次"完成"必须同时满足：

1. 该批次全部条目的 `zh_sc_new` 已回填，且为简体中文、经润色（非机翻直出）。
2. `python3 scripts/validate_sheet.py` 无硬性错误（字节预算、占位符、`～`、英文残留）。
3. 日文新字体残留（説/毎/撃/値等）已全部转为简体写法；专名与 `localization_standards.md` 术语表一致。
4. 在 `localization_modification_index.md` 登记该批次的修改摘要与验证结果。
5. 在 `localization_project_plan.md` 将对应任务勾选为 `[x]`。
6. 提交（commit）并推送（push）到远端 `main`。完成即推，不得积压多个批次后批量推送。

## 常用命令

```bash
python3 scripts/build_batch_index.py   # 重新生成批次索引与 T01 清单（批次划分变更时）
python3 scripts/validate_sheet.py      # 数据契约校验；退出码非 0 即存在硬性错误
python3 scripts/validate_sheet.py --quiet
```

## 翻译与格式约束（摘要）

- 字节预算：`min_byte_budget`（CP932 口径，非 ASCII=2 字节，ASCII/换行=1 字节），回填文本不得超预算。
- `%d` / `%s` / `%2d` 占位符原样保留，数量与顺序不变。
- TSV 内换行为字面 `\n`，多行对白默认不超过 3 行；原底稿 8 条 3→4 行异常必须修回 3 行。
- 旧版因 CP932 缺字产生的 `～` 代换必须按语境还原；原文自带的 `㌍`/`㍍`/`♪`/`―` 等符号保留。
- 英文仅允许 `Memory Stick`、`KB` 等系统/硬件专名（见校验器白名单）。
- 术语与文风以 `localization_standards.md` 为准；新专名先登记入术语表再使用。

## 禁止事项

- 不得为凑字节预算删改语义、丢弃占位符或换行。
- 不得改动其他批次正在编辑的条目（跨批次冲突时先协商）。
- 不得跳过 `validate_sheet.py` 直接提交。
- 不得提交 `tmp/`、`.DS_Store`、`__pycache__/` 等非工程文件。
