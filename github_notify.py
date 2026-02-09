#!/usr/bin/env python3
"""
GitHub Notification Bot - GitHub 通知监控
支持：PR、Issue、Review、Star、Fork 监控、飞书发送
"""

import os
import json
import requests
from datetime import datetime
from pathlib import Path
from typing import Dict, List

# 配置
CONFIG_PATH = Path.home() / ".openclaw" / "openclaw.json"
SECRET_PATH = Path.home() / ".openclaw" / "secrets" / "feishu_app_secret"
RECEIVER_ID = "ou_a44cdd1c2064d3c9c22242b61ff8b926"


def load_config():
    default = {
        "username": "gallifreyCar",
        "watch_repos": ["everything-for-ai/everything-for-ai"],
        "keywords": ["PR", "Issue", "review", "approved", "merged"]
    }
    if Path("config.json").exists():
        with open("config.json") as f:
            default.update(json.load(f))
    return default


def load_openclaw_config():
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH) as f:
            return json.load(f)
    return {}


def load_secret():
    if SECRET_PATH.exists():
        with open(SECRET_PATH) as f:
            return f.read().strip()
    return None


def get_github_token():
    """获取 GitHub Token"""
    config = load_openclaw_config()
    token = config.get("models", {}).get("providers", {}).get("minimax", {}).get("apiKey", "")
    if not token:
        token = os.environ.get("GITHUB_TOKEN", "")
    return token


def get_headers():
    token = get_github_token()
    return {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }


def get_notifications(participating: bool = True) -> List[Dict]:
    """获取通知"""
    try:
        url = "https://api.github.com/notifications"
        params = {"participating": str(participating).lower(), "per_page": 20}
        resp = requests.get(url, headers=get_headers(), params=params, timeout=10)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return []


def get_repo_events(repo: str, limit: int = 10) -> List[Dict]:
    """获取仓库事件"""
    try:
        url = f"https://api.github.com/repos/{repo}/events"
        resp = requests.get(url, headers=get_headers(), params={"per_page": limit}, timeout=10)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return []


def get_prs(repo: str, state: str = "open", limit: int = 5) -> List[Dict]:
    """获取 PR 列表"""
    try:
        url = f"https://api.github.com/repos/{repo}/pulls"
        resp = requests.get(url, headers=get_headers(), params={"state": state, "per_page": limit}, timeout=10)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return []


def format_notification(notification: Dict) -> str:
    """格式化单条通知"""
    repo = notification.get("repository", {}).get("full_name", "")
    subject = notification.get("subject", {})
    ntype = subject.get("type", "")
    title = subject.get("title", "")
    url = subject.get("url", "")
    updated = notification.get("updated_at", "")[:16].replace("T", " ")
    
    emoji_map = {
        "PullRequest": "🔀 PR",
        "Issue": "🐛 Issue",
        "Commit": "📝 Commit",
        "Release": "🚀 Release",
        "RepositoryInvitation": "👋 邀请"
    }
    
    emoji = emoji_map.get(ntype, "📌")
    
    message = f"{emoji} **{repo}**"
    message += f"\n   📝 {title}"
    message += f"\n   🕐 {updated}"
    
    if url:
        message += f"\n   🔗 {url[:80]}..."
    
    return message


def format_notifications_summary(notifications: List[Dict]) -> str:
    """格式化通知汇总"""
    if not notifications:
        return ""
    
    message = [f"🔔 **GitHub 通知** - {datetime.now().strftime('%m/%d %H:%M')}\n"]
    message.append(f"📊 共 {len(notifications)} 条通知\n")
    
    # 按仓库分组
    by_repo = {}
    for n in notifications:
        repo = n.get("repository", {}).get("full_name", "Unknown")
        if repo not in by_repo:
            by_repo[repo] = []
        by_repo[repo].append(n)
    
    # 显示前 5 个仓库
    for i, (repo, notifs) in enumerate(list(by_repo.items())[:5], 1):
        message.append(f"**{i}. {repo}** ({len(notifs)} 条)")
        for n in notifs[:3]:
            subject = n.get("subject", {})
            ntype = subject.get("type", "📌")
            title = subject.get("title", "")[:50]
            message.append(f"   {ntype} {title}")
        message.append("")
    
    return "\n".join(message)


def format_pr_summary(repo: str, prs: List[Dict]) -> str:
    """格式化 PR 汇总"""
    if not prs:
        return ""
    
    message = [f"\n🔀 **{repo}** PR 动态:\n"]
    
    emoji_map = {"open": "🆕", "closed": "✅", "merged": "🔀"}
    
    for pr in prs[:5]:
        state = pr.get("state", "open")
        emoji = emoji_map.get(state, "📌")
        title = pr.get("title", "")[:45]
        user = pr.get("user", {}).get("login", "Unknown")
        created = pr.get("created_at", "")[:10]
        
        message.append(f"{emoji} {title}")
        message.append(f"   👤 {user} | 📅 {created} | 💬 {pr.get('comments', 0)}")
    
    return "\n".join(message)


def format_events_summary(repo: str, events: List[Dict]) -> str:
    """格式化事件汇总"""
    if not events:
        return ""
    
    message = [f"\n📢 **{repo}** 近期事件:\n"]
    
    event_emojis = {
        "PushEvent": "📤",
        "PullRequestEvent": "🔀",
        "IssuesEvent": "🐛",
        "ForkEvent": "🍴",
        "WatchEvent": "⭐",
        "CreateEvent": "🆕",
        "DeleteEvent": "🗑️",
        "ReleaseEvent": "🚀",
        "PullRequestReviewEvent": "👀",
        "MemberEvent": "👥"
    }
    
    for event in events[:5]:
        etype = event.get("type", "")
        emoji = event_emojis.get(etype, "📌")
        actor = event.get("actor", {}).get("login", "Unknown")
        repo_name = event.get("repo", {}).get("name", "")[:40]
        created = event.get("created_at", "")[:16].replace("T", " ")
        
        message.append(f"{emoji} {actor} → {repo_name}")
        message.append(f"   🕐 {created}")
    
    return "\n".join(message)


def get_tenant_access_token(app_id, app_secret):
    url = "https://open.larksuite.com/open-apis/auth/v3/tenant_access_token/internal"
    resp = requests.post(url, json={"app_id": app_id, "app_secret": app_secret})
    result = resp.json()
    return result.get("tenant_access_token") if result.get("code") == 0 else None


def send_to_feishu(token, receiver_id, content):
    url = "https://open.larksuite.com/open-apis/im/v1/messages"
    params = {"receive_id_type": "open_id"}
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    data = {
        "receive_id": receiver_id,
        "msg_type": "text",
        "content": json.dumps({"text": content})
    }
    resp = requests.post(url, params=params, headers=headers, json=data)
    return resp.json().get("code") == 0


def main():
    print(f"\n{'='*50}")
    print(f"🔔 GitHub 通知监控 - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*50}\n")
    
    config = load_config()
    username = config.get("username", "")
    watch_repos = config.get("watch_repos", [])
    
    # 获取通知
    print("📥 获取通知...")
    notifications = get_notifications()
    
    # 构建消息
    all_message = format_notifications_summary(notifications)
    print(all_message)
    
    # 获取关注仓库的 PR 和事件
    for repo in watch_repos[:3]:
        print(f"\n📊 检查 {repo}...")
        prs = get_prs(repo)
        events = get_repo_events(repo)
        
        if prs:
            print(format_pr_summary(repo, prs))
        
        if events:
            print(format_events_summary(repo, events))
    
    # 发送到飞书
    app_config = load_openclaw_config()
    app_id = app_config.get("channels", {}).get("feishu", {}).get("appId")
    app_secret = load_secret()
    
    if app_id and app_secret:
        token = get_tenant_access_token(app_id, app_secret)
        if token:
            full_message = f"🔔 **GitHub 监控报告** - {datetime.now().strftime('%m/%d')}\n\n" + all_message
            
            if send_to_feishu(token, RECEIVER_ID, full_message):
                print("\n✅ 已发送至飞书！")
            else:
                print("\n⚠️ 飞书发送失败")
    else:
        print("\n💡 未配置飞书")


if __name__ == "__main__":
    main()
