# Changelog

## 2026-12-12 (full sync)

- 全量同步 Iconary 918 枚、墨图云 40 套共 80,000 枚、IconStash 28 库共 134,701 枚
- 几何 hash 去重 86,821 枚，最终入库 128,743 枚 / 33 分类 / 3 来源
- 改为流式写入 staging.jsonl，解决 1.9GB 内存机器上的 OOM
- 增加 prune.py 清理未入库 SVG，check.py 改为流式校验
- 检索支持多关键词 AND 与 --source / --category / --license 过滤

## 2026-12-12

- 初始化仓库结构：icons / index / raw / licenses / scripts
- 接入 Iconary 与墨图云两个源
- 实现 sync / filter / normalize / dedupe / build_index / search / check 流程
- 生成全量索引、分类与来源倒排索引、CC BY 署名文件
- 加入每周同步并自动开 PR 的 CI
