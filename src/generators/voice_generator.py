"""
Voice Synthesis Module
Uses ElevenLabs API to generate natural dialogue with character-specific voices
"""
import os
import requests
from typing import Dict, List, Optional
from pathlib import Path
from elevenlabs import generate, Voice, VoiceSettings, set_api_key
import json

from core.config import config
from processors.script_parser import Character

class VoiceSynthesizer:
    """Generates natural speech using ElevenLabs API"""
    
    def __init__(self):
        set_api_key(config.elevenlabs_api_key)
        self.voice_cache = {}
        self.character_voices = {}
        
    def assign_character_voice(self, character: Character) -> str:
        """Assign appropriate voice to character based on characteristics"""
        
        # Predefined voice mappings for common character types
        voice_assignments = {
            "LUCY": {
                "voice_id": "EXAVITQu4vr4xnSDxMaL",  # Bella - young female
                "settings": VoiceSettings(stability=0.75, similarity_boost=0.8)
            },
            "ETHAN": {
                "voice_id": "ErXwobaYiN019PkySvjV",  # Antoni - young male
                "settings": VoiceSettings(stability=0.7, similarity_boost=0.85)
            }
        }
        
        char_name = character.name.upper()
        
        if char_name in voice_assignments:
            voice_config = voice_assignments[char_name]
        else:
            # Default voice assignment based on character traits
            if self._is_female_character(character):
                voice_config = {
                    "voice_id": "EXAVITQu4vr4xnSDxMaL",  # Default female
                    "settings": VoiceSettings(stability=0.75, similarity_boost=0.8)
                }
            else:
                voice_config = {
                    "voice_id": "ErXwobaYiN019PkySvjV",  # Default male
                    "settings": VoiceSettings(stability=0.7, similarity_boost=0.85)
                }
        
        self.character_voices[character.name] = voice_config
        return voice_config["voice_id"]
    
    def generate_dialogue_audio(
        self, 
        character: Character, 
        dialogue_text: str, 
        emotion: str = "neutral",
        scene_context: str = ""
    ) -> str:
        """
        Generate audio for character dialogue
        Returns path to generated audio file
        """
        
        # Ensure character has assigned voice
        if character.name not in self.character_voices:
            self.assign_character_voice(character)
        
        voice_config = self.character_voices[character.name]
        
        # Adjust text based on emotion and context
        processed_text = self._process_dialogue_text(dialogue_text, emotion, scene_context)
        
        # Generate cache key
        cache_key = f"{character.name}_{emotion}_{hash(processed_text)}"
        
        if cache_key in self.voice_cache:
            return self.voice_cache[cache_key]
        
        try:
            # Generate audio
            audio = generate(
                text=processed_text,
                voice=Voice(
                    voice_id=voice_config["voice_id"],
                    settings=self._adjust_voice_settings(voice_config["settings"], emotion)
                ),
                model="eleven_monolingual_v1"
            )
            
            # Save audio file
            output_dir = config.temp_dir / "audio"
            output_dir.mkdir(exist_ok=True)
            
            audio_path = output_dir / f"{cache_key}.mp3"
            
            with open(audio_path, "wb") as f:
                f.write(audio)
            
            # Cache the result
            self.voice_cache[cache_key] = str(audio_path)
            
            return str(audio_path)
            
        except Exception as e:
            print(f"Error generating dialogue audio: {e}")
            return None
    
    def _process_dialogue_text(self, text: str, emotion: str, scene_context: str) -> str:
        """Process dialogue text to enhance natural delivery"""
        
        processed_text = text.strip()
        
        # Add natural pauses for emotional delivery
        if emotion in ["scared", "terrified"]:
            # Add slight hesitations for fear
            processed_text = processed_text.replace(".", "... ")
            processed_text = processed_text.replace(",", "... ")
        
        elif emotion in ["desperate", "angry"]:
            # Make delivery more intense
            processed_text = processed_text.replace(".", "!")
        
        elif emotion == "whisper":
            # Soften the delivery
            processed_text = f"(whispering) {processed_text}"
        
        # Handle special context cues
        if "calling out" in scene_context.lower():
            processed_text = f"(calling out) {processed_text}"
        
        if "growl" in scene_context.lower():
            processed_text = f"(with a growling undertone) {processed_text}"
        
        return processed_text
    
    def _adjust_voice_settings(self, base_settings: VoiceSettings, emotion: str) -> VoiceSettings:
        """Adjust voice settings based on emotion"""
        
        # Create a copy of base settings
        stability = base_settings.stability
        similarity_boost = base_settings.similarity_boost
        
        emotion_adjustments = {
            "scared": {"stability": 0.5, "similarity_boost": 0.9},
            "terrified": {"stability": 0.3, "similarity_boost": 0.95},
            "desperate": {"stability": 0.4, "similarity_boost": 0.85},
            "angry": {"stability": 0.6, "similarity_boost": 0.75},
            "whisper": {"stability": 0.9, "similarity_boost": 0.95},
            "concerned": {"stability": 0.7, "similarity_boost": 0.85},
            "sad": {"stability": 0.8, "similarity_boost": 0.9}
        }
        
        if emotion in emotion_adjustments:
            adjustments = emotion_adjustments[emotion]
            stability = adjustments.get("stability", stability)
            similarity_boost = adjustments.get("similarity_boost", similarity_boost)
        
        return VoiceSettings(
            stability=stability,
            similarity_boost=similarity_boost
        )
    
    def _is_female_character(self, character: Character) -> bool:
        """Determine if character is likely female based on name and description"""
        female_names = ["LUCY", "SARAH", "EMMA", "ANNA", "MARIA", "JANE"]
        female_keywords = ["woman", "girl", "female", "she", "her"]
        
        name_upper = character.name.upper()
        desc_lower = character.description.lower()
        
        # Check name
        if any(name in name_upper for name in female_names):
            return True
        
        # Check description
        if any(keyword in desc_lower for keyword in female_keywords):
            return True
        
        return False
    
    def generate_scene_audio_track(
        self, 
        scene_elements: List[Dict],
        characters: Dict[str, Character]
    ) -> List[Dict]:
        """
        Generate complete audio track for a scene
        Returns list of audio segments with timing information
        """
        audio_segments = []
        current_time = 0.0
        
        for element in scene_elements:
            if element.get("type") == "dialogue" and element.get("character"):
                character_name = element["character"]
                
                if character_name in characters:
                    character = characters[character_name]
                    dialogue_text = element["content"]
                    emotion = element.get("emotion", "neutral")
                    
                    # Generate audio
                    audio_path = self.generate_dialogue_audio(
                        character, dialogue_text, emotion
                    )
                    
                    if audio_path:
                        # Estimate duration (rough calculation: ~150 words per minute)
                        word_count = len(dialogue_text.split())
                        duration = max(1.0, word_count / 2.5)  # Minimum 1 second
                        
                        audio_segments.append({
                            "audio_path": audio_path,
                            "start_time": current_time,
                            "duration": duration,
                            "character": character_name,
                            "dialogue": dialogue_text,
                            "emotion": emotion
                        })
                        
                        current_time += duration + 0.5  # Add small pause between dialogues
            
            elif element.get("type") == "action":
                # Add pause for action descriptions
                action_text = element["content"]
                word_count = len(action_text.split())
                pause_duration = max(1.0, word_count / 10)  # Faster than dialogue
                current_time += pause_duration
        
        return audio_segments
    
    def get_available_voices(self) -> List[Dict]:
        """Get list of available ElevenLabs voices"""
        try:
            from elevenlabs import voices
            voice_list = voices()
            
            return [
                {
                    "voice_id": voice.voice_id,
                    "name": voice.name,
                    "category": getattr(voice, 'category', 'Unknown'),
                    "description": getattr(voice, 'description', '')
                }
                for voice in voice_list
            ]
        except Exception as e:
            print(f"Error fetching voices: {e}")
            return []