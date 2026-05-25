import customtkinter as ctk
import threading
import os
import subprocess
import json
from orchestrator import VBotOrchestrator

class VBotUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("V-Bot Web | Anti-Cheat Chess Automation")
        self.geometry("450x950")
        self.configure(fg_color="#1a1a1a")

        # Initialize Orchestrator
        self.orchestrator = VBotOrchestrator(self)
        self.config_path = os.path.join("data", "settings.json")

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # Title
        self.label_title = ctk.CTkLabel(self, text="V-BOT WEB", font=("Orbitron", 32, "bold"), text_color="#00ffcc")
        self.label_title.pack(pady=20)

        # Status Frame
        self.status_frame = ctk.CTkFrame(self, fg_color="#2a2a2a", corner_radius=10)
        self.status_frame.pack(pady=10, padx=20, fill="x")

        self.label_status = ctk.CTkLabel(self.status_frame, text="STATUS: DISCONNECTED", font=("Consolas", 14), text_color="#ff4d4d")
        self.label_status.pack(pady=10)

        # --- GAME MODE SELECTION ---
        self.mode_frame = ctk.CTkFrame(self, fg_color="#222222", corner_radius=10)
        self.mode_frame.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(self.mode_frame, text="GAME MODE", font=("Consolas", 14, "bold"), text_color="#00ffcc").pack(pady=5)
        
        self.mode_var = ctk.StringVar(value="Blitz 3 min")
        self.option_mode = ctk.CTkOptionMenu(self.mode_frame, 
                                             values=[
                                                 "Bullet 1 min", "Bullet 1|1", "Bullet 2|1",
                                                 "Blitz 3 min", "Blitz 3|2", "Blitz 5 min",
                                                 "Rapid 10 min", "Rapid 15|10", "Rapid 30 min",
                                                 "Computer"
                                             ],
                                             variable=self.mode_var,
                                             command=self.update_game_mode,
                                             font=("Consolas", 12),
                                             fg_color="#333333",
                                             button_color="#444444")
        self.option_mode.pack(pady=(0, 10), padx=15, fill="x")

        # --- BOT LEVEL SETTINGS ---
        self.level_frame = ctk.CTkFrame(self, fg_color="#222222", corner_radius=10)
        self.level_frame.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(self.level_frame, text="BOT STRENGTH CONTROL", font=("Consolas", 14, "bold"), text_color="#00ffcc").pack(pady=5)

        # Elo Slider (Level)
        self.label_elo = ctk.CTkLabel(self.level_frame, text="Target Level: 2000 Elo", font=("Consolas", 12))
        self.label_elo.pack(anchor="w", padx=15)
        self.slider_elo = ctk.CTkSlider(self.level_frame, from_=400, to=3200, number_of_steps=112, command=self.update_elo)
        self.slider_elo.set(2000)
        self.slider_elo.pack(pady=(0, 10), padx=15, fill="x")

        # Max Power Toggle
        self.max_var = ctk.BooleanVar(value=False)
        self.switch_max = ctk.CTkSwitch(self.level_frame, text="MAX STRENGTH (God Mode)", variable=self.max_var, 
                                        command=self.update_max, font=("Consolas", 12), progress_color="#00cc99")
        self.switch_max.pack(pady=(5, 5), padx=15, anchor="w")

        # Adaptive Winner Toggle
        self.adaptive_var = ctk.BooleanVar(value=False)
        self.switch_adaptive = ctk.CTkSwitch(self.level_frame, text="ADAPTIVE / SNEAKY MODE", variable=self.adaptive_var, 
                                             command=self.update_adaptive, font=("Consolas", 12), progress_color="#ffcc00")
        self.switch_adaptive.pack(pady=(5, 5), padx=15, anchor="w")

        # Hint Mode Toggle
        self.hint_var = ctk.BooleanVar(value=False)
        self.switch_hint = ctk.CTkSwitch(self.level_frame, text="HINT MODE (Draw Arrows)", variable=self.hint_var, 
                                         command=self.update_hint, font=("Consolas", 12), progress_color="#ffcc00")
        self.switch_hint.pack(pady=(5, 10), padx=15, anchor="w")
        
        ctk.CTkLabel(self.level_frame, text="Adaptive mode analyzes opponent and\nplays slightly above or 'throws' to avoid ban.", 
                    font=("Consolas", 10), text_color="#888888").pack(pady=(0, 10))

        # --- HUMANIZATION SETTINGS ---
        self.human_frame = ctk.CTkFrame(self, fg_color="#222222", corner_radius=10)
        self.human_frame.pack(pady=10, padx=20, fill="x")

        self.label_delay = ctk.CTkLabel(self.human_frame, text="Humanization: Medium", font=("Consolas", 12))
        self.label_delay.pack(anchor="w", padx=15, pady=(5, 0))
        self.slider_delay = ctk.CTkSlider(self.human_frame, from_=0, to=2, number_of_steps=2, command=self.update_delay)
        self.slider_delay.set(1)
        self.slider_delay.pack(pady=(0, 10), padx=15, fill="x")

        # --- CONTROL BUTTONS ---
        self.btn_chrome = ctk.CTkButton(self, text="LAUNCH DEBUG CHROME", font=("Consolas", 14), 
                                         fg_color="#333333", hover_color="#444444", command=self.launch_chrome)
        self.btn_chrome.pack(pady=(10, 5), padx=40, fill="x")

        self.btn_start = ctk.CTkButton(self, text="START BOT", font=("Consolas", 16, "bold"), 
                                        fg_color="#00cc99", hover_color="#00aa88", command=self.start_bot)
        self.btn_start.pack(pady=5, padx=40, fill="x")
        
        self.btn_stop = ctk.CTkButton(self, text="STOP BOT", font=("Consolas", 16, "bold"), 
                                       fg_color="#ff4d4d", hover_color="#cc0000", command=self.stop_bot, state="disabled")
        self.btn_stop.pack(pady=5, padx=40, fill="x")
        
        # Log Console
        self.log_text = ctk.CTkTextbox(self, height=150, font=("Consolas", 10), fg_color="#000000", text_color="#00ff00")
        self.log_text.pack(pady=10, padx=20, fill="both", expand=True)
        
        self.load_settings()

    def update_game_mode(self, val):
        self.orchestrator.brain.game_mode = val
        self.log_message_safe(f"Game Mode: {val}")
        self.save_settings()

    def update_elo(self, val):
        elo = int(val // 25) * 25
        self.label_elo.configure(text=f"Target Level: {elo} Elo")
        self.orchestrator.brain.target_elo = elo
        self.save_settings()

    def update_max(self):
        is_max = self.max_var.get()
        self.orchestrator.brain.max_mode = is_max
        self.slider_elo.configure(state="disabled" if is_max else "normal")
        
        if is_max:
            self.adaptive_var.set(False)
            self.orchestrator.brain.adaptive_mode = False
            
        self.log_message_safe(f"Max Mode: {'ON' if is_max else 'OFF'}")
        self.save_settings()

    def update_adaptive(self):
        is_adaptive = self.adaptive_var.get()
        self.orchestrator.brain.adaptive_mode = is_adaptive
        
        if is_adaptive:
            self.max_var.set(False)
            self.orchestrator.brain.max_mode = False
            self.slider_elo.configure(state="normal")
            
        self.log_message_safe(f"Adaptive Mode: {'ON' if is_adaptive else 'OFF'}")
        self.save_settings()

    def update_hint(self):
        is_hint = self.hint_var.get()
        self.orchestrator.hint_mode = is_hint
        self.log_message_safe(f"Hint Mode: {'ON' if is_hint else 'OFF'}")
        self.save_settings()

    def load_settings(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r") as f:
                    data = json.load(f)
                    self.mode_var.set(data.get("game_mode", "Blitz"))
                    self.update_game_mode(data.get("game_mode", "Blitz"))
                    self.slider_elo.set(data.get("elo", 2000))
                    self.update_elo(data.get("elo", 2000))
                    self.max_var.set(data.get("max_mode", False))
                    self.update_max()
                    self.adaptive_var.set(data.get("adaptive_mode", False))
                    self.update_adaptive()
                    self.hint_var.set(data.get("hint_mode", False))
                    self.update_hint()
                    self.slider_delay.set(data.get("humanization", 1))
                    self.update_delay(data.get("humanization", 1))
            except: pass

    def save_settings(self):
        data = {
            "game_mode": self.mode_var.get(),
            "elo": self.slider_elo.get(),
            "max_mode": self.max_var.get(),
            "adaptive_mode": self.adaptive_var.get(),
            "hint_mode": self.hint_var.get(),
            "humanization": self.slider_delay.get()
        }
        with open(self.config_path, "w") as f:
            json.dump(data, f)

    def launch_chrome(self):
        chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
        profile_path = os.path.join(os.getcwd(), "data", "ChromeProfile")
        if not os.path.exists(profile_path): os.makedirs(profile_path)
        cmd = f'"{chrome_path}" --remote-debugging-port=9222 --user-data-dir="{profile_path}"'
        subprocess.Popen(cmd, shell=True)
        self.log_message_safe("Launching Debug Chrome...")

    def play_alert_sound(self):
        try:
            import winsound
            # Play a short frequency sound
            winsound.Beep(1000, 300) 
        except:
            pass

    def update_status_safe(self, text, color="white"):
        try:
            if self.winfo_exists():
                self.after(0, lambda: self.label_status.configure(text=text, text_color=color))
        except:
            pass

    def log_message_safe(self, msg):
        try:
            if self.winfo_exists():
                self.after(0, lambda: self.log_message(msg))
        except:
            pass

    def log_message(self, msg):
        try:
            self.log_text.insert("end", f"> {msg}\n")
            self.log_text.see("end")
        except:
            pass

    def update_delay(self, val):
        levels = ["Low", "Medium", "High"]
        self.label_delay.configure(text=f"Humanization: {levels[int(val)]}")
        self.orchestrator.brain.stealth_mode = (val > 0)
        self.save_settings()

    def start_bot(self):
        if not self.orchestrator.is_running:
            self.btn_start.configure(state="disabled")
            self.btn_stop.configure(state="normal")
            self.orchestrator.start()

    def stop_bot(self):
        if self.orchestrator.is_running:
            self.orchestrator.stop()
            self.btn_start.configure(state="normal")
            self.btn_stop.configure(state="disabled")
            self.update_status_safe("STATUS: STOPPED", color="#ff4d4d")

if __name__ == "__main__":
    app = VBotUI()
    app.mainloop()
