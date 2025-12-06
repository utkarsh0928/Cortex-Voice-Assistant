import os  # Standard library for OS interaction (file paths, env vars)
import threading  # Allows running tasks in parallel (like TTS) without freezing the UI
import speech_recognition as sr  # Library for converting speech to text
import google.generativeai as genai  # Google's Gemini AI library
from dotenv import load_dotenv  # Loads environment variables from a .env file

import shared_state as state  # Imports the shared state module for global variables
from utils import log_message, set_status_text  # Imports utility functions for logging and status updates
from sound import speak, stop_speaking, tts_worker, listen_for_audio  # Imports sound-related functions
from ui_frontend import setup_frontend  # Imports the function to launch the GUI
import features as feat  # Imports the module containing various assistant features
import action_mode  # Imports the action mode module for controlling apps

# --- INIT ---
# Function to initialize the assistant's configuration and API keys
def initialize_assistant():
    load_dotenv()  # Load environment variables from .env file
    key = os.getenv("GEMINI_API_KEY")  # Get Gemini API key
    news_key = os.getenv("NEWS_API_KEY")  # Get News API key
    weather_key = os.getenv("WEATHER_API_KEY")  # Get Weather API key
    
    # Check if Gemini key is missing and warn the user
    if not key:
        print("WARNING: GEMINI_API_KEY not found. AI features will fail.")
        # Don't exit, just warn, so UI still opens
    
    # Configure Gemini if key exists
    if key: genai.configure(api_key=key)
    # Store keys and models in the global config dictionary
    state.ASSISTANT_CONFIG["gemini_model"] = genai.GenerativeModel('gemini-2.5-flash')
    state.ASSISTANT_CONFIG["news_api_key"] = news_key
    state.ASSISTANT_CONFIG["weather_api_key"] = weather_key
    state.ASSISTANT_CONFIG["recognizer"] = sr.Recognizer()  # Initialize speech recognizer
    
    # Start the text-to-speech worker thread in the background
    threading.Thread(target=tts_worker, daemon=True).start()


# --- COMMANDS ---
# Function to handle exit command
def exit_assistant() -> bool:
    speak("Goodbye!")  # Say goodbye
    return False  # Return False to signal termination

# Function to stop the assistant from speaking
def stop_speaking_cmd(_:str="") -> bool:
    stop_speaking()  # Call the stop function
    speak("Stopped.")  # Confirm action
    return True  # Keep running

# Function to greet the user
def greet_assistant() -> bool:
    speak("Hello! I am Cortex.")  # Speak greeting
    return True  # Keep running

# Function to process general queries using Gemini AI
def ai_process(command: str) -> bool:
    try:
        log_message("Sending to Gemini...")  # Log the action
        # Attempt to generate content using the AI model
        res = state.ASSISTANT_CONFIG["gemini_model"].generate_content(command)
        speak(res.text)  # Speak the AI's response
        
    except Exception as e:
        # Convert error to string to check for specific codes
        error_message = str(e).lower()
        log_message(f"AI Error: {e}")  # Log the error

        # Check for Quota Exceeded (HTTP 429)
        if "429" in error_message or "quota" in error_message or "exhausted" in error_message:
            speak("I have run out of AI energy for today. I cannot answer general questions, but I can still open apps, take notes, and manage your computer.")
        
        # Check for Internet/Connection issues
        elif "connection" in error_message or "socket" in error_message:
            speak("I am having trouble connecting to the internet.")
            
        # Default generic error for other issues
        else:
            speak("I am having trouble processing that request right now.")
            
    return True  # Keep running

# --- UPDATED COMMAND DISPATCHER WITH HINDI ---
# Dictionary mapping command phrases to functions
COMMANDS = {
    # Help command variations
    ("help", "madad", "sahayata"): (feat.get_help, False),

    # Capabilities query
    ("What can you do", "kya kar sakta hai", "kya kar sakti hai","what can you do"): (feat.list_features, False),

    # Name query
    ("What's your name", "tumhara naam kya hai", "aapka naam kya hai","what's your name"): (feat.tell_name, False),

    # Weather query
    ("What's the weather", "weather batao", "aaj ka mausam kya hai","vedar batao","what's the weather"): (feat.get_weather_skill, True),

    # Action mode query
    ("What are your actions modes","what are your actions modes", "tumhare action modes kya hai", "aapke action modes kya hai"): (feat.list_action_mode_commands, False),

    # Read Screen / OCR
    ("read screen", "read text", "kya likha hai", "screen padho"): (feat.read_screen, False),

    # Music playback
    ("play", "bajao", "chalao", "sunao"): (feat.play_music, True),
    
    # Note taking
    ("note that", "add a note", "likho", "note karo"): (feat.add_note, True),
    
    # To-Do list management
    ("add to do", "to-do list", "list me dalo", "list me Dalo","list mein dalo", "list main dalo"): (feat.add_todo, True),
    
    # Reminders
    ("remind me", "yaad dilana","Yad dilana", "reminder"): (feat.set_reminder, True),
    
    # Repeat function
    ("say", "repeat after me", "bolo"): (feat.repeat_after_me, True),

    # Web Opening (Specific sites)
    ("open youtube", "youtube kholo"): (lambda:feat.open_website("https://www.youtube.com", "YouTube"), False),
    ("open google", "google kholo"): (lambda:feat.open_website("https://www.google.com", "Google"), False),
    
    # Web Search (General)
    ("search for", "search", "khojo", "dhundo", "kya hai", "google"): (feat.open_and_search, True),
    
    # App Launching
    ("open app", "open", "kholo", "chalao"): (feat.launch_application, True),
    
    # Window Management
    ("snap window", "maximize", "minimize","minimise", "new desktop", "switch desktop", 
    "bada karo", "chota karo", "side karo"): (feat.manage_window, True),
    
    # Screenshot
    ("take screenshot", "capture screen", "screenshot lo"): (feat.take_screenshot, False),
    
    # Volume control
    ("volume up", "volume down", "mute", "awaaz", "chup"): (feat.control_volume, True),
    
    # File Search
    ("find file", "search file", "file dhundo", "file khojo", "computer search"): (feat.find_and_open, True),
    
    # Status/News
    ("system status", "check system", "kaise chal raha hai"): (feat.get_system_status, False),
    ("news", "khabar", "samachar"): (feat.get_news, False),
    
    # Notes/To-Do Retrieval
    ("show my notes", "notes dikhao", "kya likha hai"): (feat.show_notes, False),
    ("show my to-do", "list dikhao"): (feat.show_todos, False),
    ("check my calendar", "calendar dekho", "calendar Dekho", "kya meetings hai"): (feat.get_calendar_events, False),
    
    # Time/Date
    ("what's the time", "what is the date", "time kya hai", "kya samay hai", "aaj kya hai","samay batao","samay","time"): (feat.get_current_time_date, False),
    
    # Close Browser Tab
    ("close tab", "close this tab", "tab band karo", "tab close"): (feat.close_browser_tab, False),

    # Close Active Application
    ("close app", "close application", "close this app"): (feat.close_active_application, False),

    # Close Specific Application
    ("close", "terminate", "band karo"): (feat.close_specific_app, True),

    # Stop/Exit
    ("stop speaking", "shut up", "chup raho", "ruko"): (stop_speaking_cmd, False),
    ("exit", "shut down", "band karo", "bye","shutdown"): (exit_assistant, False),

    # Greetings
    ("hello", "hi", "hey", "namaste", "namaskar"): (greet_assistant, False),
    ("good morning", "good afternoon", "good evening", "subah", "dopahar", "shaam","raat","good night"): (feat.greet_assistant_2, False),

    # Motivation
    ("motivate me", "give me motivation", "prerna do"): (feat.tell_motivational_quote, False),

    #Joke
    ("tell me joke","joke","joke sunao","koi joke sunao"):(feat.tell_joke,False)
}

# Function to find the best matching command
def process_command(command: str) -> bool:
    cmd = (command or "").strip().lower()  # Clean the input command
    
    best_match_len = -1  # Initialize best match length
    best_func = None  # Initialize best function
    best_needs_arg = False  # Initialize argument requirement flag
    
    # Iterate through ALL commands to find the longest specific match
    for keys, (func, needs_arg) in COMMANDS.items():
        for k in keys:
            if k in cmd:
                # If this match is longer than the previous best, keep it (prioritizes "open youtube" over "open")
                if len(k) > best_match_len:
                    best_match_len = len(k)
                    best_func = func
                    best_needs_arg = needs_arg
                    log_message(f"Candidate match: '{k}' (Length: {len(k)})")

    # If we found a match, execute the best one
    if best_func:
        log_message(f"Executing Best Match: {best_func.__name__}")
        try:
            return best_func(cmd) if best_needs_arg else best_func()  # Execute with or without args
        except Exception as e:
            log_message(f"Command Error: {e}")
            speak("I encountered an error executing that command.")
            return True

    # If no match found, fallback to AI processing
    return ai_process(cmd)

# --- SHUTDOWN & LISTENER ---
# Function to handle clean shutdown
def shutdown_assistant():
    if state.stop_listening_func: state.stop_listening_func(wait_for_stop=False)  # Stop background listener
    state.tts_queue.put(None)  # Signal TTS thread to stop
    if state.root: state.root.after_idle(state.root.quit)  # Close GUI
    log_message("Shutdown complete.")
    os._exit(0)  # Force exit

# Callback function for background listening
def background_callback(rec, audio):
    # Ignore if action mode or manual listening is active
    if state.is_action_mode_active.is_set() or state.is_manual_listening.is_set(): return
    try:
        cmd = rec.recognize_google(audio).lower()  # Convert audio to text
        log_message(f"Bg Heard: {cmd}")
        # Check if wake word is detected
        if state.WAKE_WORD in cmd:
            log_message("Wake Word!", is_status=True)
            stop_speaking()  # Stop current speech
            set_status_text(state.STATE_ACTIVE[0], state.STATE_ACTIVE[1], state.STATE_ACTIVE[2])  # Update UI
            speak("Yes?")  # Acknowledge
            
            follow_up = listen_for_audio()  # Listen for the actual command
            # Reset UI status if not in action mode
            if not state.is_action_mode_active.is_set():
                set_status_text(state.STATE_PASSIVE[0], state.STATE_PASSIVE[1], state.STATE_PASSIVE[2])
            
            if follow_up:
                # Process the command and check if we should exit
                if not process_command(follow_up): 
                    if state.root: state.root.after_idle(shutdown_assistant)
    except (sr.UnknownValueError, sr.RequestError): pass  # Ignore recognition errors

# Main execution block
if __name__ == "__main__":
    initialize_assistant()  # Initialize config
    gui = setup_frontend(shutdown_assistant)  # Setup GUI
    
    speak("Hello sir, I am Cortex. I am online.")  # Initial greeting
    
    r = state.ASSISTANT_CONFIG["recognizer"]
    # Calibrate microphone for ambient noise
    with sr.Microphone() as s:
        log_message("Calibrating...")
        r.adjust_for_ambient_noise(s, duration=1)
    
    state.background_callback_ref = background_callback  # Store callback reference
    # Start background listening
    state.stop_listening_func = r.listen_in_background(sr.Microphone(), background_callback, phrase_time_limit=3)
    log_message(f"Waiting for '{state.WAKE_WORD}'...", is_status=True)
    
    try: gui.mainloop()  # Start GUI loop
    except KeyboardInterrupt: shutdown_assistant()  # Handle manual interrupt