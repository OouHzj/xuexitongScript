# Companion：学习通 AI 助手（独立窗口版）

参考 [UnipusAI-Helper](https://github.com/YSJohnson/UnipusAI-Helper) 的“独立桌面窗口 + 自带浏览器 + 任务识别”思路做的学习通版本。

## 特性

- 独立 Tkinter 窗口，一键启动本地 Node 服务和独立 Edge；
- 独立 Edge profile（`companion/edge-profile`），登录一次后可保持；
- 检测到进入 `/mycourse/studentstudy` 后自动注入 `versions/current/xuexitong-console.js`；
- 整页跳转后 Selenium 自动重新注入，不依赖 F12 控制台；
- 窗口内显示脚本日志；
- 自动复制 `versions/current/` 里的运行时脚本到 `companion/.runtime/`，不会改动仓库原文件；
- 视频、PPT/文档自动滚动、章节测验自动答题等能力与 current 版本一致。

## 使用

1. 先确保本机有 Python 3.10+ 和 Node.js 20+；
2. 把 `config.example.json` 复制为 `config.json`，填入你的 OpenCode Go API Key：
   ```json
   {
     "api_key": "oc_sk_...",
     "api_url": "https://opencode.ai/inference/go/openai/v1/chat/completions",
     "model": "deepseek-v4.1-flash",
     "simple": "2",
     "user_agent": "xuexitong-helper/1.0",
     "home_url": "https://mooc1.chaoxing.com/",
     "edge_path": ""
   }
   ```
3. 双击 `启动.cmd`；
4. 在打开的独立 Edge 窗口里手动登录学习通，进入课程播放页；
5. 观察窗口日志，看到 `DeepSeek 本地服务已连接` / `注入 xuexitong-console.js` 即开始运行。

首次运行会创建 `.venv` 并安装 Selenium；如果已有 `.venv` 会直接使用。

## 注意

- `config.json` 含 API Key，`companion/.gitignore` 已忽略，不要提交；
- 不要同时使用 F12 版脚本和独立窗口版；
- 首次需要手动登录，验证码/二次验证需要手动通过；
- 当前非视频页面为自动滚动 + 完成标记检测 + 自动下一节，尚未逐页点击 PPT 翻页；
- 章节测验目前支持单选、多选、判断，填空/简答等后续扩展。
