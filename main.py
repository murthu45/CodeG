import json
import os
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from database import AVATARS, get_player_stats, init_db, set_player_avatar
from game import GameWindow

XP_PER_LEVEL = 500
MAX_LEVEL = 150


def get_profile_config_path() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        base_dir = Path(local_app_data) / "CodeG"
    else:
        base_dir = Path.home() / ".codeg"
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir / "codeg_profile.json"


PROFILE_CONFIG_FILE = get_profile_config_path()


class CodegDashboard:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("CODEG - Dashboard")
        self.root.geometry("860x620")
        self.root.configure(bg="#121622")

        saved_profile = self._load_profile_config()
        raw_name = str(saved_profile.get("name", "")).strip()
        self.player_name = raw_name
        self.selected_avatar = saved_profile.get("avatar", "king")
        self.is_profile_locked = bool(saved_profile.get("locked", False) and raw_name)

        if self.player_name:
            init_db(self.player_name, self.selected_avatar)

        self.build_dashboard()
        self.refresh_stats()
        self._apply_setup_visibility()

    def _load_profile_config(self) -> dict:
        if PROFILE_CONFIG_FILE.exists():
            try:
                data = json.loads(PROFILE_CONFIG_FILE.read_text(encoding="utf-8"))
                return data if isinstance(data, dict) else {}
            except Exception:
                return {}
        return {}

    def _save_profile_config(self):
        data = {
            "name": self.player_name,
            "avatar": self.selected_avatar,
            "locked": self.is_profile_locked,
        }
        try:
            PROFILE_CONFIG_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception:
            pass

    def build_dashboard(self):
        tk.Label(
            self.root,
            text="CODEG",
            font=("Segoe UI", 28, "bold"),
            bg="#121622",
            fg="white",
        ).pack(pady=(20, 2))

        tk.Label(
            self.root,
            text=f"Python Missions & XP Tracker (10 XP / Question | {XP_PER_LEVEL} XP = Next Level)",
            font=("Segoe UI", 11),
            bg="#121622",
            fg="#cbd5e1",
        ).pack(pady=(0, 14))

        # Player Name Input + Profile Symbol Picker (hidden after saving once)
        self.setup_frame = tk.Frame(self.root, bg="#121622")
        self.setup_frame.pack(pady=(0, 14))

        tk.Label(
            self.setup_frame,
            text="Name:",
            font=("Segoe UI", 11, "bold"),
            bg="#121622",
            fg="#e2e8f0",
        ).pack(side="left", padx=(0, 6))

        self.name_entry = tk.Entry(
            self.setup_frame,
            font=("Segoe UI", 11),
            bg="#1e2436",
            fg="white",
            insertbackground="white",
            width=20,
        )
        self.name_entry.insert(0, self.player_name)
        self.name_entry.pack(side="left", padx=(0, 8))

        tk.Button(
            self.setup_frame,
            text="SAVE & LOCK",
            font=("Segoe UI", 10, "bold"),
            bg="#22c55e",
            fg="#0f172a",
            padx=12,
            pady=4,
            command=self.apply_player_name,
        ).pack(side="left", padx=(0, 16))

        tk.Label(
            self.setup_frame,
            text="Profile:",
            font=("Segoe UI", 11, "bold"),
            bg="#121622",
            fg="#e2e8f0",
        ).pack(side="left", padx=(0, 6))

        self.avatar_buttons = {}
        for av in AVATARS:
            btn = tk.Button(
                self.setup_frame,
                text=f"{av['symbol']} {av['label']}",
                font=("Segoe UI", 10, "bold"),
                bg="#1e2436",
                fg="white",
                padx=8,
                pady=3,
                command=lambda key=av["key"]: self.change_avatar(key),
            )
            btn.pack(side="left", padx=3)
            self.avatar_buttons[av["key"]] = btn

        # Stats Card
        card = tk.Frame(
            self.root,
            bg="#1c2336",
            highlightbackground="#334155",
            highlightthickness=1,
            padx=28,
            pady=22,
        )
        card.pack(fill="x", padx=48)
        card.columnconfigure(0, weight=1)
        card.columnconfigure(1, weight=1)

        self.player_label = tk.Label(
            card,
            text="👑 Enter your name",
            font=("Segoe UI", 17, "bold"),
            bg="#1c2336",
            fg="white",
            anchor="w",
        )
        self.player_label.grid(row=0, column=0, sticky="w", pady=(0, 14))

        self.level_label = tk.Label(
            card,
            text="Level: 1 (Noob)",
            font=("Segoe UI", 17, "bold"),
            bg="#1c2336",
            fg="#4ade80",
            anchor="e",
        )
        self.level_label.grid(row=0, column=1, sticky="e", pady=(0, 14))

        self.xp_label = tk.Label(
            card,
            text="XP: 0",
            font=("Segoe UI", 15, "bold"),
            bg="#1c2336",
            fg="white",
            anchor="w",
        )
        self.xp_label.grid(row=1, column=0, sticky="w")

        self.missions_label = tk.Label(
            card,
            text="Missions Solved: 0",
            font=("Segoe UI", 15, "bold"),
            bg="#1c2336",
            fg="#e2e8f0",
            anchor="e",
        )
        self.missions_label.grid(row=1, column=1, sticky="e")

        self.progress_label = tk.Label(
            self.root,
            text=f"Next Level Progress: 0 / {XP_PER_LEVEL} XP",
            font=("Segoe UI", 12),
            bg="#121622",
            fg="#e2e8f0",
        )
        self.progress_label.pack(pady=(24, 8))

        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "XP.Horizontal.TProgressbar",
            troughcolor="#26304a",
            background="#22c55e",
            thickness=18,
        )
        self.progress_bar = ttk.Progressbar(
            self.root,
            style="XP.Horizontal.TProgressbar",
            maximum=XP_PER_LEVEL,
            value=0,
            length=560,
        )
        self.progress_bar.pack(pady=(0, 26))

        btn_frame = tk.Frame(self.root, bg="#121622")
        btn_frame.pack()

        tk.Button(
            btn_frame,
            text="START GAME",
            font=("Segoe UI", 12, "bold"),
            bg="#93a5f7",
            fg="#0f172a",
            padx=28,
            pady=12,
            command=self.start_game,
        ).pack(side="left", padx=10)

        tk.Button(
            btn_frame,
            text="CHANGE PROFILE",
            font=("Segoe UI", 12, "bold"),
            bg="#334155",
            fg="white",
            padx=20,
            pady=12,
            command=self.unlock_profile,
        ).pack(side="left", padx=10)

        tk.Button(
            btn_frame,
            text="REFRESH STATS",
            font=("Segoe UI", 12, "bold"),
            bg="#242d42",
            fg="white",
            padx=24,
            pady=12,
            command=self.refresh_stats,
        ).pack(side="left", padx=10)

    def _apply_setup_visibility(self):
        if self.is_profile_locked:
            self.setup_frame.pack_forget()
        else:
            self.setup_frame.pack(pady=(0, 14), before=self.player_label.master)

    def unlock_profile(self):
        self.is_profile_locked = False
        self._save_profile_config()
        self._apply_setup_visibility()
        self.name_entry.delete(0, "end")
        self.name_entry.insert(0, self.player_name)
        self.name_entry.focus_set()

    def apply_player_name(self) -> bool:
        typed = self.name_entry.get().strip()
        if not typed:
            messagebox.showwarning("Profile Required", "Please enter your player name first.")
            self.name_entry.focus_set()
            return False

        self.player_name = typed
        self.is_profile_locked = True
        init_db(self.player_name, self.selected_avatar)
        set_player_avatar(self.player_name, self.selected_avatar)
        self._save_profile_config()
        self._apply_setup_visibility()
        self.refresh_stats()
        return True

    def change_avatar(self, avatar_key: str):
        self.selected_avatar = avatar_key
        if self.player_name:
            init_db(self.player_name, self.selected_avatar)
            set_player_avatar(self.player_name, avatar_key)
        self._save_profile_config()
        self.refresh_stats()

    def _highlight_avatar(self, active_key: str):
        for key, btn in self.avatar_buttons.items():
            if key == active_key:
                btn.configure(bg="#6366f1", fg="white")
            else:
                btn.configure(bg="#1e2436", fg="#cbd5e1")

    def _rank_for_level(self, level: int, fallback_rank: str) -> str:
        if level <= 1:
            return "Noob"
        if level < 50:
            return "Intermediate"
        if level < 100:
            return "Pro"
        return fallback_rank or "Master"

    def start_game(self):
        if not self.is_profile_locked and not self.apply_player_name():
            return
        GameWindow(
            self.root,
            player_name=self.player_name,
            on_progress_updated=lambda _stats: self.refresh_stats(),
        )

    def refresh_stats(self):
        self._highlight_avatar(self.selected_avatar)

        if not self.player_name:
            self.player_label.config(text="👑 Enter your name")
            self.level_label.config(text="Level: 1 (Noob)")
            self.xp_label.config(text="XP: 0")
            self.missions_label.config(text="Missions Solved: 0")
            self.progress_label.config(text=f"Next Level Progress: 0 / {XP_PER_LEVEL} XP")
            self.progress_bar["maximum"] = XP_PER_LEVEL
            self.progress_bar["value"] = 0
            return

        stats = get_player_stats(self.player_name) or {}
        self.selected_avatar = stats.get("avatar", self.selected_avatar)
        self._highlight_avatar(self.selected_avatar)

        xp = int(stats.get("xp", 0))
        xp_per_level = XP_PER_LEVEL
        level = min(MAX_LEVEL, (xp // xp_per_level) + 1)
        xp_into_level = xp_per_level if level >= MAX_LEVEL else (xp % xp_per_level)
        rank = self._rank_for_level(level, stats.get("rank", "Intermediate"))

        symbol = stats.get("avatar_symbol", "👑")
        name = stats.get("name", self.player_name)

        self.player_label.config(text=f"{symbol} {name}")
        self.level_label.config(text=f"Level: {level} ({rank})")
        self.xp_label.config(text=f"XP: {xp}")
        self.missions_label.config(text=f"Missions Solved: {stats.get('missions_solved', 0)}")
        self.progress_label.config(
            text=f"Next Level Progress: {xp_into_level} / {xp_per_level} XP"
        )
        self.progress_bar["maximum"] = xp_per_level
        self.progress_bar["value"] = xp_into_level


if __name__ == "__main__":
    root = tk.Tk()
    app = CodegDashboard(root)
    root.mainloop()