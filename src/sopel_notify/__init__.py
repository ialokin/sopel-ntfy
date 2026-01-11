# sopel-ntfy v0.1.0 - github.com/ialokin/sopel-ntfy
# Copyright 2026 Nikolai Stensen < oss@ialokin.no >
# Licensed under the MIT License (see LICENSE)
###

#[ntfy]
#url = https://ntfy.sh
#topics = network, alerts, security
#token = your_access_token_here
#channels = #yourchannel

import requests
import json
import threading
import time
import logging
from sopel import plugin

# Initialize the standard Sopel logger
LOGGER = logging.getLogger(__name__)

# --- Configuration ---
NTFY_TOPIC = "network"
NTFY_URL = f"https://ntfy.nshome.it/{NTFY_TOPIC}/json"
NTFY_TOKEN = "tk_n3dugnli5jaiumiazmyns4zs7vz70"  # Leave as None or "" if not using a token
TARGET_CHANNELS = ["#nshome"]

def ntfy_listener(bot):
    headers = {
        "User-Agent": "SopelIRC_ntfy_Plugin/1.1",
    }
    if NTFY_TOKEN and NTFY_TOKEN != "your_token_here":
        headers["Authorization"] = f"Bearer {NTFY_TOKEN}"

    while True:
        try:
            bot.memory['ntfy_status'] = "Connecting..."
            
            # timeout=(connect_timeout, read_timeout)
            # We use None for read_timeout because SSE is a permanent stream
            with requests.get(NTFY_URL, headers=headers, stream=True, timeout=(10, None)) as r:
                if r.status_code == 200:
                    bot.memory['ntfy_status'] = "Connected"
                    LOGGER.info("ntfy successfully connected to %s", NTFY_TOPIC)
                    
                    for line in r.iter_lines():
                        if line:
                            data = json.loads(line)
                            if data.get("event") == "message":
                                msg = data.get("message", "")
                                title = data.get("title", "")
                                prefix = f"[\x0307ntfy\x0f] \x02{title}\x02: " if title else "[\x0307ntfy\x0f] "
                                for channel in TARGET_CHANNELS:
                                    bot.say(f"{prefix}{msg}", channel)
                else:
                    bot.memory['ntfy_status'] = f"HTTP {r.status_code}"
                    LOGGER.error("ntfy error: HTTP %s", r.status_code)
                    
        except requests.exceptions.ConnectionError:
            bot.memory['ntfy_status'] = "Connection Refused"
        except requests.exceptions.Timeout:
            bot.memory['ntfy_status'] = "Connect Timeout"
        except Exception as e:
            # This captures the error properly now without crashing
            error_msg = str(e)
            bot.memory['ntfy_status'] = f"Err: {error_msg[:15]}"
            LOGGER.exception("ntfy general error") # This logs the full traceback to your bot logs
        
        time.sleep(15)

def setup(bot):
    bot.memory['ntfy_status'] = "Starting..."
    t = threading.Thread(target=ntfy_listener, args=(bot,), daemon=True)
    t.start()

@plugin.command("ntfy")
def ntfy_status_cmd(bot, trigger):
    status = bot.memory.get('ntfy_status', 'Unknown')
    color = "\x0303" if status == "Connected" else "\x0304"
    bot.reply(f"ntfy status: {color}{status}\x0f (Topic: {NTFY_TOPIC})")