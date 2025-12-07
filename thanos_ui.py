"""
Thanos AI desktop UI built with CustomTkinter.

Features:
- Personality selector (Professional, Friendly, Thanos)
- Model selector with supported Gemini 2.x models and fallback awareness
- Voice input (single + hands-free) with wake word
- Quick actions and smart routing
- Typing indicator and smooth auto-scroll
- Exportable chat history
"""
import json
import os
import threading
import tkinter as tk
import webbrowser
from urllib.parse import quote_plus
from datetime import datetime
from tkinter import messagebox
from typing import Dict, List, Tuple

import customtkinter as ctk

import ai_engine
import voice_engine

PALETTE = {
    "bg": "#0b1021",
    "panel": "#0f172a",
    "surface": "#111827",
    "card": "#131a2f",
    "accent": "#8b5cf6",
    "accent_hover": "#7c3aed",
    "muted": "#9ca3af",
    "user_bubble": "#2563eb",
    "ai_bubble": "#1f2937",
    "success": "#22c55e",
    "warning": "#f59e0b",
}

PERSONALITY_OPTIONS = ["professional", "friendly", "thanos"]

QUICK_ACTIONS: List[Tuple[str, str]] = [
    ("Summarize", "summarize"),
    ("Translate", "translate to French"),
    ("Write Code", "write code to"),
    ("Email", "write an email about"),
    ("Search", "search"),
    ("Explain", "explain"),
    ("Fix Grammar", "fix grammar"),
]

HISTORY_FILE = "chat_history.json"
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", ai_engine.list_supported_models()[0])

# Global TK appearance
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class ThanosAIApp:
    """Main application class for Thanos AI desktop assistant."""

    def __init__(self, root: ctk.CTk):
        self.root = root
        self.root.title("Thanos AI — Premium Desktop Assistant")
        self.root.geometry("1240x900")
        self.root.configure(bg=PALETTE["bg"])

        # State
        self.chat_history: List[Dict[str, str]] = []
        self.load_chat_history()
        self.active_model = DEFAULT_MODEL
        self.mode = tk.StringVar(value="professional")
        self.use_llm_router = tk.BooleanVar(value=True)
        self.is_listening_once = False
        self.hands_free_event = threading.Event()
        self.typing = False
        self.is_generating = False
        self.cancel_response = threading.Event()

        # UI refs
        self.main_frame = None
        self.content_frame = None
        self.chat_content = None
        self.status_chip = None
        self.model_chip = None
        self.mode_chip = None
        self.history_chip = None
        self.message_widgets = []
        self.input_area: ctk.CTkTextbox = None  # type: ignore
        self.thinking_label: ctk.CTkLabel = None  # type: ignore
        self.model_menu = None
        self.mode_menu = None

        self.setup_layout()
        self.add_message(
            "Welcome! I can summarize, translate, code, write emails, search the web, and more. "
            "Use quick actions or ask freely. Try saying 'Hey Thanos' with voice.",
            sender="Thanos AI",
        )

        # Keyboard shortcuts
        self.root.bind("<Return>", lambda event: self.handle_query())
        self.root.bind("<Escape>", lambda event: self.root.quit())

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def setup_layout(self):
        self.setup_main_frames()
        self.setup_sidebar()
        self.setup_topbar()
        self.setup_chat_area()
        self.setup_input_area()

    def setup_main_frames(self):
        self.main_frame = ctk.CTkFrame(self.root, fg_color=PALETTE["bg"])
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        self.content_frame = ctk.CTkFrame(self.main_frame, fg_color=PALETTE["panel"])
        self.content_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    def setup_sidebar(self):
        sidebar = ctk.CTkFrame(self.main_frame, width=260, corner_radius=0, fg_color=PALETTE["card"])
        sidebar.pack(side=tk.LEFT, fill=tk.Y)

        ctk.CTkLabel(
            sidebar,
            text="THANOS AI",
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color=PALETTE["accent"],
        ).pack(pady=(22, 6))

        ctk.CTkLabel(
            sidebar,
            text="Voice • Chat • Code • Research",
            font=ctk.CTkFont(size=13),
            text_color=PALETTE["muted"],
        ).pack(pady=(0, 12))

        # Personality selector
        ctk.CTkLabel(sidebar, text="Personality", font=ctk.CTkFont(size=13), text_color="white").pack(
            pady=(6, 2)
        )
        self.mode_menu = ctk.CTkOptionMenu(
            sidebar,
            values=PERSONALITY_OPTIONS,
            command=self.change_mode,
            fg_color=PALETTE["surface"],
            button_color=PALETTE["accent"],
        )
        self.mode_menu.set(self.mode.get())
        self.mode_menu.pack(padx=14, pady=(0, 12), fill=tk.X)

        # Model selector
        ctk.CTkLabel(sidebar, text="Model", font=ctk.CTkFont(size=13), text_color="white").pack(pady=(6, 2))
        self.model_menu = ctk.CTkOptionMenu(
            sidebar,
            values=ai_engine.list_supported_models(),
            command=self.change_model,
            fg_color=PALETTE["surface"],
            button_color=PALETTE["accent"],
        )
        self.model_menu.set(self.active_model)
        self.model_menu.pack(padx=14, pady=(0, 14), fill=tk.X)

        # Buttons
        buttons = [
            ("🆕 New Chat", self.clear_chat),
            ("🎙 Voice Input", self.toggle_voice_input),
            ("■ Stop Response", self.stop_response),
            ("📤 Export Chat", self.export_chat),
            ("📱 Share via WhatsApp", self.share_chat_whatsapp),
            ("⚙️ Settings", self.show_settings),
            ("ℹ️ About", self.show_about),
            ("⏻ Quit", self.root.quit),
        ]

        for text, command in buttons:
            ctk.CTkButton(
                sidebar,
                text=text,
                command=command,
                height=40,
                fg_color=PALETTE["surface"],
                hover_color=PALETTE["accent_hover"],
            ).pack(padx=14, pady=5, fill=tk.X)

        status_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        status_frame.pack(side=tk.BOTTOM, pady=18)
        self.status_indicator = ctk.CTkLabel(
            status_frame,
            text="● Online",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=PALETTE["success"],
        )
        self.status_indicator.pack()

    def setup_topbar(self):
        topbar = ctk.CTkFrame(self.content_frame, fg_color=PALETTE["card"], corner_radius=12)
        topbar.pack(fill=tk.X, padx=20, pady=(18, 10))

        left = ctk.CTkFrame(topbar, fg_color="transparent")
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        ctk.CTkLabel(
            left,
            text="Thanos AI — Portfolio-Ready Assistant",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=PALETTE["accent"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            left,
            text="Emails • Summaries • Code • Search • Reports • Voice • Personality modes",
            font=ctk.CTkFont(size=14),
            text_color=PALETTE["muted"],
            wraplength=580,
        ).pack(anchor="w", pady=(6, 0))

        right = ctk.CTkFrame(topbar, fg_color="transparent")
        right.pack(side=tk.RIGHT, padx=10, pady=10)

        self.model_chip = self.make_chip(right, "Model", self.active_model)
        self.mode_chip = self.make_chip(right, "Mode", self.mode.get().title())
        self.status_chip = self.make_chip(right, "Status", "Online")
        self.history_chip = self.make_chip(right, "Messages", str(len(self.chat_history)))

    def make_chip(self, parent, label, value):
        chip = ctk.CTkFrame(parent, fg_color=PALETTE["surface"], corner_radius=12)
        chip.pack(side=tk.LEFT, padx=5)
        ctk.CTkLabel(chip, text=label, font=ctk.CTkFont(size=12), text_color=PALETTE["muted"]).pack(
            padx=10, pady=(6, 0)
        )
        value_label = ctk.CTkLabel(
            chip, text=value, font=ctk.CTkFont(size=14, weight="bold"), text_color="white"
        )
        value_label.pack(padx=10, pady=(0, 8))
        return value_label

    def setup_chat_area(self):
        chat_frame = ctk.CTkFrame(self.content_frame, fg_color=PALETTE["panel"])
        chat_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 18))

        header = ctk.CTkFrame(chat_frame, fg_color=PALETTE["card"])
        header.pack(fill=tk.X)

        ctk.CTkLabel(
            header,
            text="Conversation",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="white",
        ).pack(side=tk.LEFT, padx=10, pady=8)

        self.thinking_label = ctk.CTkLabel(
            header,
            text="",
            font=ctk.CTkFont(size=12, slant="italic"),
            text_color=PALETTE["muted"],
        )
        self.thinking_label.pack(side=tk.RIGHT, padx=10)

        self.chat_content = ctk.CTkScrollableFrame(chat_frame, fg_color=PALETTE["panel"])
        self.chat_content.pack(fill=tk.BOTH, expand=True, padx=0, pady=(6, 0))

        for message in self.chat_history:
            self.display_message(message["sender"], message["text"], message["timestamp"])

    def setup_input_area(self):
        input_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        input_frame.pack(fill=tk.X, padx=20, pady=(0, 16))

        # Quick actions
        actions_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        actions_frame.pack(fill=tk.X, pady=(0, 8))
        for label, hint in QUICK_ACTIONS:
            ctk.CTkButton(
                actions_frame,
                text=label,
                fg_color=PALETTE["surface"],
                hover_color=PALETTE["accent_hover"],
                command=lambda h=hint: self.quick_action(h),
                height=34,
            ).pack(side=tk.LEFT, padx=4)

        # Input row
        row = ctk.CTkFrame(input_frame, fg_color="transparent")
        row.pack(fill=tk.X)

        self.input_area = ctk.CTkTextbox(
            row,
            height=110,
            fg_color=PALETTE["surface"],
            border_width=1,
            corner_radius=10,
            font=ctk.CTkFont(size=14),
            text_color="white",
        )
        self.input_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        self.input_area.bind("<Return>", self.handle_return_key)

        button_col = ctk.CTkFrame(row, fg_color="transparent", width=150)
        button_col.pack(side=tk.RIGHT, fill=tk.Y)

        ctk.CTkButton(
            button_col,
            text="Send",
            fg_color=PALETTE["accent"],
            hover_color=PALETTE["accent_hover"],
            height=46,
            command=self.handle_query,
        ).pack(fill=tk.X, pady=(0, 6))

        ctk.CTkButton(
            button_col,
            text="🎙 Voice (Hey Thanos)",
            fg_color=PALETTE["surface"],
            hover_color=PALETTE["accent_hover"],
            height=44,
            command=self.toggle_voice_input,
        ).pack(fill=tk.X, pady=(0, 6))

        ctk.CTkButton(
            button_col,
            text="👐 Hands-free",
            fg_color=PALETTE["surface"],
            hover_color=PALETTE["accent_hover"],
            height=44,
            command=self.toggle_hands_free,
        ).pack(fill=tk.X)

    # ------------------------------------------------------------------
    # Chat helpers
    # ------------------------------------------------------------------
    def add_message(self, message: str, sender: str = "You", timestamp: str = None):
        ts = timestamp or datetime.now().strftime("%H:%M:%S")
        self.chat_history.append({"sender": sender, "text": message, "timestamp": ts})
        self.save_chat_history()

        if self.history_chip:
            self.history_chip.configure(text=str(len(self.chat_history)))

        self.display_message(sender, message, ts)

    def display_message(self, sender: str, message: str, timestamp: str):
        is_user = sender == "You"
        frame_color = PALETTE["user_bubble"] if is_user else PALETTE["ai_bubble"]
        border_color = "#0b769c" if is_user else PALETTE["accent"]
        anchor = tk.E if is_user else tk.W
        text_color = "white" if is_user or ctk.get_appearance_mode() == "Dark" else "black"

        wrapper = ctk.CTkFrame(
            self.chat_content,
            fg_color=frame_color,
            corner_radius=14,
            border_width=1,
            border_color=border_color,
        )
        wrapper.pack(fill=tk.X, padx=12, pady=6, anchor=anchor)

        header = ctk.CTkFrame(wrapper, fg_color="transparent")
        header.pack(fill=tk.X, padx=12, pady=(10, 0))

        name_label = f"{sender}" if sender == "You" else f"🟣 Thanos ({self.mode.get()})"
        ctk.CTkLabel(
            header, text=name_label, font=ctk.CTkFont(size=13, weight="bold"), text_color=text_color
        ).pack(side=tk.LEFT, padx=(0, 6))

        ctk.CTkLabel(
            header, text=timestamp, font=ctk.CTkFont(size=12), text_color=PALETTE["muted"]
        ).pack(side=tk.RIGHT)

        ctk.CTkLabel(
            wrapper,
            text=message,
            justify=tk.LEFT,
            wraplength=940,
            anchor="w",
            font=ctk.CTkFont(size=14),
            text_color=text_color,
        ).pack(fill=tk.BOTH, expand=True, padx=12, pady=10)

        if not is_user:
            action_row = ctk.CTkFrame(wrapper, fg_color="transparent")
            action_row.pack(fill=tk.X, padx=10, pady=(0, 10), anchor=tk.E)
            ctk.CTkButton(
                action_row,
                text="Copy",
                width=70,
                height=26,
                fg_color="transparent",
                border_width=1,
                border_color=PALETTE["muted"],
                text_color=PALETTE["muted"],
                hover_color=PALETTE["surface"],
                command=lambda m=message: self.copy_to_clipboard(m),
            ).pack(side=tk.RIGHT, padx=4)

        self.message_widgets.append((wrapper, sender, message))
        self.chat_content.update()
        self.chat_content._parent_canvas.yview_moveto(1.0)  # Scroll to bottom

    # ------------------------------------------------------------------
    # Interaction
    # ------------------------------------------------------------------
    def handle_return_key(self, event):
        if event.state & 0x1:  # Shift pressed -> newline
            return
        self.handle_query()
        return "break"

    def handle_query(self):
        query = self.input_area.get("1.0", tk.END).strip()
        if not query:
            return

        self.cancel_response.clear()
        self.input_area.delete("1.0", tk.END)
        self.add_message(query, "You")
        self.set_thinking(True)
        self.update_status("Thinking", PALETTE["warning"])
        self.is_generating = True

        threading.Thread(target=self.process_query, args=(query,), daemon=True).start()

    def process_query(self, query: str):
        try:
            response = ai_engine.route_and_generate(
                query,
                mode=self.mode.get(),
                history=self.chat_history,
                model_name=self.active_model,
            )
        except Exception as exc:  # pylint: disable=broad-except
            response = f"Error: {exc}"

        if not self.cancel_response.is_set():
            self.root.after(0, lambda: self.add_message(response, "Thanos AI"))
            self.root.after(0, lambda: voice_engine.say(response))

        self.root.after(0, self.set_thinking, False)
        self.root.after(0, lambda: self.update_status("Online", PALETTE["success"]))
        self.is_generating = False

    def quick_action(self, hint: str):
        self.input_area.delete("1.0", tk.END)
        self.input_area.insert("1.0", hint + ": ")
        self.input_area.focus_set()

    # ------------------------------------------------------------------
    # Voice flow
    # ------------------------------------------------------------------
    def toggle_voice_input(self):
        if self.is_listening_once:
            return
        self.is_listening_once = True
        self.update_status("Listening", PALETTE["warning"])
        threading.Thread(target=self.capture_voice_once, daemon=True).start()

    def capture_voice_once(self):
        try:
            spoken, status = voice_engine.listen_once(wake_word="hey thanos")
            if status == "timeout":
                self.root.after(0, lambda: self.add_message("I heard only silence. Try again.", "Thanos AI"))
            elif spoken:
                command = voice_engine.parse_voice_command(spoken)
                if command["action"] == "mode":
                    self.root.after(0, lambda: self.change_mode(command["value"]))
                    self.root.after(0, lambda: self.add_message(f"Switched to {command['value']} mode.", "Thanos AI"))
                else:
                    self.cancel_response.clear()
                    self.is_generating = True
                    self.root.after(0, lambda: self.add_message(spoken, "You"))
                    self.root.after(0, self.set_thinking, True)
                    threading.Thread(target=self.process_query, args=(spoken,), daemon=True).start()
            else:
                self.root.after(0, lambda: self.add_message("No clear voice input detected.", "Thanos AI"))
        finally:
            self.is_listening_once = False
            self.root.after(0, lambda: self.update_status("Online", PALETTE["success"]))

    def toggle_hands_free(self):
        if self.hands_free_event.is_set():
            self.hands_free_event.clear()
            self.update_status("Online", PALETTE["success"])
            return

        self.hands_free_event.set()
        self.update_status("Hands-free", PALETTE["warning"])
        threading.Thread(target=self.capture_hands_free, daemon=True).start()

    def capture_hands_free(self):
        stop_event = self.hands_free_event

        def on_text(spoken: str):
            if not spoken:
                return
            command = voice_engine.parse_voice_command(spoken)
            if command["action"] == "mode":
                self.root.after(0, lambda: self.change_mode(command["value"]))
                self.root.after(0, lambda: self.add_message(f"Switched to {command['value']} mode.", "Thanos AI"))
            else:
                self.cancel_response.clear()
                self.is_generating = True
                self.root.after(0, lambda: self.add_message(spoken, "You"))
                self.root.after(0, self.set_thinking, True)
                threading.Thread(target=self.process_query, args=(spoken,), daemon=True).start()

        while stop_event.is_set():
            spoken, status = voice_engine.listen_once(phrase_time_limit=18, wake_word="hey thanos")
            if status == "timeout":
                continue
            if not spoken:
                self.root.after(0, lambda: self.add_message("...listening (no speech detected)", "Thanos AI"))
                continue
            on_text(spoken)

        self.root.after(0, lambda: self.update_status("Online", PALETTE["success"]))

    # ------------------------------------------------------------------
    # Status + typing indicator
    # ------------------------------------------------------------------
    def update_status(self, text: str, color: str):
        self.status_indicator.configure(text=f"● {text}", text_color=color)
        if self.status_chip:
            self.status_chip.configure(text=text)

    def set_thinking(self, state: bool):
        self.typing = state
        if state:
            self.show_loading()
        else:
            self.hide_loading()

    def show_loading(self):
        self.typing = True
        self.spin_typing(0)

    def hide_loading(self):
        self.typing = False
        self.thinking_label.configure(text="")

    def spin_typing(self, index: int):
        if not self.typing:
            return
        frames = ["Thanos is thinking.", "Thanos is thinking..", "Thanos is thinking..."]
        self.thinking_label.configure(text=frames[index % len(frames)])
        self.root.after(420, lambda: self.spin_typing(index + 1))

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------
    def copy_to_clipboard(self, text: str):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

    def clear_chat(self):
        self.chat_history = []
        self.save_chat_history()
        for widget, _, _ in self.message_widgets:
            widget.destroy()
        self.message_widgets = []
        if self.history_chip:
            self.history_chip.configure(text="0")
        self.add_message("New chat started. How can I help?", "Thanos AI")

    def export_chat(self):
        if not self.chat_history:
            self.add_message("No chat history to export.", "Thanos AI")
            return
        filename = f"chat_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(self.chat_history, f, indent=2)
            self.add_message(f"Chat history exported to {filename}", "Thanos AI")
        except Exception as exc:  # pylint: disable=broad-except
            self.add_message(f"Error exporting chat: {exc}", "Thanos AI")

    def _build_share_text(self, max_chars: int = 1400) -> str:
        """
        Flatten recent chat messages into a compact string suitable for WhatsApp.
        Truncates long conversations to stay under URL limits.
        """
        header = f"Thanos AI chat — {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        lines = []
        for item in self.chat_history[-10:]:  # last 10 entries to avoid overflow
            sender = item.get("sender", "You")
            text = item.get("text", "").replace("\n", " ").strip()
            lines.append(f"{sender}: {text}")
        body = " | ".join(lines)
        message = f"{header}\n{body}"
        if len(message) > max_chars:
            message = message[: max_chars - 3] + "..."
        return message

    def share_chat_whatsapp(self):
        if not self.chat_history:
            self.add_message("No chat history to share.", "Thanos AI")
            return
        try:
            message = self._build_share_text()
            url = f"https://wa.me/?text={quote_plus(message)}"
            webbrowser.open(url)
            self.add_message("Opening WhatsApp with your chat prefilled. Review and hit send.", "Thanos AI")
        except Exception as exc:  # pylint: disable=broad-except
            self.add_message(f"Unable to share via WhatsApp: {exc}", "Thanos AI")

    def show_settings(self):
        messagebox.showinfo("Settings", "Settings panel placeholder — customize models, voice, and themes here.")

    def show_about(self):
        messagebox.showinfo(
            "About Thanos AI",
            "Thanos AI — a portfolio-grade desktop assistant with voice, routing, and personality modes.",
        )

    def stop_response(self):
        """
        Signal any in-flight generation to be ignored and reset UI indicators.
        Note: model calls cannot be cancelled mid-flight, but their output will be discarded.
        """
        self.cancel_response.set()
        if self.is_generating:
            self.add_message("Stopping response…", "Thanos AI")
        self.is_generating = False
        self.set_thinking(False)
        self.update_status("Online", PALETTE["success"])

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def load_chat_history(self):
        try:
            if os.path.exists(HISTORY_FILE):
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    self.chat_history = json.load(f)
            else:
                self.chat_history = []
        except Exception:
            self.chat_history = []

    def save_chat_history(self):
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.chat_history, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Model + mode handling
    # ------------------------------------------------------------------
    def change_model(self, model_name: str):
        self.active_model = model_name
        if self.model_chip:
            self.model_chip.configure(text=model_name)
        self.add_message(f"Switched to model: {model_name}", "Thanos AI")

    def change_mode(self, value: str):
        self.mode.set(value)
        if self.mode_chip:
            self.mode_chip.configure(text=value.title())
        self.add_message(f"Personality set to {value}.", "Thanos AI")


def main():
    root = ctk.CTk()
    app = ThanosAIApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
