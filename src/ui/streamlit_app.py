"""
Streamlit Web Interface for AI Video Generator
Provides user-friendly interface for script input and video generation
"""
import streamlit as st
import os
import json
from pathlib import Path
import time
from datetime import datetime

# Add src to path for imports
import sys
sys.path.append(str(Path(__file__).parent.parent))

from ai_video_generator import AIVideoGenerator
from core.config import config

class VideoGeneratorUI:
    """Streamlit-based UI for the AI Video Generator"""
    
    def __init__(self):
        self.generator = None
        self._setup_page()
    
    def _setup_page(self):
        """Setup Streamlit page configuration"""
        st.set_page_config(
            page_title="AI Cinematic Video Generator",
            page_icon="🎬",
            layout="wide",
            initial_sidebar_state="expanded"
        )
        
        # Custom CSS for styling
        st.markdown("""
        <style>
        .main-header {
            font-size: 2.5rem;
            color: #2E4057;
            text-align: center;
            margin-bottom: 2rem;
        }
        .subtitle {
            font-size: 1.2rem;
            color: #666;
            text-align: center;
            margin-bottom: 3rem;
        }
        .cost-box {
            padding: 1rem;
            border-radius: 0.5rem;
            border-left: 4px solid #4CAF50;
            background-color: #f8f9fa;
            margin: 1rem 0;
        }
        .error-box {
            padding: 1rem;
            border-radius: 0.5rem;
            border-left: 4px solid #f44336;
            background-color: #ffebee;
            margin: 1rem 0;
        }
        </style>
        """, unsafe_allow_html=True)
    
    def run(self):
        """Main UI loop"""
        
        # Header
        st.markdown('<h1 class="main-header">🎬 AI Cinematic Video Generator</h1>', unsafe_allow_html=True)
        st.markdown('<p class="subtitle">Transform your scripts into Pan\'s Labyrinth-inspired cinematic videos</p>', unsafe_allow_html=True)
        
        # Sidebar for configuration
        self._render_sidebar()
        
        # Main content area
        self._render_main_interface()
        
        # Footer
        st.markdown("---")
        st.markdown("*Powered by OpenAI DALL-E 3, ElevenLabs, and advanced video processing*")
    
    def _render_sidebar(self):
        """Render sidebar with configuration options"""
        
        st.sidebar.title("⚙️ Configuration")
        
        # API Keys section
        st.sidebar.subheader("🔑 API Keys")
        
        # Check if keys are configured
        keys_configured = self._check_api_keys()
        
        if not keys_configured:
            st.sidebar.error("⚠️ API keys required!")
            
            with st.sidebar.expander("Configure API Keys"):
                st.info("Add your API keys to the .env file:")
                st.code("""
OPENAI_API_KEY=your_key_here
ELEVENLABS_API_KEY=your_key_here
                """)
        else:
            st.sidebar.success("✅ API keys configured")
        
        # Generation settings
        st.sidebar.subheader("🎨 Style Settings")
        
        color_palette = st.sidebar.selectbox(
            "Color Palette",
            ["dark_fantasy", "warm_cinematic", "cold_mystical"],
            index=0
        )
        
        lighting_style = st.sidebar.selectbox(
            "Lighting Style", 
            ["cinematic_shadows", "soft_natural", "dramatic_contrast"],
            index=0
        )
        
        video_quality = st.sidebar.selectbox(
            "Video Quality",
            ["high", "medium", "ultra"],
            index=0
        )
        
        # Cost estimation
        st.sidebar.subheader("💰 Cost Estimation")
        if st.sidebar.button("Estimate Costs"):
            self._show_cost_estimation()
    
    def _render_main_interface(self):
        """Render main interface for script input and generation"""
        
        # Tab layout
        tab1, tab2, tab3 = st.tabs(["📝 Script Input", "🎬 Generation", "📊 Results"])
        
        with tab1:
            self._render_script_input_tab()
        
        with tab2:
            self._render_generation_tab()
            
        with tab3:
            self._render_results_tab()
    
    def _render_script_input_tab(self):
        """Render script input interface"""
        
        st.subheader("📝 Script Input")
        
        # Option to use sample script or custom input
        input_method = st.radio(
            "Choose input method:",
            ["Use provided werewolf script", "Upload custom script", "Enter script manually"]
        )
        
        script_text = ""
        
        if input_method == "Use provided werewolf script":
            # Load the provided script
            try:
                script_path = Path("assignment_details.txt")
                if script_path.exists():
                    with open(script_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        # Extract script from the assignment text
                        script_start = content.find("[INT. MOONLIT CLEARING – NIGHT]")
                        if script_start != -1:
                            script_text = content[script_start:]
                        else:
                            script_text = content
                    
                    st.success("✅ Loaded werewolf transformation script")
                    with st.expander("Preview Script"):
                        st.text_area("Script Content", script_text, height=300, disabled=True)
                else:
                    st.error("Could not find assignment_details.txt")
                    
            except Exception as e:
                st.error(f"Error loading script: {e}")
        
        elif input_method == "Upload custom script":
            uploaded_file = st.file_uploader("Choose a script file", type=['txt'])
            if uploaded_file:
                script_text = str(uploaded_file.read(), "utf-8")
                st.success("✅ Script uploaded successfully")
        
        elif input_method == "Enter script manually":
            script_text = st.text_area(
                "Enter your script:",
                placeholder="[INT. LOCATION - TIME]\\n\\nCHARACTER\\nDialogue here...",
                height=400
            )
        
        # Store script in session state
        if script_text:
            st.session_state['current_script'] = script_text
            
            # Show script analysis
            if st.button("🔍 Analyze Script"):
                self._analyze_script(script_text)
    
    def _render_generation_tab(self):
        """Render video generation interface"""
        
        st.subheader("🎬 Video Generation")
        
        if 'current_script' not in st.session_state:
            st.warning("⚠️ Please provide a script in the Script Input tab first.")
            return
        
        script_text = st.session_state['current_script']
        
        # Generation options
        col1, col2 = st.columns(2)
        
        with col1:
            output_name = st.text_input("Output Video Name", "werewolf_transformation")
            
        with col2:
            quality_preset = st.selectbox(
                "Quality Preset",
                ["Professional", "Standard", "Preview"],
                index=0
            )
        
        # Advanced options
        with st.expander("🔧 Advanced Options"):
            st.slider("Character Image Variations", 1, 5, 3)
            st.checkbox("Generate Reference Sheets", True)
            st.checkbox("Apply Film Grain Effect", True)
            st.checkbox("Enable Color Grading", True)
        
        # Cost display
        if st.button("💰 Calculate Generation Cost"):
            self._calculate_and_display_cost(script_text)
        
        # Generate button
        st.markdown("---")
        
        if st.button("🚀 Generate Video", type="primary", use_container_width=True):
            if self._check_api_keys():
                self._run_video_generation(script_text, output_name)
            else:
                st.error("❌ Please configure API keys first!")
    
    def _render_results_tab(self):
        """Render results and output interface"""
        
        st.subheader("📊 Generation Results")
        
        # Check for recent generations
        output_dir = Path("output")
        if output_dir.exists():
            video_files = list(output_dir.glob("*.mp4"))
            report_files = list(output_dir.glob("*_report.json"))
            
            if video_files:
                st.success(f"✅ Found {len(video_files)} generated videos")
                
                # Display latest video
                latest_video = max(video_files, key=os.path.getctime)
                
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.video(str(latest_video))
                
                with col2:
                    st.download_button(
                        "📥 Download Video",
                        data=open(latest_video, 'rb').read(),
                        file_name=latest_video.name,
                        mime="video/mp4"
                    )
                    
                    if st.button("🗑️ Clear Results"):
                        self._clear_results()
                
                # Show generation report if available
                if report_files:
                    latest_report = max(report_files, key=os.path.getctime)
                    with open(latest_report) as f:
                        report_data = json.load(f)
                    
                    with st.expander("📋 Generation Report"):
                        st.json(report_data)
            
            else:
                st.info("🎬 No generated videos found. Generate your first video!")
        
        else:
            st.info("🎬 No output directory found. Generate your first video!")
    
    def _check_api_keys(self) -> bool:
        """Check if required API keys are configured"""
        try:
            return bool(config.openai_api_key and config.elevenlabs_api_key)
        except Exception:
            return False
    
    def _analyze_script(self, script_text: str):
        """Analyze and display script information"""
        try:
            if not self.generator:
                self.generator = AIVideoGenerator()
            
            # Parse script
            parsed_data = self.generator.parser.parse(script_text)
            
            # Display analysis
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Characters", len(parsed_data["characters"]))
            
            with col2:
                st.metric("Scenes", len(parsed_data["scenes"]))
            
            with col3:
                # Count dialogue lines
                dialogue_count = sum(
                    1 for scene in parsed_data["scenes"] 
                    for element in scene.elements 
                    if element.type.value == "dialogue"
                )
                st.metric("Dialogue Lines", dialogue_count)
            
            # Character details
            st.subheader("👥 Characters Found")
            for name, char in parsed_data["characters"].items():
                with st.expander(f"Character: {name}"):
                    st.write(f"**Age:** {char.age or 'Unknown'}")
                    st.write(f"**Description:** {char.description}")
                    st.write(f"**Voice Style:** {char.voice_characteristics}")
            
            # Scene details
            st.subheader("🎭 Scenes")
            for i, scene in enumerate(parsed_data["scenes"]):
                with st.expander(f"Scene {i+1}: {scene.location}"):
                    st.write(f"**Time:** {scene.time}")
                    st.write(f"**Atmosphere:** {scene.atmosphere}")
                    st.write(f"**Elements:** {len(scene.elements)}")
                    
        except Exception as e:
            st.error(f"Error analyzing script: {e}")
    
    def _calculate_and_display_cost(self, script_text: str):
        """Calculate and display generation costs"""
        try:
            if not self.generator:
                self.generator = AIVideoGenerator()
            
            costs = self.generator.estimate_generation_cost(script_text)
            
            st.markdown('<div class="cost-box">', unsafe_allow_html=True)
            st.subheader("💰 Estimated Costs (USD)")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Character Images:**", f"${costs['dalle_character_images']:.2f}")
                st.write("**Scene Backgrounds:**", f"${costs['dalle_scene_backgrounds']:.2f}")
            
            with col2:
                st.write("**Voice Synthesis:**", f"${costs['elevenlabs_dialogue']:.2f}")
                st.write("**Processing:**", f"${costs['processing_overhead']:.2f}")
            
            st.write("---")
            st.write("**Total Estimated Cost:**", f"**${costs['total_estimated']:.2f}**")
            st.markdown('</div>', unsafe_allow_html=True)
            
        except Exception as e:
            st.error(f"Error calculating costs: {e}")
    
    def _run_video_generation(self, script_text: str, output_name: str):
        """Run the video generation process"""
        try:
            if not self.generator:
                self.generator = AIVideoGenerator()
            
            # Create progress tracking
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # Start generation
            status_text.text("🎬 Initializing video generation...")
            progress_bar.progress(10)
            
            # This is a placeholder - in reality you'd need to modify the generator
            # to support progress callbacks
            with st.spinner("Generating your cinematic video... This may take several minutes."):
                report = self.generator.generate_video_from_script(
                    script_text=script_text,
                    output_name=output_name
                )
                
                progress_bar.progress(100)
                status_text.text("✅ Video generation complete!")
                
                # Display results
                if report.get("output_files", {}).get("final_video"):
                    st.success("🎉 Video generated successfully!")
                    st.balloons()
                    
                    # Automatically switch to results tab
                    st.session_state['active_tab'] = 'Results'
                    st.rerun()
                else:
                    st.error("❌ Video generation failed. Check the logs for details.")
                    
        except Exception as e:
            st.error(f"❌ Generation error: {e}")
            st.exception(e)
    
    def _clear_results(self):
        """Clear generated results"""
        import shutil
        try:
            output_dir = Path("output")
            temp_dir = Path("temp")
            
            if output_dir.exists():
                shutil.rmtree(output_dir)
            if temp_dir.exists():
                shutil.rmtree(temp_dir)
            
            # Recreate directories
            output_dir.mkdir(exist_ok=True)
            temp_dir.mkdir(exist_ok=True)
            
            st.success("🧹 Results cleared successfully!")
            st.rerun()
            
        except Exception as e:
            st.error(f"Error clearing results: {e}")

def main():
    """Main entry point for Streamlit app"""
    ui = VideoGeneratorUI()
    ui.run()

if __name__ == "__main__":
    main()