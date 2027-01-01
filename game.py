import io
import tkinter as tk
from contextlib import redirect_stdout
from tkinter import ttk

from database import get_player_stats, record_mission_solve
from questions import MISSIONS

DEFAULT_STARTERS = {
    "m1": 'print("Hello World")\n',
    "m2": "a = 15\nb = 25\ntotal = a + b\nprint(total)\n",
    "m3": "items = [1, 2, 3, 4]\nprint(len(items))\n",
    "m4": "n = 10\nprint(n % 2 == 0)\n",
    "m5": 'text = "hello"\nprint(text.upper())\n',
}


def get_mission_starter(mission: dict) -> str:
    for key in ("starter_code", "template", "example_syntax", "syntax"):
        val = mission.get(key)
        if isinstance(val, str) and val.strip():
            return val if val.endswith("\n") else f"{val}\n"

    mission_id = str(mission.get("id", "")).lower()
    if mission_id in DEFAULT_STARTERS:
        return DEFAULT_STARTERS[mission_id]

    return "print()\n"


class GameWindow(tk.Toplevel):
    def __init__(self, parent, player_name: str, on_progress_updated=None):
        super().__init__(parent)
        self.title("CODEG - Missions")
        self.geometry("760x570")
        self.configure(bg="#141824")

        clean_name = (player_name or "").strip()
        self.player_name = clean_name if clean_name else "Player"
        self.on_progress_updated = on_progress_updated

        self.stats = get_player_stats(self.player_name) or {}
        self.current_index = self._find_next_unsolved_index(0)
        self._auto_advance_job = None

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_ui()
        self._load_mission(self.current_index)

    def _on_close(self):
        self._cancel_auto_advance()
        self.destroy()

    def _cancel_auto_advance(self):
        if self._auto_advance_job is not None:
            try:
                self.after_cancel(self._auto_advance_job)
            except tk.TclError:
                pass
            self._auto_advance_job = None

    def _find_next_unsolved_index(self, start_from: int = 0) -> int:
        solved_ids = set(self.stats.get("solved_ids") or ())
        total = len(MISSIONS)
        for offset in range(total):
            idx = (start_from + offset) % total
            if MISSIONS[idx]["id"] not in solved_ids:
                return idx
        return 0

    def _build_ui(self):
        header = tk.Frame(self, bg="#141824")
        header.pack(fill="x", padx=24, pady=(16, 6))

        tk.Label(
            header,
            text=f"{self.stats.get('avatar_symbol', '👑')} {self.player_name} — Python Missions",
            font=("Segoe UI", 18, "bold"),
            bg="#141824",
            fg="white",
        ).pack(side="left")

        top_frame = tk.Frame(self, bg="#141824")
        top_frame.pack(fill="x", padx=24)

        self.mission_selector = ttk.Combobox(
            top_frame,
            state="readonly",
            values=[f"{m['id'].upper()}: {m['title']} (+10 XP)" for m in MISSIONS],
            width=48,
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
            wraplength=700,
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
            undo=True,
        )
        self.code_box.pack(fill="both", expand=True, padx=24)

        btn_frame = tk.Frame(self, bg="#141824")
        btn_frame.pack(fill="x", padx=24, pady=14)

        self.submit_btn = tk.Button(
            btn_frame,
            text="SUBMIT SOLUTION",
            font=("Segoe UI", 11, "bold"),
            bg="#6366f1",
            fg="white",
            padx=18,
            pady=8,
            command=self.submit_solution,
        )
        self.submit_btn.pack(side="left")

        self.next_btn = tk.Button(
            btn_frame,
            text="NEXT MISSION",
            font=("Segoe UI", 10, "bold"),
            bg="#242d42",
            fg="#e2e8f0",
            padx=12,
            pady=8,
            command=lambda: self._go_to_next_mission(),
        )
        self.next_btn.pack(side="left", padx=8)

        self.status_label = tk.Label(
            btn_frame,
            text="",
            font=("Segoe UI", 10, "bold"),
            bg="#141824",
            fg="#cbd5e1",
            wraplength=390,
            justify="left",
        )
        self.status_label.pack(side="left", padx=12)

    def _on_select(self, _event):
        self._cancel_auto_advance()
        self.submit_btn.config(state="normal")
        self._load_mission(self.mission_selector.current())

    def _load_mission(self, index: int, status_msg: str = "", status_color: str = "#cbd5e1"):
        self.current_index = max(0, min(index, len(MISSIONS) - 1))
        mission = MISSIONS[self.current_index]
        solved_ids = set(self.stats.get("solved_ids") or ())
        solved_tag = " [SOLVED]" if mission["id"] in solved_ids else ""

        self.mission_selector.current(self.current_index)
        self.reward_label.config(text="Reward: +10 XP")
        self.prompt_label.config(text=f"{mission['title']}{solved_tag} — {mission['prompt']}")
        self.code_box.delete("1.0", "end")
        self.code_box.insert("1.0", get_mission_starter(mission))
        self.status_label.config(text=status_msg, fg=status_color)

    def _go_to_next_mission(self, status_msg: str = "", status_color: str = "#4ade80"):
        self._cancel_auto_advance()
        self.submit_btn.config(state="normal")
        solved_ids = set(self.stats.get("solved_ids") or ())
        next_idx = self._find_next_unsolved_index(self.current_index + 1)

        if len(solved_ids) == len(MISSIONS):
            next_idx = (self.current_index + 1) % len(MISSIONS)
            if not status_msg:
                status_msg = "All missions solved! Cycling to next mission."

        self._load_mission(next_idx, status_msg=status_msg, status_color=status_color)

    def submit_solution(self):
        mission = MISSIONS[self.current_index]
        user_code = self.code_box.get("1.0", "end")

        stdout_buffer = io.StringIO()
        exec_globals = {"__builtins__": __builtins__}
        exec_locals = {}

        try:
            with redirect_stdout(stdout_buffer):
                exec(user_code, exec_globals, exec_locals)
        except Exception as exc:
            self.status_label.config(text=f"Error: {exc}", fg="#f87171")
            return

        actual_output = stdout_buffer.getvalue().strip()
        expected_output = str(mission.get("expected_output", "")).strip()

        if actual_output != expected_output:
            hint = ""
            if expected_output and (
                f'"{expected_output}"' in user_code or f"'{expected_output}'" in user_code
            ):
                hint = " (Remove quotes around variable name!)"
            self.status_label.config(
                text=f"Expected '{expected_output}', got '{actual_output}'{hint}",
                fg="#fbbf24",
            )
            return

        old_level = self.stats.get("level", 1)
        old_xp = self.stats.get("xp", 0)

        try:
            updated_stats = record_mission_solve(
                name=self.player_name,
                mission_id=mission["id"],
                xp_reward=10,
            )
            if isinstance(updated_stats, dict):
                self.stats = updated_stats
            else:
                self.stats = get_player_stats(self.player_name) or {}
        except Exception as exc:
            self.status_label.config(text=f"Solved, but save failed: {exc}", fg="#fb923c")
            return

        if callable(self.on_progress_updated):
            try:
                self.on_progress_updated(self.stats)
            except Exception:
                pass

        xp_added = self.stats.get("xp_added", max(0, self.stats.get("xp", old_xp) - old_xp))
        new_xp = self.stats.get("xp", old_xp)
        new_level = self.stats.get("level", old_level)
        level_up_note = " LEVEL UP!" if new_level > old_level else ""

        msg = (
            f"+{xp_added} XP! Total: {new_xp} XP | "
            f"Level {new_level}{level_up_note} — Next mission..."
        )
        self.status_label.config(text=msg, fg="#4ade80")
        self.submit_btn.config(state="disabled")

        self._cancel_auto_advance()
        self._auto_advance_job = self.after(
            1200,
            lambda m=msg: self._go_to_next_mission(status_msg=m, status_color="#4ade80"),
        )