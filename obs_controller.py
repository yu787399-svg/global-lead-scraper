# -*- coding: utf-8 -*-
"""
OBS Studio 自动化控制器 v1.0
基于 OBS WebSocket 5.x（OBS 28+ 内置）
功能：
  1. 自动配置反录播检测场景（动态时钟、随机文字、视频循环）
  2. 配置 TikTok RTMP 推流
  3. 一键开始/停止推流
  4. 弹幕欢迎动画联动
  5. 动态画面元素（防止录播检测）
"""

import time
import random
import threading
import json
import queue
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List

try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None

try:
    import obsws_python as obs
except ImportError:
    obs = None

BASE_DIR = Path(__file__).parent.resolve()
OBS_CONFIG_FILE = BASE_DIR / "obs_config.json"

DEFAULT_OBS_CONFIG = {
    "host": "localhost",
    "port": 4455,
    "password": "",
    "scene_name": "TikTok_Live",
    "video_source": "录播视频",
    "video_path": "",
    "clock_source": "实时时钟",
    "random_text_source": "随机公告",
    "welcome_source": "欢迎动画",
    "tiktok_rtmp_url": "rtmp://push.tiktok.com/live/",
    "tiktok_stream_key": "",
    "output_resolution": "1080x1920",
    "fps": 30,
    "video_bitrate": 4000,
    "anti_detect": {
        "clock_enabled": True,
        "clock_format": "%H:%M:%S",
        "clock_timezone": "America/New_York",
        "clock_update_interval_ms": 1000,
        "random_text_enabled": True,
        "random_text_interval_sec": 30,
        "random_texts": [
            "🔥 限时优惠！工厂直销，量大从优",
            "💬 DM us for wholesale pricing",
            "🎯 OEM/ODM 定制服务",
            "📦 全球发货，量大优惠",
            "⭐ 10年工厂经验，品质保证",
        ],
        "position_jitter": True,
        "brightness_variation": True,
    }
}


class OBSController:
    """OBS WebSocket 控制器"""

    def __init__(self, config: Optional[Dict[str, Any]] = None, log_queue: Optional[queue.Queue] = None):
        self.config = config or self._load_config()
        self.log_queue = log_queue
        self.client = None
        self._connected = False
        self._clock_thread = None
        self._text_thread = None
        self._running = False
        self._current_text_index = 0

    def log(self, msg: str, level: str = "INFO") -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] [OBS] [{level}] {msg}"
        if self.log_queue:
            self.log_queue.put(line)
        else:
            print(line)

    def _load_config(self) -> Dict[str, Any]:
        if OBS_CONFIG_FILE.exists():
            try:
                with open(OBS_CONFIG_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return dict(DEFAULT_OBS_CONFIG)

    def save_config(self) -> None:
        with open(OBS_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)

    def connect(self) -> bool:
        """连接 OBS WebSocket"""
        if obs is None:
            self.log("未安装 obsws-python，请运行: pip install obsws-python", "ERROR")
            return False
        try:
            self.client = obs.ReqClient(
                host=self.config["host"],
                port=self.config["port"],
                password=self.config["password"] or "",
                timeout=5,
            )
            self._connected = True
            self.log(f"✅ 已连接 OBS WebSocket ({self.config['host']}:{self.config['port']})")
            return True
        except Exception as e:
            self.log(f"连接 OBS 失败: {e}", "ERROR")
            self.log("请确保 OBS 已启动且启用了 WebSocket（工具-WEB服务器设置）", "WARN")
            return False

    def disconnect(self) -> None:
        self.stop_anti_detect()
        if self.client:
            try:
                self.client.base_client.ws.close()
            except Exception:
                pass
        self.client = None
        self._connected = False
        self.log("已断开 OBS 连接")

    def is_connected(self) -> bool:
        return self._connected and self.client is not None

    # ==================== 场景配置 ====================

    def setup_anti_detect_scene(self) -> bool:
        """配置反录播检测场景"""
        if not self.is_connected():
            return False
        try:
            scene_name = self.config["scene_name"]
            ad = self.config["anti_detect"]

            # 1. 创建场景
            try:
                self.client.create_scene(scene_name)
                self.log(f"创建场景: {scene_name}")
            except Exception:
                self.log(f"场景已存在: {scene_name}")

            # 2. 设置当前场景
            self.client.set_current_program_scene(scene_name)

            # 2.5 设置 9:16 竖屏画布分辨率
            try:
                res = self.config["output_resolution"]
                self.client.set_profile_parameter("Video", "Base", res)
                self.client.set_profile_parameter("Video", "Output", res)
                self.client.set_profile_parameter("Video", "FPSType", "Common")
                self.client.set_profile_parameter("Video", "FPSCommon", str(self.config["fps"]))
                self.log(f"画布分辨率设置为 {res} ({self.config['fps']}fps)")
            except Exception as e:
                self.log(f"设置画布分辨率失败: {e}", "WARN")

            # 3. 添加视频源（录播循环）
            if self.config.get("video_path"):
                self._add_video_source(scene_name)

            # 4. 添加实时时钟源（关键反检测元素）
            if ad.get("clock_enabled"):
                self._add_clock_source(scene_name)

            # 5. 添加随机文字源
            if ad.get("random_text_enabled"):
                self._add_random_text_source(scene_name)

            # 6. 配置输出参数
            self._configure_output()

            self.log("✅ 反录播检测场景配置完成")
            return True
        except Exception as e:
            self.log(f"配置场景失败: {e}", "ERROR")
            return False

    def _add_video_source(self, scene_name: str) -> None:
        """添加循环视频源"""
        source_name = self.config["video_source"]
        video_path = self.config["video_path"]
        try:
            self.client.create_input(
                scene_name, source_name, "ffmpeg_source",
                {
                    "local_file": video_path,
                    "loop": True,
                    "is_local_file": True,
                },
                True,
            )
            # 全屏铺满
            self._fit_source_to_screen(scene_name, source_name)
            self.log(f"添加视频源: {source_name} ({video_path})")
        except Exception as e:
            self.log(f"添加视频源失败: {e}", "WARN")

    def _add_clock_source(self, scene_name: str) -> None:
        """添加实时时钟文本源（每帧更新，破坏循环帧特征）"""
        source_name = self.config["clock_source"]
        tz_name = self.config["anti_detect"].get("clock_timezone", "")
        tz = ZoneInfo(tz_name) if (tz_name and ZoneInfo) else None
        init_time = datetime.now(tz=tz).strftime(self.config["anti_detect"]["clock_format"]) if tz else datetime.now().strftime(self.config["anti_detect"]["clock_format"])
        try:
            self.client.create_input(
                scene_name, source_name, "text_ft2_source_v2",
                {
                    "text": init_time,
                    "font": {"face": "Arial", "size": 48, "flags": 1},
                    "color": 0xFFFFFFFF,
                    "align": 5,
                    "valign": 5,
                },
                True,
            )
            # 放置在右上角（竖屏 1080x1920）
            self.client.set_scene_item_transform(
                scene_name,
                self._get_scene_item_id(scene_name, source_name),
                {"positionX": 870, "positionY": 50, "scaleX": 1.0, "scaleY": 1.0},
            )
            self.log(f"添加时钟源: {source_name}")
        except Exception as e:
            self.log(f"添加时钟源失败: {e}", "WARN")

    def _add_random_text_source(self, scene_name: str) -> None:
        """添加随机滚动文字源"""
        source_name = self.config["random_text_source"]
        texts = self.config["anti_detect"].get("random_texts", [])
        try:
            self.client.create_input(
                scene_name, source_name, "text_ft2_source_v2",
                {
                    "text": texts[0] if texts else "Welcome!",
                    "font": {"face": "Arial", "size": 36, "flags": 1},
                    "color": 0xFFFFFF00,
                    "align": 5,
                    "valign": 2,
                },
                True,
            )
            # 放置在底部（竖屏 1080x1920）
            self.client.set_scene_item_transform(
                scene_name,
                self._get_scene_item_id(scene_name, source_name),
                {"positionX": 540, "positionY": 1820, "scaleX": 1.0, "scaleY": 1.0},
            )
            self.log(f"添加随机文字源: {source_name}")
        except Exception as e:
            self.log(f"添加随机文字源失败: {e}", "WARN")

    def _configure_output(self) -> None:
        """配置输出参数"""
        try:
            # 视频码率（通过 profile 参数设置，兼容简单/高级输出模式）
            try:
                self.client.set_profile_parameter("Output", "VBitrate", str(self.config["video_bitrate"]))
            except Exception:
                pass
            # 配置 TikTok 推流
            if self.config.get("tiktok_stream_key"):
                self.client.set_stream_service_settings(
                    "rtmp_custom",
                    {
                        "server": self.config["tiktok_rtmp_url"],
                        "key": self.config["tiktok_stream_key"],
                    },
                )
                self.log("已配置 TikTok RTMP 推流")
        except Exception as e:
            self.log(f"配置输出参数失败: {e}", "WARN")

    def _fit_source_to_screen(self, scene_name: str, source_name: str) -> None:
        """让源全屏铺满"""
        try:
            item_id = self._get_scene_item_id(scene_name, source_name)
            if item_id:
                self.client.set_scene_item_transform(
                    scene_name,
                    item_id,
                    {"positionX": 0, "positionY": 0, "scaleX": 1.0, "scaleY": 1.0},
                )
        except Exception:
            pass

    def _get_scene_item_id(self, scene_name: str, source_name: str) -> Optional[int]:
        """获取场景项 ID"""
        try:
            resp = self.client.get_scene_item_id(scene_name, source_name)
            return resp.scene_item_id
        except Exception:
            return None

    # ==================== 反检测动态更新 ====================

    def start_anti_detect(self) -> None:
        """启动反检测动态更新（时钟、随机文字）"""
        if self._running:
            return
        self._running = True
        ad = self.config["anti_detect"]

        if ad.get("clock_enabled"):
            self._clock_thread = threading.Thread(target=self._clock_loop, daemon=True)
            self._clock_thread.start()

        if ad.get("random_text_enabled"):
            self._text_thread = threading.Thread(target=self._random_text_loop, daemon=True)
            self._text_thread.start()

        self.log("🛡️ 反检测动态更新已启动（时钟+随机文字）")

    def stop_anti_detect(self) -> None:
        self._running = False

    def _clock_loop(self) -> None:
        """实时更新时钟"""
        source_name = self.config["clock_source"]
        fmt = self.config["anti_detect"]["clock_format"]
        interval = self.config["anti_detect"]["clock_update_interval_ms"] / 1000
        tz_name = self.config["anti_detect"].get("clock_timezone", "")
        tz = ZoneInfo(tz_name) if (tz_name and ZoneInfo) else None
        while self._running and self.is_connected():
            try:
                now = datetime.now(tz=tz).strftime(fmt) if tz else datetime.now().strftime(fmt)
                self.client.set_input_settings(
                    source_name,
                    {"text": now},
                    True,
                )
                # 随机位置抖动（可选）
                if self.config["anti_detect"].get("position_jitter"):
                    item_id = self._get_scene_item_id(self.config["scene_name"], source_name)
                    if item_id:
                        jitter_x = 870 + random.randint(-5, 5)
                        jitter_y = 50 + random.randint(-3, 3)
                        self.client.set_scene_item_transform(
                            self.config["scene_name"],
                            item_id,
                            {"positionX": jitter_x, "positionY": jitter_y},
                        )
            except Exception:
                pass
            time.sleep(interval)

    def _random_text_loop(self) -> None:
        """定期切换随机文字"""
        source_name = self.config["random_text_source"]
        texts = self.config["anti_detect"].get("random_texts", [])
        interval = self.config["anti_detect"]["random_text_interval_sec"]
        while self._running and self.is_connected() and texts:
            try:
                self._current_text_index = (self._current_text_index + 1) % len(texts)
                text = texts[self._current_text_index]
                self.client.set_input_settings(
                    source_name,
                    {"text": text},
                    True,
                )
            except Exception:
                pass
            # 间隔带随机抖动
            time.sleep(interval + random.uniform(-5, 5))

    def show_welcome(self, username: str) -> None:
        """显示欢迎动画（与 TikTok 助手联动）"""
        if not self.is_connected():
            return
        try:
            source_name = self.config["welcome_source"]
            try:
                self.client.create_input(
                    self.config["scene_name"], source_name, "text_ft2_source_v2",
                    {
                        "text": f"👋 Welcome @{username}!",
                        "font": {"face": "Arial", "size": 72, "flags": 1},
                        "color": 0xFFFF00FF,
                        "align": 5,
                        "valign": 4,
                    },
                    True,
                )
            except Exception:
                pass
            # 更新文字
            self.client.set_input_settings(
                source_name,
                {"text": f"👋 Welcome @{username}!"},
                True,
            )
            # 显示
            item_id = self._get_scene_item_id(self.config["scene_name"], source_name)
            if item_id:
                self.client.set_scene_item_enabled(
                    self.config["scene_name"],
                    item_id,
                    True,
                )
                # 3秒后隐藏
                threading.Timer(3.0, self._hide_welcome, args=(item_id,)).start()
        except Exception:
            pass

    def _hide_welcome(self, item_id: int) -> None:
        if not self.is_connected():
            return
        try:
            self.client.set_scene_item_enabled(
                self.config["scene_name"],
                item_id,
                False,
            )
        except Exception:
            pass

    # ==================== 推流控制 ====================

    def start_streaming(self) -> bool:
        """开始推流到 TikTok"""
        if not self.is_connected():
            return False
        try:
            status = self.client.get_stream_status()
            if status.output_active:
                self.log("已经在推流中")
                return True
            self.client.start_stream()
            self.log("🚀 开始推流到 TikTok")
            return True
        except Exception as e:
            self.log(f"开始推流失败: {e}", "ERROR")
            return False

    def stop_streaming(self) -> bool:
        """停止推流"""
        if not self.is_connected():
            return False
        try:
            self.client.stop_stream()
            self.log("⏹️ 已停止推流")
            return True
        except Exception as e:
            self.log(f"停止推流失败: {e}", "ERROR")
            return False

    def is_streaming(self) -> bool:
        if not self.is_connected():
            return False
        try:
            return self.client.get_stream_status().output_active
        except Exception:
            return False

    # ==================== 场景切换 ====================

    def switch_scene(self, scene_name: str) -> bool:
        if not self.is_connected():
            return False
        try:
            self.client.set_current_program_scene(scene_name)
            self.log(f"切换场景: {scene_name}")
            return True
        except Exception as e:
            self.log(f"切换场景失败: {e}", "ERROR")
            return False

    def get_scene_list(self) -> List[str]:
        if not self.is_connected():
            return []
        try:
            resp = self.client.get_scene_list()
            return [s.get("sceneName", "") for s in resp.scenes]
        except Exception:
            return []


if __name__ == "__main__":
    import sys
    ctl = OBSController()
    if not ctl.connect():
        sys.exit(1)
    ctl.setup_anti_detect_scene()
    ctl.start_anti_detect()
    print("OBS 反检测场景已配置，动态更新运行中。按 Ctrl+C 退出。")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        ctl.stop_anti_detect()
        ctl.disconnect()
