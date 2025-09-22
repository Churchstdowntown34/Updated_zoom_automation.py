import webbrowser
import schedule
import time
import pyautogui
from datetime import datetime
import threading

# === CONFIG ===
MEETINGS = {
    "Tuesday": {
        "9:00": {
            "link": "https://teams.microsoft.com/l/meetup-join/your-meeting-link-1",
            "duration": 90  # minutes
        },
    },
    "Wednesday": {
        "14:00": {
            "link": "https://teams.microsoft.com/l/meetup-join/your-meeting-link-2",
            "duration": 60
        },
    },
}

def join_and_leave(link, duration):
    now = datetime.now().strftime('%H:%M')
    print(f"[{now}] Joining meeting: {link}")
    webbrowser.open(link)

    # Schedule leave after X minutes
    def leave():
        time.sleep(duration * 60)
        print(f"[{datetime.now().strftime('%H:%M')}] Leaving meeting")
        pyautogui.hotkey('command', 'w')

    threading.Thread(target=leave).start()

# === SCHEDULING ===
for day, slots in MEETINGS.items():
    for time_str, info in slots.items():
        schedule.every().day.at(time_str).do(
            lambda link=info["link"], duration=info["duration"]: join_and_leave(link, duration)
        )

# === MAIN LOOP ===
print("Teams auto-join with timed leave is running.")
while True:
    schedule.run_pending()
    time.sleep(10)