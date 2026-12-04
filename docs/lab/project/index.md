---
date: 2026-08-25
authors:
  - cloaks
categories:
  - 札记
tags:
  - Go
  - SQLite
  - 前端
  - 工程化
  - 开源
comments: true
description: 从零到一做一个个人开发工作台，把文件浏览、上传与管理、Todo 看板、用户与组织管理、AI 助手与 AI 定时任务揉进一个 Go + SQLite 的二进制里。聊聊这一年多踩过的坑和想明白的事。
hide:
  - navigation
  - toc
---

<!-- ===== Top Announce Bar ===== -->
<div class="hero-topbar">
  <div class="announce-bar">
    <div class="announce-track">
      <span class="announce-item">✦ Workbench · 个人开发工作台</span>
      <span class="announce-item">🐹 Go + SQLite · 单二进制交付</span>
      <span class="announce-item">🤖 AI 助手 · 18 个内置工具 · 写操作人工确认</span>
      <span class="announce-item">⏰ AI 定时任务 · 结果先进站内信与审计</span>
      <span class="announce-item">🔍 混合检索 · 向量 + FTS5 · 引用按行跳转</span>
      <span class="announce-item">🗓️ Todo 日历 · 重复任务 · 多重提醒</span>
      <span class="announce-item">✦ Workbench · 个人开发工作台</span>
      <span class="announce-item">🐹 Go + SQLite · 单二进制交付</span>
      <span class="announce-item">🤖 AI 助手 · 18 个内置工具 · 写操作人工确认</span>
      <span class="announce-item">⏰ AI 定时任务 · 结果先进站内信与审计</span>
      <span class="announce-item">🔍 混合检索 · 向量 + FTS5 · 引用按行跳转</span>
      <span class="announce-item">🗓️ Todo 日历 · 重复任务 · 多重提醒</span>
    </div>
  </div>
</div>

<!-- ===== Hero ===== -->
<div class="hero hero--center">
  <div class="hero__inner">
    <div class="hero__text">
      <div class="hero__eyebrow">
        <span class="hero__eyebrow-dot"></span>
        <span>Personal Dev Workbench</span>
      </div>
      <div class="hero__name">Workbench</div>
      <div class="hero__tags">
        <span class="hero__tag">🛠️ 个人开发工作台</span>
        <span class="hero__tag">🐹 Go + SQLite</span>
        <span class="hero__tag">⚡ 单二进制</span>
        <span class="hero__tag">🤖 AI 助手 · 工具调用</span>
        <span class="hero__tag">📱 移动端可用</span>
      </div>
      <div class="hero__quote">把个人数据全攥在自己手里，想加什么功能就加什么功能。不是又一个"演示项目"，而是打开浏览器就能干活的东西。</div>
      <div class="hero__actions">
        <a href="https://github.com/yiiewang/workbench" target="_blank" class="btn btn--primary">🐙 GitHub</a>
        <a href="http://159.75.112.77/" target="_blank" class="btn btn--secondary">🚀 在线体验</a>
      </div>
    </div>
  </div>
</div>

我给自己定的目标一直没变：做一个能真正天天用的个人开发工作台。它叫 **Workbench**，跑在 Go + SQLite 上，前端是 Vite + Vue3 + TypeScript。文件浏览、上传与管理、Todo 看板、用户与组织管理、分享下载，再加上 AI 助手与 AI 定时任务，全在一个二进制里。

一路迭代到 **v1.4.2**：文件从"只能看"补成"能上传、能建目录、能改名移动"，软链接有了独立身份，预览面统一成带行号的代码视图——JSON / XML 在树与代码之间切换，操作按钮收进面包屑，行数与体积挪到底部状态栏。Todo 从一张四象限长出了看板与日历四视图（日 / 周 / 月 / 列表），重复任务、多重提醒、标签筛选一样不少。移动端重做了一版独立的 `/m` 视图集，深色跟随系统，手机上打开分享链接也不再撞 401。

最近这一年最重的一块仍是 **AI**——对话面板带着 18 个工具读写文件与任务，写操作先弹确认；定时任务到点自己跑一份编排流程，结果先落站内信与审计，邮件变成显式动作；文件一落盘就进语义索引，提问时按向量与关键词两路召回，回答底部还列着可跳转的引用。审计覆盖到全平台写操作：分类、目标名快照、IP 只留网段、180 天自动清理、CSV 导出。这些都不是规划出来的，是每天用着用着发现"这里少一块"，然后补上的。

## 为什么不用现成的

市面上不是没有类似的东西。但用别人的工具，总有几个绕不开的坎：

- **数据不在自己手里**。笔记、任务、文件散落在各家云端，想导出、想迁移，麻烦。
- **改不动**。想要个"按组织隔离文件"的功能，得等官方排期，或者自己 fork 一坨。
- **太重**。为了看个文件、记个任务，要起一整套服务，杀鸡用牛刀。

所以干脆自己写。**自己写的好处是：每一个功能都是"我需要的"，而不是"别人觉得我需要的"。**

## 技术选型：Go + SQLite 就够了

选型上我几乎没纠结。

**后端 Go** ——单二进制、无依赖、部署就是 `scp` 一个文件过去。**存储 SQLite** ——一个 `workbench.db` 文件搞定所有数据，WAL 模式，备份就是复制文件。**前端 Vite + Vue3 + TS** ——组件化开发，`//go:embed` 把构建产物直接嵌进二进制，前端后端一个包。

这套组合最大的好处是 **心智负担极低**。没有微服务、没有消息队列、没有容器编排，一个进程跑完所有事。对个人工具来说，简单就是最大的可靠。

## 现在它能做什么

<div class="card-grid">

  <div class="card card--link">
    <div class="card__head">
      <div class="icon-box blue">📁</div>
      <div class="card__title">文件浏览与管理</div>
    </div>
    <div class="card__body">
      <div class="card__desc">目录树、Tab 预览、多文件上传，新建 / 重命名 / 移动 / 删除（带环检测），软链接单独标识且只操作链接本身，所有操作锁在用户沙箱内并记审计日志。</div>
    </div>
  </div>

  <div class="card card--link">
    <div class="card__head">
      <div class="icon-box orange">✅</div>
      <div class="card__title">Todo 看板</div>
    </div>
    <div class="card__body">
      <div class="card__desc">四象限、看板、日历三个主视图，日历再分日 / 周 / 月 / 列表：跨天任务按天裁剪、重叠事件走泳道、月视图长任务永远在上，放不下折叠成「+N more」。重复任务按视图展开、多重提醒按 iOS Calendar 的提醒层对齐、标签即分类可筛选；多用户多组织，带冲突检测与版本同步。</div>
    </div>
  </div>

  <div class="card card--link">
    <div class="card__head">
      <div class="icon-box green">👥</div>
      <div class="card__title">用户与组织管理</div>
    </div>
    <div class="card__body">
      <div class="card__desc">角色体系、组织切换、功能开关，每个用户在每个组织有独立权限。</div>
    </div>
  </div>

  <div class="card card--link">
    <div class="card__head">
      <div class="icon-box violet">🔗</div>
      <div class="card__title">下载与分享</div>
    </div>
    <div class="card__body">
      <div class="card__desc">带访问次数、时间范围、密码的分享链接，文件夹递归包含子目录。</div>
    </div>
  </div>

  <div class="card card--link">
    <div class="card__head">
      <div class="icon-box violet">🤖</div>
      <div class="card__title">AI 助手</div>
    </div>
    <div class="card__body">
      <div class="card__desc">服务端代理上游模型（key 不出后端），SSE 逐行流式；18 个内置工具能读写文件与任务、发通知与邮件、跑编排、重建索引，写操作先弹卡片等人确认。关面板、断网都不打断循环——后台继续跑完，刷新按游标续着读，多个会话还能同时生成。工具结果落库前只存一份、超过 4 KB 直接截断，会话不会被一次大搜索撑爆。</div>
    </div>
  </div>

  <div class="card card--link">
    <div class="card__head">
      <div class="icon-box orange">⏰</div>
      <div class="card__title">AI 定时任务</div>
    </div>
    <div class="card__body">
      <div class="card__desc">cron 到点执行一份编排 Definition（tool / llm / api 三类步骤，支持 DAG 依赖与失败重试），执行历史逐步可查。结果默认写站内信 + 审计，邮件要显式开启（任务详情开关或流程里加一步 send_email）；标为公共的任务，每个成员各收一份自己的结果。</div>
    </div>
  </div>

  <div class="card card--link">
    <div class="card__head">
      <div class="icon-box green">🔍</div>
      <div class="card__title">语义检索与引用</div>
    </div>
    <div class="card__body">
      <div class="card__desc">文件写入即建索引：向量召回治语义、FTS5 trigram 召回治函数名与错误码这类专有名词，两路候选再用 RRF 融合。回答底部列出引用来源，点编号直接跳到原文行。</div>
    </div>
  </div>

  <div class="card card--link">
    <div class="card__head">
      <div class="icon-box blue">🧩</div>
      <div class="card__title">声明式编排</div>
    </div>
    <div class="card__body">
      <div class="card__desc">一次编排就是一份纯数据 Definition，三个入口共用同一个 Runner：对话里 AI 自己拼步骤调用、页面上点「立即执行」、或交给 cron 定时触发。写类工具与非 GET 接口必须预先授权。</div>
    </div>
  </div>

  <div class="card card--link">
    <div class="card__head">
      <div class="icon-box teal">📊</div>
      <div class="card__title">访问统计</div>
    </div>
    <div class="card__body">
      <div class="card__desc">按访问者与页面统计，持久化到 SQLite，数据完全自持。</div>
    </div>
  </div>

  <div class="card card--link">
    <div class="card__head">
      <div class="icon-box green">📥</div>
      <div class="card__title">站内信与审计</div>
    </div>
    <div class="card__body">
      <div class="card__desc">定时任务结果、AI 主动通知都先落站内信：首页铃铛未读、浮层最近 20 条、点开即跳转，每人留最近 200 条。审计覆盖全平台写操作与 AI 调用（每条工具调用、每次审批决定），目标名写成快照所以改名删目标不影响历史，IP 只留网段、请求体不入库，组织管理员看全组织、普通成员只看自己，180 天清理，可导出 CSV。</div>
    </div>
  </div>

  <div class="card card--link">
    <div class="card__head">
      <div class="icon-box blue">📝</div>
      <div class="card__title">Markdown 与 HTML 预览</div>
    </div>
    <div class="card__body">
      <div class="card__desc">所有文本预览共用一套带行号的代码视图：无扩展名的 Makefile / LICENSE 也一样，复制、折叠、Wrap 都在面包屑右侧。JSON / XML 默认代码视图，可切树视图，解析失败直接标 Invalid JSON。行数与体积收进底部状态栏，关联任务悬停即出；Markdown 宽屏铺满、标题折叠（连子标题一起折）、悬浮目录、宽表格首列常驻，Mermaid 与代码高亮链路解耦，HTML 走沙箱 iframe 且页内锚点可跳。</div>
    </div>
  </div>

  <div class="card card--link">
    <div class="card__head">
      <div class="icon-box orange">📱</div>
      <div class="card__title">移动端视图集</div>
    </div>
    <div class="card__body">
      <div class="card__desc">≤900px 走独立的 <code>/m</code> 视图集，不是把桌面缩一缩：首页、文件下钻、全屏预览、AI 全屏对话、待办、我的六屏按 v2 原型重做，底部五项平铺导航、浅深两套语义令牌跟随系统。分享链接自动改写成 <code>/m/s/&#123;token&#125;</code>，只读入口也是专属视图；通知邮箱在「我的」页自助修改。复杂的编排与审计刻意留在桌面。</div>
    </div>
  </div>

</div>

## 技术栈

<div class="chips">
  <span class="chip"><span class="chip__icon">🐹</span>Go</span>
  <span class="chip"><span class="chip__icon">🗄️</span>SQLite</span>
  <span class="chip"><span class="chip__icon">⚡</span>Vite</span>
  <span class="chip"><span class="chip__icon">🟢</span>Vue3</span>
  <span class="chip"><span class="chip__icon">🔷</span>TypeScript</span>
  <span class="chip"><span class="chip__icon">🧩</span>Element Plus</span>
  <span class="chip"><span class="chip__icon">📝</span>marked</span>
  <span class="chip"><span class="chip__icon">🧼</span>DOMPurify</span>
  <span class="chip"><span class="chip__icon">🎨</span>highlight.js</span>
  <span class="chip"><span class="chip__icon">📈</span>Mermaid</span>
  <span class="chip"><span class="chip__icon">🤖</span>OpenAI 兼容网关</span>
  <span class="chip"><span class="chip__icon">📡</span>SSE 流式</span>
  <span class="chip"><span class="chip__icon">🔍</span>sqlite-vec</span>
  <span class="chip"><span class="chip__icon">🔤</span>FTS5 trigram</span>
  <span class="chip"><span class="chip__icon">🔌</span>MCP 工具</span>
  <span class="chip"><span class="chip__icon">⏰</span>cron + 事件总线</span>
  <span class="chip"><span class="chip__icon">📦</span>golang-migrate</span>
  <span class="chip"><span class="chip__icon">🌍</span>xgo 跨平台</span>
  <span class="chip"><span class="chip__icon">🔐</span>HMAC-SHA256</span>
  <span class="chip"><span class="chip__icon">📋</span>slog</span>
</div>

## 从"能用"到"好用"：几个关键决策

### 账号体系：从字符串主键到整数自增

最早我图省事，用业务名（比如 `yiiewang`）当主键。后来发现这是个坑——改名、重名、跨组织引用，全都会出问题。最后老老实实迁到整数自增 `id`，业务名只当展示字段。

**教训：主键就该是"无意义"的，有意义的字段永远不该当主键。**

### 权限模型：用户、组织、功能三层

一开始只有"登录/未登录"两态，后来加了组织，再后来加了角色（admin / org_admin / user）和功能开关。现在每个用户在每个组织有独立的功能开关，文件按用户物理隔离。

这套模型不是一次设计出来的，是 **被需求推着长出来的**。每次加一层，都对应一个真实的使用场景。

### 安全：默认严格

路径穿越、符号链接逃逸、CORS 沙箱、Token 鉴权……这些不是"锦上添花"，是 **默认就该做对** 的事。个人工具暴露在公网上，一个洞就是整个数据目录。

### 预览：一条链路，两处复用

Markdown 预览原本有两套实现：文件预览走 CDN 加载 marked + DOMPurify，Todo 编辑器预览走 npm 的 marked 且**完全不做净化**。同一个功能两套代码，既是重复也是隐患（后者等于把 `v-html` 直接暴露给任意输入）。

后来收敛成一个 `MarkdownPreview` 组件：`marked → DOMPurify → v-html`，文件预览和 Todo 预览都用它，只靠一个 `compact` prop 区分尺寸。收敛之后，宽屏、表格增强、折叠、目录这些改动只写一遍，两处同时生效。

**教训：同一件事有两份实现时，落后的那份迟早会变成安全漏洞。**

### 沙箱：HTML 预览为什么用 srcdoc

HTML 文件是任意内容，必须隔离在 iframe 里，所以 `sandbox` 不能给 `allow-same-origin`——否则页面能读到父页面的 `localStorage`，登录 token 就漏了。

但这样 `#hash` 锚点全都点不动：用 `blob:` URL 作 `src`，Chrome 直接拒绝（`Not allowed to load local resource`）；换成 `srcdoc`，`href="#id"` 又会被解析成导航到 `about:srcdoc#id`，触发整页重载，表现就是"点了没反应"。

最后的做法是 **srcdoc + 注入一小段脚本**：拦截页内锚点点击，改成 `scrollIntoView`。脚本跑在独立源里，碰不到父页面。**安全边界没退让，功能也没丢——多数时候这两件事并不冲突，只是要找对方案。**

### AI：key 只留在服务端

模型 key 只存在 `config.yaml` 或环境变量里，前端永远拿不到。`/api/ai/chat` 在服务端代理上游、把增量逐行 flush 给浏览器；工具也在服务端执行，模型只看得到结果文本。换模型只是改一段配置，前端不用动，key 也不会跟着浏览器跑。

### 断连不等于失败

一次对话在服务端就是一个后台 run：关面板、断网、刷新都不会掐断 Agent 循环。正文增量按节流落库，前端凭 `runId` 轮询、按游标只取新增的正文，恢复后是"接着打"而不是整段重来。代价是要维护 run 的生命周期与游标，但比"网络一抖就白跑五分钟"划算得多。

### 写操作必须有人点头

读工具直接执行，写工具（改文件、改任务）先发审批事件、阻塞等用户点确认，超时按拒绝处理。定时任务没人守着，就换成创建时写死的预授权白名单——没列进去的写步骤执行时直接失败，而不是"到点偷偷改了你的文件"。

### 检索：向量治语义，FTS 治专名

只靠向量，问「retry 字段哪来的」经常召回一堆语义相近却没用处的片段；加一路 FTS5 trigram 做关键词召回，函数名、错误码这类专有名词就能精确命中。两路各取候选再 RRF 融合，query 太短（trigram 凑不出 gram）时自动降级纯向量——降级路径想清楚了，功能才敢默认开着。

### 通知：先落站内信，邮件是显式出口

早期定时任务跑完就发一封邮件，问题是"发没发出去"只能去翻邮箱，站内也没有痕迹。v1.4 把它倒过来：每次执行结束先写一条站内信（成功失败都写）并记审计，邮件改成任务详情里的一个开关，或流程里显式加一步 `send_email`。

顺序一换，好几个问题一起消失：没配 SMTP 的环境照样能看到结果；邮件失败不再等于任务失败；所有 `notify.email` 只在一个地方产生，审计里能标清来源是 `send_email` 还是 `notify_user`。**默认动作越安静，显式动作才越有价值。**

### 移动端：不是把桌面缩小

一开始只做了响应式——≤768px 侧栏变抽屉。真在手机上用才发现，文件管理、分享创建、审计查询这些操作本来就不该出现在 5 英寸屏上，硬塞进去只会让每个页面都别扭。

v1.4 重做了一版独立的 `/m` 视图集：路由守卫按视口分流，六屏只保留"看和轻改"，底部五项平铺导航，浅深两套语义令牌跟随系统。和 PC 共用 api / stores / 预览组件 / AI 对话核心，但布局与交互各自成立。**同构的是能力内核，不是界面。**

## 踩过的坑

- **SQLite 迁移**：`ALTER TABLE ADD COLUMN` 不能带外键，旧库升级时索引依赖新列会直接崩。最后上了 golang-migrate 版本化迁移，每个 schema 变更加一个脚本。
- **前端状态**：KeepAlive + onMounted 的组合下，任何依赖 onMounted 的"模式切换重置"逻辑都会因组件复用而不执行，必须在路由 watch 里显式收敛。
- **构建链路**：`//go:embed` 要求 `frontend/dist` 存在，fresh clone 必须先 `make all` 才能编译，否则直接报错。
- **`!important` 会盖掉内联样式**：移动端抽屉的媒体查询写了 `width: 280px !important`，把折叠态的内联 `width: 0` 一起盖掉，抽屉再也收不起来。显隐这类状态最好交给 `transform` 这类不会与布局宽度打架的属性。
- **全局注册函数被自己覆盖**：有个组件把包装函数又写回 `window.openShareModal`，而包装函数内部正是调用 `window.openShareModal`——访问过那个页面后再点分享就是无限递归。`window` 上的全局入口只能有一个注册方。
- **渲染链路上游会污染下游**：mermaid 代码块先被 highlight.js 的 `highlightAuto` 插了一堆 `<span>`，而 `mermaid.run()` 拿的正是节点 `innerHTML` —— 这些标签被当成源码文本，直接报 `Syntax error in text`。修法是 mermaid 块原样输出（只转义 `&`、`<`、`>`）。**两个库共用一条渲染链时，上游的"美化"就是下游的"污染"，顺序必须显式约定，不能靠默认。**
- **迭代残留比代码债更难发现**：`noUnusedLocals` 一直是 `false`，于是没人调用的导出、永远不会被触发的 emit 链路、写了但没逻辑对应的 CSS 类，就这么一轮轮攒下来。后来开启这个开关，一次清出六处未使用符号。**能给编译器管的检查，别交给自觉。**
- **"续读"比"重新拉"难**：断流恢复最初是每 2 秒拉一次全量结果、整段覆盖正文，结果断流期间看不到打字过程，刷新后还得等下一次轮询才整块蹦出来。改成服务端按 rune 记 offset、前端带游标只取增量，才恢复成正常的流式观感。**增量落库如果不设计游标，等于没有增量。**
- **索引会留下孤儿**：文件删了、索引还在，AI 照样检索并引用已经不存在的内容。重建索引时补一步差集清理，把"库里有、盘上没有"的块清掉。**任何缓存型数据都要有对应的删除路径，不能只靠"下次重建"。**
- **审计中间件把请求体截断了**：为了记 JSON 顶层字段名，中间件用 `io.LimitReader` 读前 64KB，再把"已读前缀"塞回 `Request().Body`——超过 64KB 的请求就这么少了后半截，保存大会话时稳定返回 `Invalid JSON`。改成前缀 + 剩余流用 `io.MultiReader` 拼回去，探测仍只读 64KB、不多占内存。**读一半的流要么还原，要么别碰。**
- **同一份工具结果存了两份**：`steps[].call` 与 `toolCalls[]` 指向同一个对象，落库时被序列化两次，一条 130KB 的消息里约 64KB 是重复内容。修法是落库前做一次投影、读回时按 id 回填；顺手把工具结果上限从 32KB 收到 4KB——错误文案已经要求模型缩小查询，剩下的大段原文它用不上。**同一个事实只该有一个存储位置，投影和读回必须成对存在。**
- **交叉编译的 target 字符串自己带语义**：`make build-all` 编 Windows 时反复报 `GetTickCount64 undeclared`，`-env CGO_CFLAGS` 怎么传都不生效——xgo 是从 `windows-<ver>` 后缀推导 `_WIN32_WINNT` 的，裸 `windows` 按 NT 4.0 编译，而 cgo 版 sqlite3 需要 ≥ 0x0600。改成 `windows-7/amd64` 就对了。**工具没暴露的开关，通常藏在它的命名约定里。**

## 写在最后

写这个工作台，最大的收获不是代码，是 **想清楚了一个问题：工具应该长在人的工作流里，而不是让人去适应工具**。

它现在还在持续迭代，当前版本 **v1.4.2**（[Release 与变更记录](https://github.com/yiiewang/workbench/releases/tag/v1.4.2)）。如果你也想要一个"数据在自己手里、想改就改"的个人工具，欢迎来 [GitHub](https://github.com/yiiewang/workbench) 看看，或者直接体验[在线实例](http://159.75.112.77/)。

板块里还有[示例代码](../examples/)和[效率工具](../tools/zsh-setup/)——[返回实验室概览](../)。

---

*最后更新：2026-12-03（v1.4.2）*
