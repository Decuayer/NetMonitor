"""
Configuration settings for Network Monitor
Works on macOS and Linux
"""

# Network Interface Settings
# None = auto-detect the interface carrying the default route.
# Override with the NETMONITOR_INTERFACE environment variable or --interface.
#   macOS: en0 (WiFi/Ethernet), en1, lo0, awdl0 ...  (list: ifconfig)
#   Linux: eth0, enp3s0, wlp2s0, lo ...              (list: ip -br link)
NETWORK_INTERFACE = None

# Database Settings
# The database location is resolved at runtime by netmonitor.paths:
#   $NETMONITOR_DB, else /var/lib/netmonitor/ (root),
#   else $XDG_DATA_HOME/netmonitor/ (~/.local/share/netmonitor/).

# Packet Capture Settings
# BPF (Berkeley Packet Filter) for efficient packet filtering
# Filter for TCP and UDP only (most common protocols)
PACKET_FILTER = "tcp or udp"

# Maximum number of packets to capture (0 = unlimited)
MAX_PACKETS = 0

# Packet capture timeout (seconds)
CAPTURE_TIMEOUT = 1

# Dashboard Settings
DASHBOARD_PORT = 8501
DASHBOARD_REFRESH_RATE = 2  # seconds

# Data Aggregation Settings
MAX_RECENT_PACKETS = 100  # Number of recent packets to keep in memory
MAX_CACHED_DNS = 1000  # Maximum DNS cache entries
PROCESS_CACHE_SIZE = 500  # Maximum process mapping cache entries

# Bandwidth Calculation
BANDWIDTH_WINDOW = 5  # seconds - rolling window for rate calculation

# Thread Settings
SNIFFER_QUEUE_SIZE = 1000  # Maximum queue size for packet processing
BATCH_INSERT_SIZE = 10  # Number of records to batch before database insert

# Packet capture requires root on both macOS (BPF) and Linux (raw sockets)
REQUIRES_SUDO = True

# DNS Resolution
DNS_TIMEOUT = 2  # seconds - timeout for reverse DNS lookup

# Category Keywords for Traffic Classification
CATEGORY_KEYWORDS = {
    "Streaming": [
        "youtube", "youtu.be", "netflix", "hulu", "spotify", "twitch",
        "vimeo", "dailymotion", "soundcloud", "tidal", "pandora",
        "disneyplus", "hbomax", "primevideo", "appletv"
    ],
    "Social Media": [
        "facebook", "fb.com", "instagram", "twitter", "tiktok",
        "linkedin", "reddit", "snapchat", "pinterest", "whatsapp",
        "telegram", "discord", "slack"
    ],
    "Development": [
        "github", "gitlab", "bitbucket", "stackoverflow", "stackexchange",
        "npmjs", "pypi", "docker", "kubernetes", "jenkins"
    ],
    "Cloud Services": [
        "amazonaws", "aws", "azure", "googlecloud", "gcp",
        "cloudflare", "digitalocean", "heroku", "vercel"
    ],
    "Shopping": [
        "amazon", "ebay", "shopify", "etsy", "walmart",
        "alibaba", "aliexpress", "target"
    ],
    "Communication": [
        "zoom", "teams", "meet.google", "webex", "skype",
        "gotomeeting", "bluejeans"
    ],
    "Gaming": [
        "steam", "epicgames", "origin", "battle.net", "playstation",
        "xbox", "nintendo", "twitch"
    ],
    "News": [
        "nytimes", "cnn", "bbc", "reuters", "bloomberg",
        "theguardian", "wsj", "washingtonpost"
    ],
    "Apple Services": [
        "apple.com", "icloud", "itunes", "appstore", "apple-dns"
    ]
}

# Logging
ENABLE_LOGGING = True
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
