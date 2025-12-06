import tkinter as tk
import customtkinter as ctk
import threading
import shared_state as state
from sound import stop_speaking, listen_for_audio, speak

# --- THEME CONFIG ---
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("dark-blue")

class CortexGUI(ctk.CTk):
    def __init__(self, shutdown_callback):
        super().__init__()

        self.shutdown_callback = shutdown_callback
        
        # Window Setup (Resizable & Adaptable)
        self.title(f"CORTEX | {state.WAKE_WORD.upper()}")
        self.geometry("500x700")  # Default starting size
        self.minsize(400, 600)    # Minimum size to prevent breaking
        self.resizable(True, True) # ENABLE RESIZING
        self.configure(fg_color="#050505")

        # Main layout configuration
        self.grid_rowconfigure(0, weight=1)  # Top area (Eye + Log) expands
        self.grid_rowconfigure(1, weight=0)  # Bottom area (Buttons) fixed height
        self.grid_columnconfigure(0, weight=1)

        # ======================
        # TOP AREA
        # ======================
        self.top_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.top_frame.grid(row=0, column=0, sticky="nsew", padx=20, pady=10)

        self.top_frame.grid_columnconfigure(0, weight=1)
        self.top_frame.grid_rowconfigure(0, weight=0) # Eye
        self.top_frame.grid_rowconfigure(1, weight=0) # Status
        self.top_frame.grid_rowconfigure(2, weight=1) # Log (Expands)

        # ---- EYE (Initial Setup) ----
        self.canvas_size = 220
        self.scale = 1.0

        self.canvas = tk.Canvas(
            self.top_frame,
            width=self.canvas_size,
            height=self.canvas_size,
            bg="#050505",
            highlightthickness=0
        )
        self.canvas.grid(row=0, column=0, pady=(20, 10))

        # Animation variables
        self.angle = 0
        self.pulse_size = 0
        self.pulse_growing = True
        self.current_color = "#00ffcc"
        self.is_animating = True

        # ---- STATUS LABEL ----
        self.status_label = ctk.CTkLabel(
            self.top_frame,
            text="SYSTEM ONLINE",
            font=("Consolas", 20, "bold"),
            text_color=self.current_color
        )
        self.status_label.grid(row=1, column=0, pady=(0, 15))

        # ---- MESSAGE AREA ----
        self.log_box = ctk.CTkTextbox(
            self.top_frame,
            fg_color="#111111",
            text_color="#00ff00",
            font=("Consolas", 14),
            border_width=1,
            border_color="#333333",
            corner_radius=10,
            activate_scrollbars=True 
        )
        self.log_box.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.log_box.configure(state="disabled")

        # ======================
        # BOTTOM BUTTON BAR
        # ======================
        self.bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.bottom_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 20))

        self.bottom_frame.grid_columnconfigure(0, weight=1)
        self.bottom_frame.grid_columnconfigure(1, weight=1)
        self.bottom_frame.grid_columnconfigure(2, weight=1)

        btn_height = 55
        btn_font = ("Arial", 14, "bold")
        btn_radius = 15

        # Wake Button
        self.btn_wake = ctk.CTkButton(
            self.bottom_frame,
            text="WAKE",
            command=self.manual_wake,
            fg_color="#00cc44",
            hover_color="#00ff55",
            font=btn_font,
            height=btn_height,
            corner_radius=btn_radius
        )
        self.btn_wake.grid(row=0, column=0, padx=5, sticky="ew")

        # Silence Button
        self.btn_silence = ctk.CTkButton(
            self.bottom_frame,
            text="SILENCE",
            command=stop_speaking,
            fg_color="#ffaa00",
            hover_color="#ffcc33",
            text_color="black",
            font=btn_font,
            height=btn_height,
            corner_radius=btn_radius
        )
        self.btn_silence.grid(row=0, column=1, padx=5, sticky="ew")

        # Terminate Button
        self.btn_exit = ctk.CTkButton(
            self.bottom_frame,
            text="EXIT",
            command=shutdown_callback,
            fg_color="transparent",
            border_color="#ff3333",
            border_width=2,
            text_color="#ff3333",
            hover_color="#330000",
            font=btn_font,
            height=btn_height,
            corner_radius=btn_radius
        )
        self.btn_exit.grid(row=0, column=2, padx=5, sticky="ew")

        # Start animation
        self.animate_eye()

        # Shared state sync
        state.root = self
        state.log_area = self.log_box
        state.status_text_label = self.status_label

        # BIND RESIZE EVENT
        self.bind("<Configure>", self.on_resize)

    # -----------------------
    # Dynamic Resizing Logic
    # -----------------------
    def on_resize(self, event):
        # Only handle the main window resize event (ignore child widgets)
        if event.widget == self:
            # Calculate new size based on window height (keep it proportional)
            new_height = event.height
            
            # Target size: 30% of window height
            target_size = int(new_height * 0.30)
            
            # Clamp the size (Min: 150px, Max: 400px)
            if target_size < 150: target_size = 150
            if target_size > 400: target_size = 400
            
            # Only update if the size difference is significant (prevents jitter)
            if abs(self.canvas_size - target_size) > 5:
                self.canvas_size = target_size
                self.scale = self.canvas_size / 220
                self.canvas.configure(width=self.canvas_size, height=self.canvas_size)

    # -----------------------
    # Manual Wake
    # -----------------------
    def manual_wake(self):
        threading.Thread(target=self._wake_thread, daemon=True).start()

    def _wake_thread(self):
        if state.is_action_mode_active.is_set():
            self.update_visuals("ACTION MODE BUSY", "#ff0000")
            return

        self.update_visuals("LISTENING...", "#00ff00")
        speak("Yes?")

        from main import process_command
        cmd = listen_for_audio(timeout=8)

        if cmd:
            self.update_visuals("PROCESSING...", "#00ccff")
            process_command(cmd)

        self.update_visuals("STANDING BY", "#00ffcc")


    # -----------------------
    # Status Update
    # -----------------------
    def update_visuals(self, text, color):
        self.status_label.configure(text=text, text_color=color)
        self.current_color = color


    # -----------------------
    # Eye Animation
    # -----------------------
    def animate_eye(self):
        if not self.is_animating:
            return

        self.canvas.delete("all")
        cx = cy = self.canvas_size // 2

        # Pulse
        if self.pulse_growing:
            self.pulse_size += 1.0 * self.scale
            if self.pulse_size > 18 * self.scale:
                self.pulse_growing = False
        else:
            self.pulse_size -= 1.0 * self.scale
            if self.pulse_size < 0:
                self.pulse_growing = True

        # Radii
        outer_base = 85 * self.scale
        inner_base = 65 * self.scale
        radius = outer_base + self.pulse_size

        self.angle += 3.5

        # Outer
        for i in range(0, 360, 90):
            self.canvas.create_arc(
                cx - radius, cy - radius,
                cx + radius, cy + radius,
                start=self.angle + i,
                extent=70,
                style="arc",
                outline=self.current_color,
                width=int(4 * self.scale)
            )

        # Inner
        for i in range(0, 360, 120):
            self.canvas.create_arc(
                cx - inner_base, cy - inner_base,
                cx + inner_base, cy + inner_base,
                start=(self.angle * -1.5) + i,
                extent=45,
                style="arc",
                outline=self.current_color,
                width=int(6 * self.scale)
            )

        # Core
        core_rad = (30 * self.scale) + (self.pulse_size / 3)
        self.canvas.create_oval(
            cx - core_rad, cy - core_rad,
            cx + core_rad, cy + core_rad,
            fill=self.current_color, outline=""
        )

        self.after(33, self.animate_eye)

def setup_frontend(shutdown_callback):
    return CortexGUI(shutdown_callback)