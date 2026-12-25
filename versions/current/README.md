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

1. 双击 `start-local-service-opencode.cmd`；
2. 粘贴 OpenCode Go 的 API Key（`oc_sk_...`），回车；
3. 看到 `本地服务已启动：http://127.0.0.1:37841` 后保持窗口打开；
4. 用记事本打开 `xuexitong-console.js`，`Ctrl+A`、`Ctrl+C`；
5. 学习通课程页 F12 → Console → 粘贴 → 回车。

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
