> 本文件原按本机路径编写；在本仓库中，对应文件位于 `versions/current/`，把文中的 `versions/current/` 视为 `versions/current/` 即可。

# 学习通脚本（chaolucky18/xuexitongScript）使用说明

> 仓库地址：https://github.com/chaolucky18/xuexitongScript
> 本地副本：`versions/current/`
> 版本：V3.3.0（v3_optimized.user.js），仓库最后更新 2026-10-16，约 4.4k Star。

## 一、这个脚本能做什么

普通版（v3_optimized.js / v3_optimized.user.js）只做三件事：

1. 自动识别课程播放页 iframe 里的 `<video>`，自动 `play()`，播放失败自动静音重试；
2. 视频结束后自动在左侧 `#coursetree` 目录树里点“下一节”，跨章节也会继续；
3. 遇到“学习目标”等非视频步骤，自动点顶部“2视频”页签；遇到“章节测验”页，点“下一节”跳过（最多 3 次，防循环）。

它 **不会替你答题**。章节测验只是被跳过，测验任务点仍然是未完成状态。要自动答题，用下面的 DeepSeek 控制台版。

默认参数：

```javascript
playbackRate: 1.5        // 倍速
autoplay: true
retryInterval: 2000
maxRetries: 10
videoCheckInterval: 1000
autoAdvanceNoVideo: false // 无视频小节不自动跳，避免课件未完成时反复提示
```

## 二、方案 A：Tampermonkey 油猴版（推荐，装一次长期用）

1. 给 Edge / Chrome 安装 Tampermonkey 扩展：
   - Edge 扩展商店搜索 `Tampermonkey`；
   - 或打开 https://microsoftedge.microsoft.com/addons/ → 搜索 Tampermonkey → 获取。
2. 安装脚本，二选一：
   - **在线装**：打开 https://github.com/chaolucky18/xuexitongScript/blob/master/v3_optimized.user.js → 点右上角 `Raw` → Tampermonkey 自动弹出安装页 → 点“安装”。
   - **本地装**：打开 Tampermonkey 管理面板 → `实用工具` → `从文件导入` → 选择本目录的 `v3_optimized.user.js` → 安装。
   - 也可以直接把 `v3_optimized.user.js` 拖进已装 Tampermonkey 的浏览器窗口。
3. 打开学习通课程播放页，地址形如：
   `https://mooc1.chaoxing.com/mycourse/studentstudy?courseId=...&clazzid=...`
   或 `https://mooc2-ans.chaoxing.com/mycourse/studentstudy?...`
4. 刷新页面。按 F12 打开 Console，看到绿色日志
   `=== 学习通自动刷课脚本 V3 优化版启动 ===`
   即表示生效；左侧目录会自动高亮并开始播放。

匹配范围只有 `studentstudy` 播放页，其他页面（首页、考试、资料）不会执行。

## 三、方案 B：F12 控制台版（不装扩展，临时用）

1. 打开学习通课程播放页。
2. 按 `F12` → 切到 `Console`。
3. 第一次粘贴若提示 “Don't paste code...”，先手动输入 `allow pasting` 回车（Edge/Chrome 的反粘贴保护）。
4. 用记事本打开本目录 `v3_optimized.js`，`Ctrl+A` 全选、`Ctrl+C` 复制，粘贴到 Console，回车。
5. 看到启动日志即成功。之后可在 Console 用：

```javascript
app.run()                          // 重新接管当前页面
app.nextUnit()                     // 手动切下一节
app.configs.playbackRate = 1       // 改回 1 倍速（默认 1.5）
app.configs.autoAdvanceNoVideo = true  // 无视频小节自动跳过（确认课件已完成再用）
app.cellData                       // 查看当前章节/小节/标题
```

注意：刷新页面后脚本会消失，需要重新粘贴；同一页面不要重复粘贴多次，否则监听器叠加、日志重复。

## 四、工作原理与已知限制

- 依赖的页面结构：`#coursetree`、`.posCatalog_select`、`.posCatalog_name`、`.prev_white`、`.prev_title`、`#prevNextFocusNext`。学习通改版后这些选择器可能失效，脚本会打印“未检测到课程目录 / 找不到视频列表”。
- 视频在最多 2 层 iframe 内查找，选择器为 `video#video_html5_api`、`video[id*="video_html5"]`。
- 页面使用 `code.jquery.com` 的 jQuery 3.6.0；如果公司/校园网加载失败，脚本会停在等待状态——先看 Network 里 jQuery 是否 200，或把脚本第 16 行改成国内 CDN。
- 默认 1.5 倍速。部分学校/平台会把倍速播放记为异常，想稳妥就设 `app.configs.playbackRate = 1`。
- 无视频页面（PPT/文档/作业）默认不自动跳，防止“当前章节还有任务未完成”的死循环，需要手动 `app.nextUnit()` 或开启 `autoAdvanceNoVideo`。
- 浏览器最小化/切后台时，部分浏览器仍会暂停视频；脚本监听了 `visibilitychange`/`blur` 尝试恢复，但建议单独开一个窗口保持前台。
- 已知 issue：#95 同一小节有多个“视频”页签时，播完第一个可能直接跳下一章；#65 网络慢时切章后播放器未渲染导致脚本停止（可在 `play()` 找不到视频时加重试）。介意的话用仓库 fork 的修复分支或自行改。

## 五、DeepSeek 控制台版（自动答章节测验）

目录：`versions/current/`

和普通版不是一套东西：它通过本地 Node 服务调用 DeepSeek API，识别单选/多选/判断题并自动作答、提交、下一节。

前置条件：Node.js（本机 `C:\Program Files\nodejs\node.exe`，v24.21.0 可用）、DeepSeek API Key（会产生调用费用）。

步骤：

1. 确认整个 `deepseek-console` 文件夹在本机（不要只拿一个文件）。
2. 双击 `start-local-service.cmd`（仓库 README 里叫“启动 DeepSeek 本地服务.cmd”，实际文件名是 `start-local-service.cmd`）。
3. 黑色窗口提示 `请粘贴 DeepSeek API Key 后按 Enter（输入不显示）`，粘贴 Key 回车。看到“本地服务已启动”后**保持窗口打开**。
   - 服务监听 `http://127.0.0.1:37841`，只允许 `*.chaoxing.com` 的 Origin。
   - 每次启动服务都会把 `xuexitong-console.js` 里的 `__LOCAL_TOKEN__` 替换成新的临时令牌，所以**必须启动服务后重新复制该文件**。
4. 用记事本打开 `xuexitong-console.js`，`Ctrl+A` `Ctrl+C`。
5. 在 Edge 打开学习通课程播放页 → F12 → Console → 粘贴执行。
   - 首次会弹出“学习通自动任务辅助窗口”，用于整页跳转后自动重启脚本，允许 `mooc1.chaoxing.com` 弹窗并保持该小窗。
6. 脚本自动：视频页静音播放（不设倍速）→ 播完点“下一节”；测验页识别题目 → 调 DeepSeek → 勾选 → 提交（含二次确认）→ 等成绩 → 点“下一节”。

调试命令：

```javascript
app.inspectQuiz()   // 查看识别到的题目/选项
```

注意：
- 题目和选项会发送到 DeepSeek API，按 token 计费；模型名写死 `deepseek-flash`，输出上限 8000 tokens。
- 题目图片、图表题、跨题材料不会发送，识别可能出错，提交前最好抽查。
- 如果服务窗口退出，页面脚本会提示“无法连接本地 DeepSeek 服务”，重新启动服务并重新复制脚本。
- 测验在 iframe 内时可能找不到提交按钮（issue #91），遇到就手动提交。

## 五-补、用第三方 / 中转 API Key

可以，但要分清 key 的类型。脚本默认写死 `https://api.deepseek.com/chat/completions` 和模型 `deepseek-flash`，直接把第三方 key 填进原版启动窗口，常见结果是 401 / 404 / 400。

### 1. 第三方卖的是“DeepSeek 官方接口的转发”

中转域名背后就是 api.deepseek.com、完整兼容官方参数（含 `thinking`、`response_format`）——直接双击原版 `start-local-service.cmd`，粘贴 key 即可，不用改。

### 2. OpenCode Go（当前使用）—— 已内置预设

OpenCode Go 是 `opencode.ai/inference/go`，不是普通 OpenCode，也不是 OpenDesign。根据 OpenCode 官方 Go 文档和模型接口返回：

- Chat Completions 地址：`https://opencode.ai/inference/go/openai/v1/chat/completions`
- 模型 ID：`deepseek-v4.1-flash`（DeepSeek V4.1 Flash 1214）
- 支持 `reasoning_effort`（low / high / max）和 `response_format: json_object`
- 需要在 `Authorization: Bearer <key>` 之外带 `User-Agent` 和 `x-opencode-session`

直接双击 `deepseek-console\start-local-service-opencode.cmd`，粘贴以 `oc_sk_` 开头的 OpenCode Go API Key。预设内容：

```bat
set "DEEPSEEK_API_URL=https://opencode.ai/inference/go/openai/v1/chat/completions"
set "DEEPSEEK_MODEL=deepseek-v4.1-flash"
set "DEEPSEEK_SIMPLE=2"
set "DEEPSEEK_USER_AGENT=xuexitong-helper/1.0"
```

`deepseek-request.mjs` 会自动给每个本地服务进程生成一个稳定的 `x-opencode-session`。OpenCode Go 有 5 小时、每周、每月额度限制，返回里的 `usage.opencode` 可以看到消耗；限流时会返回 429。

### 3. OpenDesign Go（go.open-design.ai）—— 旧预设，保留备用

OpenDesign Go 的 API 是标准 OpenAI 兼容接口，实测文档给出：

- Chat Completions 地址：`https://amr-link.open-design.ai/v1/chat/completions`
- DeepSeek V4.1 Flash 的模型 ID：`deepseek-v4.1-flash`（页面写作 `deepseek-v4.1-flash`，别写成 `deepseek-flash`）
- 支持 `reasoning_effort`（low / medium / high / max）和 `response_format`

直接双击 `deepseek-console\start-local-service-opendesign.cmd`，粘贴 OpenDesign 控制台生成的 API Key 即可。预设内容：

```bat
set "DEEPSEEK_API_URL=https://amr-link.open-design.ai/v1/chat/completions"
set "DEEPSEEK_MODEL=deepseek-v4.1-flash"
set "DEEPSEEK_SIMPLE=2"
```

`DEEPSEEK_SIMPLE=2` 的含意是：发送 `reasoning_effort: low` 和 `response_format: {type:"json_object"}`，但不发送 DeepSeek 官方的 `thinking` 字段。如果 OpenDesign 对 `response_format` 报错，把 `2` 改成 `1` 再启动。

### 4. OpenAI 兼容中转（大多数中转站属于这种）

已给你准备好适配版：

1. 用记事本打开 `deepseek-console\start-local-service-relay.cmd`，改顶部三行：

```bat
set "DEEPSEEK_API_URL=https://你的中转域名/v1/chat/completions"
set "DEEPSEEK_MODEL=deepseek-chat"
set "DEEPSEEK_SIMPLE=1"
```

- `DEEPSEEK_API_URL`：中转站控制台给的 Base URL + `/chat/completions`，有的站是 `https://xxx.com/v1`，就补成 `https://xxx.com/v1/chat/completions`。
- `DEEPSEEK_MODEL`：填中转站模型列表里真实存在的名字，常见 `deepseek-chat`、`deepseek-v3`、`deepseek-reasoner`；不要照抄 `deepseek-flash`，多数中转没有这个名。
- `DEEPSEEK_SIMPLE`：`1` = 最简，只发 `max_tokens`；`2` = OpenAI 兼容增强，发 `reasoning_effort` + `response_format`，不发 `thinking`；空/`0` = 官方 DeepSeek，三个参数都发。中转报 `400 unknown field` 时用 1。

2. 双击 `start-local-service-relay.cmd`，粘贴第三方 key（输入不回显、不落盘）。
3. 其余步骤和官方版一样：启动服务后重新复制 `xuexitong-console.js` → 课程页 Console 粘贴。

### 5. 先单独测 key 能不能用（强烈建议）

在 PowerShell 7 里跑，返回 JSON 就说明 key、地址、模型名三者都对：

```powershell
$key  = 'sk-你的第三方key'
$body = @{
  model    = 'deepseek-chat'
  messages = @(@{ role = 'user'; content = '只输出JSON：{"ok":true}' })
} | ConvertTo-Json -Depth 5
Invoke-RestMethod -Uri 'https://你的中转域名/v1/chat/completions' -Method Post `
  -Headers @{ Authorization = "Bearer $key"; 'Content-Type' = 'application/json' } `
  -Body $body
```

### 6. 第三方 key 常见错误对照

| 返回 | 含义 | 处理 |
|---|---|---|
| 401 `invalid api key` | key 不对，或 key 不属于这个中转域名 | 核对 key 与 Base URL 是否同一家 |
| 404 `model not found` | 模型名不存在 | 换中转站模型列表里的名字，如 `deepseek-chat` |
| 400 `unknown field: thinking` | 中转不支持 DeepSeek 专属参数 | `DEEPSEEK_SIMPLE=1` |
| 400 `response_format` | 中转不支持 JSON 模式 | `DEEPSEEK_SIMPLE=1`（脚本已做 JSON 提取兜底） |
| 429 | 余额/频率限制 | 换 key 或降速，别并发跑多门课 |
| 返回带 ```` ```json ```` 围栏 | 模型没按纯 JSON 输出 | 新版 `deepseek-request.mjs` 已自动剥围栏 |

### 7. 完全不同的厂商 key（Claude / Gemini 官方 key 等）

它们不是 OpenAI 格式，不能直接填。要么在中转站开一个 OpenAI 兼容通道，要么自己写适配层：脚本只要求接口返回 `choices[0].message.content` 且用 `Authorization: Bearer KEY`。请求从本机 Node 服务发出，不走浏览器，所以没有 CORS 问题。

## 五-补二、2026-11-30 修复：视频播完不自动切下一节

原版 `xuexitong-console.js` 的 `goToNextStep()` 只用“页签标题是否变化”判断是否切节成功。连续两个小节都是“视频”时，`previousStep` 和 `currentStep` 都是“视频”，判断永远为假，于是点击“下一节”后一直等到 120 秒并报错：

```text
点击“下一节”后等待 120 秒，新学习步骤仍未加载完成；当前页签：视频
```

已修改 `xuexitong-console.js`：

- 同时用 `location.href`、`#coursetree .posCatalog_active` 节点、当前 `<video>` 元素三个信号判断是否真的切节；
- 如果 5 秒内没有变化，自动再点一次“下一节”，直到 120 秒超时；
- 日志额外打印当前小节名，方便确认切到了哪一节。

另外补了“切到章节测验但被识别成视频页”的问题：

- `_currentStepTitle()` 新增 DOM 级判断：页面出现“题量：N”且带“【单选题/多选题/判断题】”标记时，直接返回“章节测验”（不再依赖“提交”按钮是否已渲染）；
- `_getVideoEl()` 跳过不可见的 iframe，避免抓到上一个视频残留的隐藏 `<video>`；
- 新增 `_startCatalogWatch()`：每 2 秒对比左侧目录当前激活节点和脚本内部记录，一旦发现你在目录里手动切了小节（或整页跳转后脚本上下文还停在上一节），自动清空旧 video、重建课程索引并重新识别页面；
- 这样进入 1.5 第一章测试这类页面会自动触发 `_advanceChapterTest()`，不再傻等视频。

### 模式切换（当前：DeepSeek 自动答题）

`xuexitong-console.js` 第 8 行：

```javascript
const SKIP_CHAPTER_TEST = false; // true=只刷视频，自动跳过章节测验；false=调用 DeepSeek 自动答题
```

- `false`（当前默认）：调用 DeepSeek 自动答题，需要先启动本地服务并保持窗口打开；
- `true`：进入章节测验后只点“下一节”跳过，不调用 DeepSeek，不需要启动本地服务、不需要 API Key。

两种模式切换后都要重新复制 `xuexitong-console.js` 再粘贴到 Console。切到 `false` 时先双击 `start-local-service-opendesign.cmd` 启动服务。

用法：刷新学习通课程页 → 重新用记事本打开 `xuexitong-console.js` → `Ctrl+A` `Ctrl+C` → 课程页 F12 Console 粘贴回车。不需要重启本地服务（令牌没变）。

## 六、常见报错速查

| 现象 | 原因 / 处理 |
|---|---|
| `脚本启动超时：未检测到课程目录（#coursetree）` | 不在课程播放页，或页面改版。确认 URL 含 `/mycourse/studentstudy`。 |
| 控制台没有日志、Network 里 jQuery 失败 | `code.jquery.com` 被墙/被校园网拦，换 CDN 或本地 jQuery。 |
| `The play() request was interrupted by a call to pause()` | 正常现象，播放器初始化打断，脚本会自动恢复，不用管。 |
| 同一段日志打印好几遍 | 同一页面重复粘贴了多次，刷新后只执行一次。 |
| 播完一个视频直接跳下一章 | 同一小节多个“视频”页签的已知问题（#95），手动点第二个页签后执行 `app.run()`。 |
| 无视频小节卡住 | 默认安全停止。确认该节无需完成课件后执行 `app.nextUnit()`，或设 `autoAdvanceNoVideo = true`。 |
| 油猴版和 DeepSeek 版同时开 | 会互相抢播放器，只能留一个，另一个禁用。 |

## 七、文件清单

```
versions/current/
├── v3_optimized.js          # 控制台直接执行版
├── v3_optimized.user.js     # Tampermonkey 油猴版（V3.3.0）
├── README.md                # 仓库原始说明
├── 使用说明.md              # 本文件
└── deepseek-console\
    ├── xuexitong-console.js     # 控制台版脚本（需服务注入令牌）
    ├── deepseek-local.mjs       # 本地 HTTP 服务（端口 37841）
    ├── deepseek-request.mjs     # DeepSeek API 调用（支持 DEEPSEEK_API_URL / DEEPSEEK_MODEL / DEEPSEEK_SIMPLE 环境变量）
    ├── start-local-service.cmd  # 官方接口一键启动
    ├── start-local-service-relay.cmd # 第三方/中转接口启动（改顶部三行）
    ├── start-local-service-opendesign.cmd # OpenDesign Go 预设启动
    └── README.md                # 原版说明
```
