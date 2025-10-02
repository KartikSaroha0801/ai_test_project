"""
Demo and Test Script for AI Video Generator
This script demonstrates the capabilities and tests components
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_script_parsing():
    """Test the script parser with the provided werewolf script"""
    print("🧪 Testing Script Parser...")
    
    from processors.script_parser import ScriptParser
    
    # Load the werewolf script
    with open("assignment_details.txt", 'r', encoding='utf-8') as f:
        content = f.read()
        script_start = content.find("[INT. MOONLIT CLEARING – NIGHT]")
        if script_start != -1:
            script_text = content[script_start:]
        else:
            # Fallback to find any script-like content
            lines = content.split('\n')
            script_lines = []
            found_script = False
            for line in lines:
                if '[INT.' in line or '[EXT.' in line or found_script:
                    found_script = True
                    script_lines.append(line)
            script_text = '\n'.join(script_lines)
    
    parser = ScriptParser()
    parsed_data = parser.parse(script_text)
    
    print(f"✅ Found {len(parsed_data['characters'])} characters:")
    for name, char in parsed_data['characters'].items():
        print(f"   - {name}: {char.description[:100]}...")
    
    print(f"✅ Found {len(parsed_data['scenes'])} scenes:")
    for i, scene in enumerate(parsed_data['scenes']):
        print(f"   - Scene {i+1}: {scene.location} ({scene.time})")
    
    return parsed_data

def test_cost_estimation():
    """Test cost estimation"""
    print("\n💰 Testing Cost Estimation...")
    
    from src.ai_video_generator import AIVideoGenerator
    
    # Load script
    with open("assignment_details.txt", 'r', encoding='utf-8') as f:
        content = f.read()
        script_start = content.find("[INT. MOONLIT CLEARING – NIGHT]")
        if script_start != -1:
            script_text = content[script_start:]
        else:
            script_text = content  # Use full content as fallback
    
    generator = AIVideoGenerator()
    costs = generator.estimate_generation_cost(script_text)
    
    print("📊 Cost Breakdown (USD):")
    for item, cost in costs.items():
        print(f"   {item.replace('_', ' ').title()}: ${cost:.2f}")
    
    return costs

def demo_character_analysis():
    """Demonstrate character analysis capabilities"""
    print("\n👥 Character Analysis Demo...")
    
    from processors.script_parser import ScriptParser
    
    # Sample script for testing
    sample_script = """
[INT. MOONLIT CLEARING – NIGHT]

The silver moon hangs low, bathing the forest in pale light.

LUCY, about 19, stands with a flashlight. Her breath fogs in the cold air.

LUCY
(calling out)
Ethan? You out here?

ETHAN steps forward. His face is pale, eyes sharp. His hands tremble.

ETHAN
(strained)  
Lucy, you need to go. Now.

LUCY
Go? No. Ethan, you scared me half to death.

ETHAN
(desperate whisper)
I hurt people. Every month. And tonight...
"""
    
    parser = ScriptParser()
    parsed_data = parser.parse(sample_script)
    
    for name, char in parsed_data['characters'].items():
        print(f"\n🎭 Character: {name}")
        print(f"   Age: {char.age}")
        print(f"   Physical: {char.physical_description}")
        print(f"   Voice: {char.voice_characteristics}")

def create_sample_env_file():
    """Create a sample .env file if it doesn't exist"""
    env_path = Path(".env")
    
    if not env_path.exists():
        print("\n⚙️ Creating sample .env file...")
        
        sample_env = """# AI Video Generator Configuration
# Replace 'your_key_here' with your actual API keys

# OpenAI API (for DALL-E 3 image generation)
OPENAI_API_KEY=your_openai_api_key_here

# ElevenLabs API (for voice synthesis)  
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here

# Optional: Anthropic API (for enhanced script analysis)
# ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Video Generation Settings
OUTPUT_RESOLUTION=1920x1080
FRAME_RATE=24
VIDEO_QUALITY=high

# Character Settings
CHARACTER_STYLE=photorealistic
CONSISTENCY_SEED=42

# Pan's Labyrinth Style Settings
COLOR_PALETTE=dark_fantasy
LIGHTING_STYLE=cinematic_shadows
ATMOSPHERE=mystical_dark
"""
        
        with open(env_path, 'w') as f:
            f.write(sample_env)
        
        print("✅ Created .env file - please add your API keys!")
    else:
        print("ℹ️ .env file already exists")

def main():
    """Run comprehensive demo and tests"""
    print("🎬 AI Video Generator - Demo & Test Suite")
    print("=" * 50)
    
    # Create env file if needed
    create_sample_env_file()
    
    try:
        # Test script parsing
        parsed_data = test_script_parsing()
        
        # Test cost estimation
        costs = test_cost_estimation()
        
        # Demo character analysis
        demo_character_analysis()
        
        print("\n🎯 Demo Summary:")
        print("=" * 30)
        print("✅ Script parsing: Working")
        print("✅ Character analysis: Working") 
        print("✅ Cost estimation: Working")
        print(f"💰 Estimated total cost: ${costs['total_estimated']:.2f}")
        print("\n🚀 Ready for video generation!")
        print("Run 'python main.py --ui' to start the web interface")
        
    except Exception as e:
        print(f"❌ Demo error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()