#!/usr/bin/env python3
"""
Resume Video Generation Pipeline
Continues from dialogue generation using existing image assets
"""
import sys
import json
from pathlib import Path
import os

# Add src to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from ai_video_generator import AIVideoGenerator
from processors.script_parser import ScriptParser
from core.config import config

def collect_existing_assets():
    """Collect all existing generated assets"""
    
    temp_dir = Path("temp")
    assets = {
        "character_images": {},
        "scene_backgrounds": {},
        "existing_files": []
    }
    
    # Collect character images
    for img_file in temp_dir.glob("char_*.png"):
        assets["existing_files"].append(str(img_file))
        filename = img_file.stem
        if "_LUCY_" in filename:
            if "LUCY" not in assets["character_images"]:
                assets["character_images"]["LUCY"] = []
            assets["character_images"]["LUCY"].append(str(img_file))
        elif "_ETHAN_" in filename:
            if "ETHAN" not in assets["character_images"]:
                assets["character_images"]["ETHAN"] = []
            assets["character_images"]["ETHAN"].append(str(img_file))
    
    # Collect scene backgrounds
    if (temp_dir / "temp_bg.png").exists():
        assets["scene_backgrounds"]["MOONLIT_CLEARING"] = str(temp_dir / "temp_bg.png")
    
    print(f"📁 Found existing assets:")
    print(f"   LUCY images: {len(assets['character_images'].get('LUCY', []))}")
    print(f"   ETHAN images: {len(assets['character_images'].get('ETHAN', []))}")
    print(f"   Scene backgrounds: {len(assets['scene_backgrounds'])}")
    print(f"   Total files: {len(assets['existing_files'])}")
    
    return assets

def resume_from_dialogue_generation():
    """Resume pipeline from dialogue generation step"""
    
    print("🔄 Resuming AI Video Generation from dialogue step...")
    
    # Read the script
    script_file = Path("assignment_details.txt")
    if script_file.exists():
        with open(script_file, 'r', encoding='utf-8') as f:
            script_text = f.read()
    else:
        print("❌ Script file not found!")
        return False
    
    # Collect existing assets
    existing_assets = collect_existing_assets()
    
    # Initialize components
    generator = AIVideoGenerator()
    
    # Parse script again to get structure
    print("📝 Re-parsing script for structure...")
    parsed_data = generator.parser.parse(script_text)
    characters = parsed_data["characters"]
    scenes = parsed_data["scenes"]
    visual_moments = parsed_data["visual_moments"]
    
    print(f"Found {len(characters)} characters, {len(scenes)} scenes, {len(visual_moments)} visual moments")
    
    # Create mock moment_assets using existing images
    print("🎭 Mapping existing images to visual moments...")
    moment_assets = create_moment_assets_from_existing(visual_moments, existing_assets, characters)
    
    # Generate dialogue audio (this is where we resume)
    print("🎵 Generating dialogue audio...")
    try:
        dialogue_segments = generator._generate_dialogue_only_audio(parsed_data["elements"], characters)
        print(f"✅ Generated {len(dialogue_segments)} dialogue segments")
    except Exception as e:
        print(f"❌ Dialogue generation failed: {e}")
        return False
    
    # Generate scene backgrounds if not exists
    print("🖼️ Checking scene backgrounds...")
    scene_backgrounds = existing_assets["scene_backgrounds"]
    if not scene_backgrounds:
        scene_backgrounds = generator._generate_all_scene_backgrounds(scenes)
    
    # Enable fast mode for video composition
    print("⚡ Enabling fast mode for video composition...")
    generator.video_composer.set_fast_mode(True)
    
    # Compose final video
    print("🎞️ Composing final video...")
    try:
        final_video_path = generator._compose_cinematic_video_from_moments(
            visual_moments=visual_moments,
            moment_assets=moment_assets,
            dialogue_segments=dialogue_segments,
            scene_backgrounds=scene_backgrounds,
            scenes=scenes
        )
        
        if final_video_path and os.path.exists(final_video_path):
            print(f"✅ Success! Video generated: {final_video_path}")
            
            # Generate simple report
            report = {
                "generation_timestamp": str(Path().cwd()),
                "script_analysis": {
                    "total_characters": len(characters),
                    "total_scenes": len(scenes),
                    "total_visual_moments": len(visual_moments),
                    "characters": list(characters.keys())
                },
                "generated_assets": {
                    "visual_moments": len(moment_assets),
                    "character_images": len(existing_assets["existing_files"]),
                    "scene_backgrounds": len(scene_backgrounds),
                    "audio_segments": len(dialogue_segments)
                },
                "output_files": {
                    "final_video": final_video_path,
                    "existing_images": existing_assets["existing_files"]
                },
                "resume_info": {
                    "resumed_from": "dialogue_generation",
                    "reused_assets": len(existing_assets["existing_files"])
                }
            }
            
            # Save report
            report_path = Path("output") / "resumed_video_report.json"
            report_path.parent.mkdir(exist_ok=True)
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2)
            
            print(f"📋 Report saved to: {report_path}")
            return True
        else:
            print("❌ Video composition failed")
            return False
            
    except Exception as e:
        print(f"❌ Video composition error: {e}")
        import traceback
        traceback.print_exc()
        return False

def create_moment_assets_from_existing(visual_moments, existing_assets, characters):
    """Create moment assets structure using existing images"""
    
    moment_assets = {}
    lucy_images = existing_assets["character_images"].get("LUCY", [])
    ethan_images = existing_assets["character_images"].get("ETHAN", [])
    
    for i, moment in enumerate(visual_moments):
        assets = {
            "timestamp": moment.timestamp,
            "description": moment.description,
            "action_type": moment.action_type,
            "visual_focus": moment.visual_focus,
            "character_images": {},
            "duration": calculate_moment_duration(moment)
        }
        
        # Assign images to characters based on moment
        if "LUCY" in moment.characters_present and lucy_images:
            # Use different images for different moments
            img_index = i % len(lucy_images)
            assets["character_images"]["LUCY"] = {
                "image_path": lucy_images[img_index],
                "state": moment.character_states.get("LUCY", "normal"),
                "focus_level": "high" if "lucy" in moment.visual_focus.lower() else "medium"
            }
        
        if "ETHAN" in moment.characters_present and ethan_images:
            # Use different images for different moments
            img_index = i % len(ethan_images)
            assets["character_images"]["ETHAN"] = {
                "image_path": ethan_images[img_index],
                "state": moment.character_states.get("ETHAN", "normal"),
                "focus_level": "high" if "ethan" in moment.visual_focus.lower() else "medium"
            }
        
        moment_assets[f"moment_{i}"] = assets
    
    return moment_assets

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
    success = resume_from_dialogue_generation()
    if success:
        print("\n🎉 Video generation resumed and completed successfully!")
    else:
        print("\n❌ Resume failed - check logs for details")
    
    sys.exit(0 if success else 1)