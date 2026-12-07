---
name: wechat-draft
description: >
  把博客 Markdown 文章推送为微信公众号草稿（只进草稿箱，不发布）。
  自动完成 access_token 缓存、封面永久素材上传、正文图片转存 mmbiz 域名、
  按标题查重、超长正文自动分篇。
  触发场景：(1) 把文章推送到公众号草稿箱, (2) 把博客发到公众号/微信,
  (3) 生成微信图文草稿, (4) 用户说"推草稿""发公众号""传到草稿箱"。
---

# Skill: wechat-draft

一条命令把 `docs/blog/posts/**/*.md` 变成公众号草稿：`token → 封面永久素材 → 正文图片换域名 → draft/add`。

只写草稿，**不调 freepublish**。最后一步去后台手动点发表。

## 前置条件（先检查，缺一个都跑不通）

1. **凭据文件** `~/.wechat-gzh.env`（权限 600，不放仓库）。模板在 `references/wechat-gzh.env.example`：

   ```bash
   install -m 600 .skills/wechat-draft/references/wechat-gzh.env.example ~/.wechat-gzh.env
   # 然后填 WECHAT_APPID / WECHAT_APPSECRET
   ```

   取值位置：https://developers.weixin.qq.com/platform → 我的业务 → 公众号 → 基础信息 → 开发密钥。

2. **IP 白名单**：「开发密钥」页把调用方出口 IP 加进去，否则换 token 直接报 `40164`。
   本机出口 IP 会漂移（NAT 池），先读 `references/troubleshooting.md` 确认是否已固定出口。

3. **账号权限**：个人未认证订阅号可以建草稿；`freepublish/submit` 会报 `48001`，不要重试。

## 用法

```bash
# 先干跑：只渲染 HTML，不调接口
python3 .skills/wechat-draft/scripts/push_draft.py docs/blog/posts/2026/12/07.md \
  --cover docs/blog/posts/2026/12/images/fcf-fig1-q3-bridge.png --dry-run

# 确认无误再真推
python3 .skills/wechat-draft/scripts/push_draft.py docs/blog/posts/2026/12/07.md \
  --cover docs/blog/posts/2026/12/images/fcf-fig1-q3-bridge.png
```

| 参数 | 说明 |
|---|---|
| `--cover` | 封面图，默认 `auto`=取正文第一张图；比例建议 2.35:1 |
| `--title` | 覆盖标题（默认正文 H1），超 32 字必须给短的 |
| `--author` | 默认 frontmatter `authors[0]`，上限 16 字 |
| `--digest` | 默认 frontmatter `description`，上限 120 字，超出自动截断 |
| `--link-mode` | `keep` 保留外链 / `footnote` 转成文末参考列表（未认证号外链不可点） |
| `--no-comment` | 关闭留言 |
| `--force` | 同名草稿已存在时仍新建（默认跳过，避免重复） |
| `--refresh-token` / `--refresh-cover` | 忽略 token / 封面 media_id 缓存 |

## 脚本做了什么

1. 解析 frontmatter + 正文 H1 取标题、摘要、作者
2. Markdown → HTML，**全量内联样式**（微信会剥 `<style>` 和 `class`），删 `<!-- more -->` 和 H1
3. 正文 `<img>`：本地相对路径 / 远程 URL 一律下载后走 `media/uploadimg`，`src` 换成 `mmbiz.qpic.cn`；
   `uploadimg` 限 1MB，超限自动缩放压缩；svg/webp/bmp 自动转 png
4. 封面上传 `material/add_material` 取永久素材 `media_id`，按文件 sha256 缓存复用（永久素材有 5000 张配额，别每次重传）
5. `draft/batchget` 翻页按标题查重 → `draft/add` 建草稿，打印 `media_id`

## 硬限制与自动处理

| 字段 | 限制 | 处理方式 |
|---|---|---|
| title | 32 字 | 超了直接报错，要求 `--title` 给短标题 |
| author | 16 字 | 截断 |
| digest | 120 字 | 截断加省略号 |
| content | 约 2 万字符 | **超了自动按 H2 分篇**，标题加（上）（中）（下），每篇一条草稿 |
| 正文图片 | 1MB | 自动缩放压缩，压不下来报错 |
| 封面素材 | 10MB | 同上 |

## 完成后必须做的校验

- 干跑产物在 `/tmp/wxdraft-*/<文章>-<分篇>.html`，可直接打开看排版
- 真推成功会打印每个分篇的 `media_id`
- 提醒用户去公众号后台「草稿箱」预览，重点看代码块横向滚动和表格窄屏是否可读

## 报错处理

看 `references/troubleshooting.md`：错误码含义、出口 IP 漂移的根治方案、图片与去重的边界情况。
