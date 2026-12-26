# Changelog

本文件记录本项目的所有重要变更，格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。

## [Unreleased]

### Added

- 新增「从经济到制度」十三篇系列合集：`docs/blog/posts/2026/12/27.md` 至 `27-13.md` 共 14 个文件（正文 13 篇 + 27-13 全系列总结/索引），统一补齐 frontmatter 与 `<!-- more -->` 摘要分隔符，并共用一个 `从经济到制度` 标签便于归档；`zensical.toml` 的「博客」导航新增「从经济到制度」分组，以 27-13 作为总索引置顶，其余 13 篇按编号排列。
- 构建工具 Zensical 从 `0.1.3` 升级到 `0.1.8`（0.1.4–0.1.8 无破坏性变更）：新增 `jupyter` 插件（0.1.7）、`git-authors` 插件（0.1.5）、`nav` 相对路径对齐 MkDocs、构建时报告缺失图片（0.1.6）、RSS 摘要改取渲染后正文并在浅克隆仓库时告警（0.1.7）、`serve` 模式镜像优化与视频 `poster` 处理（0.1.8），UI 更新至 v0.0.47。Dockerfile 除 `zensical==0.1.8` 外新增 Notebook 运行时依赖 `nbconvert>=7.2.9,<8` 与 `jupytext>=1.13.8,<2`。
- 启用 `mkdocs-jupyter` 兼容插件（`zensical.toml` 的 `[project.plugins."mkdocs-jupyter"]`，TOML 键含连字符必须加引号；写成 `[project.plugins.jupyter]` 会被静默忽略并原样拷贝 `.ipynb`）。`include = ["notebooks/*.ipynb", "notebooks/**/*.ipynb"]` 只收 `docs/notebooks/`（glob 无 globstar 语义，两档都要写，只写 `**/` 会漏顶层文件），默认 `execute = false` 只展示已保存输出，故镜像无需 `ipykernel`。新增体验页 `docs/notebooks/notebook-demo.ipynb`：不进导航，由 `docs/lab/examples/index.md` 用相对 `.ipynb` 链接引用（实测 Zensical 会把 Markdown 里的 `.ipynb` 链接改写成渲染页 URL）；博客列表、RSS、llmstxt 仍只处理 `.md`，文章正文保持普通 Markdown 写链接即可。
- 构建工具 Zensical 从 `0.0.66` 升级到 `0.1.3`。版本仍只固定在 `.github/workflows/Dockerfile`，`Makefile` 的 `PINNED_VERSION` 与 `ci.yml` 的 `Resolve image tag` 步骤自动推导镜像 tag；`zensical --version` 输出格式在新版仍是纯版本号，`Verify image version` 校验不会误判。
- 启用官方 `exclude_docs`（0.0.70+）排除图源 `_*.ditaa.txt` / `_*.svgbob.txt`，7 个图源不再随站点发布，生成的 7 个 `_*.svg` 不受影响。配置校验要求字符串形式的多行 glob，写成数组会报 `'exclude_docs' must be a str`。
- 启用官方 `llmstxt` 插件（0.0.67+）：按首页 / 博客 / 知识库 / 软考·架构师 / 设计模式 / 实验室六个命名分节生成 `llms.txt` 索引、约 307 个页面 Markdown 副本，并用 `full_output = "llms-full.txt"` 输出全文；`markdown_description` 保留站点介绍。配置校验要求 `sections` 为 mapping（分节名 → 页面路径列表），`title` / `pages` 数组形式会报 `sections must be a mapping`。
- 启用官方 `rss` 插件（0.0.65+）：`match_path = "blog/posts/.*"` 限定只收录博文，`date_from_meta.as_creation = "date"` 配合 `datetime_format = "%Y-%m-%d"` 让 `pubDate` 取 frontmatter 日期并按最新 20 篇排序；产物为 `feed_rss_created.xml`、`feed_rss_updated.xml`、两个 JSON Feed 与 `rss.xsl`。未配 `date_from_meta` 时所有日期会退化为构建时间、且收录最老的 20 篇。
- 启用官方 `social` 插件（0.0.67+）按页生成社交卡。`theme.logo` 是 ICO，插件不支持该格式，直接启用会报 `RuntimeError: unsupported social background format`；需用 `[project.plugins.social.cards_layout_options] logo = "docs/assets/images/logo.png"` 覆盖，且该路径从项目根解析（不是 docs_dir）。实测 0.1.3 的原生实现无需额外 Python / 系统依赖。
- 新增根目录 `CHANGELOG.md`，记录本次升级与官方插件迁移。
- 新增站点统计（Umami Cloud 托管方案）：`zensical.toml` 增加 `[project.extra.umami].website_id` 作为采集脚本唯一配置入口，留空时 `overrides/main.html` 的 scripts 块不注入脚本，避免向无效 ID 发送采集请求；配置后以 `defer` 加载 `https://cloud.umami.is/script.js`。新增 `docs/stats/index.md` 静态引导页并挂入 `nav`，通过 Share URL 只读链接跳转公开面板——本站为纯 GitHub Pages，无服务端可配 nginx 反代，且 Umami 的 `ALLOWED_FRAME_URLS` 是自建实例的 build-time 变量（Cloud 端不可设），故不使用 iframe 嵌入。GA（`extra.analytics`）保持原样。
- 新增项目级技能 `.skills/wechat-draft/`：把 `docs/blog/posts/**/*.md` 一键推成微信公众号草稿。`scripts/push_draft.py` 完成 `stable_token`（缓存到 `~/.cache/wechat-draft/`，提前 5 分钟过期）→ 封面 `material/add_material` 永久素材（按文件 sha256 缓存 `media_id`，避免消耗 5000 张配额）→ 正文图片 `media/uploadimg` 转存 `mmbiz.qpic.cn` → `draft/add` 建草稿的链路。Markdown 渲染后全量注入内联样式（微信会剥 `<style>` 与 `class`），删 `<!-- more -->` 与 H1；`uploadimg` 的 1MB 限制由 Pillow 缩放 + JPEG 降质兜底，svg 走 `cairosvg` / `rsvg-convert` / `inkscape` 转 PNG。正文超过约 2 万字符上限时按 H2 自动分篇为（上）（中）（下）多条草稿；`draft/add` 不幂等，推送前用 `draft/batchget` 按标题精确查重，命中则跳过。「外链不可点」用 `--link-mode footnote` 转文末参考列表，`--dry-run` 只渲染 HTML 不调接口。凭据从仓库外 `~/.wechat-gzh.env` 读取，不写入仓库，模板放在 `references/wechat-gzh.env.example`，用 `install -m 600` 复制后填值。

### Changed

- 小说栏目并入实验室：`docs/novel/` 整体移到 `docs/lab/novel/`（网址由 `/novel/...` 变为 `/lab/novel/...`，旧地址不做重定向），`zensical.toml` 的顶层「小说」nav 块删除，改为「实验室」下的末项子分组，内部路径统一加 `lab/` 前缀。`llmstxt` 的「实验室」分节为 `lab/**/*.md`，原「小说」不在独立分节中，迁移后仍由该分节收录，无需改配置。
- `docs/lab/index.md` 同步补充小说入口：顶栏滚动条与 Hero 文案加入「小说」，新增「连载小说 · 2 部」统计项与指向 `novel/` 的卡片。
- `docs/lab/project/index.md`（Workbench 项目页）追平代码基线 v1.3.0 → **v1.4.2**：能力卡片更新为 18 个内置工具、Todo 四视图与重复/多重提醒/标签、预览面统一（行号 + 面包屑操作 + 状态栏）、独立 `/m` 移动端视图集与深色、定时任务结果改为站内信 + 审计优先（邮件显式开启）、新增「站内信与审计」卡片；新增两节决策（通知先落站内信、移动端不是缩小的桌面）与三条踩坑（审计中间件截断请求体、工具结果重复存储、xgo 的 windows target 语义）。`docs/lab/index.md` 的 Workbench 卡片版本徽标与描述同步到 v1.4.2。
- `scripts/gen_seo.py` 的 llms 两段逻辑由官方 `llmstxt` 接管、RSS 逻辑由官方 `rss` 接管；构建前不再向 `docs/` 生成 `llms.txt` / `llms-full.txt` / `rss.xml`，改为构建时直接输出到 `site/`。
- 站内 RSS 入口统一指向 `feed_rss_created.xml`：`zensical.toml` 的 `extra.social`、`overrides/main.html` 的 RSS autodiscovery，并恢复 `docs/index.md` 首页 RSS 订阅按钮。对外旧地址 `/rss.xml` 不再提供（未加 redirect：静态 HTML 重定向对 RSS 阅读器无效）。
- 分享预览从全站共用一张 `og-card.png` 改为官方 `social` 插件按页生成 PNG；`overrides/main.html` 移除手写的 `og:image` / `og:image:width` / `og:image:height` / `twitter:image` 以免与插件输出重复，`og_image` 变量保留给 JSON-LD 的 `image` 字段（结构化数据仍引用统一固定卡）。`scripts/og_card.py` 与 `docs/assets/images/og-card.png` 保留。
- `Makefile` 移除 `seo` 目标，`dev` / `serve` / `build` / `prod` 直接依赖 `ensure-image`；`.github/workflows/ci.yml` 移除 "Generate RSS feed" 步骤；`.gitignore` 移除三个生成物规则。
- `zensical.toml` 插件现状注释、`Makefile` 图源约定说明、CI 步骤注释同步更新；`README.md` / `deploy/github-workflow.md` 的版本字面量统一到 `0.1.3`。
- 博客插件保持不接入，`scripts/blog_macros.py` 与博客首页、年度页原样保留：官方 `blog` 插件不提供 `_CATEGORY_META` 自定义分类元数据、`annual_list()` 按月年度归档与「未收录分类」硬门禁。

### Fixed

- 勘误「从经济到制度」系列：清理 `27-1` / `27-3` / `27-4` 残留的 `<Cite refs={...}/>` 标记与 `27-4` 的 `<AsyncImage .../>`、`<text ...>` 标签，修正 `27-7` 的 `<PRIVATE_PERSON>` 占位符为「美国」，对齐 `27-13` 索引标题与各篇 H1，并将 `27`~`27-4` 的分节标题层级由 `###` 统一为 `##`（子标题 `####` 同步调整为 `###`）。

- 修复 0.1.3 将 `config.site_url` 规范化为带尾斜杠后，`overrides/main.html` 中 `{{ config.site_url }}/...` 拼接产生双斜杠的问题：RSS autodiscovery 与 JSON-LD 使用的 `og_image` 现在输出单斜杠绝对 URL；`og:image` 标签已改由官方 social 插件输出。
- 修正 README 中「Zensical 0.0.x 尚未实现 blog 插件」的过时描述：官方 blog 插件自 0.0.64 起可用，本站是主动选择不接入。

### Removed

- 移除页脚不蒜子计数：`zensical.toml` 的 `copyright` 只保留版权与备案号（删掉两个 `busuanzi_container_*` span 及 `<br/>` / `|` 分隔符），`overrides/main.html` 的 scripts 块删除 `busuanzi.pure.mini.js`。不蒜子的历史累计 PV/UV 与 Umami 会话级口径不一致且无法迁移，站点统计统一由 `docs/stats/index.md` 跳转的 Umami 只读 Share 面板承担。
- 删除 `scripts/gen_seo.py`（自建 SEO / RSS 生成脚本）与 `docs/rss.xml`。
- 从 git 索引移除此前被跟踪的 `docs/llms.txt` / `docs/llms-full.txt` 生成物（未提交，删除随下次提交生效）。
