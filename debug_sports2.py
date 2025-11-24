import requests
import time
from datetime import datetime

r = requests.get('https://gamma-api.polymarket.com/events?limit=100&active=True')
data = r.json()

target_keywords = ['nba', 'nfl', 'football', 'soccer', 'nhl', 'cfb']
current_time = time.time()
seven_days_ago = current_time - (7 * 86400)

print(f"Current time: {datetime.fromtimestamp(current_time)}")
print(f"7 days ago: {datetime.fromtimestamp(seven_days_ago)}\n")
print("=" * 80)

found_events = []

for e in data:
    title = e['title']
    title_lower = title.lower()
    
    # Check if target sport
    is_target = any(kw in title_lower for kw in target_keywords)
    
    if not is_target:
        continue
    
    start_date = e.get('startDate')
    end_date = e.get('endDate')
    
    if not start_date or not end_date:
        continue
    
    try:
        if isinstance(start_date, str):
            start_ts = datetime.fromisoformat(start_date.replace('Z', '+00:00')).timestamp()
        else:
            start_ts = float(start_date)
            
        if isinstance(end_date, str):
            end_ts = datetime.fromisoformat(end_date.replace('Z', '+00:00')).timestamp()
        else:
            end_ts = float(end_date)
        
        # Skip old events
        if start_ts < seven_days_ago:
            continue
        
        # Check if live or upcoming
        is_live = start_ts <= current_time <= end_ts
        is_upcoming = current_time < start_ts < (current_time + 172800)
        
        if is_live or is_upcoming:
            found_events.append({
                'title': title,
                'start': datetime.fromtimestamp(start_ts),
                'end': datetime.fromtimestamp(end_ts),
                'is_live': is_live,
                'is_upcoming': is_upcoming
            })
    except Exception as ex:
        print(f"Parse error for {title[:50]}: {ex}")

print(f"\nFound {len(found_events)} relevant events:\n")

for i, ev in enumerate(found_events[:15], 1):
    status = "🔴 LIVE" if ev['is_live'] else "📅 UPCOMING"
    print(f"{i}. {status} - {ev['title'][:70]}")
    print(f"   Start: {ev['start'].strftime('%Y-%m-%d %H:%M')}")
    print(f"   End:   {ev['end'].strftime('%Y-%m-%d %H:%M')}")
    print()

if len(found_events) == 0:
    print("❌ No NBA/NFL/Football games found in the data!")
    print("\nLet's check what sports ARE available:")
    all_titles = [e['title'][:60] for e in data[:30]]
    for t in all_titles[:10]:
        print(f"  - {t}")
