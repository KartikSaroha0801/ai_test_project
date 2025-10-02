"""
Scene Generation Module
Creates atmospheric scenes and environments using AI image/video generation
"""
import os
import requests
from typing import Dict, List, Optional, Tuple
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter
import cv2
import numpy as np
from openai import OpenAI

from core.config import config
from processors.script_parser import Scene

class SceneGenerator:
    """Generates atmospheric scenes and environments"""
    
    def __init__(self):
        self.client = OpenAI(api_key=config.openai_api_key)
        self.scene_cache = {}
        self.pans_labyrinth_style = self._get_pans_labyrinth_style()
        
    def _get_pans_labyrinth_style(self) -> str:
        """Define the visual style inspired by Pan's Labyrinth"""
        return (
            "Cinematic scene in the style of Pan's Labyrinth: "
            "dark fantasy atmosphere, gothic and mystical elements, "
            "muted color palette with deep shadows and warm amber highlights, "
            "dramatic chiaroscuro lighting, film grain texture, "
            "Guillermo del Toro's visual aesthetic, otherworldly and haunting, "
            "35mm film cinematography, practical lighting effects, "
            "rich textures and atmospheric depth"
        )
    
    def generate_scene_background(
        self, 
        scene: Scene, 
        mood: str = "mysterious",
        time_of_day: str = None
    ) -> str:
        """
        Generate atmospheric background for a scene
        Returns path to generated background image
        """
        
        time_of_day = time_of_day or scene.time
        cache_key = f"bg_{scene.location}_{time_of_day}_{mood}"
        
        if cache_key in self.scene_cache:
            return self.scene_cache[cache_key]
        
        # Build scene description
        prompt = self._build_scene_prompt(scene, mood, time_of_day)
        
        try:
            response = self.client.images.generate(
                model="dall-e-3",
                prompt=prompt,
                size="1792x1024",  # Cinematic aspect ratio
                quality="hd",
                style="vivid"
            )
            
            image_url = response.data[0].url
            image_path = self._save_and_process_scene_image(image_url, cache_key)
            
            self.scene_cache[cache_key] = image_path
            return image_path
            
        except Exception as e:
            print(f"Error generating scene background: {e}")
            return None
    
    def _build_scene_prompt(self, scene: Scene, mood: str, time_of_day: str) -> str:
        """Build detailed prompt for scene generation"""
        
        # Base scene description
        location_desc = self._enhance_location_description(scene.location)
        
        # Time and lighting
        time_desc = self._get_time_lighting_description(time_of_day)
        
        # Mood and atmosphere
        mood_desc = self._get_mood_description(mood, scene.atmosphere)
        
        # Combine all elements
        prompt = (
            f"{self.pans_labyrinth_style}. "
            f"{location_desc}. "
            f"{time_desc}. "
            f"{mood_desc}. "
            f"No people in the scene, empty environment shot, "
            f"cinematic composition, wide establishing shot, "
            f"professional film photography, highly detailed"
        )
        
        return prompt
    
    def _enhance_location_description(self, location: str) -> str:
        """Enhance basic location with atmospheric details"""
        
        location_lower = location.lower()
        
        if "clearing" in location_lower and "forest" in location_lower:
            return (
                "A moonlit forest clearing surrounded by tall ancient trees, "
                "with twisted branches creating ominous silhouettes, "
                "patches of mist rolling across the ground, "
                "dead leaves scattered on the forest floor"
            )
        elif "forest" in location_lower:
            return (
                "Dense mysterious forest with towering trees, "
                "thick canopy filtering light, twisted roots, "
                "undergrowth and fallen logs, atmospheric fog"
            )
        elif "clearing" in location_lower:
            return (
                "Open forest clearing with bare earth, "
                "surrounded by dark tree line, "
                "scattered stones and wild grass"
            )
        else:
            return f"Atmospheric {location} environment"
    
    def _get_time_lighting_description(self, time_of_day: str) -> str:
        """Get lighting description based on time"""
        
        time_lower = time_of_day.lower()
        
        if "night" in time_lower:
            return (
                "Night scene with pale moonlight casting long shadows, "
                "silver illumination creating dramatic contrasts, "
                "deep blue and black color tones"
            )
        elif "moonlit" in time_lower:
            return (
                "Bathed in ethereal moonlight, silver-blue illumination, "
                "soft shadows and mystical atmosphere, "
                "cool color temperature with warm highlights"
            )
        elif "dawn" in time_lower or "dusk" in time_lower:
            return (
                "Golden hour lighting with warm amber glow, "
                "long dramatic shadows, atmospheric haze"
            )
        else:
            return "Dramatic cinematic lighting"
    
    def _get_mood_description(self, mood: str, atmosphere: str) -> str:
        """Get mood and atmosphere description"""
        
        mood_descriptions = {
            "mysterious": "enigmatic and foreboding atmosphere, sense of hidden secrets",
            "ominous": "threatening and dark mood, impending danger",
            "eerie": "unsettling and supernatural feeling, ghostly presence",
            "tense": "charged atmosphere, anticipation and suspense",
            "melancholy": "sorrowful and contemplative mood, emotional weight",
            "magical": "mystical and enchanted atmosphere, otherworldly beauty"
        }
        
        base_mood = mood_descriptions.get(mood, "atmospheric and cinematic")
        
        if atmosphere:
            return f"{base_mood}, {atmosphere}"
        
        return base_mood
    
    def _save_and_process_scene_image(self, image_url: str, filename: str) -> str:
        """Download, save and apply Pan's Labyrinth style processing"""
        
        # Download image
        response = requests.get(image_url)
        
        # Create output directory
        output_dir = config.temp_dir / "scenes"
        output_dir.mkdir(exist_ok=True)
        
        # Save original
        original_path = output_dir / f"{filename}_original.png"
        with open(original_path, 'wb') as f:
            f.write(response.content)
        
        # Apply style processing
        processed_path = output_dir / f"{filename}.png"
        self._apply_pans_labyrinth_processing(original_path, processed_path)
        
        return str(processed_path)
    
    def _apply_pans_labyrinth_processing(self, input_path: str, output_path: str):
        """Apply Pan's Labyrinth visual style processing to image"""
        
        # Load image
        image = Image.open(input_path)
        
        # Convert to numpy array for OpenCV processing
        cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        
        # Apply film grain
        cv_image = self._add_film_grain(cv_image)
        
        # Adjust color grading for Pan's Labyrinth look
        cv_image = self._apply_color_grading(cv_image)
        
        # Enhance contrast and shadows
        cv_image = self._enhance_contrast_shadows(cv_image)
        
        # Convert back to PIL and save
        processed_image = Image.fromarray(cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB))
        processed_image.save(output_path, quality=95)
    
    def _add_film_grain(self, image: np.ndarray) -> np.ndarray:
        """Add subtle film grain texture"""
        
        # Generate noise
        noise = np.random.normal(0, 8, image.shape).astype(np.uint8)
        
        # Blend with original image
        grain_image = cv2.addWeighted(image, 0.95, noise, 0.05, 0)
        
        return grain_image
    
    def _apply_color_grading(self, image: np.ndarray) -> np.ndarray:
        """Apply Pan's Labyrinth color grading"""
        
        # Convert to float for processing
        img_float = image.astype(np.float32) / 255.0
        
        # Reduce saturation slightly
        hsv = cv2.cvtColor(img_float, cv2.COLOR_BGR2HSV)
        hsv[:,:,1] = hsv[:,:,1] * 0.8  # Reduce saturation
        img_float = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
        
        # Apply color matrix for warm/cool tones
        # Emphasize amber/gold in highlights, blue in shadows
        color_matrix = np.array([
            [0.9, 0.1, 0.0],   # Red channel
            [0.1, 0.9, 0.1],   # Green channel  
            [0.0, 0.0, 1.1]    # Blue channel (slightly enhanced)
        ])
        
        # Apply color transformation
        img_flat = img_float.reshape(-1, 3)
        img_transformed = np.dot(img_flat, color_matrix.T)
        img_transformed = np.clip(img_transformed, 0, 1)
        img_float = img_transformed.reshape(img_float.shape)
        
        # Convert back to uint8
        return (img_float * 255).astype(np.uint8)
    
    def _enhance_contrast_shadows(self, image: np.ndarray) -> np.ndarray:
        """Enhance contrast and deepen shadows"""
        
        # Convert to LAB color space for better luminance control
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l_channel = lab[:,:,0]
        
        # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization) to L channel
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        l_channel = clahe.apply(l_channel)
        
        # Deepen shadows by applying curve
        # Create a curve that darkens lower values more aggressively
        curve = np.array([self._shadow_curve(i) for i in range(256)], dtype=np.uint8)
        l_channel = cv2.LUT(l_channel, curve)
        
        # Reconstruct image
        lab[:,:,0] = l_channel
        enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        
        return enhanced
    
    def _shadow_curve(self, x: int) -> int:
        """Define shadow enhancement curve"""
        # Normalize to 0-1
        normalized = x / 255.0
        
        # Apply power curve to darken shadows while preserving highlights
        if normalized < 0.5:
            # Darken shadows more aggressively
            result = normalized ** 1.3
        else:
            # Preserve or slightly enhance highlights
            result = normalized ** 0.9
        
        return int(result * 255)
    
    def generate_scene_sequence(
        self, 
        scene: Scene, 
        key_moments: List[str],
        transition_type: str = "fade"
    ) -> List[str]:
        """
        Generate a sequence of images for different moments in the scene
        Returns list of image paths
        """
        
        sequence_images = []
        
        for i, moment in enumerate(key_moments):
            mood = self._determine_mood_from_moment(moment)
            
            # Generate variation of the scene for this moment
            cache_key = f"seq_{scene.location}_{scene.time}_{mood}_{i}"
            
            if cache_key not in self.scene_cache:
                # Modify the scene prompt for this specific moment
                modified_scene = Scene(
                    heading=scene.heading,
                    location=scene.location,
                    time=scene.time,
                    atmosphere=f"{scene.atmosphere}, {moment}",
                    elements=scene.elements
                )
                
                image_path = self.generate_scene_background(modified_scene, mood)
                self.scene_cache[cache_key] = image_path
            
            sequence_images.append(self.scene_cache[cache_key])
        
        return sequence_images
    
    def _determine_mood_from_moment(self, moment_description: str) -> str:
        """Determine mood from moment description"""
        
        moment_lower = moment_description.lower()
        
        if any(word in moment_lower for word in ["transformation", "change", "growl"]):
            return "ominous"
        elif any(word in moment_lower for word in ["scared", "terrified", "fear"]):
            return "eerie"
        elif any(word in moment_lower for word in ["calm", "peaceful", "still"]):
            return "mysterious"
        elif any(word in moment_lower for word in ["chase", "run", "escape"]):
            return "tense"
        else:
            return "mysterious"