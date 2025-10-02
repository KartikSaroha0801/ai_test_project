"""
Video Processing Settings
Optimized settings for faster processing
"""

# Fast processing preset (for development/testing)
FAST_PRESET = {
    "resolution": "720x480",  # Lower resolution for faster processing
    "frame_rate": 24,  # Standard cinematic frame rate
    "quality": "standard",  # Reduced quality for speed
    "codec": "libx264",
    "preset": "ultrafast",  # Fastest encoding
    "audio_codec": "aac",
    "audio_bitrate": "128k"  # Lower audio bitrate
}

# Production preset (for final output)
PRODUCTION_PRESET = {
    "resolution": "1920x1080", # Full HD
    "frame_rate": 30,
    "quality": "hd",
    "codec": "libx264", 
    "preset": "medium",  # Balanced quality/speed
    "audio_codec": "aac",
    "audio_bitrate": "192k"
}

# Quick preview preset (for rapid iteration)
PREVIEW_PRESET = {
    "resolution": "480x320",  # Very low resolution
    "frame_rate": 15,  # Low frame rate
    "quality": "draft", 
    "codec": "libx264",
    "preset": "ultrafast",
    "audio_codec": "aac", 
    "audio_bitrate": "96k"
}

def get_preset(preset_name: str = "fast") -> dict:
    """Get video settings preset by name"""
    
    presets = {
        "fast": FAST_PRESET,
        "production": PRODUCTION_PRESET, 
        "preview": PREVIEW_PRESET
    }
    
    return presets.get(preset_name, FAST_PRESET)