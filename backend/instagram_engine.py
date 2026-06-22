from instagrapi import Client
from instagrapi.exceptions import LoginRequired
import time
import random
import os
import asyncio
from typing import Callable, Optional

from .database import is_messaged, record_message

# We store session cookies to avoid repeated logins
SESSION_FILE = "session.json"

class InstagramEngine:
    def __init__(self):
        self.client = Client()
        self.delay_range = (5, 10) # Seconds between actions to prevent bans
        
        # Enable proxy if configured via environment variable
        proxy_url = os.getenv("PROXY_URL")
        if proxy_url:
            self.client.set_proxy(proxy_url)
    
    def _delay(self):
        """Sleep a random amount of time to simulate human behavior."""
        time.sleep(random.uniform(self.delay_range[0], self.delay_range[1]))
        
    def login(self, username, password, log_callback: Callable):
        log_callback(f"Attempting to login as {username}...")
        
        # Try loading session
        if os.path.exists(SESSION_FILE):
            self.client.load_settings(SESSION_FILE)
            try:
                self.client.login(username, password)
                self.client.get_timeline_feed() # verify session
                log_callback(f"Logged in successfully using cached session.")
                return True
            except LoginRequired:
                log_callback("Session expired. Logging in fresh...")
                
        # Fresh login
        try:
            self.client.login(username, password)
            self.client.dump_settings(SESSION_FILE)
            log_callback("Login successful. Session saved.")
            return True
        except Exception as e:
            log_callback(f"Login failed: {e}")
            return False

    async def run_campaign(self, campaign_id: int, username: str, password: str, keyword: str, message_template: str, log_callback: Callable):
        try:
            # Login
            success = self.login(username, password, log_callback)
            if not success:
                return

            log_callback(f"Searching for users matching keyword: '{keyword}'...")
            
            # Using instagrapi search
            users = self.client.search_users(keyword)
            log_callback(f"Found {len(users)} potential profiles.")
            
            messaged_count = 0
            for user in users:
                if messaged_count >= 5: # Small limit for testing
                    log_callback("Reached max limit for this run. Stopping campaign.")
                    break
                    
                target_username = user.username
                full_name = user.full_name or target_username
                nickname = full_name.split()[0]
                
                # Check database
                if is_messaged(target_username):
                    log_callback(f"Skipping @{target_username} (already messaged).")
                    continue
                    
                # Skip private accounts
                user_info = self.client.user_info(user.pk)
                if user_info.is_private:
                    log_callback(f"Skipping @{target_username} (Account is private).")
                    continue
                    
                log_callback(f"Preparing to message @{target_username} ({full_name})...")
                self._delay()
                
                # Format message
                final_msg = message_template.replace("{name}", nickname)
                
                try:
                    # Send DM
                    self.client.direct_send(final_msg, user_ids=[user.pk])
                    log_callback(f"Successfully sent DM to @{target_username}!")
                    record_message(campaign_id, target_username, full_name)
                    messaged_count += 1
                    
                    self._delay() # Delay after messaging
                except Exception as e:
                    log_callback(f"Failed to send DM to @{target_username}: {e}")
                    
            log_callback("Campaign finished successfully.")
            
        except Exception as e:
            log_callback(f"Campaign error: {e}")
