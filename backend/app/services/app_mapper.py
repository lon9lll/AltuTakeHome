from __future__ import annotations

import re

KNOWN_BUNDLE_ID_TO_APP_NAME = {
    "com.google.ios.youtube": "YouTube",
    "com.reddit.Reddit": "Reddit",
    "com.burbn.instagram": "Instagram",
    "com.linkedin.LinkedIn": "LinkedIn",
    "com.atebits.Tweetie2": "Twitter/X",
    "net.whatsapp.WhatsApp": "WhatsApp",
    "com.apple.MobileSMS": "Messages",
    "com.zhiliaoapp.musically": "TikTok",
    "com.facebook.Facebook": "Facebook",
    "com.toyopagroup.picaboo": "Snapchat",
    "com.anthropic.claudefordesktop": "Claude",
    "com.apple.Terminal": "Terminal",
    "com.apple.dt.Xcode": "Xcode",
    "com.google.Chrome": "Google Chrome",
    "com.apple.Safari": "Safari",
    "org.mozilla.firefox": "Firefox",
    "com.microsoft.edgemac": "Microsoft Edge",
    "com.tinyspeck.chatlyio": "Slack",
    "com.notion.id": "Notion",
    "us.zoom.xos": "Zoom",
    "ph.telegra.Telegraph": "Telegram",
}

BROWSER_BUNDLE_IDS = {
    "com.google.Chrome",
    "com.apple.Safari",
    "org.mozilla.firefox",
    "com.microsoft.edgemac",
    "com.operasoftware.Opera",
    "com.brave.Browser",
}

DOMAIN_TO_APP_NAME = {
    "youtube.com": "YouTube",
    "reddit.com": "Reddit",
    "twitter.com": "Twitter/X",
    "x.com": "Twitter/X",
    "linkedin.com": "LinkedIn",
    "facebook.com": "Facebook",
    "instagram.com": "Instagram",
    "threads.net": "Threads",
    "tiktok.com": "TikTok",
    "snapchat.com": "Snapchat",
}

SOCIAL_MEDIA_APPS = {
    "Instagram",
    "TikTok",
    "Twitter/X",
    "YouTube",
    "Threads",
    "Reddit",
    "Facebook",
    "LinkedIn",
    "Snapchat",
}


def map_bundle_id_to_app_name(bundle_id: str | None) -> str | None:
    if not bundle_id:
        return None

    mapped = KNOWN_BUNDLE_ID_TO_APP_NAME.get(bundle_id)
    if mapped:
        return mapped

    return _fallback_bundle_name(bundle_id)


def map_domain_to_app_name(domain: str | None) -> str | None:
    normalized = normalize_domain(domain)
    if not normalized:
        return None

    for known_domain, app_name in DOMAIN_TO_APP_NAME.items():
        if normalized == known_domain or normalized.endswith(f".{known_domain}"):
            return app_name

    return None


def is_browser_bundle_id(bundle_id: str | None) -> bool:
    return bool(bundle_id and bundle_id in BROWSER_BUNDLE_IDS)


def is_social_media_app(app_name: str | None) -> bool:
    return bool(app_name and app_name in SOCIAL_MEDIA_APPS)


def normalize_domain(domain: str | None) -> str | None:
    if not domain:
        return None

    normalized = domain.strip().lower()
    if normalized.startswith("www."):
        normalized = normalized[4:]

    return normalized or None


def _fallback_bundle_name(bundle_id: str) -> str:
    token = bundle_id.rsplit(".", maxsplit=1)[-1]
    token = token.replace("-", " ").replace("_", " ")
    token = re.sub(r"([a-z])([A-Z])", r"\1 \2", token)
    token = re.sub(r"\s+", " ", token).strip()

    if not token:
        return bundle_id

    return token.title()
