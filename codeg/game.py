import io
import tkinter as tk
from tkinter import ttk
from contextlib import redirect_stdout

from database import get_player_stats, record_mission_solve
from questions import MISSIONS


class GameWindow(tk.Toplevel):
    def __init__(self, parent, player_name: str, on_progress_updated=None):
        super().__init__(parent)
        self.title("CODEG - Missions")
        self.geometry("720x530")
        self.configure(bg="#141824")
        self.player_name = player_name
        self.on_progress_updated = on_progress_updated

        self.stats = get_player_stats(player_name)
        self.current_index = self._find_next_unsolved_index(0)

        self._build_ui()
        self._load_mission(self.current_index)

    def _find_next_unsolved_index(self, start_from: int = 0) -> int:
        solved_ids = self.stats.get("solved_ids", set())
        total = len(MISSIONS)
        for offset in range(total):
            idx = (start_from + offset) % total
            if MISSIONS[idx]["id"] not in solved_ids:
                return idx
        return 0

    def _build_ui(self):
        tk.Label(
            self,
            text=f"{self.stats['avatar_symbol']} {self.player_name} — Python Missions",
            font=("Segoe UI", 18, "bold"),
            bg="#141824",
            fg="white",
        ).pack(pady=(16, 6))

        top_frame = tk.Frame(self, bg="#141824")
        top_frame.pack(fill="x", padx=24)

        self.mission_selector = ttk.Combobox(
            top_frame,
            state="readonly",
            values=[f"{m['id'].upper()}: {m['title']} (+10 XP)" for m in MISSIONS],
            width=46,
        )
        self.mission_selector.pack(side="left")
        self.mission_selector.bind("<<ComboboxSelected>>", self._on_select)

        self.reward_label = tk.Label(
            top_frame,
            text="Reward: +10 XP",
            font=("Segoe UI", 11, "bold"),
            bg="#141824",
            fg="#7dd3fc",
        )
        self.reward_label.pack(side="right")

        self.prompt_label = tk.Label(
            self,
            text="",
            font=("Segoe UI", 12),
            bg="#1e2436",
            fg="#e2e8f0",
            wraplength=660,
            justify="left",
            padx=14,
            pady=12,
        )
        self.prompt_label.pack(fill="x", padx=24, pady=12)

        self.code_box = tk.Text(
            self,
            height=10,
            font=("Consolas", 12),
            bg="#0f172a",
            fg="#f8fafc",
            insertbackground="white",
        )
        self.code_box.pack(fill="both", expand=True, padx=24)

        btn_frame = tk.Frame(self, bg="#141824")
        btn_frame.pack(fill="x", padx=24, pady=14)

        tk.Button(
            btn_frame,
            text="SUBMIT SOLUTION",
            font=("Segoe UI", 11, "bold"),
            bg="#6366f1",
            fg="white",
            padx=18,
            pady=8,
            command=self.submit_solution,
        ).pack(side="left")

        tk.Button(
            btn_frame,
            text="NEXT MISSION",
            font=("Segoe UI", 10, "bold"),
            bg="#242d42",
            fg="#e2e8f0",
            padx=12,
            pady=8,
            command=self._go_to_next_mission,
        ).pack(side="left", padx=8)

        self.status_label = tk.Label(
            btn_frame,
            text="",
            font=("Segoe UI", 11),
            bg="#141824",
            fg="#cbd5e1",
        )
        self.status_label.pack(side="left", padx=12)

    def _on_select(self, _event):
        self._load_mission(self.mission_selector.current())

    def _load_mission(self, index: int, status_msg: str = "", status_color: str = "#cbd5e1"):
        self.current_index = max(0, min(index, len(MISSIONS) - 1))
        mission = MISSIONS[self.current_index]
        solved_tag = " [SOLVED]" if mission["id"] in self.stats.get("solved_ids", set()) else ""

        self.mission_selector.current(self.current_index)
        self.reward_label.config(text="Reward: +10 XP")
        self.prompt_label.config(text=f"{mission['title']}{solved_tag} — {mission['prompt']}")
        self.code_box.delete("1.0", "end")
        self.code_box.insert("1.0", "print()\n")
        self.status_label.config(text=status_msg, fg=status_color)

    def _go_to_next_mission(self, status_msg: str = "", status_color: str = "#4ade80"):
        next_idx = self._find_next_unsolved_index(self.current_index + 1)
        if next_idx == self.current_index and len(self.stats.get("solved_ids", set())) == len(MISSIONS):
            next_idx = (self.current_index + 1) % len(MISSIONS)
            status_msg = "All missions solved! Moving to next mission."
        self._load_mission(next_idx, status_msg=status_msg, status_color=status_color)

    def submit_solution(self):
        mission = MISSIONS[self.current_index]
        user_code = self.code_box.get("1.0", "end")

        stdout_buffer = io.StringIO()
        try:
            with redirect_stdout(stdout_buffer):
                exec(user_code, {"__builtins__": __builtins__}, {})
        except Exception as exc:
            self.status_label.config(text=f"Error: {exc}", fg="#f87171")
            return

        actual_output = stdout_buffer.getvalue().strip()
        expected_output = mission["expected_output"].strip()

        if actual_output != expected_output:
            self.status_label.config(
                text=f"Expected '{expected_output}', got '{actual_output}'",
                fg="#fbbf24",
            )
            return

        old_level = self.stats["level"]
        self.stats = record_mission_solve(
            name=self.player_name,
            mission_id=mission["id"],
            xp_reward=10,
        )

        if callable(self.on_progress_updated):
            self.on_progress_updated(self.stats)

        level_up_note = " LEVEL UP!" if self.stats["level"] > old_level else ""
        msg = (
            f"+{self.stats['xp_added']} XP! Total: {self.stats['xp']} XP | "
            f"Level {self.stats['level']}{level_up_note}"
        )
        self._go_to_next_mission(status_msg=msg, status_color="#4ade80")