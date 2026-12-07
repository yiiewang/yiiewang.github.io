# wechat-draft 排错与边界情况

## 出口 IP 漂移（最容易反复踩的坑）

公众号后台 IP 白名单**只接受单个 IP，不支持网段/CIDR**。若调用方在 NAT 池后面，出口 IP 每次请求都可能不同，表现为：

- 换 token 间歇性 `40164`
- 刚加进白名单的 IP，过一会儿又失效

自查当前出口 IP：

```bash
for i in 1 2 3 4 5; do curl -s https://ifconfig.me; echo; sleep 2; done
```

出现多个不同 IP 就说明在池里。根治办法（按推荐度）：

| 方案 | 做法 |
|---|---|
| NAT 网关绑固定 EIP | 让运维给现网 NAT 网关绑一个 EIP 做独占出口，白名单只填这一个 |
| 跳板机 + 正向代理 | 一台绑 EIP 的小机器跑 squid/nginx，`export https_proxy=...` 后跑脚本 |
| 对端放宽 | 把整个 CIDR 都加进白名单——池扩容即失效，仅临时兜底 |

白名单改完有几分钟延迟，别立刻重试就判定配置写错。

## 错误码对照

| errcode | 含义 | 处理 |
|---|---|---|
| 40164 | 调用 IP 不在白名单 | 脚本会打印当前出口 IP，加进白名单；见上节 |
| 40001 | access_token 失效 | 多进程并发各自取 token 会互踢，加 `--refresh-token` 重跑；并用 `force_refresh:false` |
| 40013 | AppID 非法 | 检查 `~/.wechat-gzh.env` |
| 40125 | AppSecret 非法 | 同上，密钥重置后要同步更新 |
| 40007 | media_id 非法 | 封面必须走 `material/add_material`（永久素材），临时素材不行 |
| 45009 | 接口调用超限 | 当天配额用完，隔天再试 |
| 45166 | content 非法 | 外链图没转存、含 `<style>` 块、含非法标签 |
| 48001 | 接口未授权 | 个人订阅号没有发布权限，只走草稿箱 |
| 53404 | 账号被限制 | 无法调接口 |

## stable_token 与旧接口

`/cgi-bin/stable_token` 与 `/cgi-bin/token` 的 token 池**互相隔离**，两个接口混用会出现"刚取的 token 40001"。
本项目只用 `stable_token`，并把结果缓存到 `~/.cache/wechat-draft/token-<appid>.json`（提前 5 分钟过期）。
`force_refresh:true` 会让上一个 token 立刻作废，并发场景一律 `false`。

## 图片

- `media/uploadimg`（正文图）限 **1MB**，超了报错；脚本自动缩放 + JPEG 降质压到 1MB 内
- `material/add_material`（封面）限 **10MB**，格式限 jpg/png/bmp/gif
- 正文 `<img src>` 不能是外链或本地路径，必须是 `mmbiz.qpic.cn`；脚本会把远程图下载后重传
- 返回的是 `http://mmbiz.qpic.cn/...`，**原样使用**，改成 https 后不一定能加载
- SVG 会先转 PNG（`rsvg-convert` / `cairosvg` / `inkscape` 任一可用）；base64 内联图直接报错，先落盘

## 去重与幂等

`draft/add` **不幂等**，超时重跑会多出一条草稿。脚本推送前用 `draft/batchget`（`no_content:1`，每页 20，翻页到空）按标题精确比对：

- 命中 → 打印已有 `media_id` 并跳过，`--force` 可强行新建
- `batchget` 没有标题过滤参数，只能翻页后本地比对，草稿多时较慢

分篇模式下每篇标题带（上）（中）（下），查重按各自标题独立判断。

## 渲染限制（微信端）

- `<style>`、`class`、`id` 全部剥离，样式必须内联——脚本已处理
- 未认证订阅号外链不可点，建议 `--link-mode footnote`
- 代码块无语法高亮（`pygments` 的 class 方案会被剥离），只保留底色和等宽字体
- `<table>` 不会横向滚动，列多的表格在窄屏会挤，超过 4 列建议改成图片
- 脚注、任务列表等扩展语法渲染效果不稳定，尽量用纯 HTML 常规标签
