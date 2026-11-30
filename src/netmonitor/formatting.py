"""
Streamlit-free formatting and classification helpers.

Shared by the dashboard; kept in the core package so they can be used
and tested without streamlit, pandas or numpy installed.
"""

from datetime import datetime


def format_bytes(bytes_val):
    """Convert bytes to human-readable format"""
    if bytes_val is None or bytes_val == 0:
        return "0 B"
    
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_val < 1024:
            return f"{bytes_val:.2f} {unit}"
        bytes_val /= 1024
    return f"{bytes_val:.2f} PB"


def format_timestamp(ts):
    """Convert Unix timestamp to readable format"""
    return datetime.fromtimestamp(ts).strftime('%H:%M:%S')


def categorize_unknown_app(dest_ip, dest_hostname):
    """
    Attempt to categorize Unknown apps based on destination.
    
    Args:
        dest_ip: Destination IP address
        dest_hostname: Resolved hostname
        
    Returns:
        Best guess app name or 'Unknown'
    """
    if not dest_hostname or dest_hostname == 'Local Network':
        # Check for common IP patterns
        if dest_ip.startswith('192.168.') or dest_ip.startswith('10.'):
            return 'Local Network'
        return 'Unknown'
    
    hostname_lower = dest_hostname.lower()
    
    # Common service patterns
    patterns = {
        'google': 'Google Services',
        'gstatic': 'Google Services',
        'apple': 'Apple Services',
        'icloud': 'Apple Services',
        'microsoft': 'Microsoft Services',
        'amazonaws': 'AWS Services',
        'cloudfront': 'CDN Services',
        'akamai': 'CDN Services',
        'facebook': 'Meta Services',
        'instagram': 'Meta Services',
    }
    
    for pattern, service in patterns.items():
        if pattern in hostname_lower:
            return service
    
    return 'Unknown'
