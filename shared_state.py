import queue  # Import queue for thread-safe communication
import threading  # Import threading for concurrency
import os  # Import os for file path handling

user_home=os.path.expanduser("~")  # Get the current user's home directory

# --- CONSTANTS ---
WAKE_WORD = "cortex"  # The word that activates the assistant
STOP_TOKEN = "__STOP__"  # Token to signal the TTS engine to stop
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))  # Absolute path to the script directory

# --- UI STATE COLORS ---
# Tuples defining (Text, Text Color, LED/Indicator Color)
STATE_PASSIVE = ("Waiting", "darkgreen", "gray")
STATE_ACTIVE = ("Listening for Command", "red", "#FFD700")
STATE_ACTION = ("ACTION MODE ACTIVE", "red", "#FF4500")

# --- SHARED GLOBALS ---
root = None  # Reference to the main Tkinter window
log_area = None  # Reference to the log text box
status_indicator = None  # Reference to the status LED (if used)
status_text_label = None  # Reference to the status text label

# Threading & Control
tts_queue = queue.Queue()  # Queue to hold text for speech synthesis
is_action_mode_active = threading.Event()  # Flag for Action Mode status
is_manual_listening = threading.Event()  # Flag for manual listening status
stop_listening_func = None  # Function to stop the background listener
background_callback_ref = None # <--- NEW: Stores the callback function to avoid circular imports

# --- CONFIGURATION DATA (Windows/Unix) ---

# 1. Spoken Name -> System Command (Windows)
APP_MAPPINGS_WINDOWS = {
    "steam": "steam", 
    "code": "code", 
    "vscode": "code", 
    "chrome": "chrome",
    "notepad": "notepad", 
    "calculator": "calc", 
    "excel": "excel", 
    "word": "winword",
    "whatsapp": "WhatsApp"
}

# 2. Spoken Name -> Absolute Path (Fallback if command fails)
APP_PATHS_WINDOWS = {
    "vlc": r"C:\Program Files\VideoLAN\VLC\vlc.exe",
    "chrome": r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs\Google Chrome.lnk",
    "steam": r"C:\Program Files (x86)\Steam\steam.exe",
    "Steam": r"C:\Program Files (x86)\Steam\steam.exe",
    "vscode": os.path.join(user_home,r"AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Visual Studio Code\Visual Studio Code.lnk")
}

# (Optional) Empty dicts for Linux/Mac if you plan to support them later
APP_MAPPINGS_UNIX = {}
APP_PATHS_UNIX = {}

# --- MAIN CONFIG DICT ---
# Central dictionary to store API keys, models, and app mappings
ASSISTANT_CONFIG = {
    "recognizer": None,
    "gemini_model": None,
    "news_api_key": None,
    "weather_api_key": None, # <--- Added placeholder
    "app_mappings_windows": APP_MAPPINGS_WINDOWS,
    "app_paths_windows": APP_PATHS_WINDOWS,
    "app_mappings_unix": APP_MAPPINGS_UNIX,
    "app_paths_unix": APP_PATHS_UNIX
}