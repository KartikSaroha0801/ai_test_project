#!/usr/bin/env python3
"""
Context-Aware Image Generation
Generates images that match specific story moments and character states
"""
import sys
import os
from pathlib import Path

# Add src to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from ai_video_generator import AIVideoGenerator
from processors.script_parser import ScriptParser
from generators.character_generator import CharacterImageGenerator
from core.config import config

def generate_context_aware_images():
    """Generate images that match specific story contexts"""
    
    print("🎭 Generating Context-Aware Character Images...")
    
    # Read script
    script_file = Path("assignment_details.txt")
    if script_file.exists():
        with open(script_file, 'r', encoding='utf-8') as f:
            script_text = f.read()
    else:
        print("❌ Script file not found!")
        return False
    
    # Parse script to get visual moments
    parser = ScriptParser()
    parsed_data = parser.parse(script_text)
    characters = parsed_data["characters"]
    visual_moments = parsed_data["visual_moments"]
    
    print(f"📝 Found {len(visual_moments)} visual moments to generate images for")
    
    # Initialize character generator
    char_gen = CharacterImageGenerator()
    
    # Create temp directory
    os.makedirs("temp/context_images", exist_ok=True)
    
    # Generate images for each unique character state
    unique_states = {}
    
    for moment in visual_moments:
        for char_name, char_state in moment.character_states.items():
            if char_name in characters:
                key = f"{char_name}_{char_state}"
                if key not in unique_states:
                    unique_states[key] = {
                        'character': characters[char_name],
                        'state': char_state,
                        'description': moment.description,
                        'visual_focus': moment.visual_focus,
                        'action_type': moment.action_type
                    }
    
    print(f"🎨 Generating {len(unique_states)} unique character state images...")
    
    generated_images = {}
    
    for key, data in unique_states.items():
        character = data['character']
        state = data['state']
        description = data['description']
        
        print(f"  Creating {character.name} in state: {state}")
        
        try:
            # Generate state-specific image
            image_path = char_gen.generate_character_state_image(
                character=character,
                character_state=state,
                visual_description=description,
                scene_context="moonlit forest clearing at night"
            )
            
            if image_path:
                # Create descriptive filename
                safe_filename = f"{character.name}_{state}_{data['action_type']}.png"
                new_path = f"temp/context_images/{safe_filename}"
                
                # Move/copy to organized location
                if os.path.exists(image_path):
                    import shutil
                    shutil.copy2(image_path, new_path)
                    generated_images[key] = {
                        'path': new_path,
                        'character': character.name,
                        'state': state,
                        'action_type': data['action_type']
                    }
                    print(f"    ✅ Generated: {safe_filename}")
                else:
                    print(f"    ❌ Failed to generate {safe_filename}")
            else:
                print(f"    ⚠️  Skipped {character.name} {state} (API issue)")
                
        except Exception as e:
            print(f"    ❌ Error generating {character.name} {state}: {e}")
    
    print(f"\n📊 Generation Summary:")
    print(f"   Total unique states: {len(unique_states)}")
    print(f"   Successfully generated: {len(generated_images)}")
    
    # Save mapping file for video composition
    import json
    mapping_file = "temp/image_mapping.json"
    with open(mapping_file, 'w') as f:
        json.dump(generated_images, f, indent=2)
    
    print(f"   Image mapping saved to: {mapping_file}")
    
    return len(generated_images) > 0

def create_smart_video_with_context_images():
    """Create video using context-aware image selection"""
    
    print("\n🎬 Creating Video with Context-Aware Images...")
    
    # Check if we have the image mapping
    mapping_file = Path("temp/image_mapping.json")
    if not mapping_file.exists():
        print("❌ Image mapping not found! Run image generation first.")
        return False
    
    # Load image mapping
    import json
    with open(mapping_file, 'r') as f:
        image_mapping = json.load(f)
    
    # Read script
    script_file = Path("assignment_details.txt")
    with open(script_file, 'r', encoding='utf-8') as f:
        script_text = f.read()
    
    # Initialize components
    generator = AIVideoGenerator()
    
    # Parse script
    parsed_data = generator.parser.parse(script_text)
    characters = parsed_data["characters"]
    scenes = parsed_data["scenes"]
    visual_moments = parsed_data["visual_moments"]
    
    # Generate dialogue audio
    print("🎵 Generating dialogue audio...")
    dialogue_segments = generator._generate_dialogue_only_audio(parsed_data["elements"], characters)
    
    # Create smart moment assets using context mapping
    print("🧠 Creating smart moment assets...")
    moment_assets = create_smart_moment_assets(visual_moments, image_mapping, characters)
    
    # Generate scene background
    scene_backgrounds = {}
    if scenes:
        bg_path = generator.scene_gen.generate_scene_background(
            scene=scenes[0],
            mood="dark_mystical",
            time_of_day="night"
        )
        if bg_path:
            scene_backgrounds[scenes[0].location] = bg_path
    
    # Enable fast mode
    generator.video_composer.set_fast_mode(True)
    
    # Compose video
    print("🎞️ Composing final video...")
    final_video_path = generator._compose_cinematic_video_from_moments(
        visual_moments=visual_moments,
        moment_assets=moment_assets,
        dialogue_segments=dialogue_segments,
        scene_backgrounds=scene_backgrounds,
        scenes=scenes
    )
    
    if final_video_path and os.path.exists(final_video_path):
        print(f"✅ Context-aware video generated: {final_video_path}")
        return True
    else:
        print("❌ Video generation failed")
        return False

def create_smart_moment_assets(visual_moments, image_mapping, characters):
    """Create moment assets using intelligent image selection"""
    
    moment_assets = {}
    
    for i, moment in enumerate(visual_moments):
        assets = {
            "timestamp": moment.timestamp,
            "description": moment.description,
            "action_type": moment.action_type,
            "visual_focus": moment.visual_focus,
            "character_images": {},
            "duration": calculate_moment_duration(moment)
        }
        
        # Smart image selection based on character state
        for char_name in moment.characters_present:
            if char_name in characters:
                char_state = moment.character_states.get(char_name, "normal")
                
                # Find best matching image
                best_image = find_best_matching_image(char_name, char_state, moment.action_type, image_mapping)
                
                if best_image:
                    assets["character_images"][char_name] = {
                        "image_path": best_image["path"],
                        "state": char_state,
                        "action_type": best_image["action_type"],
                        "focus_level": "high" if char_name.lower() in moment.visual_focus.lower() else "medium"
                    }
                    print(f"  Moment {i+1}: {char_name} -> {best_image['path']}")
        
        moment_assets[f"moment_{i}"] = assets
    
    return moment_assets

def find_best_matching_image(char_name, char_state, action_type, image_mapping):
    """Find the best matching image for character state and action"""
    
    # First try exact match
    exact_key = f"{char_name}_{char_state}"
    if exact_key in image_mapping:
        return image_mapping[exact_key]
    
    # Then try to find similar state
    for key, img_data in image_mapping.items():
        if (img_data["character"] == char_name and 
            img_data["state"] == char_state):
            return img_data
    
    # Finally, try to find same character with similar action
    for key, img_data in image_mapping.items():
        if (img_data["character"] == char_name and 
            img_data["action_type"] == action_type):
            return img_data
    
    # Last resort: any image of this character
    for key, img_data in image_mapping.items():
        if img_data["character"] == char_name:
            return img_data
    
    return None

def calculate_moment_duration(moment):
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

if __name__ == "__main__":
    print("🚀 Starting Context-Aware Video Generation Pipeline...")
    
    # Step 1: Generate context-aware images
    images_success = generate_context_aware_images()
    
    if images_success:
        # Step 2: Create video with smart image selection
        video_success = create_smart_video_with_context_images()
        
        if video_success:
            print("\n🎉 Context-aware video generation completed successfully!")
        else:
            print("\n❌ Video generation failed")
    else:
        print("\n❌ Image generation failed")