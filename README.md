# xuexitongScript Fork · 学习通自动刷课 / 章节测验助手

本仓库 fork 自 [chaolucky18/xuexitongScript](https://github.com/chaolucky18/xuexitongScript)，保留原作者的完整版本，并额外提供两个可在本机直接使用的版本：

| 目录 | 内容 | 状态 |
|---|---|---|
| 根目录 / `master` 分支 | 原作者版本，文件未改动 | 上游原样 |
| [`versions/current/`](versions/current/) | 本机实际使用、已验证可用的版本 | **推荐** |
| [`versions/image-scenario/`](versions/image-scenario/) | 图片方向的说明目录，代码复用 current | 仅文档，无第二份代码 |

> 结论：如果你只想找一个能用的版本，直接用 `versions/current/`；`image-scenario` 的方向已经被 current 覆盖，不再放第二份代码。

## 三个版本的区别

### 1. 原作者版本（根目录）

- `v3_optimized.js` / `v3_optimized.user.js`：自动播放、自动切下一节、章节测验页点“下一节”跳过。
- `deepseek-console/`：本地 Node 服务 + DeepSeek API，识别章节测验并自动作答。
- 适合想研究原实现、或自己继续改的人。

### 2. `versions/current/`（推荐）

在本机实际跑过的版本，包含以下修复：

- 连续两个“视频”小节时，不再误判为“没有切节”而等 120 秒；
- 章节测验页识别不再依赖 `.prev_title` 或“提交”按钮是否已渲染，改用“题量：N + 【单选题/多选题/判断题】”；
- 每 2 秒检查左侧目录激活节点，手动切小节或整页跳转后会自动重新识别；
- DeepSeek 返回缺少 `finish_reason`、内容为空、`max_tokens` 不够时，会自动降级重试（最多 4 档，16000 tokens）；
- 本地服务重启后复用原令牌，不用每次重新复制控制台脚本；
- 支持 `SKIP_CHAPTER_TEST` 开关：只看视频时自动跳过测验，需要答题时调用 DeepSeek。
- 非视频页面（PPT / 文档 / 阅读）自动滚动阅读，检测到完成/100% 或按 `autoAdvanceNoVideo` 自动切下一节；
- 独立桌面窗口版代码见 `companion/`（参考 UnipusAI-Helper 的独立控制窗口思路）。

快速开始：

1. 双击 `versions/current/start-local-service-opencode.cmd`（OpenCode Go，当前使用），输入 `oc_sk_` 开头的 API Key；OpenDesign 用 `start-local-service-opendesign.cmd`，其他中转用 `start-local-service-relay.cmd`；
2. 用记事本打开 `xuexitong-console.js`，全选复制；
3. 学习通课程页 F12 → Console → 粘贴 → 回车。

详细步骤见 [`docs/guide-zh.md`](docs/guide-zh.md)。

### 3. `versions/image-scenario/`

按你提供的图片方向整理：

- 本地 sidecar：API Key 不落盘，只监听 `127.0.0.1:37841`；
- 弹窗看门狗：整页跳转后用 `window.open('')` 子窗口重新注入脚本；
- 无 class 页面结构化提取：TreeWalker 找题型，向上最多 9 层找选项，连续 3 次签名一致才提交。

这三项在 `versions/current/` 中已经全部实现，因此本目录的代码与 current 完全一致，只额外提供一份对应说明，避免出现“看起来是新版本、实际没测过”的分支。

## 为什么要改原作者版本

原版能跑，但在真实课程里会遇到几个固定坑：

1. **连续视频小节卡 120 秒**  
   原版 `goToNextStep()` 只比较页签标题。1.1 是“视频”，1.2 还是“视频”，`currentStep !== previousStep` 永远为假，于是点击“下一节”后一直等到超时。对应上游 issue #97。

2. **章节测验页被识别成视频页**  
   原版依赖 `knowledge/cards` iframe 的 `num` 或 `.prev_title`。实际页面里这两个值经常还是“视频”，脚本于是继续找 `<video>`，不会进入答题流程。

3. **OpenDesign / 中转接口不返回 `finish_reason`**  
   原版要求 `finish_reason === 'stop'`，否则直接报错。OpenDesign 有时返回 200 但不带该字段，原版会显示 502 / `finish_reason=缺失`。

4. **8000 tokens 对 11 道题偏紧**  
   模型思考 tokens 也计入输出上限，题目多时可能只返回空内容。current 提到 16000，并在失败时自动降级重试。

5. **服务重启后令牌变化**  
   原版每次启动生成新令牌并写回脚本，重启服务后必须重新复制。current 复用已有令牌，减少重复操作。

6. **手动切目录后脚本上下文不更新**  
   原版只在点击 `.prev_white` 页签时重识别；直接点左侧目录时，脚本还停留在上一节。current 每 2 秒对比激活节点。

更细的代码级说明见 [`docs/WHY_MODIFIED.md`](docs/WHY_MODIFIED.md)。

## 不改原版时怎么避免踩坑

如果你坚持用根目录的原作者版本：

- **只看视频**：优先用 `v3_optimized.user.js`（Tampermonkey），不要同时开 DeepSeek 控制台版；
- **遇到章节测验卡住**：手动点一次页面底部“下一节”，不要等脚本自己跳；
- **用官方 DeepSeek 接口**：不要用不返回 `finish_reason` 的中转；如果必须用中转，改用 current；
- **服务窗口不要关**：原版每次重启服务令牌都会变，必须重新复制脚本；
- **题目多时**：不要一次提交超过 10 道，或改用 current 的 16000 tokens + 重试；
- **浏览器后台**：关闭 Edge 睡眠标签页和效率模式，课程窗口不要最小化；
- **调试**：在 Console 执行 `app._currentStepTitle()`、`app.inspectQuiz()`，先确认页面识别是否正确。

## 目录结构

```
.
├── README.md                     # 本文件
├── README.upstream.md -> docs/README.upstream.md
├── v3_optimized.js               # 上游原版（控制台）
├── v3_optimized.user.js          # 上游原版（Tampermonkey）
├── deepseek-console/             # 上游原版 DeepSeek 控制台版
├── versions/
│   ├── current/                  # 本机已验证版本
│   └── image-scenario/           # 图片方向说明（代码复用 current）
└── docs/
    ├── README.upstream.md        # 上游 README 备份
    ├── guide-zh.md               # 中文使用说明
    ├── WHY_MODIFIED.md           # 改动原因与代码差异
    └── IMAGE_DIRECTION.md        # 图片中三项机制的对应实现
```

## 安全说明

- 仓库里不包含任何 API Key；`xuexitong-console.js` 的 `LOCAL_TOKEN` 已重置为 `__LOCAL_TOKEN__`，启动服务后由本地服务写入；
- `deepseek-local.mjs` 只在内存中保存 API Key，不写入文件；
- 只监听 `127.0.0.1:37841`，并校验 `Origin` 必须是 `*.chaoxing.com`；
- 不要把 `.gh_token`、API Key、Cookie 提交到仓库。

## 验证状态

- `versions/current/` 在 2026-11-30 至 2026-12-01 的本机课程中手动验证：视频自动播放、连续小节切换、章节测验识别、11 题 DeepSeek 作答、502 降级重试、令牌复用；
- 未做全课程、全题型、全平台自动化测试；
- 上游自带的 `tests/verify-v3.mjs` 在当前 checkout 下因油猴元数据块检测失败，未作为本仓库的通过依据。

## 上游与许可

- 上游：https://github.com/chaolucky18/xuexitongScript
- 上游未声明 LICENSE；本 fork 仅保留原文件并追加修改说明，使用前请自行确认上游条款。
