from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.clock import Clock
import threading
import requests
import json
import time
import random
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class DragonFishPlunder:
    def __init__(self, user_id, token, game_type="潮玩宇宙"):
        self.user_id = user_id
        self.token = token
        self.game_type = game_type
        self.headers = self._get_headers()
        self.base_url = "https://api.example.com"  # 替换为实际API地址

    def _get_headers(self):
        ua_map = {
            "潮玩宇宙": "Mozilla/5.0 (Linux; Android 10; ...) AppleWebKit/537.36 ...",
            "仙侠宇宙": "Mozilla/5.0 (Linux; Android 10; ...) AppleWebKit/537.36 ...",
            "方块兽": "Mozilla/5.0 (Linux; Android 10; ...) AppleWebKit/537.36 ...",
            "世界宝石": "Mozilla/5.0 (Linux; Android 10; ...) AppleWebKit/537.36 ..."
        }
        return {
            "User-Agent": ua_map.get(self.game_type, ua_map["潮玩宇宙"]),
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

    def get_stone_count(self):
        try:
            res = requests.get(f"{self.base_url}/user/stone", headers=self.headers, timeout=10)
            return res.json().get("data", {}).get("count", 0)
        except:
            return 0

    def get_plunder_list(self):
        try:
            res = requests.get(f"{self.base_url}/dragonfish/plunder_list", headers=self.headers, timeout=10)
            return res.json().get("data", [])
        except:
            return []

    def filter_targets(self, targets, min_stone=100, max_power=10000):
        filtered = []
        now = time.time()
        for t in targets:
            if (t.get("stone", 0) >= min_stone and
                t.get("power", 999999) <= max_power and
                t.get("remain_time", 0) > 300 and
                t.get("plundered", 0) < t.get("max_plunder", 1)):
                filtered.append(t)
        return sorted(filtered, key=lambda x: x["power"])

    def plunder(self, target_id):
        try:
            data = {"target_id": target_id}
            res = requests.post(f"{self.base_url}/dragonfish/plunder", headers=self.headers, json=data, timeout=10)
            return res.json()
        except Exception as e:
            return {"code": -1, "msg": str(e)}

class DragonFishAutoPlunder(DragonFishPlunder):
    def __init__(self, user_id, token, game_type="潮玩宇宙", min_stone=100, max_power=10000, times=10, delay=1):
        super().__init__(user_id, token, game_type)
        self.min_stone = min_stone
        self.max_power = max_power
        self.times = times
        self.delay = delay
        self.running = False

    def start(self, log_callback):
        self.running = True
        count = 0
        while self.running and count < self.times:
            targets = self.get_plunder_list()
            filtered = self.filter_targets(targets, self.min_stone, self.max_power)
            if not filtered:
                log_callback("未找到符合条件的目标，等待刷新...", "warning")
                time.sleep(60)
                continue
            for t in filtered[:3]:
                if not self.running:
                    break
                log_callback(f"尝试掠夺: {t['name']} (灵石: {t['stone']}, 战力: {t['power']})", "info")
                res = self.plunder(t["id"])
                if res.get("code") == 0:
                    log_callback(f"掠夺成功! 获得 {res['data']['reward']} 灵石", "success")
                    count += 1
                else:
                    log_callback(f"掠夺失败: {res.get('msg', '未知错误')}", "error")
                time.sleep(self.delay + random.random())
        self.running = False
        log_callback("掠夺任务结束", "info")

class DragonFishGUI(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.plunder_instance = None
        self.logs = []

        # 账号输入
        self.add_widget(Label(text="账号 (角色ID----Token):", size_hint_y=None, height=30))
        self.account_input = TextInput(multiline=False, size_hint_y=None, height=40)
        self.add_widget(self.account_input)

        # 游戏选择
        self.add_widget(Label(text="游戏类型:", size_hint_y=None, height=30))
        self.game_btn = Button(text="潮玩宇宙", size_hint_y=None, height=40)
        self.game_btn.bind(on_press=self.switch_game)
        self.add_widget(self.game_btn)
        self.current_game = "潮玩宇宙"

        # 阈值设置
        self.add_widget(Label(text="最小灵石:", size_hint_y=None, height=30))
        self.min_stone_input = TextInput(text="100", multiline=False, size_hint_y=None, height=40)
        self.add_widget(self.min_stone_input)

        self.add_widget(Label(text="最大战力:", size_hint_y=None, height=30))
        self.max_power_input = TextInput(text="10000", multiline=False, size_hint_y=None, height=40)
        self.add_widget(self.max_power_input)

        self.add_widget(Label(text="掠夺次数:", size_hint_y=None, height=30))
        self.times_input = TextInput(text="10", multiline=False, size_hint_y=None, height=40)
        self.add_widget(self.times_input)

        self.add_widget(Label(text="延迟(秒):", size_hint_y=None, height=30))
        self.delay_input = TextInput(text="1", multiline=False, size_hint_y=None, height=40)
        self.add_widget(self.delay_input)

        # 控制按钮
        btn_layout = BoxLayout(size_hint_y=None, height=50)
        self.start_btn = Button(text="开始掠夺")
        self.start_btn.bind(on_press=self.start_plunder)
        btn_layout.add_widget(self.start_btn)

        self.stop_btn = Button(text="停止掠夺")
        self.stop_btn.bind(on_press=self.stop_plunder)
        btn_layout.add_widget(self.stop_btn)
        self.add_widget(btn_layout)

        # 日志显示
        self.add_widget(Label(text="运行日志:", size_hint_y=None, height=30))
        self.log_scroll = ScrollView(size_hint=(1, 0.5))
        self.log_layout = GridLayout(cols=1, size_hint_y=None)
        self.log_scroll.add_widget(self.log_layout)
        self.add_widget(self.log_scroll)

    def switch_game(self, instance):
        games = ["潮玩宇宙", "仙侠宇宙", "方块兽", "世界宝石"]
        idx = (games.index(self.current_game) + 1) % len(games)
        self.current_game = games[idx]
        instance.text = self.current_game

    def add_log(self, msg, level="info"):
        color_map = {
            "info": [1,1,1,1],
            "success": [0,1,0,1],
            "warning": [1,1,0,1],
            "error": [1,0,0,1]
        }
        lbl = Label(text=f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", color=color_map.get(level, [1,1,1,1]), size_hint_y=None, height=20)
        self.log_layout.add_widget(lbl)
        self.log_layout.height += 20
        self.log_scroll.scroll_y = 0

    def start_plunder(self, instance):
        account = self.account_input.text.strip()
        if "----" not in account:
            self.add_log("账号格式错误: 角色ID----Token", "error")
            return
        user_id, token = account.split("----", 1)
        try:
            min_stone = int(self.min_stone_input.text)
            max_power = int(self.max_power_input.text)
            times = int(self.times_input.text)
            delay = float(self.delay_input.text)
        except:
            self.add_log("参数必须是数字", "error")
            return

        self.plunder_instance = DragonFishAutoPlunder(
            user_id, token, self.current_game,
            min_stone, max_power, times, delay
        )
        self.add_log("开始自动掠夺...", "info")
        threading.Thread(target=self.plunder_instance.start, args=(self.add_log,)).start()

    def stop_plunder(self, instance):
        if self.plunder_instance:
            self.plunder_instance.running = False
            self.add_log("正在停止...", "warning")

class LongYuApp(App):
    def build(self):
        return DragonFishGUI()

if __name__ == "__main__":
    LongYuApp().run()
