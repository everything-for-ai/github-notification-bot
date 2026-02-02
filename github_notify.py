#!/usr/bin/env python3
"""
GitHub Notification Bot - Track PRs, issues, and mentions
"""

import os
import json
import requests
from datetime import datetime


class GitHubNotificationBot:
    def __init__(self, config_file: str = "config.json"):
        self.config = self.load_config(config_file)
        self.headers = {
            "Authorization": f"token {self.config.get('github_token', os.environ.get('GITHUB_TOKEN', ''))}",
            "Accept": "application/vnd.github.v3+json"
        }
    
    def load_config(self, config_file: str) -> Dict:
        default_config = {
            "schedule": "09:00",
            "platforms": ["feishu"],
            "watch_repos": [],
            "username": ""
        }
        
        if os.path.exists(config_file):
            with open(config_file, 'r') as f:
                default_config.update(json.load(f))
        
        return default_config
    
    def get_notifications(self) -> List[Dict]:
        """Get GitHub notifications"""
        url = "https://api.github.com/notifications"
        params = {"participating": "true", "per_page": 10}
        
        response = requests.get(url, headers=self.headers, params=params)
        
        if response.status_code == 200:
            return response.json()
        return []
    
    def format_notifications(self, notifications: List[Dict]) -> str:
        if not notifications:
            return "✅ 没有新的 GitHub 通知"
        
        lines = ["🔔 GitHub 通知 - " + datetime.now().strftime('%H:%M')]
        
        for n in notifications[:10]:
            repo = n["repository"]["full_name"]
            reason = n["reason"]
            title = n.get("subject", {}).get("title", "无标题")
            url = n["subject"]["url"]
            lines.append(f"\n📌 {repo}")
            lines.append(f"   {reason}: {title}")
        
        return "\n".join(lines)
    
    def run(self):
        notifications = self.get_notifications()
        message = self.format_notifications(notifications)
        print(message)
        return message


if __name__ == "__main__":
    bot = GitHubNotificationBot()
    bot.run()
