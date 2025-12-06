import os  # Import os
import time  # Import time
import pyautogui  # Import pyautogui
import speech_recognition as sr  # Import speech recognition
import shared_state as state  # Import shared state
from utils import log_message, set_status_text  # Import utils
from sound import speak  # Import sound

def _continuous_action_mode_loop(app_name: str):
    """Recursive listening loop."""
    if os.name == 'nt':
        # Optional: Switch window focus
        # pyautogui.hotkey('alt', 'tab')
        pass
    
    speak(f"Action mode active for {app_name}. Say 'finish session' to stop.")
    set_status_text(state.STATE_ACTION[0], state.STATE_ACTION[1], state.STATE_ACTION[2])
    r = state.ASSISTANT_CONFIG["recognizer"]

    while state.is_action_mode_active.is_set():
        try:
            with sr.Microphone() as source:
                log_message("Action Mode: Listening...")
                # Short timeout to keep checking the loop condition
                audio = r.listen(source, phrase_time_limit=3, timeout=3)
            
            cmd = r.recognize_google(audio).lower()
            log_message(f"Action Cmd: {cmd}")

            # Check for exit commands
            if "finish session" in cmd or "stop action" in cmd or "exit" in cmd:
                state.is_action_mode_active.clear()
                break
            
            # Action Map for keyboard shortcuts
            if "scroll down" in cmd: pyautogui.scroll(-500); speak("Down.")
            elif "scroll up" in cmd: pyautogui.scroll(500); speak("Up.")
            elif "press enter" in cmd: pyautogui.press('enter'); speak("Enter.")
            elif "press tab" in cmd: pyautogui.press('tab')
            elif "go back" in cmd: pyautogui.hotkey('alt', 'left')
            elif "save" in cmd: pyautogui.hotkey('ctrl', 's') # Fixed ctrl+d to ctrl+s
            elif "select all" in cmd: pyautogui.hotkey('ctrl', 'a')
            elif "copy" in cmd: pyautogui.hotkey('ctrl', 'c'); speak("Copied.")
            elif "paste" in cmd: pyautogui.hotkey('ctrl', 'v'); speak("Pasted.")
            elif "undo" in cmd: pyautogui.hotkey('ctrl', 'z')
            elif "type" in cmd: 
                txt = cmd.split("type", 1)[1].strip()
                if txt: pyautogui.write(txt + " "); speak(f"Typed {txt}")
            elif "close window" in cmd: 
                pyautogui.hotkey('alt', 'f4')
                state.is_action_mode_active.clear()
                break
            else: 
                pass # Don't type unknown commands blindly

        except sr.WaitTimeoutError:
            continue
        except sr.UnknownValueError:
            continue
        except Exception as e:
            log_message(f"Action Error: {e}")
            # Don't break loop on minor errors, just log
            continue

def enter_action_mode(app_name: str):
    """Sets flags and starts action loop."""
    # Pause background listener
    if state.stop_listening_func:
        state.stop_listening_func(wait_for_stop=False)
        log_message("Paused background listener for Action Mode.", is_status=True)

    state.is_action_mode_active.set()
    _continuous_action_mode_loop(app_name)

    # Resume background listener
    # FIX: Use the reference stored in shared_state to avoid circular import
    if state.background_callback_ref and state.ASSISTANT_CONFIG["recognizer"]:
        state.stop_listening_func = state.ASSISTANT_CONFIG["recognizer"].listen_in_background(
            sr.Microphone(), state.background_callback_ref, phrase_time_limit=3
        )
        log_message("Resumed background listener.", is_status=True)
    
    set_status_text(state.STATE_PASSIVE[0], state.STATE_PASSIVE[1], state.STATE_PASSIVE[2])