"""
AI Video Generator - Configuration Management
Handles environment variables and application settings
"""
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings

# Load environment variables
load_dotenv()

class Config(BaseSettings):
    """Application configuration class"""
    
    # API Keys
    openai_api_key: str = Field(..., env="OPENAI_API_KEY")
    elevenlabs_api_key: str = Field(..., env="ELEVENLABS_API_KEY")
    anthropic_api_key: Optional[str] = Field(None, env="ANTHROPIC_API_KEY")
    
    # Video Settings
    output_resolution: str = Field("1920x1080", env="OUTPUT_RESOLUTION")
    frame_rate: int = Field(24, env="FRAME_RATE")
    video_quality: str = Field("high", env="VIDEO_QUALITY")
    
    # Character Settings
    character_style: str = Field("photorealistic", env="CHARACTER_STYLE")
    consistency_seed: int = Field(42, env="CONSISTENCY_SEED")
    
    # Style Settings
    color_palette: str = Field("dark_fantasy", env="COLOR_PALETTE")
    lighting_style: str = Field("cinematic_shadows", env="LIGHTING_STYLE")
    atmosphere: str = Field("mystical_dark", env="ATMOSPHERE")
    
    # Paths
    output_dir: Path = Path("output")
    temp_dir: Path = Path("temp")
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# Global configuration instance
config = Config()

# Ensure directories exist
config.output_dir.mkdir(exist_ok=True)
config.temp_dir.mkdir(exist_ok=True)