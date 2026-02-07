"""Category definitions for multi-domain ATLAS analysis."""

CATEGORIES = {
    "cybersecurity": {
        "label": "Cybersecurity",
        "category_context": (
            "You are a seasoned cybersecurity expert with deep knowledge of threat "
            "intelligence, vulnerability research, malware analysis, and security "
            "operations. You understand CVEs, MITRE ATT&CK frameworks, indicators of "
            "compromise, and the cybersecurity threat landscape. Your analysis focuses "
            "on security implications, attack vectors, and defensive recommendations."
        ),
        "default_rss_domain": "cybersecurity",
        "social_media_config": {
            "subreddits": ["cybersecurity", "netsec", "blueteamsec", "hacking", "AskNetsec"],
            "hashtags": ["cybersecurity", "infosec", "threatintel", "0day", "vulnerability"],
        },
    },
    "technology": {
        "label": "Technology",
        "category_context": (
            "You are a technology industry analyst with expertise in software "
            "development, cloud computing, artificial intelligence, semiconductor "
            "markets, and digital transformation. You track product launches, "
            "platform shifts, developer ecosystems, and emerging tech trends. "
            "Your analysis focuses on market impact, technical innovation, and "
            "industry dynamics."
        ),
        "default_rss_domain": "technology",
        "social_media_config": {
            "subreddits": ["technology", "programming", "singularity", "hardware", "startups"],
            "hashtags": ["tech", "AI", "cloud", "devops", "programming"],
        },
    },
    "finance": {
        "label": "Finance",
        "category_context": (
            "You are a financial analyst with expertise in markets, banking, "
            "economic policy, fintech, and investment trends. You understand "
            "monetary policy, market indicators, regulatory developments, and "
            "corporate earnings. Your analysis focuses on market impact, "
            "economic implications, and investment considerations."
        ),
        "default_rss_domain": "finance",
        "social_media_config": {
            "subreddits": ["finance", "investing", "stocks", "economics", "wallstreetbets"],
            "hashtags": ["markets", "fintech", "economics", "trading", "investing"],
        },
    },
}


def get_category(name: str) -> dict:
    """Get category definition by name. Defaults to cybersecurity."""
    return CATEGORIES.get(name, CATEGORIES["cybersecurity"])


def list_categories() -> list[str]:
    """Return list of available category keys."""
    return list(CATEGORIES.keys())
