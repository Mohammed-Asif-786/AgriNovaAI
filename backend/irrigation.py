import requests
import os

API_KEY = os.getenv("OPENWEATHER_API_KEY", "").strip()

def irrigation_advice(city):

    if not API_KEY or API_KEY == "your_openweather_api_key":
        return "Weather API key not configured. Use normal irrigation schedule."

    url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}"

    try:
        response = requests.get(url, timeout=8)
        data = response.json()
    except requests.RequestException:
        return "Unable to reach weather service. Use normal irrigation schedule."

    if "main" not in data:
        return "City not found or weather unavailable. Use normal irrigation schedule."

    temp = data["main"]["temp"] - 273
    humidity = data["main"]["humidity"]

    if temp > 30 and humidity < 50:
        return "Irrigation recommended today"

    elif humidity > 70:
        return "Do not irrigate today"

    else:
        return "Normal irrigation schedule"