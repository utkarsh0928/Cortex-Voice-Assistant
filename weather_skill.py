import requests  # Import requests
import datetime  # Import datetime
# FIX: Use Agg backend to prevent crashing GUI threads on Windows
import matplotlib
matplotlib.use('Agg') 
import matplotlib.pyplot as plt  # Import pyplot
import os  # Import os
import shared_state as state # Use shared config
from sound import speak  # Import speak function

# Default fallback if not in state
DEFAULT_CITY = "Barabanki" 

def generate_weather_report(city=DEFAULT_CITY):
    # Use key from shared state or fallback
    api_key = state.ASSISTANT_CONFIG.get("weather_api_key")
    
    base_url = "http://api.openweathermap.org/data/2.5/forecast"
    params = {'q': city, 'appid': api_key, 'units': 'metric'}
    
    try:
        print(f"I am checking the weather for {city}...")
        response = requests.get(base_url, params=params, timeout=10)
        data = response.json()
        
        if response.status_code != 200:
            return f"Error: {data.get('message', 'Could not retrieve weather.')}"

        # 1. Parse Data for the next 24 hours (8 segments of 3 hours)
        times = []
        temps = []
        conditions = []
        
        for item in data['list'][:8]:
            dt = datetime.datetime.fromtimestamp(item['dt'])
            times.append(dt.strftime('%H:%M'))
            temps.append(item['main']['temp'])
            conditions.append(item['weather'][0]['main'])

        # 2. Generate the Graph
        plt.figure(figsize=(10, 5))
        
        plt.plot(times, temps, marker='o', linestyle='-', color='#FF5733', linewidth=2.5)
        plt.fill_between(times, temps, color='#FF5733', alpha=0.1)
        
        for i, txt in enumerate(temps):
            label = f"{txt}°\n{conditions[i]}"
            plt.annotate(label, (times[i], temps[i]), xytext=(0, 10), 
            textcoords='offset points', ha='center', fontsize=8)

        plt.title(f"Weather Forecast: {city}", fontsize=14, fontweight='bold')
        plt.xlabel("Time", fontsize=12)
        plt.ylabel("Temperature (°C)", fontsize=12)
        plt.grid(True, linestyle='--', alpha=0.5)
        
        # 3. Save the Graph
        filename = "weather_graph.png"
        if os.path.exists(filename):
            try:
                os.remove(filename) 
            except: pass # Ignore if file is open
            
        plt.savefig(filename)
        plt.close() # Close plot to free memory
        
        # Open the image automatically
        try:
            if os.name == 'nt':
                os.startfile(filename) 
            else:
                os.system(f"open {filename}")
        except Exception:
            pass
            
        return f"I have generated the weather graph for {city}. The current temperature is {temps[0]}°C."

    except Exception as e:
        return f"Critical Error in Weather Module: {e}"
    
def get_weather(command: str="") -> bool:
    city = DEFAULT_CITY
    words = command.lower().split()
    
    keywords = ["weather", "mausam"]
    for i, word in enumerate(words):
        if word in keywords and i + 1 < len(words):
            # Clean up command parsing to extract city name
            potential_city = ' '.join(words[i + 1:])
            if potential_city: city = potential_city
            break
    
    report = generate_weather_report(city)
    speak(report)
    return True