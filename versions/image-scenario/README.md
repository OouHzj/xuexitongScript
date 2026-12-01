# image-scenario：方向说明（代码复用 current）

对应你提供的图片：本地 sidecar、弹窗看门狗、无 class 页面结构化提取。

**这三项在 `versions/current/` 已经全部实现，所以本目录不再放第二份代码。** 代码请直接用：

```text
../current/
```

这样做是为了避免仓库里出现两份只差注释、但没有各自测过的脚本。

## 对照表

| 图片中的机制 | `versions/current/` 的实现 |
|---|---|
| Node 服务只监听 `127.0.0.1:37841` | `deepseek-local.mjs` 的 `server.listen(PORT, '127.0.0.1')` |
| API Key 不落盘 | Key 只存在 Node 进程内存；支持 stdin 或 `DEEPSEEK_API_KEY` |
| 24 字节随机令牌 | `randomBytes(24).toString('hex')`；current 默认复用已有令牌，可改回随机 |
| 校验 Origin | `allowedOrigin()` 仅允许 `https://*.chaoxing.com` |
| 校验 `X-Xuexitong-Token` | 不匹配返回 403 |
| `Access-Control-Allow-Private-Network` | OPTIONS 预检返回该头 |
| 弹窗看门狗 | `installNavigationKeeper()`，每秒检查 `opener.location.href` 后 `page.eval(source)` |
| TreeWalker 找题型 | `extractQuestions()` |
| 向上最多 9 层找选项 | `for (let depth = 0; card && depth < 9; ...)` |
| 连续 3 次签名一致 | `waitForQuizQuestions()` 的 `stableCount >= 3` |
| 点击后比对 `outerHTML` | `selectAnswers()` 的 `before` / `after` + `checked` 断言 |

## 为什么不再单独做一套

图片里的三项是“实现方式”，不是新功能。current 已经用这套方式实现，并且额外修了：

- 连续视频小节卡 120 秒；
- 测验页被识别成视频页；
- OpenDesign `finish_reason` 缺失导致 502；
- 8000 tokens 对 11 题不够；
- 服务重启后令牌失效；
- 手动切目录后上下文不更新。

所以“开源成果”只需要发布 current 一份可运行代码，再加原版和说明即可。

## 使用

```text
1. 进入 ../current/
2. 双击 start-local-service-opendesign.cmd
3. 输入 API Key
4. 复制 xuexitong-console.js 到学习通 Console
```

严格按图片“每次启动随机令牌”的话，把 `deepseek-local.mjs` 的令牌复用逻辑改回 `const token = randomBytes(24).toString('hex');`，代价是每次重启服务都要重新复制脚本。
