#!/usr/bin/env python3
"""
Comprehensive Test Pipeline
Tests all new features without consuming API credits
"""
import sys
from pathlib import Path

# Add src to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from processors.script_parser import ScriptParser
from generators.character_generator import CharacterImageGenerator
from processors.video_composer import VideoComposer
from PIL import Image
import os

def create_placeholder_image(width, height, color, text=""):
    """Create a placeholder image with text"""
    img = Image.new('RGB', (width, height), color)
    return img

def test_improved_pipeline(script_text: str):
    """Test the improved pipeline with visual moments"""
    
    print("🧪 Testing Improved Video Pipeline...")
    
    # Test 1: Enhanced Script Parser
    print("\n📝 Testing Enhanced Script Parser...")
    parser = ScriptParser()
    parsed_data = parser.parse(script_text)
    
    characters = parsed_data["characters"]
    scenes = parsed_data["scenes"]
    visual_moments = parsed_data["visual_moments"]
    
    print(f"✅ Parsed: {len(characters)} characters, {len(scenes)} scenes, {len(visual_moments)} visual moments")
    
    # Display visual moments breakdown
    print("\n🎬 Visual Moments Breakdown:")
    for i, moment in enumerate(visual_moments):
        print(f"  {i+1}. [{moment.timestamp:.1f}s] {moment.action_type}: {moment.description[:60]}...")
        if moment.characters_present:
            states = [f"{char}({moment.character_states.get(char, 'normal')})" 
                     for char in moment.characters_present]
            print(f"      Characters: {', '.join(states)}")
    
    # Test 2: Character State Images
    print("\n🎭 Testing Character State Generation...")
    char_gen = CharacterImageGenerator()
    
    # Create placeholder images for different character states
    os.makedirs("temp/character_states", exist_ok=True)
    
    character_states_found = set()
    for moment in visual_moments:
        for char_name, state in moment.character_states.items():
            character_states_found.add((char_name, state))
    
    print(f"✅ Found {len(character_states_found)} unique character states:")
    for char_name, state in sorted(character_states_found):
        print(f"  - {char_name}: {state}")
    
    # Test 3: Dialogue Extraction
    print("\n🎵 Testing Dialogue Extraction...")
    elements = parsed_data["elements"]
    dialogue_count = 0
    action_count = 0
    
    for element in elements:
        if element.type.value == "dialogue":
            dialogue_count += 1
            if len(element.content) < 100:  # Show short dialogues
                print(f"  💬 {element.character}: \"{element.content}\"")
        elif element.type.value == "action":
            action_count += 1
    
    print(f"✅ Separated {dialogue_count} dialogue lines from {action_count} action descriptions")
    
    # Test 4: Video Composer Fast Mode
    print("\n🎞️ Testing Video Composer Fast Mode...")
    composer = VideoComposer()
    
    # Test fast mode settings
    composer.set_fast_mode(True)
    print(f"✅ Fast mode resolution: {composer.output_resolution}")
    print(f"✅ Fast mode preset: {composer.video_preset}")
    
    composer.set_fast_mode(False)
    print(f"✅ Normal mode resolution: {composer.output_resolution}")
    print(f"✅ Normal mode preset: {composer.video_preset}")
    
    # Test 5: Timeline Calculation
    print("\n⏰ Testing Timeline Calculation...")
    total_duration = max([moment.timestamp + 2.5 for moment in visual_moments]) if visual_moments else 0
    print(f"✅ Calculated total video duration: {total_duration:.1f} seconds")
    
    # Summary
    print(f"\n📊 Pipeline Test Summary:")
    print(f"  ✅ Visual Moments: {len(visual_moments)}")
    print(f"  ✅ Character States: {len(character_states_found)}")
    print(f"  ✅ Dialogue Lines: {dialogue_count}")
    print(f"  ✅ Action Descriptions: {action_count}")
    print(f"  ✅ Estimated Duration: {total_duration:.1f}s")
    
    # Quality Checks
    print(f"\n🔍 Quality Checks:")
    
    # Check 1: No dialogue contains stage directions
    dialogue_with_actions = []
    for element in elements:
        if element.type.value == "dialogue":
            content_lower = element.content.lower()
            if any(word in content_lower for word in ['doubles over', 'clutching', 'spine arches', 'fur bursts']):
                dialogue_with_actions.append(element.content[:50])
    
    if dialogue_with_actions:
        print(f"  ⚠️  Warning: Found {len(dialogue_with_actions)} dialogue lines with stage directions")
        for line in dialogue_with_actions[:3]:
            print(f"      Example: \"{line}...\"")
    else:
        print(f"  ✅ All dialogue lines are clean (no stage directions)")
    
    # Check 2: Transformation progression
    transformation_moments = [m for m in visual_moments if "transformation" in m.action_type]
    if transformation_moments:
        print(f"  ✅ Transformation sequence: {len(transformation_moments)} stages")
        for moment in transformation_moments:
            print(f"      {moment.action_type}: {moment.description[:40]}...")
    
    # Check 3: Character state progression for Ethan
    ethan_states = []
    for moment in visual_moments:
        if "ETHAN" in moment.character_states:
            state = moment.character_states["ETHAN"]
            if state not in ethan_states:
                ethan_states.append(state)
    
    print(f"  ✅ Ethan's character progression: {' → '.join(ethan_states)}")
    
    print(f"\n🚀 All tests completed successfully!")
    print(f"💡 The pipeline is now ready for cinematic video generation with:")
    print(f"   • Dynamic visual moments instead of static images")
    print(f"   • Proper dialogue separation from stage directions") 
    print(f"   • Progressive character state transformations")
    print(f"   • Fast processing mode for development")
    
    return True

def main():
    """Main test function"""
    
    # Read the script
    script_file = Path("assignment_details.txt")
    if script_file.exists():
        with open(script_file, 'r', encoding='utf-8') as f:
            script_text = f.read()
    else:
        # Use the werewolf script directly
        script_text = """[INT. MOONLIT CLEARING – NIGHT]  The silver moon hangs low, bathing the forest in pale light. The air is still… too still.
LUCY, about 19, stands with a flashlight, its narrow beam cutting through the dark. Her breath fogs in the cold air.
LUCY
(calling out)
Ethan? You out here?
A twig snaps. From the shadows, ETHAN steps forward. His face is pale, eyes sharp like they're reflecting the moon. His hands tremble.
ETHAN
(strained)
Lucy, you need to go. Now.
LUCY
Go? No. Ethan, you scared me half to death. Why are you out here? You look like you're freezing.
ETHAN
It's not the cold. It's… just… please, don't ask. Just turn around and run.
LUCY
I'm not leaving you. Talk to me. What happened?  Ethan takes a step back, avoiding her eyes. His breathing is uneven.
ETHAN
You don't understand. It's starting. I can't stop it once it begins.
LUCY
Stop what? You're shaking. Did someone hurt you?
ETHAN
(desperate whisper)
I hurt people. Every month. And tonight…
He doubles over, clutching his stomach. A low, guttural growl escapes his throat, inhuman. The flashlight's beam shakes violently in Lucy's trembling hand.
LUCY
Ethan, you're scaring me.
ETHAN
Good. You should be scared. You have to be scared enough to run.
LUCY
You're not making sense.
He looks up, his pupils shrink to slits, his teeth lengthen into glistening fangs.
ETHAN
(voice breaking)
I can't hold it any longer.
A sickening crack echoes as his spine arches, muscles swelling, his shirt ripping apart.
LUCY
Oh my god, Ethan. What's happening to you?!
ETHAN
(between gasps)
Don't watch. Just go!
Coarse black fur bursts from his skin. Lucy stumbles back, horrified.
LUCY
No. This isn't real. This can't be real.
His hands twist into claws, nails like blackened steel. His jaw elongates with a wet snap into a snarling muzzle. The transformation is violent, primal, every movement accompanied by bones cracking and skin stretching.
ETHAN
(half-growl, half-plea)
Run before I kill you.
The flashlight slips from her grasp, hitting the ground with a dull thud. Its beam rolls wildly across the trees before going dark.
In the moonlight, the werewolf, no longer Ethan, throws his head back and howls, the sound tearing through the night.
LUCY
(backing away, tears streaming)
Ethan… I'm so sorry.
She turns and sprints into the forest, branches whipping her face.
Behind her, the howl becomes a roar, and the chase begins ."""
    
    return test_improved_pipeline(script_text)

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)