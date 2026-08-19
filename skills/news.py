import urllib.request
import xml.etree.ElementTree as ET

def get_top_news():
    """
    Google News RSS Feed se top 3 Hindi news headlines 
    fetch karta hai bina kisi API Key ke.
    """
    try:
        # Google News India in Hindi RSS Feed
        url = "https://news.google.com/rss?hl=hi&gl=IN&ceid=IN:hi"
        
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=6) as response:
            xml_data = response.read()
            
        root = ET.fromstring(xml_data)
        news_items = []
        
        # Sirf top 3 headlines extract karein
        for item in root.findall('./channel/item')[:3]:
            title = item.find('title').text
            # Source name ko title se clean karein (e.g. "Headline - Aaj Tak" -> "Headline")
            title_clean = title.split(' - ')[0]
            news_items.append(title_clean)
            
        if len(news_items) >= 3:
            return (
                f"Boss, aaj ki badi khabrein is tarah hain. "
                f"Pehli khabar: {news_items[0]}. "
                f"Dusri khabar: {news_items[1]}. "
                f"Teesri khabar: {news_items[2]}."
            )
        return "Boss, aaj ki khabrein abhi refresh nahi ho pa rahi hain."
    except Exception as e:
        print(f"[News Error] {e}")
        return "Maaf kijiyega, khabrein fetch karne me koi dikkat aa rahi hai."