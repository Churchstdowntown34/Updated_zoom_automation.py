#!/usr/bin/env python3
"""
Zoom multi-class scheduler for macOS
- Multiple classes per weekday (Mon–Fri)
- Same Zoom link reused for the same course across days
- Optional passcodes, join offset, leave delay, breaks
- Uses pyautogui image-match optionally for Join/Leave buttons
"""

import time
import subprocess
import schedule
import logging
import psutil
import os
import sys
from datetime import datetime, timedelta
from typing import List, Dict, Any

# =========================
# ====== CONFIG HERE ======
# =========================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCREENSHOT_DIR = os.path.join(BASE_DIR, "screenshots")
JOIN_BTN = os.path.join(SCREENSHOT_DIR, "join_button.png")   # optional
LEAVE_BTN = os.path.join(SCREENSHOT_DIR, "leave_button.png") # optional

# 1) Put your real Zoom links (and passcodes if any) here once:
CLASS_LINKS: Dict[str, Dict[str, str]] = {
    # "Course Name": {"link": "https://zoom.us/j/XXXXXXXXXXX", "passcode": "optional"},
    "Fundamentals of computing logic": {"link": "https://zoom.us/j/111111111", "passcode": ""},
    "Introduction to data management": {"link": "https://zoom.us/j/222222222", "passcode": ""},
    "IT essentials":                    {"link": "https://zoom.us/j/333333333", "passcode": ""},
    "Math for computer technology":     {"link": "https://zoom.us/j/444444444", "passcode": ""},
    "Intro to web development":         {"link": "https://zoom.us/j/555555555", "passcode": ""},
    "Intro to college English":         {"link": "https://zoom.us/j/666666666", "passcode": ""},
}

# 2) Weekly schedule (24h times). No breaks by default; add as needed.
#    join_offset_min = join X minutes before start
#    leave_delay_min = leave X minutes after end
CLASSES: Dict[str, List[Dict[str, Any]]] = {
    "Monday": [
        {"name": "Fundamentals of computing logic", "start_time": "10:00", "end_time": "12:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": []},
        {"name": "Introduction to data management",  "start_time": "13:00", "end_time": "15:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": []},
        {"name": "IT essentials",                    "start_time": "16:00", "end_time": "18:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": []},
    ],
    "Tuesday": [
        {"name": "Math for computer technology",     "start_time": "11:00", "end_time": "13:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": []},
        {"name": "Intro to web development",         "start_time": "16:00", "end_time": "18:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": []},
    ],
    "Wednesday": [
        {"name": "Fundamentals of computing logic",  "start_time": "09:00", "end_time": "11:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": []},
        {"name": "Intro to college English",         "start_time": "11:00", "end_time": "14:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": []},
    ],
    "Thursday": [
        {"name": "Math for computer technology",     "start_time": "10:00", "end_time": "12:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": []},
        {"name": "Intro to web development",         "start_time": "14:00", "end_time": "16:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": []},
    ],
    "Friday": [
        {"name": "Introduction to data management",  "start_time": "12:00", "end_time": "13:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": []},
        {"name": "IT essentials",                    "start_time": "15:00", "end_time": "17:00",
         "join_offset_min": 3, "leave_delay_min": 0, "breaks": []},
    ],
}

# Optional: one-off sessions by date (YYYY-MM-DD). Leave empty or add special events.
from datetime import datetime, timedelta

ONE_OFF = [
    {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "name": "Test Join",
        "zoom_link": "https://zoom.us/j/9901419328",
        "start_time": (datetime.now() + timedelta(minutes=5)).strftime("%H:%M"),
        "end_time":   (datetime.now() + timedelta(minutes=6)).strftime("%H:%M"),
        "passcode": "MW5P5A",
        "join_offset_min": 0,
        "leave_delay_min": 0,
        "breaks": []
    }
]

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s  %(levelname)s  %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

def open_in_chrome(url: str):
    try:
        subprocess.run(["open", "-a", "Google Chrome", url], check=False)
        logging.debug("Launched Chrome with URL.")
    except Exception as e:
        logging.error(f"Failed to open Chrome: {e}")

def is_zoom_running() -> bool:
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            name = (proc.info['name'] or "").lower()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        if "zoom.us" in name or name == "zoom":
            return True
    return False

def maybe_type_passcode(passcode: str):
    if not passcode:
        return
    try:
        import pyautogui
        time.sleep(2)
        pyautogui.typewrite(passcode)
        pyautogui.press("enter")
        logging.info("Typed passcode.")
    except Exception as e:
        logging.debug(f"Skipping passcode typing: {e}")

def click_image(img_path: str, confidence: float = 0.8) -> bool:
    try:
        import pyautogui
        loc = pyautogui.locateOnScreen(img_path, confidence=confidence)
        if loc:
            pyautogui.click(loc)
            return True
    except Exception as e:
        logging.debug(f"click_image error: {e}")
    return False

def join_meeting(klass: str, zoom_link: str, passcode: str):
    logging.info(f"[JOIN] {klass} — opening Zoom.")
    for p, label in [(JOIN_BTN, "Join button image"), (LEAVE_BTN, "Leave button image")]:
        if not os.path.exists(p):
            logging.debug(f"{label} not found at {p} (image-clicking may be skipped).")

    open_in_chrome(zoom_link)
    time.sleep(15)

    if not is_zoom_running():
        logging.error("Zoom did not launch after opening the link.")
        return

    try:
        import pyautogui
        time.sleep(2)
        pyautogui.hotkey('command', 'tab')
        time.sleep(2)

        if os.path.exists(JOIN_BTN) and click_image(JOIN_BTN):
            logging.info("Clicked Join button.")
        else:
            logging.debug("Join button not found; relying on auto-join.")

        if passcode:
            maybe_type_passcode(passcode)

    except Exception as e:
        logging.error(f"GUI automation error during join: {e}")

def leave_meeting(klass: str):
    logging.info(f"[LEAVE] {klass} — attempting to leave Zoom.")
    if not is_zoom_running():
        logging.info("Zoom not running. Skipping leave.")
        return
    try:
        if os.path.exists(LEAVE_BTN) and click_image(LEAVE_BTN):
            logging.info("Clicked Leave button.")
        else:
            logging.debug("Leave button not found; you may still be connected.")
    except Exception as e:
        logging.error(f"Error leaving meeting: {e}")

def parse_hhmm(t: str) -> datetime:
    today = datetime.now()
    h, m = map(int, t.split(":"))
    return today.replace(hour=h, minute=m, second=0, microsecond=0)

def schedule_session(day_name: str, sess: Dict[str, Any]):
    name = sess["name"]
    link = CLASS_LINKS[name]["link"]
    passcode = CLASS_LINKS[name].get("passcode", "")
    start = sess["start_time"]
    end = sess["end_time"]
    join_offset = int(sess.get("join_offset_min", 0))
    leave_delay = int(sess.get("leave_delay_min", 0))
    breaks = sess.get("breaks", []) or []

    start_dt = parse_hhmm(start) - timedelta(minutes=join_offset)
    end_dt = parse_hhmm(end) + timedelta(minutes=leave_delay)
    join_at = start_dt.strftime("%H:%M")
    leave_at = end_dt.strftime("%H:%M")

    logging.debug(f"{day_name} {name}: join {join_at}, leave {leave_at}, breaks={breaks}")

    day_map = {
        "Monday": schedule.every().monday,
        "Tuesday": schedule.every().tuesday,
        "Wednesday": schedule.every().wednesday,
        "Thursday": schedule.every().thursday,
        "Friday": schedule.every().friday,
    }
    if day_name not in day_map:
        logging.warning(f"Unsupported day: {day_name}")
        return

    day_map[day_name].at(join_at).do(join_meeting, klass=name, zoom_link=link, passcode=passcode)

    for br in breaks:
        bs = br.get("start"); be = br.get("end")
        if bs and be:
            day_map[day_name].at(bs).do(leave_meeting, klass=f"{name} (break start)")
            day_map[day_name].at(be).do(join_meeting, klass=f"{name} (back from break)", zoom_link=link, passcode=passcode)

    day_map[day_name].at(leave_at).do(leave_meeting, klass=name)

def schedule_for_today():
    today_name = datetime.now().strftime("%A")
    sessions = CLASSES.get(today_name, [])
    if not sessions:
        logging.info(f"No classes scheduled for {today_name}.")
        return
    for sess in sessions:
        if sess["name"] not in CLASS_LINKS:
            logging.error(f"No Zoom link set for class: {sess['name']}. Add it in CLASS_LINKS.")
            continue
        schedule_session(today_name, sess)
    logging.info(f"Scheduled {len(sessions)} session(s) for {today_name}.")

def schedule_one_off_for_today():
    today_str = datetime.now().strftime("%Y-%m-%d")
    matched = [s for s in ONE_OFF if s.get("date") == today_str]
    for s in matched:
        name = s["name"]
        link = s["zoom_link"]
        passcode = s.get("passcode", "")
        join_offset = int(s.get("join_offset_min", 0))
        leave_delay = int(s.get("leave_delay_min", 0))
        breaks = s.get("breaks", []) or []
        start_dt = parse_hhmm(s["start_time"]) - timedelta(minutes=join_offset)
        end_dt = parse_hhmm(s["end_time"]) + timedelta(minutes=leave_delay)
        schedule.every().day.at(start_dt.strftime("%H:%M")).do(join_meeting, klass=name, zoom_link=link, passcode=passcode)
        for br in breaks:
            bs = br.get("start"); be = br.get("end")
            if bs and be:
                schedule.every().day.at(bs).do(leave_meeting, klass=f"{name} (break start)")
                schedule.every().day.at(be).do(join_meeting, klass=f"{name} (back from break)", zoom_link=link, passcode=passcode)
        schedule.every().day.at(end_dt.strftime("%H:%M")).do(leave_meeting, klass=name)
    if matched:
        logging.info(f"Scheduled {len(matched)} one-off session(s) for today.")

def main():
    logging.info("Zoom multi-class scheduler starting…")
    schedule_for_today()
    schedule_one_off_for_today()

    # Add heartbeat logging
    import datetime
    def heartbeat():
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        logging.info(f"[HEARTBEAT] Script is running… {now}")
    schedule.every(1).minutes.do(heartbeat)

    while True:
        schedule.run_pending()
        time.sleep(1)

if __name__ == "__main__":
    main()