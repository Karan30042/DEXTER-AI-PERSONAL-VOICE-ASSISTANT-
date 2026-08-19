import os
import urllib.request
import urllib.parse
import re
import webbrowser
import logging

logger = logging.getLogger("dexter.skills.youtube")

# Expanded stop words including "karo", "please", "karna" etc. to keep query pure
YOUTUBE_STOP_WORDS = [
    'youtube', 'par', 'per', 'chalao', 'chalaao', 'play', 'gaana', 'gana', 
    'song', 'songs', 'music', 'video', 'videos', 'ka', 'ke', 'ko', 'nova', 
    'innova', 'dexter', 'dextar', 'lagao', 'bajao', 'lagaao', 'bajaao',
    'karo', 'karao', 'karna', 'please', 'jaldi', 'sunao', 'sunaao'
]

def clean_youtube_query(command: str) -> str:
    """
    Cleans the user input by filtering out all stop words to isolate the core song name.
    """
    words = command.lower().split()
    clean_words = [word for word in words if word not in YOUTUBE_STOP_WORDS]
    clean_query = " ".join(clean_words).strip()
    return clean_query

def open_url_in_chrome(url: str) -> bool:
    """
    Tries to open target URL in Google Chrome. Falls back to default browser on failure.
    """
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
    ]
    
    for path in chrome_paths:
        if os.path.exists(path):
            try:
                webbrowser.get(f'"{path}" %s').open(url)
                return True
            except Exception as e:
                logger.error(f"Failed to launch Chrome: {e}")
                continue
                
    webbrowser.open(url)
    return False

def play_on_youtube(command: str) -> str:
    """
    Cleans query, appends official/full track tag, searches YouTube background,
    and plays the original full track directly in Google Chrome.
    """
    query = clean_youtube_query(command)
    if not query:
        return "Boss, mujhe gaane ka naam samajh nahi aaya. Kripya naam dobara batayein."

    try:
        # Step 1: Force YouTube to prioritize full length official song
        target_search = f"{query} official song"
        print(f"[YouTube Parser] Searching clean target: '{target_search}'")
        
        encoded_query = urllib.parse.quote(target_search)
        search_url = f"https://www.youtube.com/results?search_query={encoded_query}"
        
        # User agent setup
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        req = urllib.request.Request(search_url, headers=headers)
        
        with urllib.request.urlopen(req) as response:
            html = response.read().decode('utf-8')
            
        # Isolate watch link pattern (ignoring shorts/playlists automatically)
        video_ids = re.findall(r"watch\?v=([a-zA-Z0-9_-]{11})", html)
        
        if video_ids:
            # First match link build (highly likely to be the official full song)
            direct_play_url = f"https://www.youtube.com/watch?v={video_ids[0]}"
            chrome_success = open_url_in_chrome(direct_play_url)
            
            if chrome_success:
                return f"Ji boss, Google Chrome me '{query}' ka original full song play kar rahi hoon."
            else:
                return f"Ji boss, browser me '{query}' ka original song play kar rahi hoon."
        else:
            open_url_in_chrome(search_url)
            return f"Boss, direct video link nahi mili, par maine Chrome me search open kar diya hai."
            
    except Exception as e:
        logger.error(f"Error in play_on_youtube: {e}")
        try:
            fallback_url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(query + ' official song')}"
            open_url_in_chrome(fallback_url)
            return f"Ji boss, automatic play me thodi dikkat thi, par maine browser me original query load kar di hai."
        except Exception:
            return "Sorry boss, system browser execution me dikkat aa rahi hai."

