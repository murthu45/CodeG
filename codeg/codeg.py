import json
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from database import AVATARS, get_player_stats, init_db, set_player_avatar
from game import GameWindow

XP_PER_LEVEL = 500
MAX_LEVEL = 150
PROFILE_CONFIG_FILE = Path(__file__).resolve().parent / "codeg_profile.json"


class CodegDashboard:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("CODEG - Dashboard")
        self.root.geometry("860x600")
        self.root.configure(bg="#121622")

        saved_profile = self._load_profile_config()
        raw_name = str(saved_profile.get("name", "")).strip()
        self.player_name = raw_name if raw_name else "Player 1"
        self.selected_avatar = self._validate_avatar(saved_profile.get("avatar", "king"))
        self.is_profile_locked = bool(saved_profile.get("locked", False)) and bool(raw_name)

        init_db(self.player_name, self.selected_avatar)
        self.build_dashboard()
        self.refresh_stats()
        self._apply_setup_visibility()

    def _validate_avatar(self, key: str) -> str:
        valid_keys = {av["key"] for av in AVATARS}
        return key if key in valid_keys else (AVATARS[0]["key"] if AVATARS else "king")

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

        # Setup frame (hidden once locked)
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
        if self.player_name != "Player 1":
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
        self.card = tk.Frame(
            self.root,
            bg="#1c2336",
            highlightbackground="#334155",
            highlightthickness=1,
            padx=28,
            pady=22,
        )
        self.card.pack(fill="x", padx=48)
        self.card.columnconfigure(0, weight=1)
        self.card.columnconfigure(1, weight=1)

        self.player_label = tk.Label(
            self.card,
            text="👑",
            font=("Segoe UI", 17, "bold"),
            bg="#1c2336",
            fg="white",
            anchor="w",
        )
        self.player_label.grid(row=0, column=0, sticky="w", pady=(0, 14))

        self.level_label = tk.Label(
            self.card,
            text="Level: 1 (Noob)",
            font=("Segoe UI", 17, "bold"),
            bg="#1c2336",
            fg="#4ade80",
            anchor="e",
        )
        self.level_label.grid(row=0, column=1, sticky="e", pady=(0, 14))

        self.xp_label = tk.Label(
            self.card,
            text="XP: 0",
            font=("Segoe UI", 15, "bold"),
            bg="#1c2336",
            fg="white",
            anchor="w",
        )
        self.xp_label.grid(row=1, column=0, sticky="w")

        self.missions_label = tk.Label(
            self.card,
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
            text="REFRESH STATS",
            font=("Segoe UI", 12, "bold"),
            bg="#242d42",
            fg="white",
            padx=24,
            pady=12,
            command=self.refresh_stats,
        ).pack(side="left", padx=10)

        # Hidden/subtle dev-only unlock via Ctrl+Shift+R
        self.root.bind("<Control-Shift-R>", self._unlock_profile_shortcut)
        self.root.bind("<Control-Shift-r>", self._unlock_profile_shortcut)

    def _unlock_profile_shortcut(self, _event=None):
        if messagebox.askyesno("Reset Setup", "Name & profile setup malli open cheyala?"):
            self.is_profile_locked = False
            self._save_profile_config()
            self._apply_setup_visibility()

    def _apply_setup_visibility(self):
        if self.is_profile_locked:
            self.setup_frame.pack_forget()
        else:
            self.setup_frame.pack(pady=(0, 14), before=self.card)

    def apply_player_name(self):
        typed = " ".join(self.name_entry.get().strip().split())
        if len(typed) < 2:
            messagebox.showwarning("Invalid Name", "Kaneesam 2 characters unna name enter cheyandi.")
            return
        self.player_name = typed[:24]
        self.is_profile_locked = True
        init_db(self.player_name, self.selected_avatar)
        set_player_avatar(self.player_name, self.selected_avatar)
        self._save_profile_config()
        self._apply_setup_visibility()
        self.refresh_stats()

    def change_avatar(self, avatar_key: str):
        self.selected_avatar = self._validate_avatar(avatar_key)
        set_player_avatar(self.player_name, self.selected_avatar)
        self._save_profile_config()
        self.refresh_stats()

    def _highlight_avatar(self, active_key: str):
        for key, btn in self.avatar_buttons.items():
            if key == active_key:
                btn.configure(bg="#6366f1", fg="white")
            else:
                btn.configure(bg="#1e2436", fg="#cbd5e1")

    def _rank_for_level(self, level: int) -> str:
        if level <= 1:
            return "Noob"
        if level < 50:
            return "Intermediate"
        if level < 100:
            return "Pro"
        return "Master"

    def start_game(self):
        if not self.is_profile_locked:
            messagebox.showinfo("Setup Required", "Mundhu Name enter chesi SAVE & LOCK nokkandi.")
            return
        GameWindow(
            self.root,
            player_name=self.player_name,
            on_progress_updated=lambda _stats: self.root.after(0, self.refresh_stats),
        )

    def refresh_stats(self):
        stats = get_player_stats(self.player_name) or {}
        self.selected_avatar = self._validate_avatar(stats.get("avatar", self.selected_avatar))
        self._highlight_avatar(self.selected_avatar)

        xp = max(0, int(stats.get("xp", 0) or 0))
        missions = max(0, int(stats.get("missions_solved", 0) or 0))
        max_xp = MAX_LEVEL * XP_PER_LEVEL
        clamped_xp = min(xp, max_xp)

        level = min(MAX_LEVEL, (clamped_xp // XP_PER_LEVEL) + 1)
        xp_into_level = XP_PER_LEVEL if level >= MAX_LEVEL else (clamped_xp % XP_PER_LEVEL)
        rank = self._rank_for_level(level)

        symbol = stats.get("avatar_symbol", "👑")
        name = str(stats.get("name") or self.player_name)

        self.player_label.config(text=f"{symbol} {name}")
        self.level_label.config(text=f"Level: {level} ({rank})")
        self.xp_label.config(text=f"XP: {xp}")
        self.missions_label.config(text=f"Missions Solved: {missions}")
        self.progress_label.config(
            text=f"Next Level Progress: {xp_into_level} / {XP_PER_LEVEL} XP"
        )
        self.progress_bar["maximum"] = XP_PER_LEVEL
        self.progress_bar["value"] = xp_into_level


if __name__ == "__main__":
    root = tk.Tk()
    app = CodegDashboard(root)
    root.mainloop()