# 图片方向：三项进阶机制与 current 的对应关系

你提供的图片总结了 `deepseek-console/` 的三项机制。`versions/current/` 已全部实现，`versions/image-scenario/` 只保留本说明，代码直接复用 current。

## 1. 本地 sidecar

**图片描述**

- API Key 不落盘；
- Node 服务只监听 `127.0.0.1:37841`；
- 每次启动生成 24 字节随机令牌重写进控制台脚本；
- 校验 `Origin` + `X-Xuexitong-Token` + `Access-Control-Allow-Private-Network`；
- 前端只持短期令牌。

**current 对应实现**

`deepseek-local.mjs`：

- `PORT = 37841`，`server.listen(PORT, '127.0.0.1')`；
- `allowedOrigin()` 只允许 `https://*.chaoxing.com`；
- `X-Xuexitong-Token` 不匹配返回 403；
- `OPTIONS` 返回 `Access-Control-Allow-Private-Network: true`；
- API Key 通过 stdin 或 `DEEPSEEK_API_KEY` 读入，只存在进程内存。

**与图片的差异**

current 优先复用 `xuexitong-console.js` 里已有的 `LOCAL_TOKEN`，只有占位符时才生成新令牌。原因是原版每次重启服务都要重新复制脚本，实际使用中很容易忘。需要严格“每次随机”的话，把该段改回 `randomBytes(24).toString('hex')` 即可。

## 2. 弹窗看门狗

**图片描述**

- 整页跳转会杀掉控制台脚本；
- 把 `xuexitongMain.toString()` 存进 `window.open('')` 子窗口；
- 子窗口每秒检查 `opener.location.href` 变化后 `page.eval(源码)` 重新注入。

**current 对应实现**

`xuexitong-console.js` 的 `installNavigationKeeper()`：

- `PAGE.open('', 'xuexitongConsoleKeeper', 'width=360,height=150')`；
- `keeper.__xuexitongSource = \`(${xuexitongMain.toString()})();\``；
- `keeper.__xuexitongLastUrl = location.href`；
- 子窗口内 `setInterval(..., 1000)`，检测 URL 变化、`readyState === 'complete'`、`#coursetree` 存在、未重复注入后执行 `page.eval(source)`。

## 3. 无 class 页面的结构化提取

**图片描述**

- TreeWalker 找题型标记；
- 向上爬最多 9 层尝试选项；
- 连续 3 次签名一致才认为加载完；
- 点击后比对 `outerHTML` 断言成功才提交。

**current 对应实现**

`attachQuizAutomation(app)` 内：

- `doc.createTreeWalker(doc.body, NodeFilter.SHOW_TEXT)` 遍历文本节点；
- `kindPattern = /[\[【](单选题|多选题|判断题)[\]】]/` 找题型；
- `for (let depth = 0; card && depth < 9; depth++, card = card.parentElement)` 向上找题目卡片；
- `optionElements(card)` 找 A-H 选项；
- `waitForQuizQuestions()` 用 `signature` 连续 3 次相同才返回；
- `selectAnswers()` 记录 `before = q.card.outerHTML`，点击后比较 `after`，并检查 `input.checked` / `aria-checked`；
- 全部确认后才 `submitQuiz()`。

## 结论

`versions/image-scenario/` 不需要另写一套实现。图片里的三项机制 current 已经具备，并且额外修了连续视频小节、测验识别、`finish_reason`、令牌复用等问题。因此：

- 想直接用：选 `versions/current/`；
- 想研究图片里的三项机制：读 current 的 `installNavigationKeeper()`、`extractQuestions()`、`waitForQuizQuestions()`、`selectAnswers()`；
- `versions/image-scenario/` 只保留说明，代码直接复用 current，避免出现第二份未测代码。
