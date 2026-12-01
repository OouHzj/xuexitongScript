# 为什么改原版

本文只记录 `versions/current/` 相对上游 `deepseek-console/` 的改动原因。上游原文件在仓库根目录完整保留。

## 1. 连续视频小节卡 120 秒

**原版行为**

`goToNextStep()` 用 `app._currentStepTitle()` 判断是否切节成功：

```js
if (currentStep !== previousStep && currentStep === '视频') { ... }
```

1.1 与 1.2 都是“视频”时，`previousStep === currentStep`，条件永远不成立。即使页面已经切到下一节，脚本仍会等待 120 秒并抛出：

```text
点击“下一节”后等待 120 秒，新学习步骤仍未加载完成
```

**current 的做法**

同时比较四个信号：

- `location.href` 是否变化；
- `#coursetree .posCatalog_active` 节点是否变化；
- 激活节点的标题是否变化；
- 当前 `<video>` 元素是否变化。

任一成立就认为切节成功；5 秒没有变化就再点一次“下一节”，并顺带处理 `#popok` 或“确定/继续”弹窗。

对应上游 issue：#97、#95。

## 2. 章节测验页识别失败

**原版行为**

`_currentStepTitle()` 优先看 `iframe[src*="/knowledge/cards"]` 的 `num` 参数，其次看 `.prev_title`。真实页面里测验页加载后，这两个值经常仍停留在“视频”，脚本会继续找 `<video>`，不会进入答题流程。

**current 的做法**

增加 DOM 级判断：任意同源文档里同时出现：

- `题量：N`；
- `【单选题】` / `【多选题】` / `【判断题】`；

就返回 `章节测验`。不再依赖“提交”按钮是否已经渲染。

## 3. OpenDesign / 中转不返回 `finish_reason`

**原版行为**

```js
if (reason !== 'stop') throw new Error(`DeepSeek 未正常结束（finish_reason=${reason}）`);
```

OpenDesign 有时返回 HTTP 200，但 `choices[0].finish_reason` 缺失，原版直接判失败，页面表现为 502 / `finish_reason=缺失`。

**current 的做法**

- 只要 `message.content` 能解析出完整 `answers`，就接受，不强制要求 `finish_reason`；
- 最多 4 档重试：带 `response_format` → 不带 `response_format` → 不带 `reasoning_effort` → 最简请求；
- `max_tokens` 从 8000 提到 16000，降低 11 题以上测验被思考 tokens 吃满的概率；
- 兼容 `content` 为数组的返回格式。

## 4. 服务重启导致必须重新复制脚本

**原版行为**

`deepseek-local.mjs` 每次启动生成 24 字节随机令牌并写回 `xuexitong-console.js`，重启服务后旧页面脚本的令牌立刻失效。

**current 的做法**

启动时先读取 `xuexitong-console.js` 里已有的 `LOCAL_TOKEN`，不是占位符就复用；只有占位符才生成新令牌。因此服务重启后不需要重新复制脚本。

同时支持 `DEEPSEEK_API_KEY` 环境变量，便于后台启动；正常双击启动仍然支持交互输入，Key 只在内存中。

## 5. 手动切目录后脚本上下文不更新

**原版行为**

只在点击 `.prev_white` 页签时重新识别页面。直接点左侧课程目录、或整页跳转后，脚本内部的 `_cellData` 仍停留在上一节，会一直对旧 `<video>` 做保活，日志反复刷：

```text
触发视频保活恢复(no-progress)
```

**current 的做法**

新增 `_startCatalogWatch()`，每 2 秒对比 `#coursetree .posCatalog_active .posCatalog_name` 与内部记录，发现不一致就清空旧 video、重建课程索引、重新识别页面。

## 6. 只想刷视频，不想调用 DeepSeek

**原版行为**

进入章节测验后一定走 DeepSeek 答题流程。

**current 的做法**

增加开关：

```js
const SKIP_CHAPTER_TEST = true;  // 只刷视频，自动点“下一节”跳过测验
const SKIP_CHAPTER_TEST = false; // 调用 DeepSeek 自动答题
```

跳过模式不调用 DeepSeek，不需要启动本地服务，也不需要 API Key。

## 7. 额外启动器

- `start-local-service-opendesign.cmd`：OpenDesign Go 预设；
- `start-local-service-relay.cmd`：任意 OpenAI 兼容中转，改顶部三行即可。

## 不改原版时的避坑清单

1. 只看视频：用 `v3_optimized.user.js`，但测验页仍可能被识别成视频；卡住时手动点“下一节”。
2. 用官方 DeepSeek 接口，避免不返回 `finish_reason` 的中转。
3. 服务窗口保持打开；原版每次重启服务都要重新复制脚本。
4. 一次不要提交超过 10 道题；或改用 current 的 16000 tokens + 重试。
5. 关闭 Edge 睡眠标签页/效率模式，课程窗口不要最小化。
6. 不要同时启用 Tampermonkey 版和 DeepSeek 控制台版，二者会抢播放器。
7. 调试命令：
   ```js
   app._currentStepTitle()
   app.inspectQuiz()
   ```
