#!/usr/bin/env python3
"""
AI Video Generator - Main Application Entry Point
"""
import argparse
import sys
from pathlib import Path

# Add src to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from ai_video_generator import AIVideoGenerator
from core.config import config

def main():
    """Main entry point for command line interface"""
    
    parser = argparse.ArgumentParser(description="AI Cinematic Video Generator")
    parser.add_argument("--script", "-s", help="Path to script file", type=str)
    parser.add_argument("--text", "-t", help="Script text directly", type=str)
    parser.add_argument("--output", "-o", help="Output video name", default="generated_video")
    parser.add_argument("--ui", help="Launch web interface", action="store_true")
    parser.add_argument("--estimate", help="Only estimate costs", action="store_true")
    parser.add_argument("--fast", help="Enable fast processing mode", action="store_true")
    parser.add_argument("--test", help="Test with placeholder assets (no API usage)", action="store_true")
    
    args = parser.parse_args()
    
    # Launch web UI
    if args.ui:
        print("🎬 Launching AI Video Generator Web Interface...")
        import streamlit.web.cli as stcli
        ui_path = src_path / "ui" / "streamlit_app.py"
        sys.argv = ["streamlit", "run", str(ui_path)]
        sys.exit(stcli.main())
    
    # Get script content
    script_text = ""
    if args.script:
        with open(args.script, 'r', encoding='utf-8') as f:
            script_text = f.read()
    elif args.text:
        script_text = args.text
    else:
        # Use the provided werewolf script as default
        try:
            with open("assignment_details.txt", 'r', encoding='utf-8') as f:
                content = f.read()
                script_start = content.find("[INT. MOONLIT CLEARING – NIGHT]")
                if script_start != -1:
                    script_text = content[script_start:]
                else:
                    print("Could not extract script from assignment_details.txt")
                    sys.exit(1)
        except FileNotFoundError:
            print("Error: No script provided and assignment_details.txt not found")
            print("Use --script <file> or --text <text> or --ui for web interface")
            sys.exit(1)
    
    if not script_text.strip():
        print("Error: Empty script provided")
        sys.exit(1)
    
    # Initialize generator
    generator = AIVideoGenerator()
    
    # Estimate costs only
    if args.estimate:
        print("💰 Estimating generation costs...")
        costs = generator.estimate_generation_cost(script_text)
        
        print("\n📊 Cost Breakdown (USD):")
        for item, cost in costs.items():
            print(f"  {item.replace('_', ' ').title()}: ${cost:.2f}")
        
        return
    
    # Check API keys
    try:
        if not config.openai_api_key or not config.elevenlabs_api_key:
            print("❌ Error: API keys not configured!")
            print("Please set up your .env file with:")
            print("OPENAI_API_KEY=your_key_here")
            print("ELEVENLABS_API_KEY=your_key_here")
            sys.exit(1)
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        print("Please copy .env.template to .env and fill in your API keys")
        sys.exit(1)
    
    # Test mode with placeholder assets
    if args.test:
        print("🧪 Running test with placeholder assets (no API usage)...")
        from test_improved_pipeline import test_improved_pipeline
        success = test_improved_pipeline(script_text)
        if success:
            print("✅ Test completed successfully!")
        else:
            print("❌ Test failed - check output for details")
        return

    # Generate video
    try:
        if args.fast:
            print("⚡ Fast mode enabled - using optimized settings for speed")
        
        print("🎬 Starting AI Video Generation...")
        report = generator.generate_video_from_script(
            script_text=script_text,
            output_name=args.output,
            fast_mode=args.fast
        )
        
        final_video = report.get("output_files", {}).get("final_video")
        if final_video:
            print(f"\n✅ Success! Video generated: {final_video}")
            print(f"📋 Full report saved to: {report.get('report_path')}")
        else:
            print("❌ Video generation failed - check logs for details")
            
    except KeyboardInterrupt:
        print("\n⏹️ Generation cancelled by user")
    except Exception as e:
        print(f"❌ Generation error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()