# -*- coding: utf-8 -*-
"""
TikTok 直播助手 v4.0
技术方案：
  - 监听：TikTokLive 7.x（WebSocket 直连，可连接任意直播间，无需登录）
  - 发送：Playwright 浏览器自动化（扫码登录，模拟真人打字）
  - OBS：OBS WebSocket 5.x 自动化控制（反录播检测场景配置 + 推流）
  - 反检测：多模板随机、间隔抖动、自然打字行为、全局发送冷却
功能：
  1. 自动欢迎新观众（JoinEvent 触发，多模板随机 + OBS 欢迎动画）
  2. 定时工厂介绍（间隔随机抖动，避免规律化）
  3. 关键词自动回复
  4. 仅监听模式（测试别人直播间）
  5. OBS 反录播场景自动配置 + 推流控制
"""

import json
import os
import sys
import time
import asyncio
import threading
import queue
import random
import re
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

# 导入 OBS 控制器
try:
    from obs_controller import OBSController
except ImportError:
    OBSController = None

BASE_DIR = Path(__file__).parent.resolve()
CONFIG_FILE = BASE_DIR / "tiktok_config.json"
USER_DATA_DIR = BASE_DIR / "tiktok_browser_data"

# 随机 emoji 池，用于消息末尾随机追加，增加自然度
RANDOM_EMOJIS = ["👋", "😊", "🙌", "✨", "💪", "🎯", "🔥", "👍", "💼", "🚀", "📦", "💎", "🌟", "🎉", "🤝"]

DEFAULT_CONFIG: Dict[str, Any] = {
    "live_username": "your_username",
    # ---- 自动欢迎 ----
    "welcome_enabled": True,
    "welcome_templates": [
        "Welcome @{username} to our live stream! We are a factory specializing in [your product]. {emoji}",
        "Hi @{username}! Glad to have you here. Check out our factory direct products! {emoji}",
        "Hey @{username}, welcome! DM us for wholesale pricing. {emoji}",
        "Welcome aboard @{username}! We manufacture high-quality [product]. {emoji}",
    ],
    "welcome_cooldown_sec": 5,
    "welcome_max_per_min": 8,
    "welcome_random_emoji": True,
    # ---- 工厂介绍 ----
    "intro_enabled": True,
    "intro_interval_sec": 120,
    "intro_jitter_sec": 30,
    "intro_messages": [
        "🏭 We are a professional factory with 10+ years of experience. We produce high-quality [product] at competitive prices. DM us for catalog and price list! 📩",
        "🏭 Our factory covers 5000㎡ with 200+ workers. OEM/ODM welcome. Fast delivery & strict quality control. Contact us for wholesale pricing! 💼",
        "🏭 Direct factory supply! No middleman. We offer customization, logo printing, and bulk discounts. Click the link or DM to get a quote today! 🚀",
    ],
    # ---- 关键词回复 ----
    "keyword_reply_enabled": False,
    "keyword_replies": [
        {"keywords": ["price", "cost", "how much"], "reply": "Please DM us for the latest price list! 💬"},
        {"keywords": ["catalog", "catalogue"], "reply": "DM us your email and we'll send the full catalog! 📧"},
        {"keywords": ["shipping", "delivery"], "reply": "We ship worldwide by sea/air/express. DM for shipping cost! 🚢"},
    ],
    # ---- 反检测 ----
    "listen_only": False,
    "send_delay_min": 1.5,
    "send_delay_max": 3.5,
    "global_send_cooldown_sec": 4,
    "typing_speed_min": 40,
    "typing_speed_max": 120,
    "typo_chance": 0.05,
    "intro_random_emoji": True,
    # ---- OBS 控制 ----
    "obs_enabled": False,
    "obs_host": "localhost",
    "obs_port": 4455,
    "obs_password": "",
    "obs_video_path": "",
    "obs_tiktok_rtmp_url": "rtmp://push.tiktok.com/live/",
    "obs_tiktok_stream_key": "",
    "obs_welcome_animation": True,
}


def load_config() -> Dict[str, Any]:
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            # 兼容旧版单条 welcome_template
            if "welcome_template" in cfg and "welcome_templates" not in cfg:
                cfg["welcome_templates"] = [cfg.pop("welcome_template")]
            for k, v in DEFAULT_CONFIG.items():
                if k not in cfg:
                    cfg[k] = v
            return cfg
        except (json.JSONDecodeError, OSError):
            pass
    return dict(DEFAULT_CONFIG)


def save_config(cfg: Dict[str, Any]) -> None:
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def validate_config(cfg: Dict[str, Any]) -> Optional[str]:
    """校验配置，返回错误信息或 None"""
    username = cfg.get("live_username", "").strip()
    if not username or username == "your_username":
        return "请填写直播间用户名"
    if not re.match(r'^[a-zA-Z0-9_.]{2,30}$', username):
        return "用户名格式不正确"
    if cfg.get("intro_enabled") and not cfg.get("intro_messages"):
        return "工厂介绍消息不能为空"
    if cfg.get("welcome_enabled") and not cfg.get("welcome_templates"):
        return "欢迎语模板不能为空"
    if cfg.get("intro_interval_sec", 0) < 10:
        return "工厂介绍间隔不能小于10秒"
    if cfg.get("welcome_max_per_min", 0) > 30:
        return "每分钟欢迎次数过高（建议<=15），可能触发风控"
    return None


# ==================== 发送器（Playwright） ====================
class TikTokSender:
    """通过 Playwright 控制浏览器发送聊天消息，模拟真人打字行为"""

    def __init__(self, config: Dict[str, Any], log_queue: queue.Queue):
        self.config = config
        self.log_queue = log_queue
        self.context = None
        self.page = None
        self._pw = None
        self._ready = False
        self._last_send_time = 0.0
        self._lock = threading.Lock()

    def log(self, msg: str, level: str = "INFO") -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_queue.put(f"[{ts}] [{level}] {msg}")

    def start(self, live_username: str) -> bool:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.log("未安装 playwright，请先运行安装脚本", "ERROR")
            return False

        try:
            self._pw = sync_playwright().start()
            USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
            self.context = self._pw.chromium.launch_persistent_context(
                user_data_dir=str(USER_DATA_DIR),
                headless=False,
                viewport={"width": 1280, "height": 800},
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                ],
            )
            # 注入反检测脚本
            self.context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
                Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
            """)
            self.page = self.context.new_page()
            url = f"https://www.tiktok.com/@{live_username}/live"
            self.page.goto(url, timeout=60000)
            self.log(f"浏览器已打开: {url}")
            self.log("请在浏览器中登录 TikTok（扫码/账号密码），登录后即可发送消息")
            return True
        except Exception as e:
            self.log(f"启动浏览器失败: {e}", "ERROR")
            return False

    def wait_for_login(self, timeout_sec: int = 300) -> bool:
        start = time.time()
        while time.time() - start < timeout_sec:
            if self._find_input():
                self._ready = True
                self.log("✅ 检测到登录成功，可以发送消息了")
                return True
            time.sleep(2)
        self.log("登录等待超时", "ERROR")
        return False

    def _find_input(self):
        if not self.page:
            return None
        selectors = [
            'textarea[placeholder*="comment" i]',
            'textarea[placeholder*="Comment" i]',
            'textarea[placeholder*="说点" i]',
            'textarea',
            'div[contenteditable="true"]',
        ]
        for sel in selectors:
            try:
                el = self.page.query_selector(sel)
                if el and el.is_visible():
                    return el
            except Exception:
                continue
        return None

    def send_message(self, text: str) -> bool:
        if not self.page:
            return False

        # 全局发送冷却检查
        with self._lock:
            now = time.time()
            cooldown = self.config.get("global_send_cooldown_sec", 4)
            wait_needed = cooldown - (now - self._last_send_time)
            if wait_needed > 0:
                time.sleep(wait_needed)
            now = time.time()

        try:
            # 发送前随机延时（模拟思考时间）
            delay = random.uniform(
                self.config.get("send_delay_min", 1.5),
                self.config.get("send_delay_max", 3.5)
            )
            time.sleep(delay)

            input_el = self._find_input()
            if not input_el:
                self.log("未找到聊天输入框，请确认已登录并进入直播间", "WARN")
                return False

            # 点击输入框，模拟鼠标移动
            try:
                input_el.scroll_into_view_if_needed()
                input_el.click()
            except Exception:
                pass
            time.sleep(random.uniform(0.2, 0.5))
            input_el.fill("")

            # 自然打字：随机速度、标点后停顿、偶尔打错重打
            self._natural_type(input_el, text)

            # 发送前短暂停顿
            time.sleep(random.uniform(0.3, 0.8))
            input_el.press("Enter")
            time.sleep(random.uniform(0.3, 0.6))

            # 备用发送按钮
            try:
                send_btn = self.page.query_selector(
                    'button[class*="send" i], svg[class*="send" i], [data-e2e="send-button"]'
                )
                if send_btn and send_btn.is_visible():
                    send_btn.click()
            except Exception:
                pass

            with self._lock:
                self._last_send_time = time.time()
            return True
        except Exception as e:
            self.log(f"发送消息失败: {e}", "ERROR")
            return False

    def _natural_type(self, el, text: str) -> None:
        """模拟真人打字：随机速度、标点停顿、偶尔打错"""
        speed_min = self.config.get("typing_speed_min", 40)
        speed_max = self.config.get("typing_speed_max", 120)
        typo_chance = self.config.get("typo_chance", 0.05)
        i = 0
        while i < len(text):
            ch = text[i]
            delay = random.randint(speed_min, speed_max)
            # 标点符号后停顿更久
            if ch in ".!?;:，。！？；：":
                delay += random.randint(150, 400)
            elif ch == " ":
                delay += random.randint(30, 80)

            el.type(ch, delay=delay)

            # 小概率打错字然后退格重打
            if random.random() < typo_chance and i < len(text) - 1 and ch.isalpha():
                wrong_ch = random.choice("abcdefghijklmnopqrstuvwxyz")
                el.type(wrong_ch, delay=random.randint(30, 80))
                time.sleep(random.uniform(0.1, 0.3))
                el.press("Backspace")
                time.sleep(random.uniform(0.05, 0.15))

            i += 1

    def stop(self) -> None:
        for attr in ("page", "context", "_pw"):
            obj = getattr(self, attr, None)
            if obj:
                try:
                    obj.close() if attr != "_pw" else obj.stop()
                except Exception:
                    pass
                setattr(self, attr, None)
        self._ready = False


# ==================== 监听器（TikTokLive） ====================
class TikTokListener:
    """使用 TikTokLive 监听直播间事件"""

    def __init__(self, config: Dict[str, Any], log_queue: queue.Queue, sender: Optional[TikTokSender] = None,
                 obs_controller: Optional[Any] = None):
        self.config = config
        self.log_queue = log_queue
        self.sender = sender
        self.obs_controller = obs_controller
        self.client = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._welcomed_users: Dict[str, float] = {}
        self._welcome_window: List[float] = []
        self._intro_index = 0
        self._stop_event = threading.Event()
        self._lock = threading.Lock()

    def log(self, msg: str, level: str = "INFO") -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_queue.put(f"[{ts}] [{level}] {msg}")

    def start(self, username: str) -> None:
        if self._running:
            return
        self._running = True
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, args=(username,), daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        self._stop_event.set()
        if self.client and self._loop and self._loop.is_running():
            try:
                asyncio.run_coroutine_threadsafe(self.client.disconnect(), self._loop)
            except Exception:
                pass

    def _run_loop(self, username: str) -> None:
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self._connect(username))
        except Exception as e:
            self.log(f"监听线程异常: {e}", "ERROR")
        finally:
            try:
                self._loop.close()
            except Exception:
                pass
            self._running = False

    async def _connect(self, username: str) -> None:
        from TikTokLive import TikTokLiveClient
        from TikTokLive.events import (
            ConnectEvent, JoinEvent, CommentEvent,
            LikeEvent, FollowEvent, DisconnectEvent,
        )

        self.log(f"正在连接直播间 @{username} ...")
        self.client = TikTokLiveClient(unique_id=f"@{username}")

        @self.client.on(ConnectEvent)
        async def on_connect(event):
            self.log(f"✅ 已连接直播间 @{username} (Room ID: {self.client.room_id})")

        @self.client.on(JoinEvent)
        async def on_join(event):
            try:
                user = event.user
                uid = getattr(user, "unique_id", "") or str(getattr(user, "user_id", "") or getattr(user, "userId", ""))
                nickname = getattr(user, "nickname", "") or getattr(user, "nick_name", "") or uid
                if not uid:
                    d = event.to_dict() if hasattr(event, "to_dict") else {}
                    uid = d.get("user", {}).get("unique_id", "") or str(d.get("user", {}).get("user_id", ""))
                    nickname = d.get("user", {}).get("nickname", "") or d.get("user", {}).get("nick_name", "") or uid
                if uid:
                    self._handle_join(uid, nickname)
            except Exception as e:
                self.log(f"处理加入事件失败: {e}", "WARN")

        @self.client.on(CommentEvent)
        async def on_comment(event):
            try:
                uid = getattr(event.user, "unique_id", "")
                comment = getattr(event, "comment", "")
                if uid and comment:
                    self.log(f"💬 @{uid}: {comment}")
                    self._handle_keyword(uid, comment)
            except Exception:
                pass

        @self.client.on(FollowEvent)
        async def on_follow(event):
            try:
                uid = getattr(event.user, "unique_id", "")
                if uid:
                    self.log(f"➕ @{uid} 关注了主播")
            except Exception:
                pass

        @self.client.on(LikeEvent)
        async def on_like(event):
            pass

        @self.client.on(DisconnectEvent)
        async def on_disconnect(event):
            self.log("⚠️ 与直播间断开连接")

        intro_task = None
        try:
            await self.client.start(fetch_live_check=True)
            intro_task = asyncio.create_task(self._intro_timer())
            while self._running and not self._stop_event.is_set():
                await asyncio.sleep(1)
        except Exception as e:
            err_msg = str(e)
            if "ffline" in err_msg:
                self.log(f"❌ 该主播当前未在直播 (@{username})", "ERROR")
            else:
                self.log(f"❌ 连接失败: {err_msg}", "ERROR")
        finally:
            if intro_task:
                intro_task.cancel()
                try:
                    await intro_task
                except (asyncio.CancelledError, Exception):
                    pass
            try:
                await self.client.disconnect()
            except Exception:
                pass

    async def _intro_timer(self) -> None:
        """定时发送工厂介绍，间隔带随机抖动"""
        while self._running and not self._stop_event.is_set():
            base_interval = self.config.get("intro_interval_sec", 120)
            jitter = self.config.get("intro_jitter_sec", 30)
            actual_interval = max(10, base_interval + random.uniform(-jitter, jitter))
            try:
                await asyncio.sleep(actual_interval)
            except asyncio.CancelledError:
                break

            if not self.config.get("intro_enabled"):
                continue
            if self.config.get("listen_only"):
                continue

            messages = self.config.get("intro_messages", [])
            if not messages:
                continue

            with self._lock:
                msg = messages[self._intro_index % len(messages)]
                self._intro_index += 1
                idx = self._intro_index

            if self.config.get("intro_random_emoji"):
                msg = msg.rstrip() + " " + random.choice(RANDOM_EMOJIS)

            if self.sender and self.sender._ready:
                self.sender.send_message(msg)
                self.log(f"🏭 已发送工厂介绍 (第 {idx} 条)")
            else:
                self.log("⚠️ 发送器未就绪，跳过工厂介绍（请确保已登录浏览器）", "WARN")

    def _handle_join(self, uid: str, nickname: str) -> None:
        if not self.config.get("welcome_enabled"):
            return
        if self.config.get("listen_only"):
            self.log(f"👋 [仅监听] @{nickname or uid} 加入直播间")
            return

        now = time.time()
        with self._lock:
            last = self._welcomed_users.get(uid, 0)
            if now - last < self.config["welcome_cooldown_sec"]:
                return
            self._welcome_window = [t for t in self._welcome_window if now - t < 60]
            if len(self._welcome_window) >= self.config["welcome_max_per_min"]:
                self.log(f"欢迎已达上限({self.config['welcome_max_per_min']}/分钟)，跳过 @{uid}", "WARN")
                return
            self._welcomed_users[uid] = now
            self._welcome_window.append(now)

        # 随机选择欢迎模板
        templates = self.config.get("welcome_templates", [])
        template = random.choice(templates) if templates else "Welcome @{username}!"
        display_name = nickname or uid
        welcome_msg = template.replace("{username}", display_name)
        if "{emoji}" in welcome_msg:
            welcome_msg = welcome_msg.replace("{emoji}", random.choice(RANDOM_EMOJIS))
        elif self.config.get("welcome_random_emoji") and not re.search(r'[^\w\s]', welcome_msg[-2:]):
            welcome_msg = welcome_msg.rstrip() + " " + random.choice(RANDOM_EMOJIS)

        if self.sender and self.sender._ready:
            self.sender.send_message(welcome_msg)
            self.log(f"👋 欢迎 @{display_name}")
        else:
            self.log(f"👋 检测到 @{display_name} 加入（发送器未就绪）", "WARN")

        # OBS 欢迎动画联动
        if (self.config.get("obs_welcome_animation") and self.obs_controller
                and self.obs_controller.is_connected()):
            try:
                self.obs_controller.show_welcome(display_name)
            except Exception:
                pass

    def _handle_keyword(self, uid: str, comment: str) -> None:
        if not self.config.get("keyword_reply_enabled") or self.config.get("listen_only"):
            return
        comment_lower = comment.lower()
        for kr in self.config.get("keyword_replies", []):
            for kw in kr.get("keywords", []):
                if kw.lower() in comment_lower:
                    reply = kr["reply"].replace("{username}", uid)
                    if self.sender and self.sender._ready:
                        self.sender.send_message(reply)
                        self.log(f"💬 回复 @{uid} (关键词: {kw})")
                    return


# ==================== GUI 界面 ====================
class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("TikTok 直播助手 v4.0 - 自动欢迎 & 工厂介绍 & OBS 反录播")
        self.root.geometry("1000x820")
        self.config = load_config()
        self.log_queue: queue.Queue = queue.Queue()
        self.sender: Optional[TikTokSender] = None
        self.listener: Optional[TikTokListener] = None
        self.obs: Optional[Any] = None
        if OBSController is not None:
            self.obs = OBSController(log_queue=self.log_queue)

        self._build_ui()
        self._poll_log()

    def _build_ui(self) -> None:
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill=tk.X)

        ttk.Label(top, text="直播间用户名: @").pack(side=tk.LEFT)
        self.username_var = tk.StringVar(value=self.config["live_username"])
        ttk.Entry(top, textvariable=self.username_var, width=30).pack(side=tk.LEFT, padx=2)

        self.listen_only_var = tk.BooleanVar(value=self.config.get("listen_only", False))
        ttk.Checkbutton(top, text="仅监听(测试别人直播间)", variable=self.listen_only_var).pack(side=tk.LEFT, padx=10)

        self.start_btn = ttk.Button(top, text="▶ 启动", command=self.on_start)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        self.stop_btn = ttk.Button(top, text="■ 停止", command=self.on_stop, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        ttk.Button(top, text="💾 保存配置", command=self.on_save).pack(side=tk.LEFT, padx=5)

        nb = ttk.Notebook(self.root)
        nb.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # ---- 欢迎设置 ----
        tab1 = ttk.Frame(nb, padding=10)
        nb.add(tab1, text="👋 自动欢迎")

        self.welcome_enabled = tk.BooleanVar(value=self.config["welcome_enabled"])
        ttk.Checkbutton(tab1, text="开启自动欢迎新观众", variable=self.welcome_enabled).grid(row=0, column=0, sticky="w", pady=5)

        ttk.Label(tab1, text="欢迎语模板（每行一条，随机选择。{username}=用户名，{emoji}=随机表情）:").grid(row=1, column=0, sticky="w", pady=(10, 2))
        self.welcome_text = scrolledtext.ScrolledText(tab1, height=6, width=100)
        self.welcome_text.insert("1.0", "\n".join(self.config.get("welcome_templates", [])))
        self.welcome_text.grid(row=2, column=0, sticky="ew", pady=2)

        row3 = ttk.Frame(tab1)
        row3.grid(row=3, column=0, sticky="ew", pady=(10, 2))
        ttk.Label(row3, text="同一用户冷却(秒):").pack(side=tk.LEFT)
        self.cooldown_var = tk.IntVar(value=self.config["welcome_cooldown_sec"])
        ttk.Spinbox(row3, from_=1, to=600, textvariable=self.cooldown_var, width=8).pack(side=tk.LEFT, padx=5)
        ttk.Label(row3, text="  每分钟最多欢迎次数:").pack(side=tk.LEFT)
        self.max_per_min_var = tk.IntVar(value=self.config["welcome_max_per_min"])
        ttk.Spinbox(row3, from_=1, to=30, textvariable=self.max_per_min_var, width=8).pack(side=tk.LEFT, padx=5)
        self.welcome_emoji_var = tk.BooleanVar(value=self.config.get("welcome_random_emoji", True))
        ttk.Checkbutton(row3, text="随机追加表情", variable=self.welcome_emoji_var).pack(side=tk.LEFT, padx=10)

        tab1.columnconfigure(0, weight=1)

        # ---- 工厂介绍 ----
        tab2 = ttk.Frame(nb, padding=10)
        nb.add(tab2, text="🏭 工厂介绍")

        self.intro_enabled = tk.BooleanVar(value=self.config["intro_enabled"])
        ttk.Checkbutton(tab2, text="开启定时工厂介绍", variable=self.intro_enabled).grid(row=0, column=0, sticky="w", pady=5)

        row2 = ttk.Frame(tab2)
        row2.grid(row=1, column=0, sticky="ew", pady=(10, 2))
        ttk.Label(row2, text="基础间隔(秒):").pack(side=tk.LEFT)
        self.intro_interval = tk.IntVar(value=self.config["intro_interval_sec"])
        ttk.Spinbox(row2, from_=10, to=3600, textvariable=self.intro_interval, width=8).pack(side=tk.LEFT, padx=5)
        ttk.Label(row2, text="  随机抖动(秒，±):").pack(side=tk.LEFT)
        self.intro_jitter = tk.IntVar(value=self.config.get("intro_jitter_sec", 30))
        ttk.Spinbox(row2, from_=0, to=120, textvariable=self.intro_jitter, width=8).pack(side=tk.LEFT, padx=5)
        self.intro_emoji_var = tk.BooleanVar(value=self.config.get("intro_random_emoji", True))
        ttk.Checkbutton(row2, text="随机追加表情", variable=self.intro_emoji_var).pack(side=tk.LEFT, padx=10)

        ttk.Label(tab2, text="工厂介绍消息（每行一条，轮播发送）:").grid(row=2, column=0, sticky="w", pady=(10, 2))
        self.intro_text = scrolledtext.ScrolledText(tab2, height=12, width=100)
        self.intro_text.insert("1.0", "\n".join(self.config["intro_messages"]))
        self.intro_text.grid(row=3, column=0, sticky="nsew", pady=2)

        tab2.columnconfigure(0, weight=1)
        tab2.rowconfigure(3, weight=1)

        # ---- 关键词回复 ----
        tab3 = ttk.Frame(nb, padding=10)
        nb.add(tab3, text="💬 关键词回复")

        self.kw_enabled = tk.BooleanVar(value=self.config["keyword_reply_enabled"])
        ttk.Checkbutton(tab3, text="开启关键词自动回复", variable=self.kw_enabled).grid(row=0, column=0, sticky="w", pady=5)

        ttk.Label(tab3, text="JSON 配置（关键词列表 -> 回复内容，支持 {username}）:").grid(row=1, column=0, sticky="w", pady=(10, 2))
        self.kw_text = scrolledtext.ScrolledText(tab3, height=18, width=100)
        self.kw_text.insert("1.0", json.dumps(self.config["keyword_replies"], ensure_ascii=False, indent=2))
        self.kw_text.grid(row=2, column=0, sticky="nsew", pady=2)

        tab3.columnconfigure(0, weight=1)
        tab3.rowconfigure(2, weight=1)

        # ---- 反检测设置 ----
        tab4 = ttk.Frame(nb, padding=10)
        nb.add(tab4, text="🛡️ 反检测设置")

        ttk.Label(tab4, text="发送前延时范围(秒):").grid(row=0, column=0, sticky="w", pady=5)
        row0 = ttk.Frame(tab4)
        row0.grid(row=1, column=0, sticky="w")
        self.send_delay_min = tk.DoubleVar(value=self.config["send_delay_min"])
        self.send_delay_max = tk.DoubleVar(value=self.config["send_delay_max"])
        ttk.Spinbox(row0, from_=0.5, to=10, increment=0.1, textvariable=self.send_delay_min, width=8).pack(side=tk.LEFT)
        ttk.Label(row0, text=" ~ ").pack(side=tk.LEFT)
        ttk.Spinbox(row0, from_=0.5, to=20, increment=0.1, textvariable=self.send_delay_max, width=8).pack(side=tk.LEFT)

        ttk.Label(tab4, text="全局发送冷却(秒，两次发送最小间隔):").grid(row=2, column=0, sticky="w", pady=(10, 2))
        self.global_cooldown = tk.IntVar(value=self.config.get("global_send_cooldown_sec", 4))
        ttk.Spinbox(tab4, from_=1, to=30, textvariable=self.global_cooldown, width=8).grid(row=2, column=0, sticky="e")

        ttk.Label(tab4, text="打字速度范围(毫秒/字符):").grid(row=3, column=0, sticky="w", pady=(10, 2))
        row3 = ttk.Frame(tab4)
        row3.grid(row=4, column=0, sticky="w")
        self.typing_min = tk.IntVar(value=self.config.get("typing_speed_min", 40))
        self.typing_max = tk.IntVar(value=self.config.get("typing_speed_max", 120))
        ttk.Spinbox(row3, from_=10, to=500, textvariable=self.typing_min, width=8).pack(side=tk.LEFT)
        ttk.Label(row3, text=" ~ ").pack(side=tk.LEFT)
        ttk.Spinbox(row3, from_=10, to=500, textvariable=self.typing_max, width=8).pack(side=tk.LEFT)

        ttk.Label(tab4, text="打错字概率(0~0.2):").grid(row=5, column=0, sticky="w", pady=(10, 2))
        self.typo_chance = tk.DoubleVar(value=self.config.get("typo_chance", 0.05))
        ttk.Spinbox(tab4, from_=0, to=0.2, increment=0.01, textvariable=self.typo_chance, width=8).grid(row=5, column=0, sticky="e")

        ttk.Separator(tab4, orient=tk.HORIZONTAL).grid(row=6, column=0, sticky="ew", pady=15)
        obs_tips = (
            "📌 OBS 录播防检测建议：\n"
            "1. 视频时长建议 30 分钟以上，避免短循环被检测\n"
            "2. 画面中加入随机元素（时间、动态背景、灯光变化）\n"
            "3. 本软件自动弹幕互动可模拟真实直播间活跃度\n"
            "4. 发送频率保持保守，避免被判定为机器人刷屏\n"
            "5. 建议配合真人偶尔互动，降低录播特征"
        )
        ttk.Label(tab4, text=obs_tips, justify=tk.LEFT, foreground="#555").grid(row=7, column=0, sticky="w", pady=5)

        # ---- OBS 控制 ----
        tab5 = ttk.Frame(nb, padding=10)
        nb.add(tab5, text="🎬 OBS 控制")

        # 连接区
        conn_frame = ttk.LabelFrame(tab5, text="OBS WebSocket 连接", padding=10)
        conn_frame.grid(row=0, column=0, sticky="ew", pady=5)

        ttk.Label(conn_frame, text="主机:").grid(row=0, column=0, sticky="w")
        self.obs_host_var = tk.StringVar(value=self.config.get("obs_host", "localhost"))
        ttk.Entry(conn_frame, textvariable=self.obs_host_var, width=15).grid(row=0, column=1, padx=5)

        ttk.Label(conn_frame, text="端口:").grid(row=0, column=2, sticky="w")
        self.obs_port_var = tk.IntVar(value=self.config.get("obs_port", 4455))
        ttk.Spinbox(conn_frame, from_=1, to=65535, textvariable=self.obs_port_var, width=8).grid(row=0, column=3, padx=5)

        ttk.Label(conn_frame, text="密码:").grid(row=0, column=4, sticky="w")
        self.obs_pass_var = tk.StringVar(value=self.config.get("obs_password", ""))
        ttk.Entry(conn_frame, textvariable=self.obs_pass_var, width=15, show="*").grid(row=0, column=5, padx=5)

        self.obs_connect_btn = ttk.Button(conn_frame, text="🔗 连接 OBS", command=self.on_obs_connect)
        self.obs_connect_btn.grid(row=0, column=6, padx=10)
        self.obs_disconnect_btn = ttk.Button(conn_frame, text="⏏ 断开", command=self.on_obs_disconnect, state=tk.DISABLED)
        self.obs_disconnect_btn.grid(row=0, column=7)

        self.obs_status_var = tk.StringVar(value="OBS 状态: 未连接")
        ttk.Label(conn_frame, textvariable=self.obs_status_var, foreground="red").grid(row=1, column=0, columnspan=8, sticky="w", pady=5)

        # 场景配置区
        scene_frame = ttk.LabelFrame(tab5, text="反录播场景配置", padding=10)
        scene_frame.grid(row=1, column=0, sticky="ew", pady=5)

        ttk.Label(scene_frame, text="录播视频路径:").grid(row=0, column=0, sticky="w")
        self.obs_video_var = tk.StringVar(value=self.config.get("obs_video_path", ""))
        ttk.Entry(scene_frame, textvariable=self.obs_video_var, width=50).grid(row=0, column=1, padx=5)
        ttk.Button(scene_frame, text="浏览...", command=self.on_browse_video).grid(row=0, column=2)

        ttk.Label(scene_frame, text="TikTok RTMP URL:").grid(row=1, column=0, sticky="w", pady=(5, 0))
        self.obs_rtmp_var = tk.StringVar(value=self.config.get("obs_tiktok_rtmp_url", ""))
        ttk.Entry(scene_frame, textvariable=self.obs_rtmp_var, width=50).grid(row=1, column=1, padx=5, pady=(5, 0))

        ttk.Label(scene_frame, text="推流密钥:").grid(row=2, column=0, sticky="w", pady=(5, 0))
        self.obs_key_var = tk.StringVar(value=self.config.get("obs_tiktok_stream_key", ""))
        ttk.Entry(scene_frame, textvariable=self.obs_key_var, width=50, show="*").grid(row=2, column=1, padx=5, pady=(5, 0))

        self.obs_welcome_anim_var = tk.BooleanVar(value=self.config.get("obs_welcome_animation", True))
        ttk.Checkbutton(scene_frame, text="新观众加入时显示 OBS 欢迎动画", variable=self.obs_welcome_anim_var).grid(row=3, column=0, columnspan=3, sticky="w", pady=5)

        btn_frame = ttk.Frame(scene_frame)
        btn_frame.grid(row=4, column=0, columnspan=3, pady=5)
        ttk.Button(btn_frame, text="⚙️ 一键配置反录播场景", command=self.on_obs_setup_scene).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🛡️ 启动动态更新", command=self.on_obs_start_anti).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="⏹ 停止动态更新", command=self.on_obs_stop_anti).pack(side=tk.LEFT, padx=5)

        # 推流控制区
        stream_frame = ttk.LabelFrame(tab5, text="推流控制", padding=10)
        stream_frame.grid(row=2, column=0, sticky="ew", pady=5)

        self.obs_start_stream_btn = ttk.Button(stream_frame, text="🚀 开始推流到 TikTok", command=self.on_obs_start_stream)
        self.obs_start_stream_btn.pack(side=tk.LEFT, padx=5)
        self.obs_stop_stream_btn = ttk.Button(stream_frame, text="⏹ 停止推流", command=self.on_obs_stop_stream, state=tk.DISABLED)
        self.obs_stop_stream_btn.pack(side=tk.LEFT, padx=5)

        tab5.columnconfigure(0, weight=1)

        # ---- 日志区 ----
        log_frame = ttk.LabelFrame(self.root, text="运行日志", padding=5)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.log_box = scrolledtext.ScrolledText(log_frame, height=12, state=tk.DISABLED, font=("Consolas", 9))
        self.log_box.pack(fill=tk.BOTH, expand=True)

        self.status_var = tk.StringVar(value="状态: 未启动")
        ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W).pack(fill=tk.X, side=tk.BOTTOM)

    def _collect_config(self) -> Dict[str, Any]:
        cfg = dict(self.config)
        cfg["live_username"] = self.username_var.get().strip().lstrip("@")
        cfg["welcome_enabled"] = self.welcome_enabled.get()
        templates = [l.strip() for l in self.welcome_text.get("1.0", tk.END).strip().split("\n") if l.strip()]
        cfg["welcome_templates"] = templates
        cfg["welcome_cooldown_sec"] = int(self.cooldown_var.get())
        cfg["welcome_max_per_min"] = int(self.max_per_min_var.get())
        cfg["welcome_random_emoji"] = self.welcome_emoji_var.get()
        cfg["intro_enabled"] = self.intro_enabled.get()
        cfg["intro_interval_sec"] = int(self.intro_interval.get())
        cfg["intro_jitter_sec"] = int(self.intro_jitter.get())
        intro_msgs = [l.strip() for l in self.intro_text.get("1.0", tk.END).strip().split("\n") if l.strip()]
        cfg["intro_messages"] = intro_msgs
        cfg["intro_random_emoji"] = self.intro_emoji_var.get()
        cfg["keyword_reply_enabled"] = self.kw_enabled.get()
        cfg["listen_only"] = self.listen_only_var.get()
        cfg["send_delay_min"] = float(self.send_delay_min.get())
        cfg["send_delay_max"] = float(self.send_delay_max.get())
        cfg["global_send_cooldown_sec"] = int(self.global_cooldown.get())
        cfg["typing_speed_min"] = int(self.typing_min.get())
        cfg["typing_speed_max"] = int(self.typing_max.get())
        cfg["typo_chance"] = float(self.typo_chance.get())
        try:
            cfg["keyword_replies"] = json.loads(self.kw_text.get("1.0", tk.END).strip())
        except Exception:
            pass
        # OBS 配置
        cfg["obs_host"] = self.obs_host_var.get().strip()
        cfg["obs_port"] = int(self.obs_port_var.get())
        cfg["obs_password"] = self.obs_pass_var.get()
        cfg["obs_video_path"] = self.obs_video_var.get().strip()
        cfg["obs_tiktok_rtmp_url"] = self.obs_rtmp_var.get().strip()
        cfg["obs_tiktok_stream_key"] = self.obs_key_var.get().strip()
        cfg["obs_welcome_animation"] = self.obs_welcome_anim_var.get()
        return cfg

    def on_save(self) -> None:
        self.config = self._collect_config()
        save_config(self.config)
        messagebox.showinfo("提示", "配置已保存！")

    # ==================== OBS 控制回调 ====================

    def on_obs_connect(self) -> None:
        if self.obs is None:
            messagebox.showerror("错误", "obs_controller 模块未找到，请确保 obs_controller.py 在同目录")
            return
        # 同步配置
        self.obs.config["host"] = self.obs_host_var.get().strip()
        self.obs.config["port"] = int(self.obs_port_var.get())
        self.obs.config["password"] = self.obs_pass_var.get()
        self.obs.save_config()
        if self.obs.connect():
            self.obs_status_var.set("OBS 状态: 已连接 ✅")
            self.obs_connect_btn.config(state=tk.DISABLED)
            self.obs_disconnect_btn.config(state=tk.NORMAL)
        else:
            messagebox.showerror("连接失败", "无法连接 OBS，请确认 OBS 已启动并启用 WebSocket")

    def on_obs_disconnect(self) -> None:
        if self.obs:
            self.obs.disconnect()
        self.obs_status_var.set("OBS 状态: 未连接")
        self.obs_connect_btn.config(state=tk.NORMAL)
        self.obs_disconnect_btn.config(state=tk.DISABLED)
        self.obs_stop_stream_btn.config(state=tk.DISABLED)
        self.obs_start_stream_btn.config(state=tk.NORMAL)

    def on_browse_video(self) -> None:
        from tkinter import filedialog
        path = filedialog.askopenfilename(
            title="选择录播视频",
            filetypes=[("视频文件", "*.mp4 *.mkv *.mov *.avi *.flv"), ("所有文件", "*.*")],
        )
        if path:
            self.obs_video_var.set(path)

    def on_obs_setup_scene(self) -> None:
        if not self.obs or not self.obs.is_connected():
            messagebox.showwarning("提示", "请先连接 OBS")
            return
        self.obs.config["video_path"] = self.obs_video_var.get().strip()
        self.obs.config["tiktok_rtmp_url"] = self.obs_rtmp_var.get().strip()
        self.obs.config["tiktok_stream_key"] = self.obs_key_var.get().strip()
        self.obs.save_config()
        if self.obs.setup_anti_detect_scene():
            messagebox.showinfo("完成", "反录播场景配置完成！\n已添加：视频源 + 实时时钟 + 随机公告")
        else:
            messagebox.showerror("错误", "场景配置失败，请查看日志")

    def on_obs_start_anti(self) -> None:
        if not self.obs or not self.obs.is_connected():
            messagebox.showwarning("提示", "请先连接 OBS")
            return
        self.obs.start_anti_detect()

    def on_obs_stop_anti(self) -> None:
        if self.obs:
            self.obs.stop_anti_detect()

    def on_obs_start_stream(self) -> None:
        if not self.obs or not self.obs.is_connected():
            messagebox.showwarning("提示", "请先连接 OBS")
            return
        if self.obs.start_streaming():
            self.obs_start_stream_btn.config(state=tk.DISABLED)
            self.obs_stop_stream_btn.config(state=tk.NORMAL)

    def on_obs_stop_stream(self) -> None:
        if self.obs and self.obs.stop_streaming():
            self.obs_start_stream_btn.config(state=tk.NORMAL)
            self.obs_stop_stream_btn.config(state=tk.DISABLED)

    def on_start(self) -> None:
        self.config = self._collect_config()
        err = validate_config(self.config)
        if err:
            messagebox.showwarning("配置错误", err)
            return
        save_config(self.config)

        username = self.config["live_username"]
        self.sender = None
        if not self.config["listen_only"]:
            self.sender = TikTokSender(self.config, self.log_queue)
            ok = self.sender.start(username)
            if not ok:
                messagebox.showerror("错误", "浏览器启动失败！")
                return
            threading.Thread(target=self._wait_login, daemon=True).start()

        self.listener = TikTokListener(self.config, self.log_queue, self.sender, self.obs)
        self.listener.start(username)

        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        if self.config["listen_only"]:
            self.status_var.set(f"状态: 仅监听中 (@{username})")
        else:
            self.status_var.set(f"状态: 运行中 (@{username}) - 请在浏览器登录")

    def _wait_login(self) -> None:
        if self.sender:
            self.sender.wait_for_login()

    def on_stop(self) -> None:
        if self.listener:
            self.listener.stop()
            self.listener = None
        if self.sender:
            self.sender.stop()
            self.sender = None
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_var.set("状态: 已停止")

    def _poll_log(self) -> None:
        try:
            while True:
                msg = self.log_queue.get_nowait()
                self.log_box.config(state=tk.NORMAL)
                self.log_box.insert(tk.END, msg + "\n")
                self.log_box.see(tk.END)
                lines = int(self.log_box.index('end-1c').split('.')[0])
                if lines > 2000:
                    self.log_box.delete("1.0", f"{lines - 1000}.0")
                self.log_box.config(state=tk.DISABLED)
        except queue.Empty:
            pass
        self.root.after(200, self._poll_log)

    def on_close(self) -> None:
        if self.listener:
            self.listener.stop()
        if self.sender:
            self.sender.stop()
        if self.obs:
            self.obs.disconnect()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    app = App(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
