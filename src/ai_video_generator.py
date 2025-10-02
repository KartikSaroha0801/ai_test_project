"""
Main AI Video Generator Pipeline
Orchestrates the complete video generation process
"""
import os
import json
from pathlib import Path
from typing import Dict, List, Optional
import asyncio
from tqdm import tqdm

from core.config import config
from processors.script_parser import ScriptParser
from generators.character_generator import CharacterImageGenerator
from generators.voice_generator import VoiceSynthesizer
from generators.scene_generator import SceneGenerator
from processors.video_composer import VideoComposer

class AIVideoGenerator:
    """Main orchestrator for AI video generation"""
    
    def __init__(self):
        self.parser = ScriptParser()
        self.character_gen = CharacterImageGenerator()
        self.voice_gen = VoiceSynthesizer()
        self.scene_gen = SceneGenerator()
        self.video_composer = VideoComposer()
        
    def generate_video_from_script(
        self, 
        script_text: str,
        style_preferences: Optional[Dict] = None,
        output_name: str = "generated_video",
        fast_mode: bool = False
    ) -> Dict:
        """
        Generate complete video from script
        Returns generation report with paths and metadata
        """
        
        print("🎬 Starting AI Video Generation...")
        
        # Step 1: Parse script into visual moments
        print("\n📝 Parsing script...")
        parsed_data = self.parser.parse(script_text)
        characters = parsed_data["characters"]
        scenes = parsed_data["scenes"]
        visual_moments = parsed_data["visual_moments"]
        
        print(f"Found {len(characters)} characters, {len(scenes)} scenes, {len(visual_moments)} visual moments")
        
        # Step 2: Generate assets for each visual moment
        print("\n👥 Generating visual assets for story moments...")
        moment_assets = self._generate_assets_for_visual_moments(visual_moments, characters, scenes)
        
        # Step 3: Generate dialogue audio (only actual dialogue)
        print("\n🎵 Generating dialogue audio...")
        dialogue_segments = self._generate_dialogue_only_audio(parsed_data["elements"], characters)
        
        # Step 4: Generate scene backgrounds
        print("\n🖼️ Generating scene backgrounds...")
        scene_backgrounds = self._generate_all_scene_backgrounds(scenes)
        
        # Step 5: Compose cinematic video from visual moments
        print("\n🎞️ Composing final video...")
        
        # Set processing mode
        if fast_mode:
            print("⚡ Using fast processing mode for quicker generation...")
            self.video_composer.set_fast_mode(True)
        
        final_video_path = self._compose_cinematic_video_from_moments(
            visual_moments=visual_moments,
            moment_assets=moment_assets,
            dialogue_segments=dialogue_segments,
            scene_backgrounds=scene_backgrounds,
            scenes=scenes
        )
        
        # Generate report
        report = self._generate_report(
            parsed_data=parsed_data,
            moment_assets=moment_assets,
            scene_backgrounds=scene_backgrounds,
            dialogue_segments=dialogue_segments,
            final_video=final_video_path,
            output_name=output_name
        )
        
        print(f"\n✅ Video generation complete!")
        if final_video_path:
            print(f"📁 Final video saved to: {final_video_path}")
        
        return report
    
    def _generate_all_character_images(
        self, 
        characters: Dict, 
        scenes: List
    ) -> Dict[str, List[str]]:
        """Generate all character images with various emotions"""
        
        character_images = {}
        
        for char_name, character in characters.items():
            print(f"  Generating images for {char_name}...")
            
            # Determine emotions needed for this character
            emotions = self._extract_character_emotions(character, scenes)
            
            images = []
            for emotion in emotions:
                # Generate image for this emotion
                img_path = self.character_gen.generate_character_image(
                    character=character,
                    emotion=emotion,
                    scene_context=self._get_character_scene_context(character, scenes),
                    image_type="portrait"
                )
                
                if img_path:
                    images.append(img_path)
            
            # Generate reference sheet
            ref_sheet = self.character_gen.create_character_reference_sheet(character)
            if ref_sheet:
                images.append(ref_sheet)
            
            character_images[char_name] = images
        
        return character_images
    
    def _generate_assets_for_visual_moments(
        self, 
        visual_moments: List, 
        characters: Dict, 
        scenes: List
    ) -> Dict[str, Dict]:
        """Generate visual assets for each story moment"""
        
        moment_assets = {}
        
        for moment in visual_moments:
            print(f"  Creating assets for: {moment.description[:50]}...")
            
            assets = {
                "timestamp": moment.timestamp,
                "description": moment.description,
                "action_type": moment.action_type,
                "visual_focus": moment.visual_focus,
                "character_images": {},
                "duration": self._calculate_moment_duration(moment)
            }
            
            # Generate character images for this moment
            for char_name in moment.characters_present:
                if char_name in characters:
                    character = characters[char_name]
                    char_state = moment.character_states.get(char_name, "normal")
                    
                    # Generate state-specific image
                    img_path = self.character_gen.generate_character_state_image(
                        character=character,
                        character_state=char_state,
                        visual_description=moment.description,
                        scene_context=""
                    )
                    
                    if img_path:
                        assets["character_images"][char_name] = {
                            "image_path": img_path,
                            "state": char_state,
                            "focus_level": "high" if char_name.lower() in moment.visual_focus else "medium"
                        }
            
            moment_assets[f"moment_{len(moment_assets)}"] = assets
        
        return moment_assets
    
    def _generate_dialogue_only_audio(
        self, 
        elements: List, 
        characters: Dict
    ) -> List[Dict]:
        """Generate audio only for actual dialogue (not stage directions)"""
        
        dialogue_segments = []
        current_timestamp = 0.0
        
        for element in elements:
            if element.type.value == "dialogue" and hasattr(element, 'character') and element.character:
                # This is actual character dialogue
                character_obj = characters.get(element.character)
                if character_obj:
                    audio_path = self.voice_gen.generate_dialogue_audio(
                        character=character_obj,
                        dialogue_text=element.content,
                        emotion=element.emotion or "neutral"
                    )
                
                if audio_path:
                    # Calculate duration based on text length
                    words = len(element.content.split())
                    duration = max(2.0, words * 0.3)  # ~200 words per minute
                    
                    dialogue_segments.append({
                        "audio_path": audio_path,
                        "character": element.character,
                        "text": element.content,
                        "start_time": current_timestamp,
                        "duration": duration,
                        "emotion": element.emotion or "neutral"
                    })
                    
                    current_timestamp += duration + 0.5  # Small pause between dialogue
        
        return dialogue_segments
    
    def _compose_cinematic_video_from_moments(
        self,
        visual_moments: List,
        moment_assets: Dict,
        dialogue_segments: List,
        scene_backgrounds: Dict,
        scenes: List
    ) -> str:
        """Compose final cinematic video from visual moments"""
        
        # Use the main scene background
        main_background = None
        if scenes and scene_backgrounds:
            main_background = scene_backgrounds.get(scenes[0].location)
        
        # Pass assets to video composer
        final_video_path = self.video_composer.compose_cinematic_video(
            visual_moments=visual_moments,
            moment_assets=moment_assets,
            dialogue_segments=dialogue_segments,
            scene_background=main_background,
            effects=["color_grade", "film_grain", "vignette", "fade_in", "fade_out"]
        )
        
        return final_video_path
    
    def _calculate_moment_duration(self, moment) -> float:
        """Calculate appropriate duration for a visual moment"""
        
        duration_map = {
            "scene_setting": 3.0,
            "character_action": 2.5,
            "character_entrance": 2.0,
            "dialogue": 2.0,
            "transformation_start": 3.0,
            "transformation_details": 2.5,
            "transformation_body": 4.0,
            "transformation_fur": 3.0,
            "transformation_muzzle": 3.0,
            "transformation_complete": 4.0,
            "chase_sequence": 5.0
        }
        
        return duration_map.get(moment.action_type, 2.5)
    
    def _generate_all_dialogue_audio(
        self, 
        scenes: List, 
        characters: Dict
    ) -> List[Dict]:
        """Generate all dialogue audio segments"""
        
        all_audio_segments = []
        
        for scene_index, scene in enumerate(scenes):
            print(f"  Processing dialogue for scene: {scene.location}")
            
            # Extract dialogue elements from scene
            dialogue_elements = []
            current_character = None
            
            for element in scene.elements:
                if element.type.value == "character":
                    current_character = element.character
                elif element.type.value == "dialogue" and current_character:
                    dialogue_elements.append({
                        "type": "dialogue",
                        "character": current_character,
                        "content": element.content,
                        "emotion": element.emotion or "neutral",
                        "scene_index": scene_index
                    })
            
            # Generate audio for this scene
            scene_audio = self.voice_gen.generate_scene_audio_track(
                dialogue_elements, characters
            )
            
            # Add scene index to each audio segment
            for audio_seg in scene_audio:
                audio_seg["scene_index"] = scene_index
            
            all_audio_segments.extend(scene_audio)
        
        return all_audio_segments
    
    def _generate_all_scene_backgrounds(self, scenes: List) -> Dict[str, str]:
        """Generate all scene background images"""
        
        scene_backgrounds = {}
        
        for scene in scenes:
            print(f"  Generating background for: {scene.location}")
            
            # Determine mood from scene elements
            mood = self._determine_scene_mood(scene)
            
            bg_path = self.scene_gen.generate_scene_background(
                scene=scene,
                mood=mood,
                time_of_day=scene.time
            )
            
            if bg_path:
                scene_backgrounds[scene.location] = bg_path
        
        return scene_backgrounds
    
    def _extract_character_emotions(self, character, scenes: List) -> List[str]:
        """Extract unique emotions for a character across all scenes"""
        
        emotions = set(["neutral"])  # Always include neutral
        
        for scene in scenes:
            for element in scene.elements:
                if (element.type.value == "character" and 
                    element.character == character.name and 
                    element.emotion):
                    emotions.add(element.emotion)
                
                # Extract emotions from dialogue context
                if element.type.value == "dialogue":
                    content_lower = element.content.lower()
                    if any(word in content_lower for word in ["scared", "frightened", "afraid"]):
                        emotions.add("scared")
                    elif any(word in content_lower for word in ["angry", "furious", "mad"]):
                        emotions.add("angry")
                    elif any(word in content_lower for word in ["sad", "crying", "tears"]):
                        emotions.add("sad")
        
        return list(emotions)
    
    def _get_character_scene_context(self, character, scenes: List) -> str:
        """Get contextual information about character's scenes"""
        
        contexts = []
        for scene in scenes:
            # Check if character appears in this scene
            for element in scene.elements:
                if element.type.value == "character" and element.character == character.name:
                    contexts.append(f"{scene.location} at {scene.time}, {scene.atmosphere}")
                    break
        
        return "; ".join(contexts)
    
    def _determine_scene_mood(self, scene) -> str:
        """Determine overall mood of a scene"""
        
        atmosphere_lower = scene.atmosphere.lower()
        location_lower = scene.location.lower()
        
        # Check dialogue content for mood indicators
        dialogue_content = ""
        for element in scene.elements:
            if element.type.value == "dialogue":
                dialogue_content += element.content.lower() + " "
        
        # Mood determination logic
        if any(word in dialogue_content for word in ["transformation", "growl", "monster"]):
            return "ominous"
        elif any(word in dialogue_content for word in ["scared", "terrified", "run"]):
            return "eerie"
        elif any(word in atmosphere_lower for word in ["dark", "night", "shadow"]):
            return "mysterious"
        elif any(word in dialogue_content for word in ["chase", "escape", "danger"]):
            return "tense"
        else:
            return "mysterious"
    
    def _generate_report(self, **kwargs) -> Dict:
        """Generate comprehensive generation report"""
        
        parsed_data = kwargs.get("parsed_data", {})
        moment_assets = kwargs.get("moment_assets", {})
        
        report = {
            "generation_timestamp": str(Path().cwd()),
            "script_analysis": {
                "total_characters": len(parsed_data.get("characters", {})),
                "total_scenes": len(parsed_data.get("scenes", [])),
                "total_visual_moments": len(parsed_data.get("visual_moments", [])),
                "characters": list(parsed_data.get("characters", {}).keys())
            },
            "generated_assets": {
                "visual_moments": len(moment_assets),
                "character_images": sum(len(assets.get("character_images", {})) for assets in moment_assets.values()),
                "scene_backgrounds": len(kwargs.get("scene_backgrounds", {})),
                "audio_segments": len(kwargs.get("dialogue_segments", [])),
                "scene_videos": 1 if kwargs.get("final_video") else 0
            },
            "output_files": {
                "final_video": kwargs.get("final_video"),
                "scene_videos": kwargs["scene_videos"]
            },
            "style_settings": {
                "visual_style": "Pan's Labyrinth inspired",
                "color_palette": config.color_palette,
                "lighting_style": config.lighting_style,
                "atmosphere": config.atmosphere
            }
        }
        
        # Save report
        report_path = config.output_dir / f"{kwargs['output_name']}_report.json"
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        report["report_path"] = str(report_path)
        
        return report
    
    def estimate_generation_cost(self, script_text: str) -> Dict[str, float]:
        """Estimate API costs for generating video from script"""
        
        # Parse script to get counts
        parsed_data = self.parser.parse(script_text)
        characters = parsed_data["characters"]
        scenes = parsed_data["scenes"]
        
        # Count dialogue
        total_dialogue_chars = 0
        for scene in scenes:
            for element in scene.elements:
                if element.type.value == "dialogue":
                    total_dialogue_chars += len(element.content)
        
        # Estimate costs (USD)
        costs = {
            "dalle_character_images": len(characters) * 3 * 0.04,  # 3 emotions per character
            "dalle_scene_backgrounds": len(scenes) * 0.04,
            "elevenlabs_dialogue": (total_dialogue_chars / 1000) * 0.30,
            "processing_overhead": 0.00  # No additional costs - using local processing
        }
        
        costs["total_estimated"] = sum(costs.values())
        
        return costs