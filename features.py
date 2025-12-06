import os  # Import os for file and system operations
import subprocess  # Import subprocess for running commands
import datetime  # Import datetime for time functions
import webbrowser as wb  # Import webbrowser to open URLs
from bs4 import BeautifulSoup  # Import BeautifulSoup for web scraping
import requests  # Import requests for HTTP calls
import psutil  # Import psutil for system status
import pyautogui  # Import pyautogui for automation
pyautogui.PAUSE=0.5  # Set a pause between PyAutoGUI actions
import threading  # Import threading
import time  # Import time
from dateutil import parser as dateutil_parser  # Import date parser
from dateutil import tz  # Import timezone utils
from google.auth.transport.requests import Request  # Google Auth
from google.oauth2.credentials import Credentials  # Google Credentials
from googleapiclient.discovery import build  # Google API Client
try:
    from google_auth_oauthlib.flow import InstalledAppFlow  # OAuth Flow
except ImportError:
    print("WARNING: 'google-auth-oauthlib' not installed.")
import ctypes
import shared_state as state  # Import shared state
from utils import log_message  # Import logger
# REPLACE THE OLD IMPORT WITH THIS:
from sound import speak, stop_speaking, tts_worker, listen_for_audio  # Import sound functions
import action_mode  # Import action mode
import weather_skill  # Import weather skill
import datetime


def greet_assistant_2() -> bool:
    """
    Greets the user professionally based on the time of day.
    """
    current_hour = datetime.datetime.now().hour  # Get current hour
    
    if current_hour < 12:
        greeting = "Good morning, Sir."
    elif 12 <= current_hour < 17:
        greeting = "Good afternoon, Sir."
    else:
        greeting = "Good evening, Sir."

    speak(f"{greeting} I am Cortex. All systems are online. How may I assist you today?")
    return True

def get_current_time_date() -> bool:
    try:
        now = datetime.datetime.now()  # Get current time
        formatted_time = now.strftime("%I:%M %p")  # Format time
        day_of_month = now.day
        # Determine appropriate suffix for the day (st, nd, rd, th)
        suffix = 'th' if 11 <= day_of_month <= 13 else {1:'st',2:'nd',3:'rd'}.get(day_of_month % 10, 'th')
        formatted_date = f"{now.strftime('%A')}, {now.strftime('%B')} {day_of_month}{suffix}"
        speak(f"The current time is {formatted_time}. Today is {formatted_date}.")
    except Exception as e:
        speak("I had trouble checking the time.")
    return True

def open_website(url: str, name: str) -> bool:
    wb.open(url)  # Open URL in default browser
    speak(f"Opening {name}")
    return True

def get_google_snippet(query: str) -> str:
    """
    Fetches the 'Featured Snippet' or main description from Google Search results.
    """
    try:
        url = f"https://www.google.com/search?q={query}&hl=en"
        # We use a standard User-Agent so Google treats us like a browser
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        
        response = requests.get(url, headers=headers, timeout=5)  # Fetch page
        soup = BeautifulSoup(response.text, "html.parser")  # Parse HTML

        # 1. Attempt to find the "Featured Snippet" (The highlighted box)
        # These classes (.hgKElc, .kno-rdesc) are common for Google's answer boxes
        snippet = soup.select_one(".hgKElc")
        if snippet:
            return snippet.get_text()

        # 2. Fallback: specific "description" class often used in sidebar/definitions
        desc = soup.select_one(".kno-rdesc span")
        if desc:
            return desc.get_text()
            
        # 3. Last resort: Standard first result description (Snippet)
        # This is usually in a div with class 'VwiC3b'
        standard_res = soup.select_one(".VwiC3b")
        if standard_res:
            return standard_res.get_text()

    except Exception as e:
        print(f"Scraping Error: {e}")
        
    return ""


def open_and_search(command: str) -> bool:
    triggers = ["search for", "search", "khojo", "dhundo", "kya hai"]
    query = ""
    
    # 1. Smart Query Extraction (Handles "Screenshot kya hai")
    for t in triggers:
        if t in command:
            if t == "kya hai":
                parts = command.split(t, 1)
                if parts[0].strip():
                    query = parts[0].strip() # Look BEFORE "kya hai"
                elif parts[1].strip():
                    query = parts[1].strip() # Look AFTER if before is empty
            else:
                query = command.split(t, 1)[1].strip() # Standard "search for X"
            
            if query: break

    if not query:
        speak("What should I search?")
        return True

    # 2. Notify user
    speak(f"Searching for {query}...")

    # 3. Fetch Answer in Background (The "Read" part)
    # We do this before opening the browser so the voice starts immediately
    try:
        answer_text = get_google_snippet(query)
        if answer_text:
            # Limit the speech to ~200 chars so it doesn't ramble too long
            speak_text = answer_text[:250].rsplit('.', 1)[0] 
            speak(f"Here is what I found: {speak_text}")
        else:
            speak("Here are the results.")
    except Exception:
        speak("Here are the results.")

    # 4. Open Browser
    wb.open(f"https://www.google.com/search?q={query}")
    return True

def play_music(command: str) -> bool:
    # HINDI SUPPORT: Check for 'bajao' or 'chalao'
    triggers = ["play", "bajao", "chalao", "suna"]
    song = ""
    
    for trigger in triggers:
        if trigger in command:
            song = command.split(trigger, 1)[1].strip()
            break
            
    if not song:
        speak("Please specify what to play.")
        return True
        
    wb.open(f"https://www.youtube.com/results?search_query={'+'.join(song.split())}")  # Open YouTube search
    speak(f"Searching YouTube for {song}.")
    return True

def get_system_status() -> bool:
    try:
        import psutil
        cpu = psutil.cpu_percent(interval=0.5)  # Get CPU usage
        mem = psutil.virtual_memory().percent  # Get RAM usage
        report = f"CPU {cpu:.1f}% Memory {mem:.1f}%."
        if hasattr(psutil, "sensors_battery") and psutil.sensors_battery():
            bat = psutil.sensors_battery()  # Get battery status
            report += f" Battery {bat.percent:.1f}% and {'charging' if bat.power_plugged else 'not charging'}."
        speak(report)
    except:
        speak("Trouble retrieving system status.")
    return True

def control_volume(command: str) -> bool:
    if "mute" in command or "toggle mute" in command:
        pyautogui.press('volumemute')  # Mute system
        speak("Muted.")
    elif "volume up" in command:
        for _ in range(5): pyautogui.press('volumeup')  # Increase volume
        speak("Volume up.")
    elif "volume down" in command:
        for _ in range(5): pyautogui.press('volumedown')  # Decrease volume
        speak("Volume down.")
    return True

def take_screenshot() -> bool:
    try:
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")  # Generate timestamp
        path = os.path.join(state.SCRIPT_DIR, f"screenshot_{ts}.png")  # Create file path
        pyautogui.screenshot(path)  # Take screenshot
        speak("Screenshot taken.")
        log_message(f"Saved to: {path}", is_status=True)
    except Exception:
        speak("Couldn't capture screen.")
    return True

def manage_window(command: str) -> bool:
    cmd = command.lower().strip().replace('.', '').replace('?', '')
    try:
        if ("snap" in cmd and "left" in cmd):
            pyautogui.hotkey('win', 'left')  # Snap window left
        elif ("snap" in cmd and "right" in cmd):
            pyautogui.hotkey('win', 'right')  # Snap window right
        elif "maximize" in cmd or "bada karo" in cmd:
            pyautogui.hotkey('win', 'up')      # Maximize window
        elif "minimize" in cmd or "minimise" in cmd or "chota karo" in cmd:
            pyautogui.hotkey('win', 'down')    # Minimize window
        elif "minimize all" in cmd or "show desktop" in cmd:
            pyautogui.hotkey('win', 'd')       # Show desktop (minimize all)
        elif "close" in cmd:
            pyautogui.hotkey('alt', 'f4')      # Close window
        elif "new desktop" in cmd:
            pyautogui.hotkey('win', 'ctrl', 'd')  # Create virtual desktop
        elif "switch desktop" in cmd:
            if "right" in cmd:
                pyautogui.hotkey('win', 'ctrl', 'right')  # Switch desktop right
            elif "left" in cmd:
                pyautogui.hotkey('win', 'ctrl', 'left')  # Switch desktop left
            else:
                speak("Switch desktop left or right?")
        else:
            speak("Unknown window command.")
    except Exception as e:
        log_message(f"manage_window error: {e}")
        speak("I had trouble managing windows.")
    return True

# Make sure you have this import at the top of features.py (you likely already do)
import webbrowser as wb

# Ensure 'subprocess' is imported at the top of features.py
import subprocess 

def find_and_open(command: str) -> bool:
    # 1. Define triggers (Longest first)
    triggers = [
        "file khojo", "file dhundo", "search file", "find file", 
        "computer search", "computer mein dhundo", "dhundo", "khojo", "file"
    ]
    triggers.sort(key=len, reverse=True)
    
    term = ""
    clean_cmd = command.lower()
    
    # 2. Extract search term
    for trigger in triggers:
        if trigger in clean_cmd:
            parts = clean_cmd.split(trigger, 1)
            if parts[1].strip(): term = parts[1].strip()
            elif parts[0].strip(): term = parts[0].strip()
            break
                
    if not term:
        speak("What file should I look for?")
        return True
        
    speak(f"Searching This PC for {term}...")
    
    if os.name == 'nt':
        # FIX: We target the specific Windows Explorer executable.
        # We pass the arguments as a LIST. This bypasses the command prompt,
        # so the '&' symbol is handled correctly by Explorer itself.
        explorer_path = r"C:\Windows\explorer.exe"
        
        # The URL must be formatted exactly like this for Explorer to read it.
        # We do NOT use quotes inside the string here, because Python handles the list item safely.
        search_url = f"search-ms:query={term}&crumb=location::{{20D04FE0-3AEA-1069-A2D8-08002B30309D}}"
        
        try:
            subprocess.Popen([explorer_path, search_url])  # Open Explorer search
        except Exception as e:
            speak("I encountered an error opening the file explorer.")
            print(f"Search Error: {e}")
    else:
        speak("I can only search files on Windows.")
        
    return True

def add_note(command: str) -> bool:
    # HINDI SUPPORT: "likho" or "note"
    triggers = ["that", "note", "likho"]
    content = ""
    for trigger in triggers:
        if trigger in command:
            content = command.split(trigger, 1)[1].strip()
            break
            
    if not content: content = command 
    
    try:
        # Append note to text file
        with open(os.path.join(state.SCRIPT_DIR, "notes.txt"), "a", encoding="utf-8") as f:
            f.write(f"- {content}\n")
        speak("Note taken.")
    except Exception:
        speak("Error saving note.")
    return True

def show_notes() -> bool:
    try:
        # Read notes from file
        with open(os.path.join(state.SCRIPT_DIR, "notes.txt"), "r", encoding="utf-8") as f:
            notes = f.read().strip()
            speak("Here are the notes." if notes else "No notes found.")
            if notes: log_message(f"Notes:\n{notes}"); speak(notes)
    except FileNotFoundError: speak("No notes file found.")
    return True

def add_todo(command: str) -> bool:
    # 1. List all possible phrases that trigger this command
    triggers = [
        "add to my to-do list", 
        "add to do", 
        "to-do list", 
        "list me dalo", 
        "task add", 
        "add task",
        "list me Dalo",
        "list me daalo",
        "list me Daalo",
        "list me jodo",
        "list mein dalo", 
        "list main dalo"
    ]
    
    item = ""
    
    # 2. Find which trigger was used and extract the text AFTER it
    for trigger in triggers:
        if trigger in command:
            try:
                # Split the command at the trigger word
                part_after_trigger = command.split(trigger, 1)[1].strip()
                
                # If there is text after the trigger, that's our item
                if part_after_trigger:
                    item = part_after_trigger
                    break
            except IndexError:
                continue

    # 3. Handle results
    if not item:
        speak("What should I add to the list?")
        return True

    try:
        # Append to to-do file
        with open(os.path.join(state.SCRIPT_DIR, "todo.txt"), "a", encoding="utf-8") as f:
            f.write(f"- {item}\n")
        speak(f"Added to list: {item}")
    except Exception as e:
        speak("I couldn't save that task.")
        
    return True

def show_todos() -> bool:
    try:
        # Read to-do file
        with open(os.path.join(state.SCRIPT_DIR, "todo.txt"), "r", encoding="utf-8") as f:
            todos = f.read().strip()
            speak("Here is the list." if todos else "List is empty.")
            if todos: log_message(f"To-Dos:\n{todos}"); speak(todos)
    except FileNotFoundError: speak("No to-do list found.")
    return True

def get_calendar_events() -> bool:
    try:
        creds = None
        token_path = os.path.join(state.SCRIPT_DIR, "token.json")
        # Load credentials if they exist
        if os.path.exists(token_path): creds = Credentials.from_authorized_user_file(token_path, ["https://www.googleapis.com/auth/calendar.readonly"])
        if not creds or not creds.valid:
            # Refresh credentials if expired
            if creds and creds.expired and creds.refresh_token: creds.refresh(Request())
            else:
                # Authenticate via browser if no credentials
                flow = InstalledAppFlow.from_client_secrets_file(os.path.join(state.SCRIPT_DIR, "credentials.json"), ["https://www.googleapis.com/auth/calendar.readonly"])
                creds = flow.run_local_server(port=0)
            with open(token_path, "w") as t: t.write(creds.to_json())
        
        service = build("calendar", "v3", credentials=creds)  # Build Google Calendar service
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        # Fetch upcoming events
        events = service.events().list(calendarId="primary", timeMin=now_utc, maxResults=5, singleEvents=True, orderBy="startTime").execute().get("items", [])
        
        if not events: speak("No upcoming events."); return True
        speak("Getting upcoming events.")
        for e in events:
            start = e.get("start", {}).get("dateTime")
            if start:
                dt = dateutil_parser.isoparse(start).astimezone(tz.tzlocal())
                speak(f"{e.get('summary', 'Event')} at {dt.strftime('%I:%M %p')}")
            else: speak(f"{e.get('summary', 'Event')} is all day.")
    except Exception: speak("Calendar error.")
    return True

def set_reminder(command: str) -> bool:
    try:
        parts = command.split()
        dur = int(parts[parts.index("in")+1])  # Parse duration number
        unit = parts[parts.index("in")+2]  # Parse unit (minutes/hours)
        msg = " ".join(parts[parts.index("to")+1:])  # Parse message
        sec = dur * (3600 if "hour" in unit else 60 if "minute" in unit else 1)
        # Start timer in background thread
        threading.Thread(target=lambda: (time.sleep(sec), speak(f"Reminder: {msg}")), daemon=True).start()
        speak(f"Reminder set for {dur} {unit}.")
    except Exception: speak("Please say 'Remind me in 5 minutes to...'")
    return True

def repeat_after_me(command: str) -> bool:
    # Check for all possible triggers (English & Hindi)
    triggers = ["repeat after me", "say", "bolo"]
    phrase = ""

    for trigger in triggers:
        if trigger in command:
            try:
                # Split the command by the trigger word and take the second part
                phrase = command.split(trigger, 1)[1].strip()
                if phrase:
                    break
            except IndexError:
                pass

    if phrase:
        speak(phrase)  # Speak the phrase
    else:
        speak("Please tell me what to repeat.")
        
    return True

def respond_how_are_you() -> bool:
    speak("I am functioning within normal parameters. Thank you for asking.")
    return True

def set_alarm(command: str) -> bool:
    try:
        parts = command.split()
        # Parse hour and minute
        hour = int(parts[parts.index("at")+1].split(":")[0])
        minute = int(parts[parts.index("at")+1].split(":")[1]) if ":" in parts[parts.index("at")+1] else 0
        now = datetime.datetime.now()
        alarm_time = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        # Handle alarms for the next day
        if alarm_time <= now: alarm_time += datetime.timedelta(days=1)
        delta = (alarm_time - now).total_seconds()
        # Start alarm timer
        threading.Thread(target=lambda: (time.sleep(delta), speak("Alarm ringing!")), daemon=True).start()
        speak(f"Alarm set for {hour}:{minute:02d}.")
    except Exception:
        speak("Please specify a valid time for the alarm, like 'set alarm at 7:30'.")
    return True

def respond_whats_up() -> bool:
    speak("All systems are operational. How can I assist you today?")
    return True

def tell_joke() -> bool:
    try:
        import requests
        # Fetch random joke from API
        r = requests.get("https://official-joke-api.appspot.com/random_joke", timeout=10)
        data = r.json()
        setup = data.get("setup", "")
        punchline = data.get("punchline", "")
        if setup and punchline:
            speak(setup)
            time.sleep(2)
            speak(punchline)
        else:
            speak("I couldn't find a joke right now.")
    except:
        speak("I couldn't fetch a joke at the moment.")
    return True

def list_features() -> bool:
    features = [
        "Play music from YouTube",
        "Take notes and show notes",
        "Manage a to-do list",
        "Set reminders and alarms",
        "Get current time and date",
        "Open websites",
        "Launch applications",
        "Get news headlines",
        "Control system volume",
        "Take screenshots",
        "Manage windows",
        "Find and open files",
        "Get calendar events",
        "Tell jokes",
        "Respond to greetings"
    ]
    speak("Here are some things I can do:")
    for feature in features:
        speak(feature)
    return True

def provide_definition(command: str) -> bool:
    try:
        term = command.split("define", 1)[1].strip() if "define" in command else command.split("what is", 1)[1].strip()
        if not term:
            speak("What would you like me to define?")
            return True
        # Fetch definition from API
        url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{term}"
        r = requests.get(url, timeout=10)
        data = r.json()
        if isinstance(data, list) and data:
            definitions = data[0].get("meanings", [])[0].get("definitions", [])
            if definitions:
                speak(f"The definition of {term} is: {definitions[0].get('definition')}")
            else:
                speak(f"No definitions found for {term}.")
        else:
            speak(f"No definitions found for {term}.")
    except Exception:
        speak("I couldn't fetch the definition right now.")
    return True

def get_news() -> bool:
    speak("Fetching headlines.")
    try:
        # Fetch news headlines
        url = f"https://newsapi.org/v2/top-headlines?country=us&apiKey={state.ASSISTANT_CONFIG['news_api_key']}"
        r = requests.get(url, timeout=10)
        data = r.json()
        articles = data.get("articles", [])
        if not articles:
            speak("No headlines available.")
            return True
        for i, a in enumerate(articles[:5]):
            speak(f"Headline {i+1}: {a.get('title')}")
    except:
        speak("Could not fetch news.")
    return True



def read_screen() -> bool:
    speak("Scanning screen...")
    
    try:
        # 1. Capture the screen using PyAutoGUI (returns a PIL Image)
        screenshot = pyautogui.screenshot()
        
        # 2. Get the existing Gemini model from state
        model = state.ASSISTANT_CONFIG["gemini_model"]
        
        # 3. Ask Gemini to read it
        # We send the image + a text prompt together
        response = model.generate_content([
            "Read the text clearly from this screen. Ignore clutter. If it's a long article, summarize it briefly.", 
            screenshot
        ])
        
        # 4. Speak the result
        text = response.text
        if text:
            # Clean up potential markdown asterisks for smoother speech
            clean_text = text.replace("*", "") 
            speak(f"Screen says: {clean_text}")
        else:
            speak("I couldn't read anything on the screen.")
            
    except Exception as e:
        log_message(f"Screen Read Error: {e}")
        speak("I had trouble analyzing the screen.")
        
    return True

def exit_action_mode_command() -> None:
    if state.is_action_mode_active.is_set():
        state.is_action_mode_active.clear()  # Clear action mode flag
        speak("Exiting action mode.")
    else:
        speak("Action mode is not active.")

def tell_motivational_quote() -> bool:
    try:
        url = "https://type.fit/api/quotes"
        r = requests.get(url, timeout=10)
        data = r.json()
        if data:
            import random
            quote = random.choice(data)
            speak(f"Here's a motivational quote: {quote.get('text')} by {quote.get('author', 'Unknown')}")
        else:
            speak("I couldn't find a quote right now.")
    except Exception:
        speak("I couldn't fetch a quote at the moment.")
    return True

def tell_name() -> bool:
    speak("I am Cortex, your personal AI assistant.")
    return True

def get_help() -> bool:
    speak("You can ask me to play music, take notes, manage your to-do list, set reminders, check the time and date, open websites and applications, get news headlines, control volume, take screenshots, manage windows, find files, get calendar events, tell jokes, and more.")
    return True

def get_forecast()->bool:
    try:
        city = "your location"    
        api_key = state.ASSISTANT_CONFIG.get("weather_api_key")
        if not api_key:
            speak("Weather API key is not configured.")
            return True
        url = f"http://api.openweathermap.org/data/2.5/forecast?q={city}&appid={api_key}&units=metric"
        r = requests.get(url, timeout=10)
        data = r.json()
        if data.get("cod") != "200":
            speak(f"Could not find weather forecast for {city}.")
            return True
        speak(f"Here is the weather forecast for {city}:")
        for entry in data["list"][:5]:
            dt_txt = entry["dt_txt"]
            weather_desc = entry["weather"][0]["description"]
            temp = entry["main"]["temp"]
            speak(f"On {dt_txt}, the weather will be {weather_desc} with a temperature of {temp} degrees Celsius.")
    except Exception:
        speak("I couldn't fetch the weather forecast right now.")
    return True

def get_temperature(command: str) -> bool:
    try:
        city = command.split("in", 1)[1].strip() if "in" in command else "your location"    
        api_key = state.ASSISTANT_CONFIG.get("weather_api_key")
        if not api_key:
            speak("Weather API key is not configured.")
            return True
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
        r = requests.get(url, timeout=10)
        data = r.json()
        if data.get("cod") != 200:
            speak(f"Could not find temperature for {city}.")
            return True
        temp = data["main"]["temp"]
        speak(f"The current temperature in {city} is {temp} degrees Celsius.")
    except Exception:
        speak("I couldn't fetch the temperature right now.")
    return True

def get_humidity(command: str) -> bool:
    try:
        city = command.split("in", 1)[1].strip() if "in" in command else "your location"
        api_key = state.ASSISTANT_CONFIG.get("weather_api_key")
        if not api_key:
            speak("Weather API key is not configured.")
            return True
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
        r = requests.get(url, timeout=10)
        data = r.json()
        if data.get("cod") != 200:
            speak(f"Could not find humidity for {city}.")
            return True
        humidity = data["main"]["humidity"]
        speak(f"The current humidity in {city} is {humidity} percent.")
    except Exception:
        speak("I couldn't fetch the humidity right now.")
    return True

def list_action_mode_commands() -> bool:
    commands = [
        "Open file",
        "Save file",
        "Close application",
        "Switch tab",
        "Scroll up",
        "Scroll down",
        "Copy",
        "Paste",
        "Undo",
        "Redo"
    ]
    speak("Here are some action mode commands you can use:")
    for command in commands:
        speak(command)
    return True


def launch_application(command: str) -> bool:
    triggers = ["open app", "open", "kholo", "chalao", "start"]
    app_spoken = ""
    for trigger in triggers:
        if trigger in command:
            try:
                app_spoken = command.split(trigger, 1)[1].strip().lower()
                break
            except:
                continue
    if not app_spoken:
        speak("Which app should I open?")
        return True
    speak(f"Opening {app_spoken}...")
    # Handle Windows app paths
    if os.name == 'nt':
        app_map = state.ASSISTANT_CONFIG.get("app_mappings_windows", {})
        path_map = state.ASSISTANT_CONFIG.get("app_paths_windows", {})
    else:
        app_map = state.ASSISTANT_CONFIG.get("app_mappings_unix", {})
        path_map = state.ASSISTANT_CONFIG.get("app_paths_unix", {})
    target = app_map.get(app_spoken, app_spoken)
    success = False
    try:
        if os.name == 'nt':
            if app_spoken in path_map:
                os.startfile(path_map[app_spoken])  # Launch from exact path
            else:
                os.startfile(target)  # Launch by command
            success = True
        else:
            subprocess.Popen(target, shell=True)
            success = True
    except:
        try:
            if os.name == 'nt':
                subprocess.Popen(f'start {target}', shell=True)
                success = True
            else:
                subprocess.Popen(target, shell=True)
                success = True
        except:
            speak(f"I couldn't find {app_spoken}.")
    if success:
        # Enter action mode context for the launched app
        threading.Thread(target=action_mode.enter_action_mode, args=(app_spoken,), daemon=True).start()
    return True

def get_weather_skill(command: str) -> bool:
    return weather_skill.get_weather(command)  # Delegate to weather module

def close_browser_tab() -> bool:
    """Closes the currently active browser tab."""
    # Ctrl + W is the standard shortcut for closing tabs in all major browsers
    pyautogui.hotkey('ctrl', 'w')
    speak("Closing tab.")
    return True

def close_active_application() -> bool:
    """Closes the currently active application/window."""
    # Alt + F4 closes the active window on Windows
    pyautogui.hotkey('alt', 'f4')
    speak("Closing application.")
    return True

# --- ADD TO THE BOTTOM OF features.py ---

# --- ADD/REPLACE THESE FUNCTIONS AT THE BOTTOM OF features.py ---

def get_active_window_title():
    """Helper to get the title of the currently focused window."""
    if os.name == 'nt':
        try:
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(length + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
            return buf.value
        except Exception:
            return ""
    return ""

def close_specific_app(command: str) -> bool:
    """
    Smart Close:
    1. Checks if the ACTIVE window title matches the request (Closes Tab).
    2. Checks if a RUNNING PROCESS matches the request (Closes App).
    """
    triggers = ["close", "band karo", "terminate", "kill"]
    target = ""
    
    # 1. Extract the target name (e.g. "Close YouTube" -> "youtube")
    for trigger in triggers:
        if trigger in command:
            parts = command.split(trigger, 1)
            if len(parts) > 1 and parts[1].strip():
                target = parts[1].strip().lower()
                break
    
    if not target:
        speak("What should I close?")
        return True

    # --- STRATEGY A: Check Active Window Title (For Tabs) ---
    # This lets you say "Close YouTube" while looking at a YouTube tab
    active_title = get_active_window_title().lower()
    
    if target in active_title:
        # If the user said "YouTube" and the window is "YouTube - Google Chrome"
        speak(f"Closing {target} tab.")
        pyautogui.hotkey('ctrl', 'w')
        return True

    # --- STRATEGY B: Check Process Names (For Apps) ---
    # This lets you say "Close Chrome" to kill the whole browser
    
    # Map common spoken names to actual process names
    name_map = {
        "calculator": "calc",
        "paint": "mspaint",
        "word": "winword",
        "excel": "excel",
        "chrome": "chrome",
        "google chrome": "chrome",
        "notepad": "notepad",
        "vlc": "vlc",
        "spotify": "spotify",
        "steam": "steam",
        "whatsapp": "WhatsApp"
    }
    
    search_process = name_map.get(target, target)
    
    killed_count = 0
    try:
        for proc in psutil.process_iter(['pid', 'name']):
            if proc.info['name'] and search_process in proc.info['name'].lower():
                proc.terminate()
                killed_count += 1
    except Exception as e:
        log_message(f"Error killing process: {e}")

    if killed_count > 0:
        speak(f"Closed {target}.")
    elif target not in active_title:
        speak(f"I couldn't find {target} running.")
        
    return True
# Add more features as needed