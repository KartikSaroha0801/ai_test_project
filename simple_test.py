"""
Simple Test Script - Tests core functionality without API calls
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_script_parsing_only():
    """Test just the script parser without API dependencies"""
    print("🧪 Testing Script Parser...")
    
    from processors.script_parser import ScriptParser
    
    # Load the werewolf script
    with open("assignment_details.txt", 'r', encoding='utf-8') as f:
        content = f.read()
    
    print(f"📄 Loaded file with {len(content)} characters")
    
    # Find script section
    script_start = content.find("[INT. MOONLIT CLEARING – NIGHT]")
    if script_start != -1:
        script_text = content[script_start:]
        print("✅ Found script section")
    else:
        print("❌ Could not find script section")
        return None
    
    # Parse the script
    parser = ScriptParser()
    parsed_data = parser.parse(script_text)
    
    print(f"✅ Found {len(parsed_data['characters'])} characters:")
    for name, char in parsed_data['characters'].items():
        print(f"   - {name}: Age {char.age}, Voice: {char.voice_characteristics}")
    
    print(f"✅ Found {len(parsed_data['scenes'])} scenes:")
    for i, scene in enumerate(parsed_data['scenes']):
        print(f"   - Scene {i+1}: {scene.location} ({scene.time}) - {len(scene.elements)} elements")
    
    return parsed_data

def test_config_loading():
    """Test configuration loading"""
    print("\n⚙️ Testing Configuration...")
    
    try:
        from core.config import config
        print("✅ Configuration loaded successfully")
        print(f"   - Resolution: {config.output_resolution}")
        print(f"   - Frame Rate: {config.frame_rate}")
        print(f"   - Style: {config.color_palette}")
        
        # Check API keys (without showing them)
        openai_configured = bool(config.openai_api_key and len(config.openai_api_key) > 10)
        elevenlabs_configured = bool(config.elevenlabs_api_key and len(config.elevenlabs_api_key) > 10)
        
        print(f"   - OpenAI Key: {'✅ Configured' if openai_configured else '❌ Missing'}")
        print(f"   - ElevenLabs Key: {'✅ Configured' if elevenlabs_configured else '❌ Missing'}")
        
        return openai_configured and elevenlabs_configured
        
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        return False

def estimate_costs_simple():
    """Simple cost estimation without initializing APIs"""
    print("\n💰 Cost Estimation...")
    
    # Rough estimates
    costs = {
        "Character Images (2 chars, 3 emotions each)": 6 * 0.04,  # $0.24
        "Scene Background (1 scene)": 1 * 0.04,                  # $0.04  
        "Voice Synthesis (~1500 characters)": 1.5 * 0.30,        # $0.45
    }
    
    total = sum(costs.values())
    
    print("📊 Estimated Costs (USD):")
    for item, cost in costs.items():
        print(f"   {item}: ${cost:.2f}")
    print(f"   Total: ${total:.2f}")
    
    return total

def main():
    """Run simple tests"""
    print("🎬 AI Video Generator - Simple Test Suite")
    print("=" * 50)
    
    # Test script parsing
    parsed_data = test_script_parsing_only()
    
    # Test configuration
    apis_ready = test_config_loading()
    
    # Cost estimation
    total_cost = estimate_costs_simple()
    
    # Summary
    print("\n🎯 Test Summary:")
    print("=" * 30)
    
    if parsed_data:
        print("✅ Script parsing: Working")
        print(f"   Characters: {len(parsed_data['characters'])}")
        print(f"   Scenes: {len(parsed_data['scenes'])}")
    else:
        print("❌ Script parsing: Failed")
    
    print(f"✅ Configuration: {'Working' if apis_ready else 'Needs API keys'}")
    print(f"💰 Estimated cost: ${total_cost:.2f}")
    
    if apis_ready and parsed_data:
        print("\n🚀 System is ready for video generation!")
        print("Run: python main.py --ui")
    else:
        print("\n⚠️ Setup needs attention:")
        if not parsed_data:
            print("   - Check assignment_details.txt script format")
        if not apis_ready:
            print("   - Configure API keys in .env file")

if __name__ == "__main__":
    main()