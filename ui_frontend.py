import tkinter as tk  # Import standard Tkinter library
import customtkinter as ctk  # Import CustomTkinter for modern UI styling
import threading  # Import threading to run tasks without freezing UI
import shared_state as state  # Import shared state
from sound import stop_speaking, listen_for_audio, speak  # Import sound functions

# --- THEME CONFIG ---
ctk.set_appearance_mode("Dark")  # Set UI to dark mode
ctk.set_default_color_theme("dark-blue")  # Set color theme

class CortexGUI(ctk.CTk):
    def __init__(self, shutdown_callback):
        super().__init__()  # Initialize the parent CTk class
        self.shutdown_callback = shutdown_callback  # Store the shutdown function
        
        # Window Setup
        self.title(f"CORTEX | {state.WAKE_WORD.upper()}")  # Set window title
        self.geometry("420x650")  # Set window size
        self.resizable(False, False)  # Disable resizing
        self.configure(fg_color="#050505") # Pitch black background
        
        # Main Container
        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. The "Eye" (Canvas Animation)
        self.canvas_size = 220
        self.canvas = tk.Canvas(
            self.main_frame, 
            width=self.canvas_size, 
            height=self.canvas_size, 
            bg="#050505", 
            highlightthickness=0
        )
        self.canvas.pack(pady=(20, 20))
        
        # Animation Variables
        self.angle = 0
        self.pulse_size = 0
        self.pulse_growing = True
        self.current_color = "#00ffcc" # Cyan default
        self.is_animating = True
        
        # 2. Status Label (Futuristic Font)
        self.status_label = ctk.CTkLabel(
            self.main_frame, 
            text="SYSTEM ONLINE", 
            font=("Consolas", 18, "bold"), 
            text_color=self.current_color,
            wraplength=380
        )
        self.status_label.pack(pady=10)

        # 3. Log Area (Clean & Minimal)
        self.log_box = ctk.CTkTextbox(
            self.main_frame, 
            height=120, 
            fg_color="#111111", 
            text_color="#00ff00",
            font=("Consolas", 11),
            border_width=1,
            border_color="#333333",
            corner_radius=5
        )
        self.log_box.pack(padx=10, pady=10, fill="x")
        self.log_box.configure(state="disabled")  # Make read-only initially

        # 4. CONTROL PANEL (Buttons)
        self.btn_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.btn_frame.pack(pady=20, fill="x")

        # Row 1: Wake & Silence
        self.row1 = ctk.CTkFrame(self.btn_frame, fg_color="transparent")
        self.row1.pack(fill="x", pady=(0, 10))

        # Wake Button
        self.btn_wake = ctk.CTkButton(
            self.row1, 
            text="WAKE", 
            command=self.manual_wake, 
            fg_color="#00cc44", 
            hover_color="#00ff55",
            font=("Arial", 12, "bold"),
            height=40,
            corner_radius=8
        )
        self.btn_wake.pack(side="left", expand=True, fill="x", padx=(0, 5))
        
        # Silence/Stop Button
        self.btn_stop = ctk.CTkButton(
            self.row1, 
            text="SILENCE", 
            command=stop_speaking, 
            fg_color="#ff9900", 
            hover_color="#ffbb00",
            text_color="black",
            font=("Arial", 12, "bold"),
            height=40,
            corner_radius=8
        )
        self.btn_stop.pack(side="left", expand=True, fill="x", padx=(5, 0))

        # Row 2: EXIT (Redesigned)
        # Transparent style with red border
        self.btn_exit = ctk.CTkButton(
            self.btn_frame, 
            text="TERMINATE SYSTEM", 
            command=shutdown_callback, 
            fg_color="transparent", 
            border_color="#ff3333",
            border_width=2,
            text_color="#ff3333",
            hover_color="#330000",
            font=("Arial", 11, "bold"),
            height=35,
            corner_radius=8
        )
        self.btn_exit.pack(fill="x", pady=(5, 0))

        # Start Animation Loop
        self.animate_eye()
        
        # Link global state to GUI elements
        state.root = self
        state.log_area = self.log_box
        state.status_text_label = self.status_label 

    def manual_wake(self):
        # Start the wake process in a separate thread
        threading.Thread(target=self._wake_thread, daemon=True).start()

    def _wake_thread(self):
        # Check if action mode is busy preventing manual wake
        if state.is_action_mode_active.is_set(): 
            self.update_visuals("ACTION MODE BUSY", "#ff0000")
            return
            
        self.update_visuals("LISTENING...", "#00ff00") # Green
        speak("Yes?")
        
        # Import main loop here to avoid circular imports during init
        from main import process_command
        cmd = listen_for_audio(timeout=8)
        
        if cmd:
            self.update_visuals("PROCESSING...", "#00ccff") # Blue
            process_command(cmd)
        
        self.update_visuals("STANDING BY", "#00ffcc") # Cyan

    def update_visuals(self, text, color):
        # Update the status label text and color
        self.status_label.configure(text=text, text_color=color)
        self.current_color = color

    def animate_eye(self):
        # Stop animation if flag is false
        if not self.is_animating: return
        self.canvas.delete("all")  # Clear canvas
        cx, cy = self.canvas_size // 2, self.canvas_size // 2
        
        # Pulse Logic (Expanding and contracting)
        if self.pulse_growing:
            self.pulse_size += 0.8
            if self.pulse_size > 15: self.pulse_growing = False
        else:
            self.pulse_size -= 0.8
            if self.pulse_size < 0: self.pulse_growing = True

        # Visuals
        radius = 65 + self.pulse_size
        self.angle += 4  # Rotation speed
        
        # 1. Outer Ring segments
        for i in range(0, 360, 90):
            self.canvas.create_arc(
                cx-radius, cy-radius, cx+radius, cy+radius,
                start=(self.angle + i), extent=60,
                style="arc", outline=self.current_color, width=3
            )
            
        # 2. Inner Rotating Ring (Counter-Clockwise)
        in_rad = 50
        for i in range(0, 360, 120):
             self.canvas.create_arc(
                cx-in_rad, cy-in_rad, cx+in_rad, cy+in_rad,
                start=(self.angle * -1.5 + i), extent=40,
                style="arc", outline=self.current_color, width=5
            )

        # 3. Core Glow
        core_rad = 25 + (self.pulse_size / 3)
        self.canvas.create_oval(
            cx-core_rad, cy-core_rad, cx+core_rad, cy+core_rad,
            fill=self.current_color, outline=""
        )
        
        self.after(30, self.animate_eye)  # Schedule next frame

def setup_frontend(shutdown_callback):
    app = CortexGUI(shutdown_callback)  # Create app instance
    return app  # Return app