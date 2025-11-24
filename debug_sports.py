import requests
import time
from datetime import datetime

r = requests.get('https://gamma-api.polymarket.com/events?limit=30&active=True')
data = r.json()

sports = ['nba', 'nfl', 'football', 'soccer', 'cfb', 'nhl']
esports = ['counter strike', 'dota', 'valorant', 'league of legends', 'cs2']
current_time = time.time()

print('=== CHECKING EVENTS ===\n')

for i, e in enumerate(data[:15]):
    title = e['title']
    title_lower = title.lower()
    start_date = e.get('startDate')
    end_date = e.get('endDate')
    tags = [t.get('label', '') for t in e.get('tags', [])]
    
    # Check if target sport
    is_target = any(sport in title_lower for sport in sports)
    is_esport = any(esport in title_lower for esport in esports)
    
    # Check live/upcoming
    is_live = False
    is_upcoming = False
    
    if start_date and end_date:
        try:
            if isinstance(start_date, str):
                start_ts = datetime.fromisoformat(start_date.replace('Z', '+00:00')).timestamp()
            else:
                start_ts = start_date
                
            if isinstance(end_date, str):
                end_ts = datetime.fromisoformat(end_date.replace('Z', '+00:00')).timestamp()
            else:
                end_ts = end_date
            
            if start_ts <= current_time <= end_ts:
                is_live = True
            elif current_time < start_ts < (current_time + 86400):
                is_upcoming = True
                
            start_str = datetime.fromtimestamp(start_ts).strftime('%Y-%m-%d %H:%M')
        except:
            start_str = 'Parse Error'
    else:
        start_str = 'No dates'
    
    print(f"{i+1}. {title[:60]}")
    print(f"   Tags: {', '.join(tags[:3])}")
    print(f"   Start: {start_str}")
    print(f"   Target Sport: {is_target} | E-Sport: {is_esport} | LIVE: {is_live} | Upcoming: {is_upcoming}")
    print()
