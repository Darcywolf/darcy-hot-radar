# Darcy 热点雷达

轻量常驻热点聚合页，全部题材 39 个榜：

- 选题/综合：抖音、微博、知乎、B站、百度、今日头条、澎湃、贴吧、虎扑、豆瓣、酷安、凤凰网、虫部落
- 科技：AI HOT、GitHub 趋势、Hacker News、Product Hunt、V2EX、掘金、少数派、IT之家、Solidot、远景论坛、FreeBuf
- 财经：财联社（热门/电报/深度）、华尔街见闻（热门/快讯/最新）、格隆汇、雪球、金十、法布财经、MKTNews
- 国际：联合早报、卫星通讯社、参考消息、Steam

- Python 标准库实现，零依赖、无密钥、无用户数据
- 数据来自 NewsNow 公开接口，服务端缓存 10 分钟，每榜前 8 条
- 关键词标「相关」：AI、免费、副业、骗局、服务器等
- 接口：`/` 页面，`/api/hot` JSON，`/healthz` 健康检查
- 部署：Dockerfile，监听 `0.0.0.0:$PORT`（默认 3000），适配 DeployVera 免费档（0.5 vCPU / 512MB）
- 线上：https://darcy-hot-radar-4453dd.apps.deployvera.com/
