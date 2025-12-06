import tkinter as tk  # Import Tkinter
import shared_state as state  # Import shared state

def log_message(message: str, is_status: bool = False):
    """Prints a message to the console AND updates the GUI log area safely."""
    
    # 1. Print to console
    print(message)

    # 2. Update GUI log area (must be safe for multi-threading)
    if state.log_area and state.root:
        def update_log():
            try:
                state.log_area.configure(state='normal')  # Enable editing
                tag = 'status' if is_status else 'log'
                prefix = "[STATUS] " if is_status else "[LOG] "
                state.log_area.insert(tk.END, f"{prefix}{message}\n", tag)  # Insert text
                state.log_area.see(tk.END)  # Auto-scroll to bottom
                state.log_area.configure(state='disabled')  # Disable editing
            except Exception:
                pass

        state.root.after(0, update_log)  # Schedule update on main thread

def set_status_text(text_state, color, led_color):
    """Updates the main status label and LED in the GUI safely."""
    if state.status_text_label and state.status_indicator and state.root:
        def update_status():
            try:
                state.status_text_label.config(text=f"Status: {text_state}", fg=color)  # Update label
                state.status_indicator.delete("led")  # Clear old LED
                state.status_indicator.create_oval(2, 2, 14, 14, fill=led_color, tags="led")  # Draw new LED
                
                # Update window title based on state
                if text_state == state.STATE_PASSIVE[0]:
                     state.root.title(f"Cortex Assistant - Listening for '{state.WAKE_WORD}'")
                else:
                     state.root.title(f"Cortex Assistant - {text_state}")
            except Exception:
                pass

        state.root.after(0, update_status)  # Schedule update on main thread