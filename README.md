# icon-picks

从公开开源图标库筛选出的 SVG 图标集。原始响应、规范化图标、来源与许可元数据全部入库，离线可检索，不依赖在线 API。

当前规模：**128,743 枚**（Iconary 850 / IconStash 49,421 / 墨图云 78,472），33 个分类，3 个来源。

## 目录

| 路径 | 用途 |
| --- | --- |
| `icons/<source>/` | 规范化后的 SVG |
| `index/icons.json` | 全量元数据（JSON 数组） |
| `index/icons.jsonl` | 全量元数据（逐行，供检索脚本流式读取） |
| `index/icons.min.json` | 精简索引 |
| `index/by-category/` | 语义分类倒排索引 |
| `index/by-source/` | 按来源分组 |
| `index/summary.json` | 数量统计 |
| `raw/<source>/<date>/` | 上游原始响应快照 + URL/sha256 清单 |
| `curated.yaml` | 人工白名单：源、集、库、数量上限 |
| `sources.yaml` | 源端点、许可白名单、并发数 |
| `ATTRIBUTION.md` | CC BY 图标署名 |

`staging.jsonl` 与 `manifest.jsonl` 是同步中间产物，已 gitignore，每次 `sync.py` 重新生成。

## 快速开始

```bash
pip install PyYAML
python scripts/sync.py
python scripts/build_index.py
python scripts/prune.py
python scripts/search.py 删除
python scripts/check.py
```

## 检索

```bash
python scripts/search.py 删除
python scripts/search.py 箭头 导航 --limit 20
python scripts/search.py arrow --source iconstash --limit 5
python scripts/search.py --category Navigation --license ISC --limit 10
python scripts/search.py 设置 --json > result.json
```

多关键词为 AND 匹配；`--source` / `--category` / `--license` 可过滤；`--limit 0` 显示全部；`--json` 输出结构化结果。`index/icons.jsonl` 可被其他工具直接流式读取。

## 同步流程

1. `sync.py` 拉取源清单与数据集，写 `raw/<source>/<date>/`，并发下载或本地构造 SVG，流式写 `staging.jsonl`
2. `build_index.py` 按几何 hash 去重，生成全量索引、分类/来源倒排索引与署名文件
3. `prune.py` 删除未入库的重复 SVG
4. `check.py` 校验 SVG 合法性、sha256、许可与署名

## 筛选与许可

默认只接受 MIT / ISC / Apache-2.0 / CC0-1.0；CC BY 4.0 收入但必须写入 `ATTRIBUTION.md`；其余许可拒绝。`curated.yaml` 控制规模：Iconary 全量、墨图云取 40 套、IconStash 取 28 库共 13.4 万枚；跨库重复由几何 hash 去除（本次去除 86,821 枚）。上游失败时用最近一次快照，`sync-report.md` 记录每次同步结果。
