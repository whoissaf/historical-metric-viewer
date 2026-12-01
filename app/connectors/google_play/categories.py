APP_CATEGORIES = {
    "com.spotify.music": {
        "segment": "bottom",
        "domain": "technology",
        "subdomain": "music_streaming",
        "app_name": "Spotify"
    },
    "com.whatsapp": {
        "segment": "bottom",
        "domain": "technology",
        "subdomain": "messaging",
        "app_name": "WhatsApp"
    },
    "com.instagram.android": {
        "segment": "bottom",
        "domain": "technology",
        "subdomain": "social_media",
        "app_name": "Instagram"
    },
    "com.google.android.gm": {
        "segment": "middle",
        "domain": "technology",
        "subdomain": "email",
        "app_name": "Gmail"
    },
    "com.uber": {
        "segment": "bottom",
        "domain": "labor",
        "subdomain": "ride_sharing",
        "app_name": "Uber"
    },
}

DEFAULT_CATEGORY = {
    "segment": "bottom",
    "domain": "other",
    "subdomain": "unknown",
    "app_name": "Unknown App"
}

def get_app_category(app_id: str) -> dict:
    return APP_CATEGORIES.get(app_id, DEFAULT_CATEGORY)