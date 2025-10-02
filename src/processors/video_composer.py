"""
Video Composition System
Combines generated assets into cinematic video sequences
"""
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import (
    VideoFileClip, AudioFileClip, ImageClip, CompositeVideoClip,
    concatenate_videoclips, concatenate_audioclips, TextClip,
    ColorClip, CompositeAudioClip, transfx, afx
)
import json
from dataclasses import dataclass

from core.config import config
from processors.script_parser import Scene, ScriptElement, Character

@dataclass
class VideoSegment:
    """Represents a segment of the final video"""
    scene_background: str
    character_images: Dict[str, str]
    audio_tracks: List[str]
    duration: float
    start_time: float
    dialogue_timings: List[Dict]
    effects: List[str]

class VideoComposer:
    """Composes final cinematic video from generated assets"""
    
    def __init__(self):
        self.output_resolution = self._parse_resolution(config.output_resolution)
        self.frame_rate = config.frame_rate
        self.temp_dir = config.temp_dir
        self.fast_mode = False
        self.video_preset = "medium"
        
    def _parse_resolution(self, resolution_str: str) -> Tuple[int, int]:
        """Parse resolution string like '1920x1080' to tuple"""
        width, height = resolution_str.split('x')
        return (int(width), int(height))
    
    def compose_scene_video(
        self,
        scene: Scene,
        scene_background: str,
        character_images: Dict[str, List[str]],
        audio_segments: List[Dict],
        effects: Optional[List[str]] = None
    ) -> str:
        """
        Compose a complete scene video from assets
        Returns path to generated video file
        """
        
        video_segments = []
        total_duration = 0
        
        # Calculate total scene duration from audio segments
        if audio_segments:
            total_duration = max(seg["start_time"] + seg["duration"] for seg in audio_segments)
        else:
            total_duration = 10.0  # Default 10 seconds
        
        # Create base scene clip
        background_clip = self._create_background_clip(scene_background, total_duration)
        
        # Create character clips with dialogue timing
        character_clips = self._create_character_clips(
            character_images, audio_segments, total_duration
        )
        
        # Create audio track
        audio_clip = self._compose_audio_track(audio_segments, total_duration)
        
        # Combine all visual elements
        visual_clips = [background_clip] + character_clips
        final_video = CompositeVideoClip(visual_clips, size=self.output_resolution)
        
        # Add audio if available
        if audio_clip:
            final_video = final_video.set_audio(audio_clip)
        
        # Apply cinematic effects
        if effects:
            final_video = self._apply_cinematic_effects(final_video, effects)
        
        # Export video
        output_path = self.temp_dir / "videos" / f"scene_{scene.location.replace(' ', '_')}.mp4"
        output_path.parent.mkdir(exist_ok=True)
        
        final_video.write_videofile(
            str(output_path),
            fps=self.frame_rate,
            codec='libx264',
            audio_codec='aac',
            temp_audiofile='temp-audio.m4a',
            remove_temp=True
        )
        
        # Clean up clips
        final_video.close()
        
        return str(output_path)
    
    def _create_background_clip(self, background_path: str, duration: float) -> ImageClip:
        """Create background video clip from static image"""
        
        # Load and resize background image
        background_img = Image.open(background_path)
        background_img = background_img.resize(self.output_resolution, Image.LANCZOS)
        
        # Save resized image
        resized_path = self.temp_dir / "temp_bg.png"
        background_img.save(resized_path)
        
        # Create clip with subtle zoom for cinematic feel
        clip = ImageClip(str(resized_path), duration=duration)
        
        # Add subtle zoom effect
        clip = clip.resize(lambda t: 1 + 0.02 * t / duration)  # Slow zoom in
        
        return clip
    
    def _create_character_clips(
        self,
        character_images: Dict[str, List[str]],
        audio_segments: List[Dict],
        total_duration: float
    ) -> List[ImageClip]:
        """Create character image clips synchronized with dialogue"""
        
        character_clips = []
        
        for audio_seg in audio_segments:
            character_name = audio_seg.get("character")
            if not character_name or character_name not in character_images:
                continue
            
            # Get appropriate character image for this emotion
            emotion = audio_seg.get("emotion", "neutral")
            char_images = character_images[character_name]
            
            # Select best image for emotion (simplified selection)
            image_path = char_images[0] if char_images else None
            if not image_path:
                continue
            
            # Create character clip
            char_clip = self._create_character_clip(
                image_path,
                audio_seg["start_time"],
                audio_seg["duration"],
                character_name,
                emotion
            )
            
            character_clips.append(char_clip)
        
        return character_clips
    
    def _create_character_clip(
        self,
        image_path: str,
        start_time: float,
        duration: float,
        character_name: str,
        emotion: str
    ) -> ImageClip:
        """Create individual character clip with positioning and effects"""
        
        # Load character image
        char_img = Image.open(image_path)
        
        # Resize and position character
        char_size = (int(self.output_resolution[0] * 0.3), int(self.output_resolution[1] * 0.6))
        char_img = char_img.resize(char_size, Image.LANCZOS)
        
        # Create transparent background for compositing
        composite_img = Image.new('RGBA', self.output_resolution, (0, 0, 0, 0))
        
        # Position character (right side for Lucy, left for Ethan)
        if character_name.upper() == "LUCY":
            pos_x = int(self.output_resolution[0] * 0.65)
        else:
            pos_x = int(self.output_resolution[0] * 0.05)
        
        pos_y = int(self.output_resolution[1] * 0.2)
        
        # Paste character onto composite
        if char_img.mode != 'RGBA':
            char_img = char_img.convert('RGBA')
        
        composite_img.paste(char_img, (pos_x, pos_y), char_img)
        
        # Save temporary composite
        temp_path = self.temp_dir / f"char_{character_name}_{start_time}.png"
        composite_img.save(temp_path)
        
        # Create clip
        clip = ImageClip(str(temp_path), duration=duration)
        clip = clip.set_start(start_time)
        
        # Add emotion-based effects
        clip = self._add_character_effects(clip, emotion)
        
        return clip
    
    def _add_character_effects(self, clip: ImageClip, emotion: str) -> ImageClip:
        """Add visual effects based on character emotion"""
        
        if emotion in ["scared", "terrified"]:
            # Add slight shake effect for fear
            def shake_effect(get_frame, t):
                shake_x = int(3 * np.sin(t * 20))
                shake_y = int(2 * np.cos(t * 25))
                frame = get_frame(t)
                # Simple translation (this is a simplified version)
                return frame
            
            clip = clip.fl(shake_effect)
            
        elif emotion in ["desperate", "angry"]:
            # Slight red tint for intense emotions
            clip = clip.fx(transfx.colorx, 1.1)  # Increase red channel slightly
            
        return clip
    
    def _compose_audio_track(self, audio_segments: List[Dict], duration: float) -> CompositeAudioClip:
        """Compose complete audio track from dialogue segments"""
        
        if not audio_segments:
            return None
        
        audio_clips = []
        
        for seg in audio_segments:
            audio_path = seg.get("audio_path")
            if not audio_path or not os.path.exists(audio_path):
                print(f"Warning: Audio file not found: {audio_path}")
                continue
            
            try:
                # Load audio clip
                audio_clip = AudioFileClip(audio_path)
                
                # Set timing
                audio_clip = audio_clip.set_start(seg["start_time"])
                
                # Adjust volume based on emotion
                emotion = seg.get("emotion", "neutral")
                volume = self._get_volume_for_emotion(emotion)
                audio_clip = audio_clip.fx(afx.volumex, volume)
                
                audio_clips.append(audio_clip)
                
            except Exception as e:
                print(f"Warning: Could not process audio {audio_path}: {e}")
                continue
        
        if audio_clips:
            # Composite all audio
            return CompositeAudioClip(audio_clips)
        
        return None
    
    def _get_volume_for_emotion(self, emotion: str) -> float:
        """Get volume adjustment for different emotions"""
        
        volume_map = {
            "whisper": 0.6,
            "scared": 0.8,
            "terrified": 0.9,
            "desperate": 1.1,
            "angry": 1.2,
            "calling out": 1.3
        }
        
        return volume_map.get(emotion, 1.0)
    
    def _apply_cinematic_effects(self, video_clip: CompositeVideoClip, effects: List[str]) -> CompositeVideoClip:
        """Apply cinematic effects to the video"""
        
        for effect in effects:
            if effect == "film_grain":
                video_clip = self._add_film_grain_effect(video_clip)
            elif effect == "color_grade":
                video_clip = self._apply_color_grading(video_clip)
            elif effect == "vignette":
                video_clip = self._add_vignette_effect(video_clip)
            elif effect == "fade_in":
                video_clip = video_clip.fadein(1.0)
            elif effect == "fade_out":
                video_clip = video_clip.fadeout(1.0)
        
        return video_clip
    
    def _add_film_grain_effect(self, clip: CompositeVideoClip) -> CompositeVideoClip:
        """Add film grain effect to video"""
        
        def grain_effect(get_frame, t):
            frame = get_frame(t)
            # Add noise
            noise = np.random.normal(0, 10, frame.shape).astype(np.uint8)
            grainy_frame = cv2.addWeighted(frame, 0.95, noise, 0.05, 0)
            return np.clip(grainy_frame, 0, 255)
        
        return clip.fl(grain_effect)
    
    def _apply_color_grading(self, clip: CompositeVideoClip) -> CompositeVideoClip:
        """Apply Pan's Labyrinth color grading"""
        
        def color_grade(get_frame, t):
            frame = get_frame(t)
            
            # Convert to float
            frame_float = frame.astype(np.float32) / 255.0
            
            # Apply color matrix (similar to scene generator)
            color_matrix = np.array([
                [0.9, 0.1, 0.0],   # Red channel
                [0.1, 0.9, 0.1],   # Green channel  
                [0.0, 0.0, 1.1]    # Blue channel
            ])
            
            # Reshape for matrix multiplication
            original_shape = frame_float.shape
            frame_flat = frame_float.reshape(-1, 3)
            
            # Apply transformation
            graded_flat = np.dot(frame_flat, color_matrix.T)
            graded_flat = np.clip(graded_flat, 0, 1)
            
            # Reshape back and convert to uint8
            graded_frame = graded_flat.reshape(original_shape)
            return (graded_frame * 255).astype(np.uint8)
        
        return clip.fl(color_grade)
    
    def _add_vignette_effect(self, clip: CompositeVideoClip) -> CompositeVideoClip:
        """Add vignette effect for cinematic look"""
        
        def vignette_effect(get_frame, t):
            frame = get_frame(t)
            rows, cols = frame.shape[:2]
            
            # Create vignette mask
            X_resultant_kernel = cv2.getGaussianKernel(cols, cols//3)
            Y_resultant_kernel = cv2.getGaussianKernel(rows, rows//3)
            
            resultant_kernel = Y_resultant_kernel * X_resultant_kernel.T
            mask = 255 * resultant_kernel / np.linalg.norm(resultant_kernel)
            
            # Apply vignette
            for i in range(3):  # Apply to each color channel
                frame[:,:,i] = frame[:,:,i] * mask
            
            return frame.astype(np.uint8)
        
        return clip.fl(vignette_effect)

    def combine_scenes(self, scene_videos: List[str], transitions: List[str] = None) -> str:
        """Combine multiple scene videos into final movie"""
        
        if not scene_videos:
            return None
        
        video_clips = []
        
        for i, video_path in enumerate(scene_videos):
            if not os.path.exists(video_path):
                continue
            
            clip = VideoFileClip(video_path)
            
            # Add transition effects between scenes
            if i > 0 and transitions:
                transition = transitions[min(i-1, len(transitions)-1)]
                if transition == "fade":
                    clip = clip.fadein(1.0)
                elif transition == "crossfade":
                    clip = clip.crossfadein(1.5)
            
            video_clips.append(clip)
        
        # Concatenate all scenes
        final_video = concatenate_videoclips(video_clips, method="compose")
        
        # Export final movie
        output_path = config.output_dir / "final_movie.mp4"
        
        final_video.write_videofile(
            str(output_path),
            fps=self.frame_rate,
            codec='libx264',
            audio_codec='aac',
            preset='medium',
            temp_audiofile='temp-audio.m4a',
            remove_temp=True
        )
        
        # Clean up
        final_video.close()
        for clip in video_clips:
            clip.close()
        
        return str(output_path)
    
    def compose_cinematic_video(
        self,
        visual_moments: List,
        moment_assets: Dict,
        dialogue_segments: List,
        scene_background: str,
        effects: List[str] = None
    ) -> str:
        """Compose cinematic video from visual moments and assets"""
        
        # Create base background video
        if not scene_background or not os.path.exists(scene_background):
            # Create placeholder background
            scene_background = self._create_placeholder_background()
        
        # Calculate total duration from visual moments
        total_duration = max([moment.timestamp + self._get_moment_duration(moment) 
                            for moment in visual_moments]) if visual_moments else 60.0
        
        # Create background video clip
        bg_clip = ImageClip(scene_background, duration=total_duration)
        bg_clip = bg_clip.resize(self.output_resolution)
        
        # Create video clips for each visual moment
        video_layers = [bg_clip]
        
        for i, moment in enumerate(visual_moments):
            moment_key = f"moment_{i}"
            if moment_key in moment_assets:
                assets = moment_assets[moment_key]
                
                # Create visual elements for this moment
                if moment.action_type != "dialogue":  # Skip pure dialogue moments for visuals
                    moment_clip = self._create_moment_clip(moment, assets)
                    if moment_clip:
                        video_layers.append(moment_clip)
        
        # Composite all video layers
        video_composite = CompositeVideoClip(video_layers)
        
        # Add dialogue audio
        if dialogue_segments:
            audio_composite = self._composite_audio_segments(dialogue_segments)
            if audio_composite:
                video_composite = video_composite.set_audio(audio_composite)
        
        # Apply cinematic effects
        if effects:
            video_composite = self._apply_cinematic_effects(video_composite, effects)
        
        # Export final video
        output_path = config.output_dir / "final_movie.mp4"
        
        video_composite.write_videofile(
            str(output_path),
            fps=self.frame_rate,
            codec='libx264',
            audio_codec='aac',
            preset=self.video_preset,
            temp_audiofile='temp-audio.m4a',
            remove_temp=True
        )
        
        # Clean up
        video_composite.close()
        bg_clip.close()
        
        return str(output_path)
    
    def _create_moment_clip(self, moment, assets: Dict):
        """Create video clip for a specific visual moment"""
        
        duration = assets["duration"]
        start_time = moment.timestamp
        
        # Get the main character image for this moment
        character_images = assets.get("character_images", {})
        
        if not character_images:
            return None
        
        # Find the focus character
        focus_char = None
        focus_image = None
        
        for char_name, char_data in character_images.items():
            if char_data.get("focus_level") == "high":
                focus_char = char_name
                focus_image = char_data.get("image_path")
                break
        
        # If no focus character, use the first available
        if not focus_image and character_images:
            first_char_data = list(character_images.values())[0]
            focus_image = first_char_data.get("image_path")
        
        if focus_image and os.path.exists(focus_image):
            # Create character clip
            char_clip = ImageClip(focus_image, duration=duration)
            char_clip = char_clip.set_start(start_time)
            
            # Position and resize based on moment type
            char_clip = self._position_character_for_moment(char_clip, moment)
            
            return char_clip
        
        return None
    
    def _position_character_for_moment(self, clip, moment):
        """Position character clip based on the type of moment"""
        
        # Resize to appropriate size
        if "close-up" in moment.description.lower() or "face" in moment.visual_focus.lower():
            # Close-up shot
            clip = clip.resize(height=int(self.output_resolution[1] * 0.8))
            clip = clip.set_position('center')
        elif "full" in moment.description.lower() or "body" in moment.visual_focus.lower():
            # Full body shot
            clip = clip.resize(height=int(self.output_resolution[1] * 0.9))
            clip = clip.set_position('center')
        else:
            # Medium shot
            clip = clip.resize(height=int(self.output_resolution[1] * 0.7))
            clip = clip.set_position('center')
        
        return clip
    
    def _get_moment_duration(self, moment) -> float:
        """Get duration for a visual moment"""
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
    
    def _create_placeholder_background(self) -> str:
        """Create a placeholder background image"""
        placeholder_path = self.temp_dir / "placeholder_bg.png"
        placeholder_path.parent.mkdir(exist_ok=True)
        
        # Create a simple dark background
        from PIL import Image
        bg_image = Image.new('RGB', self.output_resolution, color=(20, 30, 50))  # Dark blue
        bg_image.save(placeholder_path)
        
        return str(placeholder_path)
    
    def _composite_audio_segments(self, dialogue_segments: List[Dict]):
        """Composite dialogue audio segments into single audio track"""
        
        if not dialogue_segments:
            return None
        
        audio_clips = []
        
        for seg in dialogue_segments:
            audio_path = seg.get("audio_path")
            if not audio_path or not os.path.exists(audio_path):
                print(f"Warning: Audio file not found: {audio_path}")
                continue
            
            try:
                # Load audio clip
                audio_clip = AudioFileClip(audio_path)
                
                # Set timing
                start_time = seg.get("start_time", 0.0)
                audio_clip = audio_clip.set_start(start_time)
                
                # Adjust volume based on emotion
                emotion = seg.get("emotion", "neutral")
                volume = self._get_volume_for_emotion(emotion)
                audio_clip = audio_clip.fx(afx.volumex, volume)
                
                audio_clips.append(audio_clip)
                
            except Exception as e:
                print(f"Warning: Could not process audio {audio_path}: {e}")
                continue
        
        if audio_clips:
            # Composite all audio
            return CompositeAudioClip(audio_clips)
        
        return None
    
    def set_fast_mode(self, enabled: bool):
        """Enable fast processing mode"""
        self.fast_mode = enabled
        if enabled:
            # Use lower resolution for faster processing
            self.output_resolution = (720, 480)
            self.video_preset = "ultrafast"
            print("📊 Fast mode: Using 720x480 resolution and ultrafast preset")
        else:
            self.output_resolution = self._parse_resolution(config.output_resolution)
            self.video_preset = "medium"