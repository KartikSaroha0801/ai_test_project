"""
Character Image Generator
Uses OpenAI DALL-E 3 to generate consistent, realistic character images
"""
import os
import base64
import requests
from typing import Dict, List, Optional, Tuple
from pathlib import Path
from PIL import Image
import io
import hashlib
from openai import OpenAI

from core.config import config
from processors.script_parser import Character

class CharacterImageGenerator:
    """Generates consistent character images using DALL-E 3"""
    
    def __init__(self):
        self.client = OpenAI(api_key=config.openai_api_key)
        self.character_cache = {}
        self.pans_labyrinth_style = self._get_pans_labyrinth_style_prompt()
    
    def _get_pans_labyrinth_style_prompt(self) -> str:
        """Get the Pan's Labyrinth visual style description"""
        return (
            "In the cinematic style of Pan's Labyrinth: "
            "dark fantasy atmosphere, muted desaturated colors with hints of gold and amber, "
            "dramatic chiaroscuro lighting, gothic and mystical elements, "
            "film grain texture, 35mm cinematography look, "
            "Guillermo del Toro's visual aesthetic, "
            "realistic yet slightly otherworldly, "
            "deep shadows with warm practical lighting"
        )
    
    def generate_character_image(
        self, 
        character: Character, 
        emotion: str = "neutral",
        scene_context: str = "",
        image_type: str = "portrait"
    ) -> str:
        """
        Generate a character image with specific emotion and context
        Returns the file path of the generated image
        """
        
        # Create cache key
        cache_key = f"{character.name}_{emotion}_{image_type}_{hashlib.md5(scene_context.encode()).hexdigest()[:8]}"
        
        if cache_key in self.character_cache:
            return self.character_cache[cache_key]
        
        # Build the prompt
        prompt = self._build_character_prompt(character, emotion, scene_context, image_type)
        
        try:
            # Generate image using DALL-E 3
            response = self.client.images.generate(
                model="dall-e-3",
                prompt=prompt,
                size="1024x1024",
                quality="hd",
                style="vivid"
            )
            
            # Download and save the image
            image_url = response.data[0].url
            image_path = self._save_image_from_url(image_url, cache_key)
            
            # Cache the result
            self.character_cache[cache_key] = image_path
            
            return image_path
            
        except Exception as e:
            print(f"Error generating character image: {e}")
            return None
    
    def generate_character_state_image(
        self, 
        character: Character, 
        character_state: str,
        visual_description: str,
        scene_context: str = ""
    ) -> str:
        """
        Generate character image for specific story state/moment
        Returns the file path of the generated image
        """
        
        # Create cache key for this specific state
        cache_key = f"{character.name}_{character_state}_{hashlib.md5(visual_description.encode()).hexdigest()[:8]}"
        
        if cache_key in self.character_cache:
            return self.character_cache[cache_key]
        
        # Build state-specific prompt
        prompt = self._build_state_specific_prompt(character, character_state, visual_description, scene_context)
        
        try:
            # Generate image using DALL-E 3
            response = self.client.images.generate(
                model="dall-e-3",
                prompt=prompt,
                size="1024x1024",
                quality="hd",
                style="vivid"
            )
            
            # Download and save the image
            image_url = response.data[0].url
            image_path = self._save_image_from_url(image_url, cache_key)
            
            # Cache the result
            self.character_cache[cache_key] = image_path
            
            return image_path
            
        except Exception as e:
            print(f"Error generating character state image: {e}")
            return None
    
    def _build_character_prompt(
        self, 
        character: Character, 
        emotion: str, 
        scene_context: str, 
        image_type: str
    ) -> str:
        """Build the detailed prompt for character generation"""
        
        # Base character description
        char_desc = f"A {character.age if character.age else '20-something'} year old person named {character.name}"
        
        # Add physical description if available
        if character.physical_description:
            char_desc += f", {character.physical_description}"
        
        # Add emotion and expression
        emotion_desc = self._get_emotion_description(emotion)
        
        # Add scene-specific details
        scene_lighting = self._extract_lighting_from_context(scene_context)
        
        # Determine shot type
        shot_type = "medium portrait shot" if image_type == "portrait" else "full body shot"
        
        # Combine all elements
        prompt = (
            f"{self.pans_labyrinth_style}. "
            f"Professional cinematic {shot_type} of {char_desc}. "
            f"Facial expression: {emotion_desc}. "
            f"Lighting: {scene_lighting}. "
            f"Photorealistic, highly detailed, movie still quality, "
            f"sharp focus on the subject, shallow depth of field, "
            f"35mm film look with subtle film grain"
        )
        
        return prompt
    
    def _build_state_specific_prompt(
        self, 
        character: Character, 
        character_state: str,
        visual_description: str,
        scene_context: str
    ) -> str:
        """Build prompt for specific character states/moments"""
        
        # Base character identity
        if character.name.upper() == "LUCY":
            base_desc = "A 19-year-old young woman with concerned, intelligent eyes"
        elif character.name.upper() == "ETHAN":
            base_desc = "A young man with tormented features and pale complexion"
        else:
            base_desc = f"A {character.age if character.age else 'young'} person"
        
        # State-specific modifications (toned down for safety compliance)
        state_modifications = {
            "normal": "looking normal and composed",
            "searching_with_flashlight": "holding a flashlight, searching anxiously in the dark",
            "emerging_from_shadows": "stepping out of dark shadows, looking pale and troubled",
            "transformation_starting": "looking distressed and uncomfortable, clutching stomach",
            "transformation_eyes_teeth": "close-up portrait with intense, focused expression",
            "transformation_body": "athletic figure in dramatic lighting, shirt partially torn",
            "transformation_fur_claws": "character with wild, unkempt appearance and dramatic makeup",
            "transformation_muzzle": "character in dramatic prosthetic makeup, theatrical transformation",
            "full_werewolf": "character in elaborate werewolf costume and makeup, howling pose",
            "terrified": "expression of pure terror and shock",
            "running_away": "running through forest, branches in background, fearful expression"
        }
        
        state_desc = state_modifications.get(character_state, character_state)
        
        # Lighting based on scene
        lighting = "moonlight" if "night" in scene_context.lower() else "dramatic lighting"
        
        prompt = (
            f"{self.pans_labyrinth_style}. "
            f"Cinematic portrait of {base_desc}, {state_desc}. "
            f"Movie scene with {lighting}. "
            f"Professional film photography, dramatic lighting, "
            f"fantasy movie aesthetic, theatrical makeup and costumes, "
            f"35mm cinematography style"
        )
        
        return prompt

    def _get_emotion_description(self, emotion: str) -> str:
        """Convert emotion keywords to visual descriptions"""
        emotion_map = {
            "neutral": "calm, composed expression",
            "scared": "wide eyes, tense jaw, fearful expression",
            "desperate": "intense eyes, strained face, anguished expression",
            "concerned": "furrowed brow, worried look, attentive gaze",
            "terrified": "eyes wide with terror, mouth slightly open in shock",
            "determined": "focused gaze, set jaw, resolute expression",
            "confused": "puzzled expression, slightly tilted head",
            "angry": "narrowed eyes, tense facial muscles, stern expression",
            "sad": "downcast eyes, slight frown, melancholic expression"
        }
        
        return emotion_map.get(emotion.lower(), emotion)
    
    def _extract_lighting_from_context(self, scene_context: str) -> str:
        """Extract lighting conditions from scene context"""
        context_lower = scene_context.lower()
        
        if "moonlight" in context_lower or "moon" in context_lower:
            return "cool blue moonlight casting dramatic shadows"
        elif "flashlight" in context_lower:
            return "harsh flashlight beam creating stark contrasts"
        elif "night" in context_lower:
            return "low-key lighting with deep shadows"
        elif "forest" in context_lower:
            return "dappled natural light filtering through trees"
        else:
            return "dramatic cinematic lighting"
    
    def _save_image_from_url(self, image_url: str, filename: str) -> str:
        """Download and save image from URL"""
        response = requests.get(image_url)
        
        # Create output directory
        output_dir = config.temp_dir / "characters"
        output_dir.mkdir(exist_ok=True)
        
        # Save image
        image_path = output_dir / f"{filename}.png"
        
        with open(image_path, 'wb') as f:
            f.write(response.content)
        
        return str(image_path)
    
    def generate_character_variations(
        self, 
        character: Character, 
        emotions: List[str],
        scene_contexts: List[str]
    ) -> Dict[str, str]:
        """Generate multiple variations of a character for different emotions/scenes"""
        variations = {}
        
        for emotion in emotions:
            for i, context in enumerate(scene_contexts):
                key = f"{emotion}_{i}"
                variations[key] = self.generate_character_image(
                    character, emotion, context
                )
        
        return variations
    
    def create_character_reference_sheet(self, character: Character) -> str:
        """Create a reference sheet showing the character from multiple angles"""
        prompt = (
            f"{self.pans_labyrinth_style}. "
            f"Character reference sheet showing {character.name}, "
            f"a {character.age if character.age else '20-something'} year old person. "
            f"{character.physical_description}. "
            f"Multiple views: front view, side profile, three-quarter view. "
            f"Consistent character design, photorealistic, movie concept art style, "
            f"clean white background, professional character sheet layout"
        )
        
        try:
            response = self.client.images.generate(
                model="dall-e-3",
                prompt=prompt,
                size="1024x1024",
                quality="hd",
                style="vivid"
            )
            
            image_url = response.data[0].url
            filename = f"{character.name}_reference_sheet"
            return self._save_image_from_url(image_url, filename)
            
        except Exception as e:
            print(f"Error generating reference sheet: {e}")
            return None