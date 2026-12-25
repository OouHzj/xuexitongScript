#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
学习通 AI 助手（独立窗口版）

复用已经验证过的 xuexitong-console.js / deepseek-local.mjs：
  - 自动启动本地 OpenCode Go 服务
  - 用 Selenium 打开独立 Edge（持久化 profile，登录一次长期有效）
  - 在课程播放页自动注入脚本，整页跳转后自动重新注入
  - 窗口内显示脚本日志与状态

网页端 F12 版和这个窗口版可以二选一，不要同时开两个。
"""

from __future__ import annotations

import json
import os
import queue
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

import tkinter as tk
from tkinter import scrolledtext, ttk


BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
RUNTIME_DIR = BASE_DIR / ".runtime"
SCRIPT_PATH = RUNTIME_DIR / "xuexitong-console.js"
PROFILE_DIR = BASE_DIR / "edge-profile"
RUNTIME_FILES = ("xuexitong-console.js", "deepseek-local.mjs", "deepseek-request.mjs")

DEFAULT_CONFIG: Dict[str, Any] = {
    "api_key": "",
    "api_url": "https://opencode.ai/inference/go/openai/v1/chat/completions",
    "model": "deepseek-v4.1-flash",
    "simple": "2",
    "user_agent": "xuexitong-helper/1.0",
    "home_url": "https://mooc1.chaoxing.com/",
    "edge_path": "",
}


def load_config() -> Dict[str, Any]:
    if not CONFIG_PATH.exists() and (BASE_DIR / "config.example.json").exists():
        try:
            shutil.copyfile(BASE_DIR / "config.example.json", CONFIG_PATH)
        except Exception:
            pass
    config = dict(DEFAULT_CONFIG)
    if CONFIG_PATH.exists():
        try:
            config.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
        except Exception:
            pass
    return config


def ensure_runtime() -> None:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    local_source = BASE_DIR
    repo_source = BASE_DIR.parent / "versions" / "current"
    source = local_source if (local_source / "deepseek-local.mjs").exists() else repo_source
    for name in RUNTIME_FILES:
        target = RUNTIME_DIR / name
        if target.exists():
            continue
        source_file = source / name
        if source_file.exists():
            shutil.copy2(source_file, target)


def find_node() -> str:
    candidates = [
        shutil.which("node"),
        os.path.join(os.environ.get("USERPROFILE", ""), ".cache", "codex-runtimes",
                     "codex-primary-runtime", "dependencies", "node", "bin", "node.exe"),
        r"C:\Program Files\nodejs\node.exe",
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return ""


def find_edge(configured: str = "") -> str:
    if configured and os.path.isfile(configured):
        return configured
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Edge", "Application", "msedge.exe"),
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return ""


def port_open(port: int = 37841, timeout: float = 0.6) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except OSError:
        return False


def read_token() -> str:
    try:
        text = SCRIPT_PATH.read_text(encoding="utf-8")
        match = re.search(r"const LOCAL_TOKEN = '([^']+)';", text)
        if match:
            return match.group(1)
    except Exception:
        pass
    return ""


def service_health() -> bool:
    if not port_open():
        return False
    token = read_token()
    try:
        request = urllib.request.Request(
            "http://127.0.0.1:37841/health",
            headers={"X-Xuexitong-Token": token, "Origin": "https://mooc1.chaoxing.com"},
        )
        with urllib.request.urlopen(request, timeout=2) as response:
            return response.status == 200
    except Exception:
        return False


class CompanionApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("学习通 AI 助手 · 视频 / PPT / 章节测验")
        self.root.geometry("980x680")
        self.root.minsize(820, 540)

        ensure_runtime()
        self.config = load_config()
        self.events: "queue.Queue[tuple]" = queue.Queue()
        self.stop_event = threading.Event()
        self.worker: Optional[threading.Thread] = None
        self.driver = None
        self.service_process: Optional[subprocess.Popen] = None
        self.started_service = False
        self.running = False

        self._build_ui()
        self.root.after(200, self._poll_events)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        top = ttk.Frame(self.root, padding=12)
        top.pack(fill="x")

        self.status_var = tk.StringVar(value="服务：未启动    浏览器：未启动    页面：等待启动")
        status = ttk.Label(top, textvariable=self.status_var, font=("Microsoft YaHei UI", 10, "bold"))
        status.pack(anchor="w", pady=(0, 8))

        buttons = ttk.Frame(top)
        buttons.pack(fill="x")
        self.start_btn = ttk.Button(buttons, text="开始：启动服务 + 独立 Edge", command=self.start)
        self.start_btn.pack(side="left")
        self.stop_btn = ttk.Button(buttons, text="停止", command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text="打开配置说明", command=self._show_config_help).pack(side="left", padx=(8, 0))

        tip = ttk.Label(
            top,
            text="首次启动后，请在打开的 Edge 窗口里手动登录学习通，再进入课程播放页；脚本会自动注入。",
            foreground="#555555",
            wraplength=920,
        )
        tip.pack(anchor="w", pady=(8, 0))

        log_frame = ttk.LabelFrame(self.root, text="运行日志", padding=8)
        log_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            wrap="word",
            font=("Consolas", 9),
            background="#111418",
            foreground="#e6e6e6",
            insertbackground="#e6e6e6",
            borderwidth=0,
        )
        self.log_text.pack(fill="both", expand=True)
        self.log_text.configure(state="disabled")

        self._append_log("学习通 AI 助手已就绪。点击“开始”启动本地服务和独立 Edge。")
        self._append_log("当前模型：%s" % self.config.get("model", ""))
        self._append_log("接口：%s" % self.config.get("api_url", ""))
        self._append_log("提示：不要同时打开 F12 控制台版脚本，避免两个播放器控制器抢页面。")

    def _show_config_help(self) -> None:
        self._append_log(
            "配置文件：%s\n"
            "字段：api_key / api_url / model / simple / user_agent / home_url / edge_path。\n"
            "修改后点“停止”再点“开始”。" % CONFIG_PATH
        )

    def _append_log(self, text: str) -> None:
        if threading.current_thread() is not threading.main_thread():
            self.events.put(("log", text))
            return
        text = str(text).replace("%c", "")
        text = re.sub(r"\b(?:color|font-size|font-weight|background)\s*:[^;\n]+;?", "", text)
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            return
        self.log_text.configure(state="normal")
        self.log_text.insert("end", time.strftime("%H:%M:%S ") + text + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _poll_events(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "log":
                    self._append_log(payload)
                elif kind == "status":
                    self.status_var.set(payload)
                elif kind == "done":
                    self.start_btn.configure(state="normal")
                    self.stop_btn.configure(state="disabled")
        except queue.Empty:
            pass
        self.root.after(200, self._poll_events)

    def start(self) -> None:
        if self.running:
            return
        self.config = load_config()
        if not self.config.get("api_key"):
            self._append_log("配置缺少 api_key，请先填写 config.json。")
            return
        self.stop_event.clear()
        self.running = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.worker = threading.Thread(target=self._worker, name="xuexitong-worker", daemon=True)
        self.worker.start()

    def stop(self) -> None:
        if not self.running:
            return
        self.stop_event.set()
        self._append_log("正在停止……")

    def _on_close(self) -> None:
        self.stop_event.set()
        self.root.after(300, self._force_close)

    def _force_close(self) -> None:
        try:
            self.root.destroy()
        except Exception:
            pass

    def _start_service(self) -> None:
        if service_health():
            self._append_log("检测到本地服务已在运行（127.0.0.1:37841），直接复用。")
            return
        node = find_node()
        if not node:
            raise RuntimeError("未找到 node.exe，请先安装 Node.js 20+")
        env = os.environ.copy()
        env["DEEPSEEK_API_KEY"] = str(self.config.get("api_key", ""))
        env["DEEPSEEK_API_URL"] = str(self.config.get("api_url", ""))
        env["DEEPSEEK_MODEL"] = str(self.config.get("model", ""))
        env["DEEPSEEK_SIMPLE"] = str(self.config.get("simple", "2"))
        env["DEEPSEEK_USER_AGENT"] = str(self.config.get("user_agent", "xuexitong-helper/1.0"))
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        self.service_process = subprocess.Popen(
            [node, "deepseek-local.mjs"],
            cwd=str(RUNTIME_DIR),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
        )
        self.started_service = True
        for _ in range(30):
            if service_health():
                self._append_log("本地服务已启动：http://127.0.0.1:37841")
                return
            time.sleep(0.2)
        raise RuntimeError("本地服务启动超时，请检查 Node.js 与 config.json")

    def _start_browser(self):
        from selenium import webdriver
        from selenium.webdriver.edge.options import Options as EdgeOptions
        from selenium.webdriver.edge.service import Service as EdgeService

        PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        cache_dir = BASE_DIR / ".selenium-cache"
        temp_dir = BASE_DIR / "tmp"
        cache_dir.mkdir(parents=True, exist_ok=True)
        temp_dir.mkdir(parents=True, exist_ok=True)
        os.environ["SE_CACHE_PATH"] = str(cache_dir)
        os.environ["TEMP"] = str(temp_dir)
        os.environ["TMP"] = str(temp_dir)
        options = EdgeOptions()
        edge_path = find_edge(str(self.config.get("edge_path", "")))
        if edge_path:
            options.binary_location = edge_path
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--window-size=1600,1000")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-extensions")
        options.add_argument(f"--user-data-dir={PROFILE_DIR}")
        options.add_argument("--disable-background-timer-throttling")
        options.add_argument("--disable-backgrounding-occluded-windows")
        options.add_argument("--disable-renderer-backgrounding")
        options.add_argument("--disable-features=CalculateNativeWinOcclusion,IntensiveWakeUpThrottling,msSleepingTabs")
        try:
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
        except Exception:
            pass
        try:
            options.add_experimental_option("prefs", {"edge.sleeping_tabs.enabled": False})
        except Exception:
            pass
        flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
        service = EdgeService(popen_kw={"creation_flags": flags} if flags else None)
        driver = webdriver.Edge(options=options, service=service)
        driver.set_page_load_timeout(45)
        driver.set_script_timeout(60)
        try:
            driver.execute_cdp_cmd(
                "Page.addScriptToEvaluateOnNewDocument",
                {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => false});"},
            )
        except Exception:
            pass
        return driver

    def _inject_logger(self) -> None:
        self.driver.execute_script(
            r"""
            if (!window.__xxtLogHooked) {
                window.__xxtLogHooked = true;
                window.__xxtLogs = window.__xxtLogs || [];
                for (const level of ['log', 'info', 'warn', 'error']) {
                    const original = console[level].bind(console);
                    console[level] = (...args) => {
                        try {
                            const parts = args.filter((a) => !(typeof a === 'string' && /^(color|font-|background)[^ ]*;?$/i.test(a)));
                            const text = parts.map((a) => {
                                if (typeof a === 'string') return a;
                                try { return JSON.stringify(a); } catch (e) { return String(a); }
                            }).join(' ');
                            window.__xxtLogs.push('[' + level + '] ' + text);
                            if (window.__xxtLogs.length > 600) window.__xxtLogs.shift();
                        } catch (e) {}
                        original(...args);
                    };
                }
            }
            """
        )

    def _inject_script(self) -> None:
        source = SCRIPT_PATH.read_text(encoding="utf-8")
        self.driver.execute_script("window.__xuexitongAutoInjected = true;")
        self.driver.execute_script(source)
        self._append_log("已注入 xuexitong-console.js")

    def _flush_page_logs(self) -> None:
        try:
            logs = self.driver.execute_script(
                "if (!window.__xxtLogs) return []; return window.__xxtLogs.splice(0, window.__xxtLogs.length);"
            )
            for item in logs or []:
                self._append_log(item)
        except Exception:
            pass

    def _worker(self) -> None:
        try:
            self._append_log("正在启动本地服务……")
            self._start_service()
            self._append_log("正在启动独立 Edge（首次启动需要下载/匹配 EdgeDriver，稍等）……")
            self.driver = self._start_browser()
            self._append_log("Edge 已启动。使用独立配置目录：%s" % PROFILE_DIR)
            home_url = str(self.config.get("home_url", "https://mooc1.chaoxing.com/"))
            try:
                self.driver.get(home_url)
            except Exception as exc:
                self._append_log("打开首页超时或失败（可手动在 Edge 中输入网址）：%s" % str(exc)[:120])

            injected = False
            last_status = ""
            while not self.stop_event.is_set():
                try:
                    url = self.driver.current_url
                except Exception as exc:
                    self._append_log("浏览器连接已断开：%s" % str(exc)[:120])
                    break

                page_ok = "chaoxing.com" in url and "/mycourse/studentstudy" in url
                if page_ok:
                    try:
                        already = bool(self.driver.execute_script("return !!window.__xuexitongConsoleDeepSeek;"))
                        tree_ready = bool(self.driver.execute_script("return !!document.querySelector('#coursetree');"))
                        if not already and tree_ready:
                            self._inject_logger()
                            self._inject_script()
                            injected = True
                        elif not already:
                            injected = False
                    except Exception as exc:
                        self._append_log("注入失败：%s" % str(exc)[:160])
                else:
                    injected = False

                self._flush_page_logs()
                status = "服务：运行中    浏览器：运行中    页面：%s" % (
                    "课程播放页（已注入）" if page_ok and injected else
                    ("课程播放页（脚本尚未注入）" if page_ok else "请登录并进入课程播放页")
                )
                if status != last_status:
                    self.events.put(("status", status))
                    last_status = status
                time.sleep(1.2)
        except Exception as exc:
            self._append_log("启动失败：%s" % exc)
            self._append_log(traceback.format_exc(limit=3))
            self.events.put(("status", "服务/浏览器：启动失败，请查看日志"))
        finally:
            try:
                if self.driver is not None:
                    self.driver.quit()
            except Exception:
                pass
            self.driver = None
            try:
                if self.started_service and self.service_process is not None:
                    self.service_process.terminate()
                    self.started_service = False
            except Exception:
                pass
            self.running = False
            self.events.put(("log", "已停止。"))
            self.events.put(("status", "服务：已停止    浏览器：已停止    页面：等待启动"))
            self.events.put(("done", None))


def main() -> None:
    root = tk.Tk()
    try:
        root.tk.call("tk", "scaling", 1.15)
    except Exception:
        pass
    CompanionApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
