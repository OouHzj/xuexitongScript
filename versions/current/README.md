# current：本机已验证版本

这是实际在课程里跑过的版本。相比上游 `deepseek-console/`，修复了连续视频小节卡 120 秒、测验页识别失败、`finish_reason` 缺失、8000 tokens 不够、服务重启令牌失效等问题。

## 文件

```
xuexitong-console.js                  # 控制台脚本（仓库内 LOCAL_TOKEN 为占位符，启动服务时写入）
deepseek-local.mjs                    # 本地服务，监听 127.0.0.1:37841
deepseek-request.mjs                  # DeepSeek / OpenAI 兼容请求与重试
start-local-service-opencode.cmd      # OpenCode Go 预设（当前使用）
start-local-service-opendesign.cmd    # OpenDesign Go 预设（旧）
start-local-service-relay.cmd         # 任意 OpenAI 兼容中转
start-local-service.cmd               # 官方 DeepSeek 接口
```

## 快速开始（OpenCode Go）

OpenCode Go 是 `opencode.ai/inference/go`，不是 OpenCode 普通订阅，也不是 OpenDesign。

1. 双击 `start-local-service-opencode.cmd`（本目录已内置 Key，无需粘贴）；
2. 看到 `本地服务已启动：http://127.0.0.1:37841` 后保持窗口打开；
3. 用记事本打开 `xuexitong-console.js`，`Ctrl+A`、`Ctrl+C`；
4. 学习通课程页 F12 → Console → 粘贴 → 回车。

> 本目录的启动器含你的 Key，请不要把本目录或压缩包发给别人；公开 GitHub 仓库里的启动器不含 Key。

预设内容：

```bat
set "DEEPSEEK_API_URL=https://opencode.ai/inference/go/openai/v1/chat/completions"
set "DEEPSEEK_MODEL=deepseek-v4.1-flash"
set "DEEPSEEK_SIMPLE=2"
set "DEEPSEEK_USER_AGENT=xuexitong-helper/1.0"
```

请求会额外发送 `x-opencode-session`，每个本地服务进程生成一个稳定会话 ID，符合 OpenCode Go 的调用建议。

## 只看视频 / 自动答题

`xuexitong-console.js` 第 8 行：

```js
const SKIP_CHAPTER_TEST = false; // true=只刷视频，自动跳过测验；false=调用 DeepSeek 答题
```

- `true`：进入章节测验后只点“下一节”，不调用 API，不需要本地服务；
- `false`：调用 DeepSeek 自动作答并提交。

切换后需要重新复制脚本。

## 暂时不看视频（2026-12-26 当前设置）

`xuexitong-console.js` 第 9 行：

```js
const SKIP_VIDEO = true; // true=暂时不看视频，遇到视频直接切下一节；false=正常播放视频
```

当前默认 `true`：遇到视频页会直接点“下一节”，不播放视频；PPT/文档/阅读页和章节测验仍按原逻辑处理。

要恢复正常看视频，把 `true` 改成 `false`，重新复制脚本即可；或者在 Console 执行：

```js
app.configs.skipVideo = false
app.play()
```

## 非视频任务（2026-12-25 新增）

`xuexitong-console.js` 现在不再只能处理视频：

- 当前页面没有视频且不是章节测验时，自动进入“非视频任务”分支；
- 自动尝试滚动阅读 PPT / 文档 / 阅读页；
- 如果目录当前项已显示绿勾，或页面出现 `100%` / “任务点已完成”等完成标记，自动点击“下一节”；
- 如果页面底部“下一节”按钮点击后页面没有变化，自动改为点击左侧目录的下一个小节节点；
- 如果弹出“当前章节还有任务点未完成，是否去完成？”提示框，自动点击弹窗里的“下一节”，不会点“去学习”；
- 每 1.5 秒检查当前激活任务是否出现绿勾/100%，发现已完成会自动进入下一节，不必等页面刷新；
- `autoAdvanceNoVideo` 默认已改为 `true`：滚动后仍未检测到完成标记，也会继续下一节（如不想这样，可在 Console 执行 `app.configs.autoAdvanceNoVideo = false`）。

## 独立窗口版（参考 UnipusAI-Helper）

如果你不想每次按 F12 粘贴，可用独立窗口版：

```text
E:\deepseek\XueXiTongAI-Helper\启动.cmd
```

它会自动启动本地服务、打开独立 Edge、检测到课程播放页后自动注入脚本，并在窗口里显示日志。首次需要在打开的 Edge 里手动登录学习通。

F12 版和独立窗口版二选一，不要同时开。

## 其他中转

打开 `start-local-service-relay.cmd`，改顶部三行：

```bat
set "DEEPSEEK_API_URL=https://你的中转域名/v1/chat/completions"
set "DEEPSEEK_MODEL=deepseek-chat"
set "DEEPSEEK_SIMPLE=1"
```

`DEEPSEEK_SIMPLE`：

- `1`：最简，只发 `max_tokens`；
- `2`：发 `reasoning_effort` + `response_format`，不发 `thinking`；
- 空/`0`：官方 DeepSeek 三参数全发。

## 使用提醒

- OpenCode Go 对 5 小时、每周、每月有额度限制，请求会显示 `usage.opencode`，高频刷课可能触发限流；
- 官方文档说明 Go 面向编码代理流量，并要求客户端带自己的 User-Agent 与稳定会话 ID；本预设已加上；
- 只支持文本题，图片题、图表题不保证；
- 自动提交前不会人工确认，答案可能错。

## 已知限制

- 只匹配 `mooc1.chaoxing.com` / `mooc2-ans.chaoxing.com` 的 `/mycourse/studentstudy` 页面；
- 题目图片、图表、跨题材料不会发送给模型；
- 自动提交前不会人工确认，答案可能错；
- 没有全课程自动化测试，首次使用建议观察一遍。
