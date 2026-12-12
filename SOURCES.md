# 数据源

| 源 | 端点 | 许可 | 状态 | 入库数 |
| --- | --- | --- | --- | --- |
| Iconary | `https://ai.dnbox.cn/icon/api.php` | ISC / MIT / CC BY | 已接入 | 850 |
| 墨图云 | `https://api.motucloud.com/api/v1/sets` + `/api/{set}.json` | 逐集 SPDX | 已接入 | 78,472 |
| IconStash | `https://iconstash.io/api/v1/libraries.json` + `/data/{slug}.json` | MIT / ISC / Apache / CC0 | 已接入 | 49,421 |
| Grida Icons | `https://icons.grida.co/api` | 上游许可 | 待接入（需逐枚下载 SVG） | — |
| theSVG | `https://thesvg.org/api/registry.json` | 品牌商标 | 待接入（响应慢、需逐枚下载） | — |

## 接入新源的步骤

1. 在 `sources.yaml` 增加源配置
2. 在 `filter.py` 增加 `select_<source>` 函数
3. 在 `sync.py` 增加 `*_jobs` 生成器并注册到 `JOB_FACTORIES`
4. 在 `curated.yaml` 写入白名单（ids / categories / sets / libraries / limit）
5. 运行全流水线：`sync.py` → `build_index.py` → `prune.py` → `check.py`

## 稳定性设计

- 每次同步写 `raw/<source>/<YYYYMMDD>/` 快照，记录 URL 与 sha256
- 上游清单或数据集失败时自动使用最近一次快照，并在 `sync-report.md` 标记
- 已存在的 SVG 直接复用，仅新增图标才发起下载请求
- 单个图标失败不影响其他图标，错误汇总到报告
- 流式写入 `staging.jsonl`，避免大批量图标导致内存溢出
- 几何 hash 去重，跨库同概念保留一份，`prune.py` 清理未入库文件
- CI 每周同步，有变更自动开 PR，不直接推 main
