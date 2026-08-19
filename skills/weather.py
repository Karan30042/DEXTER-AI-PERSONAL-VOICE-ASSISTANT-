import requests

def get_weather(location: str):
    """
    wttr.in public keyless API ka use karke kisi bhi city/state ka 
    live weather fetch karta hai.
    """
    try:
        # location name ko capitalize karein (e.g., ahmedabad -> Ahmedabad)
        location_title = location.strip().title()
        
        # wttr.in ek free and keyless weather service hai
        url = f"https://wttr.in/{location_title}?format=j1"
        response = requests.get(url, timeout=6)
        
        if response.status_code == 200:
            data = response.json()
            # Current condition values extract karein
            temp = data['current_condition'][0]['temp_C']
            desc = data['current_condition'][0]['weatherDesc'][0]['value']
            humidity = data['current_condition'][0]['humidity']
            
            # Weather description ko short Hinglish me convert karne ke liye dictionary
            weather_map = {
                "Clear": "saaf", "Sunny": "dhoop", "Partly cloudy": "thode baadal",
                "Cloudy": "badal chaye huye", "Overcast": "ghane baadal", "Mist": "kohra",
                "Patchy rain possible": "halki baarish ki sambhavna", "Light rain": "halki baarish"
            }
            desc_hinglish = weather_map.get(desc, desc.lower())
            
            return f"boss, {location_title} me abhi taapmaan {temp} degree celsius hai. Aur mausam {desc_hinglish} hai, aur humidity {humidity} percent hai."
        
        return f"Maaf kijiyega boss, mujhe {location_title} ka weather data nahi mil pa raha hai."
    except Exception as e:
        print(f"[Weather Error] {e}")
        return "Mausam ki jankari fetch karne me koi dikkat aa rahi hai."