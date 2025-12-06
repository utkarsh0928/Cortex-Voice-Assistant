import queue  # Import queue for managing TTS tasks
import platform  # Import platform to detect OS
import subprocess  # Import subprocess to run system commands
import shared_state as state  # Import shared state
from utils import log_message  # Import logging utility
import threading  # Import threading for locking resources

# GLOBAL PROCESS KEEPER
current_process = None  # Tracks the current speech process
process_lock = threading.Lock() # <--- NEW: Prevents overlapping speech processes

def speak_windows_powershell(text):
    """Uses Windows PowerShell to speak. NOW INTERRUPTIBLE & SAFE."""
    global current_process
    
    # Sanitize input to prevent PowerShell syntax errors
    safe_text = text.replace("'", "").replace('"', "").replace("\n", " ").strip()
    if not safe_text: return

    # PowerShell command to use System.Speech
    ps_command = (
        f"Add-Type -AssemblyName System.Speech; "
        f"$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"try {{ $synth.SelectVoiceByHints('Hindi') }} catch {{ try {{ $synth.SelectVoiceByHints('India') }} catch {{}} }}; "
        f"$synth.Speak('{safe_text}');"
    )

    with process_lock:  # Ensure only one thread starts a process at a time
        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
            # Start process
            current_process = subprocess.Popen(
                ["powershell", "-Command", ps_command], 
                startupinfo=startupinfo
            )
            # Wait for it to finish (blocking the TTS thread, not the GUI)
            current_process.wait()
            current_process = None
            
        except Exception as e:
            log_message(f"PowerShell Error: {e}")
            current_process = None

def tts_worker():
    system_os = platform.system()  # Detect Operating System
    log_message(f"--- SOUND SYSTEM ONLINE ({system_os}) ---", is_status=True)

    while True:
        try:
            text = state.tts_queue.get()  # Get text from queue
            
            if text is None: break  # Exit loop if None is received
            if text == state.STOP_TOKEN:  # Check for stop signal
                state.tts_queue.task_done()
                continue
            
            # Process the speech based on OS
            if system_os == "Windows":
                speak_windows_powershell(text)
            elif system_os == "Darwin":  # macOS
                subprocess.run(["say", text])
            
            state.tts_queue.task_done()  # Mark task as complete
        except Exception as e:
            log_message(f"TTS Worker Error: {e}")
            state.tts_queue.task_done()

def speak(text: str):
    if text: 
        # Clear queue if it's getting too backed up (prevents lag)
        if state.tts_queue.qsize() > 5:
            with state.tts_queue.mutex:
                state.tts_queue.queue.clear()
        state.tts_queue.put(text)  # Add text to queue

def stop_speaking():
    """Instantly kills the current speech process."""
    global current_process
    
    # 1. Clear the queue of upcoming sentences
    with state.tts_queue.mutex: state.tts_queue.queue.clear()
    
    # 2. KILL the currently speaking process
    if current_process:
        try:
            current_process.terminate() # Kill signal
            current_process = None
            log_message("Speech interrupted.")
        except: pass
        
    state.tts_queue.put(state.STOP_TOKEN)  # Insert stop token
    
# STT Logic
import speech_recognition as sr
def listen_for_audio(timeout=5, phrase_time_limit=5):
    recognizer = state.ASSISTANT_CONFIG["recognizer"]  # Get recognizer instance
    try:
        with sr.Microphone() as source:
            log_message("Listening...")
            # Adjust slightly for ambient noise just before listening
            recognizer.adjust_for_ambient_noise(source, duration=0.5) 
            # Listen for audio input
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            log_message("Processing...")
            # Recognize speech using Google
            command = recognizer.recognize_google(audio, language='en-IN')
            log_message(f"Heard: {command}")
            return command.lower()  # Return lowercased command
    except sr.WaitTimeoutError:
        return None  # Return None on timeout
    except Exception: 
        return None  # Return None on error