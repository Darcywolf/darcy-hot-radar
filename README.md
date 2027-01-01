# Darcy 热点雷达

轻量常驻热点聚合页：抖音 / 微博 / 知乎 / B站（选题），GitHub / Hacker News / V2EX / 掘金 / IT之家 / Product Hunt（科技），财联社 / 华尔街见闻（财经）。

- Python 标准库实现，零依赖、无密钥、无用户数据
- 数据来自 NewsNow 公开接口，服务端缓存 10 分钟
- 关键词标「相关」：AI、免费、副业、骗局、服务器等
- 接口：`/` 页面，`/api/hot` JSON，`/healthz` 健康检查
- 部署：Dockerfile，监听 `0.0.0.0:$PORT`（默认 3000），适配 DeployVera 免费档（0.5 vCPU / 512MB）
