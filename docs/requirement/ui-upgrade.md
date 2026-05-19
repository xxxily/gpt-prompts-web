# UI 升级需求文档

> 项目：GPT Prompts Web · GPT-Image-2 提示词图库
> 文档版本：v1.0
> 创建日期：2026-05-17
> 适用文件：`index.html`（单文件应用，所有 CSS/JS 内联）

---

## 1. 背景与目标

### 1.1 当前现状

`index.html` 是一个约 2000 行的单文件静态图库应用，承担：导航侧栏、搜索头部、卡片网格、图片放大弹窗、提示词弹窗、加载/空态、页脚。

整体已具备一个"现代风格 SaaS 风格化图库"的雏形（侧栏 + 卡片网格 + 浅深主题），但存在不少**视觉一致性、信息层级、留白节奏、移动端适配、深色主题**层面的瑕疵。本次升级**不重写 IA、不改业务逻辑、不引入构建系统**，只对样式与极少量 DOM 结构做精修。

### 1.2 升级目标

- **更简洁大气**：减少噪声（过强阴影、过多大写、过粗字重、过大字号），强化信息层级；
- **更统一和谐**：建立统一设计令牌（spacing / radius / shadow / typography / motion），让所有组件遵循同一套度量；
- **桌面端 ≥ 1024px**：发挥宽屏空间，改善卡片密度、阅读节奏、侧栏与正文比例；
- **移动端 ≤ 640px**：触摸友好、首屏紧凑、操作区可达性 ≥ 44×44，避免横向溢出；
- **浅色 / 深色主题**：每一处 token 双主题对齐，不再出现"浅色玻璃在深色下浑浊""深色卡片对比不足"等问题；
- **不破坏既有能力**：双语、主题持久化、数据缓存、键盘可达、`prefers-reduced-motion` 等全部保留。

### 1.3 不在本次范围

- 不引入构建工具、CSS 框架、JS 框架；
- 不改变数据契约（`data.js` / `data.manifest.json`）；
- 不重做翻译表；
- 不新增页面 / 路由；
- 不替换字体（继续用 Fira Sans + Fira Code）。

---

## 2. 当前 UI 问题清单（审查结论）

> 基于对 `index.html` 全量代码（CSS:82–1170，JS:1176–1992，HTML 由 JS 动态构建）和四张截图（desktop/mobile × light/dark）的审查。

### 2.1 设计一致性（最关键）

| # | 问题 | 位置（行） | 影响 |
|---|---|---|---|
| C-01 | **圆角值散乱**：同时存在 `8px / 14px / 16px / 20px / 24px / 1.25rem / 1.5rem / 3rem / 999px / 28px`，无系统 | 全文 | 视觉破碎，组件像不同设计师拼出来 |
| C-02 | **字重单调**：超过 30 处 `font-weight: 900`（黑体），从 Logo、按钮、标签到正文几乎都最重 | 全文 | 没有层级感，整体"用力过猛" |
| C-03 | **过度大写 + 大字距**：`text-transform: uppercase` + `letter-spacing: 0.1em ~ 0.45em` 出现 14+ 次，含中英文混排时尤其难读 | 全文 | 装饰性强但牺牲可读性 |
| C-04 | **阴影系统不统一**：`0 1px 2px / 0 10px 15px / 0 14px 36px / 0 22px 60px / 0 25px 50px / 0 30px 80px` 混用，缺少分层语义 | 全文 | 视觉重量级混乱 |
| C-05 | **绿色品牌色滥用**：`#22C55E` 同时用于 logo、active 按钮、生成按钮、标题悬停色、border focus、阴影染色，缺少层级（强调 vs 主色 vs 辅助） | 全文 | 没有第二色 / 中性色平衡，整页"绿油油" |
| C-06 | **颜色 token 不全**：`--card / --border / --muted / --foreground / --background` 5 个，缺 `--surface-elevated / --hover / --primary-soft / --ring / --shadow-color`，导致悬停态和阴影靠 `rgba()` 字面量硬编码 | `:root` 85–108 | 维护困难、深色主题断裂 |

### 2.2 间距与节奏

| # | 问题 | 位置 | 影响 |
|---|---|---|---|
| S-01 | **侧栏 padding 过重**：`sidebar-inner` 32px、`sidebar-about` 32px、`sidebar-logo` margin-bottom 40px，288px 宽度里实际可视区被吃掉 ~80px | 222–367 | 桌面端右侧主区被压扁 |
| S-02 | **section-header margin-bottom: 40px** + section-title 48px + section-tag-line 装饰，标题块占据首屏过多 | 475–527 | 卡片要滚动一屏才看到 |
| S-03 | **卡片网格 gap: 32px**，配合 `border-radius: 24px`，桌面 1280px 三列时显得太松散 | 528–536 | 卡片像漂浮孤岛而非系列 |
| S-04 | **content-section padding 移动 24px / 桌面 40px**，4K 屏与 1280px 用同一节奏 | 463–468 | 大屏过空、小屏边缘紧 |
| S-05 | **header padding: 16px 24px** 与下方 `.content-section` 的 24/40px 不衔接 | 370–382 | 视觉上头部"漂浮"在内容上方 |

### 2.3 排版（Typography）

| # | 问题 | 位置 | 影响 |
|---|---|---|---|
| T-01 | **section-title 桌面 48px + uppercase + letter-spacing -0.04em**：中文下大写无效，但负字距让中文挤在一起 | 501–508 | 中英观感分裂 |
| T-02 | **多处 10px 文字**：cat-label / footer-copy / section-tag / brand-sub 都用 `font-size: 10px` 配 `font-weight: 900` + `letter-spacing 0.2em ~ 0.45em` | 多处 | 远低于桌面易读基线（12px），且形成"标签风暴" |
| T-03 | **prompt-card-title 18px / line-height 1.25 / weight 900**，line-clamp:2，中文标题常被截断 | 698–707 | 信息丢失 |
| T-04 | **缺乏字号阶梯**：实际只用了 10/11/12/13/14/18/20/24/36/48 共 10 档但无系统，没有 `--text-xs/sm/base/lg/xl/2xl/3xl` | 全文 | 难以维护 |
| T-05 | **section-count 数字 18px** vs 周围 12px 文字，跳跃过大 | 510–526 | 视觉重心错位 |

### 2.4 颜色 & 主题

| # | 问题 | 位置 | 影响 |
|---|---|---|---|
| K-01 | **浅色 sidebar 背景 `rgba(255,255,255,0.8)` + blur(12)**，但右侧主区是纯白 `#FFFFFF`，玻璃效果几乎不可见，反而增加 GPU 负担 | 94, 222–236 | 视觉上无价值 |
| K-02 | **深色 header 背景 `rgba(2,6,23,0.8)`** 与 body `#020617`：对比度仅 0.2 alpha，几乎贴底色，sticky 时与内容融为一体 | 374–385 | 深色主题滚动失分隔感 |
| K-03 | **prompt-card 背景使用 `linear-gradient(180deg, var(--card), var(--background))`**，浅色尚可，深色（`#0F172A → #020617`）渐变几乎不可见且让卡片底部"消失" | 539–551 | 深色卡片下半部失去边界 |
| K-04 | **prompt-card::after 内阴影 `inset 0 1px 0 rgba(255,255,255,0.6)` opacity 0.7**，深色下也强行白色高光，显得脏 | 552–560 | 深色主题"塑料感" |
| K-05 | **focus ring 颜色用 `rgba(34,197,94,0.35)` 直接硬编码**，没有跟随主题语义化 | 多处 | 无障碍可改进 |
| K-06 | **footer 背景 `rgba(248,250,252,0.5)` 与浅色 body `#FFFFFF`** 几乎无差，`dark .footer = rgba(15,23,42,0.5)` 与 dark body 也几乎无差 | 841–849 | 缺失页脚分隔感 |
| K-07 | **sidebar 阴影 `0 25px 50px -12px rgba(0,0,0,0.25)`** 在桌面常驻侧栏上属于浪费且让边界发脏 | 222–236 | 桌面端不需要 modal 级阴影 |
| K-08 | **scrollbar-thumb 在深色下 `var(--border)=#1E293B`**：和 track `var(--background)=#020617` 对比尚可，但 hover 用 `var(--muted)=#94A3B8` 反差过大 | 156–159 | 滚动时滚动条"闪光" |

### 2.5 组件细节

#### 卡片（最重要的高频组件）

| # | 问题 | 位置 |
|---|---|---|
| Card-01 | `aspect-ratio: 4/5` + `min-height: 320px` + `max-height: 400px` 三个约束打架，窄屏时容易触发非预期裁切 | 571–577 |
| Card-02 | hover 同时改变：scale 卡片(-4px)、img scale 1.035、saturate 1.08、contrast 1.03、border 颜色、阴影、背景 — 一次太多动效 | 561–592 |
| Card-03 | 卡片底部 `prompt-card-body` `min-height: 104px` 强制对齐，但短标题时显得"空旷" | 688–696 |
| Card-04 | 悬停才显示的 `prompt-card-hover-actions` 在 `hover: none` 设备（触摸屏）虽然加了 fallback（强制显示 overlay），但按钮的 `min-height: 36px / 38px` 低于 44px 触摸目标 | 633–784 |
| Card-05 | 卡片只有"图片"区块包含跳转/复制等动作；底部仅一个 title — 实际上所有 CTA 都在悬浮层，移动端需要先点击让它常显，操作路径不直觉 | 1591–1668 |

#### 头部

| # | 问题 | 位置 |
|---|---|---|
| Hdr-01 | header 高度由 padding 决定（`16px*2 + input height ~52`），桌面端总高约 84px，过厚 | 370–382 |
| Hdr-02 | 搜索框 `border-radius: 16px` 与按钮 `border-radius: 16px` 完全一致，缺少视觉主次 | 411–447 |
| Hdr-03 | 主题/语言按钮的 size = 44×44（padding 12 + icon 20），但与搜索框高度 ~52 不对齐 | 434–447 |
| Hdr-04 | 移动端汉堡按钮 + 搜索 + 主题 + 语言四件套挤在一行，在 360px 屏上溢出风险高（lang text 已隐藏，但其他不变） | 全 header |

#### 侧栏

| # | 问题 | 位置 |
|---|---|---|
| Side-01 | 13 个分类按钮均 `padding: 14px 20px`、`font-weight: 900`、active 还放大 1.02 — 列表节奏过紧、active 跳动 | 312–342 |
| Side-02 | active 按钮的阴影 + 缩放 `transform: scale(1.02)` 会让父容器溢出 8px，被 `overflow-y: auto` 截断 | 334–339 |
| Side-03 | 分类图标全用 `tag` 单一图标，仅 "All" 用 `grid` — 区分度低 | 1682 |
| Side-04 | `sidebar-about` 卡片在低分辨率会被压到 nav 下方，但由于 `margin-top: auto` 永远固定底部，滚动时挡住下面的分类 | 343–367 |
| Side-05 | 移动端打开侧栏的 `display: flex` 切换没有过渡（直接出现），`sidebar-overlay` 也是 `display: block/none`，体验突兀 | 246–263 |

#### 弹窗

| # | 问题 | 位置 |
|---|---|---|
| Mod-01 | 图片弹窗 `image-modal-info` 仅在 `min-width:768 + hover + pointer:fine` 显示 — 移动端完全看不到提示词信息 | 966–1039 |
| Mod-02 | 提示词弹窗 `prompt-modal-panel` `max-height: min(760px, 100dvh-48px)` 在长提示词时滚动区是 body，而 actions 固定 — OK，但 actions 在窄屏 `flex-wrap: wrap` 会让 3 个按钮叠两行，体验下降 | 1041–1149 |
| Mod-03 | 图片弹窗 close 按钮 `top: 24px; right: 24px` 在 iPhone 刘海屏可能被遮 | 930–947 |

#### 加载 / 空态

| # | 问题 | 位置 |
|---|---|---|
| Empty-01 | `no-results` 圆角 `3rem` (48px)，与卡片 24px、按钮 16px 完全脱节 | 786–796 |
| Empty-02 | `no-results` 的 `padding: 128px 0` 在移动端过分占屏 | 786–796 |
| Empty-03 | 加载 spinner `64×64 + border 4px` 在桌面端尚可，但移动端略大 | 196–210 |

### 2.6 响应式

| # | 问题 |
|---|---|
| R-01 | 断点零散：`min-width: 640 / 768 / 1024 / 1280 / 1536` 五档 + `max-width: 360 / 480 / 520`，无文档化的"3 档（mobile/tablet/desktop）"语义 |
| R-02 | 卡片网格 1 → 2 → 3 → 4 列，但 4 列只在 ≥1536 触发，1280–1535 的常见笔记本宽度只有 3 列、卡片偏大 |
| R-03 | 没有 `@container` 容器查询，无法在侧栏开/关切换时改变内容区列数 |
| R-04 | header 在 < 640 时 lang 文字消失，但 search input 仍占据 `flex:1` — 在 360px 上输入框会被挤到 ~150px |
| R-05 | 移动端 `prompt-card-img-overlay` 的覆盖在某些 Android 浏览器（无 hover）会一直可见，遮住缩略图主体 38% |

### 2.7 无障碍（A11y）& 动效

| # | 问题 |
|---|---|
| A-01 | focus ring 颜色 `rgba(34,197,94,0.35)` 在浅色背景上对比度可能 < 3:1（WCAG AA 推荐 ≥ 3:1） |
| A-02 | 主题切换按钮 `aria-label` 永远是"Toggle Theme"，未表明当前是 Light/Dark — 屏幕阅读器无法确认状态 |
| A-03 | 语言切换同上：未通过 `aria-pressed` 或动态 label 表达状态 |
| A-04 | `prefers-reduced-motion` 仅覆盖卡片与弹窗动画，未覆盖 spinner、shimmer、sidebar 滑入 |
| A-05 | sidebar 在移动端打开后未将焦点移入侧栏第一个分类按钮，关闭后未还原焦点 |
| A-06 | 移动端 hover-actions 按钮 min-height 36/38px < 44px iOS HIG 推荐触摸目标 |
| A-07 | 卡片整体没有 `role="article"` 或 `aria-labelledby`，对屏幕阅读器是一组散乱按钮 |

### 2.8 性能 / 实现层

| # | 问题 |
|---|---|
| P-01 | sidebar / header / sidebar-overlay / image-modal 全部启用 `backdrop-filter: blur(...)`，老 Android 与 Safari iOS 14 性能差 |
| P-02 | 卡片图片使用 IntersectionObserver 懒加载，但 hover 时同时触发 transform + filter（saturate/contrast）— 触发整张图重绘 |
| P-03 | 全局滚动条样式仅适配 WebKit，FF 用户看到默认滚动条与设计风格不一致 |

---

## 3. 升级方案总览（设计原则）

### 3.1 核心方向：从"重装饰"到"轻克制"

| 维度 | 现在 | 升级后 |
|---|---|---|
| 字重默认值 | 900 | **500（正文）/ 600（强调）/ 800（标题）** |
| 大写 + 字距 | 14+ 处 | **保留 ≤ 3 处**（仅 Logo、关键 KPI 数字标签） |
| 阴影 | 6 套乱用 | **3 套语义化**：`shadow-sm / shadow-md / shadow-lg` |
| 圆角 | 8 ~ 48px 自由值 | **5 档令牌**：`radius-sm 8 / md 12 / lg 16 / xl 20 / pill 999` |
| 主色使用 | 全页绿 | **保留品牌绿用于 1 个主 CTA + active 状态**，其余降级到中性灰 |
| 动效 | 多变量同时变 | **聚焦 1 ~ 2 个属性变化**（border + 轻 shadow，不缩放） |

### 3.2 设计令牌系统

```
颜色层
  --bg-base          页面底色
  --bg-surface       一级承载（卡片）
  --bg-surface-2     二级承载（嵌套区域、modal panel）
  --bg-elevated      浮起层（sticky header / sidebar 玻璃）
  --bg-hover         悬停背景
  --bg-active        激活背景

  --fg-primary       主文字
  --fg-secondary     次文字 / muted
  --fg-tertiary      占位、辅助
  --fg-on-brand      品牌色上的前景

  --border-subtle    极弱分隔
  --border-default   默认分隔
  --border-strong    输入框、focus

  --brand            #22C55E（保持）
  --brand-soft       8% 透明度，用于背景
  --brand-strong     hover 加深
  --ring             focus 环（brand 50% + 2px）
  --danger / --warning / --success（备用，本次仅声明）

  --shadow-color-sm / -md / -lg

排版
  --text-2xs 11 / --xs 12 / --sm 13 / --base 14 / --md 15 / --lg 17 / --xl 20 / --2xl 26 / --3xl 36
  --leading-tight 1.2 / --leading-snug 1.4 / --leading-normal 1.55 / --leading-relaxed 1.7
  --weight-regular 500 / --weight-medium 600 / --weight-semibold 700 / --weight-bold 800

间距（4 px 基）
  --space-1 4 / -2 8 / -3 12 / -4 16 / -5 20 / -6 24 / -8 32 / -10 40 / -12 48 / -16 64

圆角
  --radius-sm 8 / --md 12 / --lg 16 / --xl 20 / --pill 999

阴影
  --shadow-sm  0 1px 2px var(--shadow-color-sm)
  --shadow-md  0 4px 12px var(--shadow-color-sm), 0 2px 4px var(--shadow-color-sm)
  --shadow-lg  0 12px 32px var(--shadow-color-md), 0 4px 8px var(--shadow-color-sm)

动效
  --duration-fast 120 / --normal 180 / --slow 280
  --easing-standard cubic-bezier(0.2, 0, 0, 1)
  --easing-emphasized cubic-bezier(0.3, 0, 0, 1)

布局
  --sidebar-w 264px（从 288 减小）
  --header-h 60px（从 ~84 减小）
  --content-max 1440px（替换 1536）
```

### 3.3 主题对照表

| Token | Light | Dark |
|---|---|---|
| --bg-base | `#FAFAFA` | `#0B0F19` |
| --bg-surface | `#FFFFFF` | `#111726` |
| --bg-surface-2 | `#F4F6F8` | `#171F2E` |
| --bg-elevated | `rgba(255,255,255,0.85)` | `rgba(11,15,25,0.78)` |
| --bg-hover | `#F1F3F5` | `#1B2434` |
| --bg-active | `rgba(34,197,94,0.10)` | `rgba(34,197,94,0.16)` |
| --fg-primary | `#0F172A` | `#F1F5F9` |
| --fg-secondary | `#5B6573` | `#94A3B8` |
| --fg-tertiary | `#8A93A1` | `#64748B` |
| --border-subtle | `#EEF0F3` | `#1E2738` |
| --border-default | `#E2E6EC` | `#27314A` |
| --border-strong | `#C9D0D9` | `#3A4660` |
| --shadow-color-sm | `rgba(15,23,42,0.06)` | `rgba(0,0,0,0.4)` |
| --shadow-color-md | `rgba(15,23,42,0.10)` | `rgba(0,0,0,0.55)` |
| --ring | `rgba(34,197,94,0.45)` | `rgba(34,197,94,0.55)` |

> 浅色 `#FAFAFA` 而非纯白：减少卡片浮起所需阴影，让"白色卡片"变成第一层。
> 深色 `#0B0F19` 而非 `#020617`：避免 OLED 全黑造成的层级丢失。

---

## 4. 分模块改造规格

### 4.1 全局基础

- **R-G-01** 替换 `:root` / `.dark` 中现有 5 个变量为第 3.2 节完整 token；保留 `--background / --foreground / --primary / --card / --border / --muted` 作为别名供过渡期内 JS 不变；
- **R-G-02** 字体：`body { font-family: 'Fira Sans', ...; font-weight: var(--weight-regular); }`；
- **R-G-03** 默认 `letter-spacing: 0`；只有 `[data-display="kicker"]` 等特定类才允许 ≥ 0.08em；
- **R-G-04** 滚动条同时支持 Firefox：`scrollbar-color: var(--border-strong) transparent; scrollbar-width: thin;`；
- **R-G-05** 选区颜色：`::selection { background: var(--brand-soft); color: var(--fg-primary); }`；
- **R-G-06** `focus-visible` 全局规则：`outline: none; box-shadow: 0 0 0 2px var(--bg-base), 0 0 0 4px var(--ring);`（双层环，保证浅深背景都可见）；
- **R-G-07** 将所有 `font-weight: 900` 收敛：标题 800、按钮 700、正文 500、副文 500；
- **R-G-08** 删除 `.uppercase` + `letter-spacing > 0.2em` 用法，仅保留 sidebar-cat-label / footer-copy 两处装饰性。

### 4.2 头部 Header

- **R-H-01** 高度收敛到 `--header-h: 60px`，padding 改为 `0 var(--space-6)`，内部用 flex + `align-items: center`；
- **R-H-02** 浅色背景 `var(--bg-elevated)` + `backdrop-filter: blur(16px)`；深色同；底部分隔由 `border-bottom: 1px solid var(--border-subtle)` 提供；
- **R-H-03** 搜索框：高度 40，圆角 `--radius-lg`，左 icon 居中，placeholder `--fg-tertiary`，focus 时 `border-color: var(--border-strong); box-shadow: 0 0 0 3px var(--ring);`；
- **R-H-04** Action 按钮（主题、语言）：尺寸 40×40，圆角 `--radius-md`，背景透明，hover 时 `var(--bg-hover)`，**移除 border**；
- **R-H-05** 语言按钮文本 `ZH/EN` 在 ≥ 480px 即可显示（不必等 640），并加 `aria-pressed`；
- **R-H-06** 主题按钮加 `aria-label` 动态："切换到深色 / Switch to dark"；
- **R-H-07** 汉堡按钮在 < 1024px 显示，与 action 按钮同尺寸 40×40；
- **R-H-08** 在 < 480px：搜索框高度保持 40，header padding 缩为 `0 var(--space-4)`，按钮间距 `--space-1`。

### 4.3 侧栏 Sidebar

- **R-S-01** 宽度 `--sidebar-w: 264px`；移动端打开时宽度 `min(280px, 84vw)`，加 `transform` 过渡；
- **R-S-02** 桌面常驻：移除阴影，仅保留 `border-right: 1px solid var(--border-subtle)`；移除 `backdrop-filter`（桌面背景同 base，无需玻璃）；
- **R-S-03** sidebar-inner padding 从 32 → `var(--space-5) var(--space-5)`；
- **R-S-04** Logo 块：`margin-bottom: var(--space-6)`（24），icon 容器 40×40 替代 48×48；品牌色保留但描边内阴影去除；
- **R-S-05** 分类区标题 `sidebar-cat-label` 字号 `--text-2xs`，weight `--weight-semibold`，去除大写大字距，保留少量 letter-spacing 0.06em；
- **R-S-06** `cat-btn`：高度 36，padding `var(--space-2) var(--space-3)`，圆角 `--radius-md`，weight `--weight-medium`，hover `var(--bg-hover)`，active 用 `var(--bg-active)` + `color: var(--brand-strong)`，**取消 transform: scale**，仅文字加粗到 600；
- **R-S-07** 各分类配独立图标（grid / users / palette / camera / type / sparkles / gamepad-2 / box / building / bar-chart / shopping-bag / book / file-text）—> 在 `ICONS` 表中扩充 13 个 lucide 同款 SVG 路径；
- **R-S-08** sidebar-about：移到 sidebar-inner 内底部并去除独立 padding；卡片背景 `--bg-surface-2`，圆角 `--radius-lg`；可选项；
- **R-S-09** active 按钮加 chevron 图标的尺寸缩到 12（icon-3 已存在），改为 `opacity: 0.6`；
- **R-S-10** 移动端打开/关闭加过渡：`transform: translateX(-100%) → translateX(0)`，时长 `--duration-normal`，缓动 `--easing-emphasized`；overlay 同步 `opacity` 过渡；
- **R-S-11** 焦点管理：开启时第一个分类按钮自动获取焦点；关闭时返回汉堡按钮。

### 4.4 内容区与标题

- **R-C-01** content-section padding：`< 768px: var(--space-4) var(--space-4); 768–1280: var(--space-6) var(--space-6); ≥ 1280px: var(--space-8) var(--space-10);`；
- **R-C-02** content-max width 1440px；
- **R-C-03** section-header 移动 column / 桌面 row 不变，但 margin-bottom 从 40 → `var(--space-6)`（24）；
- **R-C-04** section-title：去除 uppercase + 负字距，桌面 32px / 移动 24px，weight 800，line-height 1.15，颜色 `--fg-primary`；
- **R-C-05** section-tag：去除 uppercase + 0.3em 字距，改为带 8×8 dot 前缀的小标签，字号 `--text-xs`，颜色 `--brand-strong`，weight 600；
- **R-C-06** section-count：`padding: 6px 12px`，圆角 `--radius-pill`，背景 `--bg-surface-2`，字号 `--text-xs`，数字与文字字重一致 600，去掉巨大数字 18px，统一节奏。

### 4.5 卡片网格

- **R-CG-01** gap 桌面 `var(--space-5)` (20)，移动 `var(--space-4)` (16)；
- **R-CG-02** 列数断点：1（默认）→ 2 (≥ 600px) → 3 (≥ 960px) → 4 (≥ 1280px) → 5 (≥ 1600px)。注意：因为有侧栏，主区在 1280px 屏宽时实际宽度约 1016px，3 列卡片 ~328px 合适；
- **R-CG-03** 无水平 scroll，溢出兜底用 `min-width: 0`。

### 4.6 卡片 Card

- **R-CD-01** 圆角统一 `--radius-lg`（16）；
- **R-CD-02** 背景：`var(--bg-surface)`，**去除渐变**；
- **R-CD-03** 边框：`1px solid var(--border-subtle)`，hover 变 `--border-strong`；
- **R-CD-04** 阴影：默认 `--shadow-sm`，hover `--shadow-md`，**移除位移**（不再 `translateY(-4px)`，保持稳定）；
- **R-CD-05** hover 仅做：边框加深 + 阴影抬一档 + 图片轻微 `scale(1.02)`，去掉 saturate/contrast；
- **R-CD-06** 图片容器 `aspect-ratio: 3/4`（更现代），去除 min/max-height；
- **R-CD-07** 卡片底部 body：padding 12 16 16，gap 8，去掉 `min-height: 104px`，去掉 `justify-content: center`；
- **R-CD-08** 标题：`--text-md`（15）/ weight 700 / line-height 1.35 / line-clamp 2 / 颜色 `--fg-primary`；hover 不变色（避免太多变量），改为整卡 border 提示；
- **R-CD-09** 在 body 增加一行**永久显示**的 meta：分类 chip + 操作图标按钮组（Prompt / Remix / Source），规格见 R-CD-10。**这是关键变更：把目前藏在悬浮层的 CTA 显式化**；
- **R-CD-10** 操作按钮组：3 个 32×32 图标按钮，gap 4，圆角 `--radius-md`，背景透明，hover `--bg-hover`，touch ≥ 40×40 通过外层 padding 实现；
- **R-CD-11** 图片悬停仅在**桌面 hover-capable** 设备显示半透明遮罩 + 标题预览（视觉锦上添花）；移动端不再依赖 hover；
- **R-CD-12** 整张卡片成为可访问的 `role="article"`，`aria-labelledby="card-title-{id}"`；
- **R-CD-13** 图片懒加载占位：去除 shimmer 动画在 `prefers-reduced-motion` 时退化为纯色块。

### 4.7 弹窗

#### 图片放大弹窗

- **R-MI-01** 背景遮罩 `rgba(8,12,20,0.86)`，blur 8；
- **R-MI-02** 关闭按钮 40×40 圆角 pill，位置 `top: max(16px, env(safe-area-inset-top))`，`right: max(16px, env(safe-area-inset-right))`；
- **R-MI-03** 移动端**也显示**信息条（kicker + title + 1 行 prompt 摘要 + Remix 按钮），底部固定，背景同浅色卡的 surface-2；
- **R-MI-04** 信息条在桌面 hover 才高亮显示主操作按钮，避免主图被持续遮挡。

#### 提示词弹窗

- **R-MP-01** 圆角 `--radius-xl`（20），panel 背景 `--bg-surface`；
- **R-MP-02** header 渐变去除，改为单色背景 + 底部 1px 分隔；
- **R-MP-03** body 内 `pre` 圆角 `--radius-md`，背景 `--bg-surface-2`，字体 `Fira Code`，字号 13/line-height 1.7；
- **R-MP-04** 底部 actions：3 个按钮平均分布 `flex: 1 1 0`，最小宽度 0，超过 480px 时不换行；< 480px 时支持纵向堆叠；
- **R-MP-05** 主操作（Remix）使用品牌色实心，次操作（Copy / Source）使用次级（surface-2 + border）— 形成主次层级；
- **R-MP-06** Esc 关闭、Tab 焦点陷阱（已实现，保留），但需在打开时存储 `aria-hidden="true"` 给主区域，关闭后还原；
- **R-MP-07** safe-area 适配：在 iPhone 全面屏底部加 `padding-bottom: env(safe-area-inset-bottom)`。

### 4.8 加载 / 空态

- **R-E-01** 空态圆角统一 `--radius-xl`，padding 移动 48 / 桌面 80；
- **R-E-02** 空态图标 48×48 → 56×56；
- **R-E-03** 空态文字两段：标题（`--text-lg` weight 700）+ 说明（`--text-sm` muted），按钮文字 `--text-sm` weight 600；
- **R-E-04** 加载 spinner 移动端 48×48，桌面端 56×56；
- **R-E-05** loading-text 字号 `--text-xs`，去除 0.1em 字距与 uppercase。

### 4.9 页脚 Footer

- **R-F-01** padding 移动 `var(--space-8) var(--space-4)` / 桌面 `var(--space-12) var(--space-10)`；
- **R-F-02** 移除背景色变化，仅 `border-top: 1px solid var(--border-subtle)`；
- **R-F-03** Logo 区与右侧链接：移动端纵向、桌面横向（保留），但 brand-name 去 uppercase + 0.25em 字距，改为 weight 700 普通排印；
- **R-F-04** copyright 文字 `--text-xs`，weight 500，颜色 `--fg-tertiary`，去除 uppercase 与 0.4em 字距；
- **R-F-05** GitHub 链接 40×40 与 header action 风格一致。

---

## 5. 主题与响应式策略

### 5.1 浅色 / 深色

- 唯一切换入口：`<html class="light|dark">`；保留 `localStorage.theme` 持久化；
- 系统偏好：首次进入若 `localStorage.theme` 为空，读取 `prefers-color-scheme` 跟随系统（**新增**）；
- 切换时给 `<html>` 加 `data-theme-transitioning` 类，CSS 全局 `transition: background-color 200ms, color 200ms;` 仅在该类存在的 250ms 内生效，避免常规 hover 也带颜色过渡。

### 5.2 三档响应式（语义化文档）

| 档 | 范围 | 特征 |
|---|---|---|
| Mobile | ≤ 639 | 单列卡片、汉堡侧栏、紧凑 header |
| Tablet | 640 – 1023 | 双列卡片、侧栏抽屉，header 双 action |
| Desktop | ≥ 1024 | 常驻侧栏、3+ 列卡片，全功能 |
| Wide | ≥ 1280 | 4 列卡片、加大 padding |
| Ultra | ≥ 1600 | 5 列卡片，content-max 1440 居中 |

> 内部断点变量：`--bp-sm 640 / md 768 / lg 1024 / xl 1280 / 2xl 1600`；CSS 中使用具体像素值，不在 media query 引用变量（不支持）。

### 5.3 移动端清单

- header 高度 ≤ 56；
- 所有可点目标 ≥ 40×40，关键 CTA ≥ 44×44；
- 卡片操作显式化（永久可见，不再依赖 hover）；
- 弹窗信息条在移动端可见；
- 安全区适配 `env(safe-area-inset-*)`；
- 横向滚动 0（任何宽度下不出现）。

---

## 6. 无障碍补强

| ID | 项 |
|---|---|
| A11Y-01 | 主题/语言切换的 `aria-label` 表达当前状态（即将切换到 X / Switch to X） |
| A11Y-02 | sidebar 打开/关闭时焦点管理（首项 / 还原汉堡按钮），已在 4.3 R-S-11 |
| A11Y-03 | `<main>` 容器加 `aria-busy="true"` 在加载态 |
| A11Y-04 | 卡片 `role="article"` + `aria-labelledby` |
| A11Y-05 | 弹窗打开时给主区 `inert` 属性（现代浏览器）+ `aria-hidden="true"` 双保险 |
| A11Y-06 | 颜色对比：所有文本对其背景 ≥ 4.5:1（正文）/ 3:1（大字）— 主要责任在 token 表（第 3.3 节）已选过 |
| A11Y-07 | `prefers-reduced-motion` 全覆盖：spinner 改为旋转极慢或淡入；shimmer 改静态色；卡片 hover 取消所有 transform |
| A11Y-08 | focus-visible 的双层环（R-G-06）即使在浅色 / 深色 / 玻璃背景下都可见 |

---

## 7. 实施计划

> 单文件项目无构建系统，按"先 token、再组件、最后 polish"顺序，分 4 个 commit，每步可独立运行验证。

### Phase 1 · 设计令牌（约 80 行 CSS）
1. 替换 `:root` / `.dark` 变量；
2. 添加全局 `font-weight / letter-spacing / focus-visible / scrollbar / selection / transition` 基础规则；
3. **验证点**：页面整体颜色 / 间距视觉与之前接近，但深浅主题对比度更舒适。

### Phase 2 · 头部 / 侧栏 / 内容区结构
1. Header 重写（高度、按钮风格、搜索框）；
2. Sidebar 重写（宽度、按钮风格、移动端过渡）；
3. content-section / section-header 重写；
4. **验证点**：Lighthouse Performance 不退化；移动端无横向滚动。

### Phase 3 · 卡片 / 弹窗 / 空态
1. 卡片重写（含 body 永久 CTA）— 需调整 `createCard` JS（轻改）；
2. 图片弹窗 / 提示词弹窗样式更新（无 JS 改动）；
3. 空态 / 加载态 / footer；
4. **验证点**：四象限截图（mobile/desktop × light/dark）对比；键盘可达通过 Tab 全部 reach。

### Phase 4 · A11y / 性能 polish
1. ARIA 状态、焦点管理、reduced-motion；
2. 移除多余 `backdrop-filter`；
3. **验证点**：axe-core 无 critical 错误；3G Fast 网络下首屏 < 2.5s。

> 实施过程中允许：
> - 在 `index.html` 中**保留旧类名**作为别名，避免 DOM 结构大改导致 JS 出 bug；
> - 部分 JS 拼接 HTML 处需配合修改（卡片 body 增加 chip 行、操作图标行）；
> - 不引入新依赖，所有图标用现有 inline SVG 系统补充。

---

## 8. 验收标准

### 8.1 视觉验收（必须）

- [ ] 4 张截图对比（mobile/desktop × light/dark），新版整体噪声明显减少；
- [ ] 任意单页所见字重不超过 3 种、字号不超过 6 种、圆角不超过 4 种；
- [ ] 主色（绿色）使用次数从 ~15 处压缩到 ≤ 6 处（logo / brand 字 / 主 CTA / active / focus ring / loading 进度色）；
- [ ] 卡片不再依赖悬浮层暴露所有 CTA。

### 8.2 体验验收（必须）

- [ ] 移动端首屏（375×667）能看到 ≥ 1 张完整卡片 + 标题区，无横向滚动；
- [ ] 桌面 1440 屏，3 列卡片，每行卡片之间间距视觉等距；
- [ ] 所有按钮 hover / focus / active 三态明确；
- [ ] 主题切换瞬间无"白屏闪烁"，颜色平滑过渡；
- [ ] 系统级 `prefers-color-scheme` 首次访问被尊重。

### 8.3 技术验收（必须）

- [ ] 文件仍是单 `index.html`，无新增依赖；
- [ ] 数据加载流程未改动（`data.manifest.json` + `data.js` + version cache）；
- [ ] 双语切换、主题切换、搜索、分类、加载更多功能 0 回归；
- [ ] `prefers-reduced-motion: reduce` 状态下页面无明显动效；
- [ ] 浏览器：Chrome ≥ 110、Safari ≥ 16、Firefox ≥ 110、iOS Safari ≥ 16、Android Chrome ≥ 110，全部正常；
- [ ] Lighthouse 桌面 Performance ≥ 92，A11y ≥ 95，Best Practices ≥ 95。

### 8.4 可选项（Nice to have）

- [ ] 容器查询优化卡片网格（侧栏开/关时主区列数自适应）；
- [ ] 添加键盘快捷键（`/` 聚焦搜索，`Esc` 关闭弹窗已有）；
- [ ] 添加 "复制成功" toast 替代当前按钮内变色提示。

---

## 9. 附：度量速查表

| 项 | 目标值 |
|---|---|
| 字号种类（实际使用） | ≤ 7 |
| 字重种类 | ≤ 4 |
| 圆角种类 | ≤ 5 |
| 阴影层级 | 3 |
| 颜色 token | ≤ 22（含双主题各一） |
| 间距阶梯 | 10 档（4 ~ 64px） |
| 断点 | 5（sm/md/lg/xl/2xl） |
| 动效持续 | 3 档（120/180/280ms） |
| 缓动函数 | 1 主用 + 1 强调 |

---

## 10. 风险与回滚

- 所有改动集中在 `index.html` 一个文件，回滚成本 = `git revert`；
- 实施过程中保留旧类名作为别名（约 20 个），降低 JS 字符串拼接出错概率；
- 视觉差异较大，需准备 4 张前后对比图放在 `docs/requirement/screenshots/` 供回顾；
- 如 Phase 3 因卡片结构变更触发 JS 回归，单独回滚 Phase 3 的 commit 即可，Phase 1/2 可独立保留。
