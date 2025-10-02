"""
Script Parser Module
Parses screenplay format and extracts structured information
"""
import re
from typing import Dict, List, Optional, NamedTuple
from dataclasses import dataclass
from enum import Enum

class ElementType(Enum):
    """Types of screenplay elements"""
    SCENE_HEADING = "scene_heading"
    CHARACTER = "character"
    DIALOGUE = "dialogue"
    ACTION = "action"
    PARENTHETICAL = "parenthetical"
    TRANSITION = "transition"

@dataclass
class ScriptElement:
    """Represents a single element in the script"""
    type: ElementType
    content: str
    character: Optional[str] = None
    emotion: Optional[str] = None
    line_number: int = 0

@dataclass
class Character:
    """Character information"""
    name: str
    age: Optional[int] = None
    description: str = ""
    physical_description: str = ""
    voice_characteristics: str = ""

@dataclass
class Scene:
    """Scene information"""
    heading: str
    location: str
    time: str
    atmosphere: str
    elements: List[ScriptElement]

@dataclass
class VisualMoment:
    """Represents a specific visual moment in the story"""
    timestamp: float
    description: str
    characters_present: List[str]
    character_states: Dict[str, str]  # character_name -> current_state
    action_type: str  # dialogue, transformation, action, etc.
    visual_focus: str  # what the camera should focus on

class ScriptParser:
    """Parses screenplay format into structured data with cinematic moments"""
    
    def __init__(self):
        self.characters: Dict[str, Character] = {}
        self.scenes: List[Scene] = []
        self.visual_moments: List[VisualMoment] = []
        
    def parse(self, script_text: str) -> Dict:
        """Parse the complete script into cinematic moments"""
        lines = script_text.strip().split('\n')
        elements = []
        current_scene = None
        current_character = None
        expect_dialogue = False
        
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
                
            element = self._parse_line(line, i + 1)
            if element:
                elements.append(element)
                
                # Handle scene breaks
                if element.type == ElementType.SCENE_HEADING:
                    if current_scene:
                        self.scenes.append(current_scene)
                    
                    current_scene = self._create_scene_from_heading(element.content)
                    current_scene.elements = []
                
                elif current_scene:
                    current_scene.elements.append(element)
                    
                    # Track dialogue context
                    if element.type == ElementType.CHARACTER:
                        current_character = element.character
                        expect_dialogue = True
                        self._extract_character_info(element, lines, i)
                    elif element.type == ElementType.DIALOGUE and expect_dialogue:
                        # This is actual dialogue
                        element.character = current_character
                        expect_dialogue = False
                    else:
                        expect_dialogue = False
        
        # Add the last scene
        if current_scene:
            self.scenes.append(current_scene)
        
        # Generate visual moments from parsed elements
        self._generate_visual_moments(elements)
            
        return {
            "characters": self.characters,
            "scenes": self.scenes,
            "elements": elements,
            "visual_moments": self.visual_moments
        }
    
    def _parse_line(self, line: str, line_number: int) -> Optional[ScriptElement]:
        """Parse a single line and determine its type"""
        
        # Scene heading (INT./EXT.)
        if re.match(r'^\[?(INT\.|EXT\.)', line.upper()):
            return ScriptElement(
                type=ElementType.SCENE_HEADING,
                content=line.strip('[]'),
                line_number=line_number
            )
        
        # Character name (ALL CAPS, possibly with emotion)
        character_match = re.match(r'^([A-Z][A-Z\s]+)(?:\s*\(([^)]+)\))?$', line)
        if character_match and len(character_match.group(1).strip()) > 1:
            character_name = character_match.group(1).strip()
            emotion = character_match.group(2) if character_match.group(2) else None
            
            return ScriptElement(
                type=ElementType.CHARACTER,
                content=character_name,
                character=character_name,
                emotion=emotion,
                line_number=line_number
            )
        
        # Parenthetical
        if line.startswith('(') and line.endswith(')'):
            return ScriptElement(
                type=ElementType.PARENTHETICAL,
                content=line[1:-1],
                line_number=line_number
            )
        
        # Dialogue vs Action detection
        if line and not line.isupper() and not re.match(r'^\[?(INT\.|EXT\.)', line.upper()):
            # Check if this is an action line (stage direction)
            if self._is_action_line(line):
                return ScriptElement(
                    type=ElementType.ACTION,
                    content=line,
                    line_number=line_number
                )
            else:
                # This is dialogue
                return ScriptElement(
                    type=ElementType.DIALOGUE,
                    content=line,
                    line_number=line_number
                )
        
        return None
    
    def _create_scene_from_heading(self, heading: str) -> Scene:
        """Create a scene object from heading"""
        # Parse location and time from heading
        # Example: "INT. MOONLIT CLEARING – NIGHT"
        parts = heading.split('–') if '–' in heading else heading.split('-')
        
        location_part = parts[0].strip()
        time_part = parts[1].strip() if len(parts) > 1 else "UNKNOWN"
        
        # Remove INT./EXT. prefix
        location = re.sub(r'^(INT\.|EXT\.)\s*', '', location_part).strip()
        
        # Determine atmosphere from description
        atmosphere = self._determine_atmosphere(heading + " " + location)
        
        return Scene(
            heading=heading,
            location=location,
            time=time_part,
            atmosphere=atmosphere,
            elements=[]
        )
    
    def _extract_character_info(self, element: ScriptElement, lines: List[str], line_index: int):
        """Extract character information from context"""
        character_name = element.character
        
        if character_name not in self.characters:
            # Look for character description in nearby action lines
            description = ""
            physical_desc = ""
            
            # Check previous and next few lines for descriptions
            start = max(0, line_index - 3)
            end = min(len(lines), line_index + 10)
            
            for i in range(start, end):
                line = lines[i].strip().lower()
                if character_name.lower() in line:
                    # Extract age if mentioned
                    age_match = re.search(r'(\d+)', line)
                    age = int(age_match.group(1)) if age_match else None
                    
                    # Extract physical descriptions
                    if any(word in line for word in ['pale', 'dark', 'tall', 'short', 'eyes', 'hair']):
                        physical_desc += line + " "
                    
                    description += line + " "
            
            self.characters[character_name] = Character(
                name=character_name,
                age=self._extract_age_from_text(description),
                description=description.strip(),
                physical_description=physical_desc.strip(),
                voice_characteristics=self._determine_voice_characteristics(character_name, description)
            )
    
    def _extract_age_from_text(self, text: str) -> Optional[int]:
        """Extract age from character description"""
        age_match = re.search(r'about (\d+)', text)
        if not age_match:
            age_match = re.search(r'(\d+)', text)
        return int(age_match.group(1)) if age_match else None
    
    def _determine_voice_characteristics(self, character_name: str, description: str) -> str:
        """Determine voice characteristics based on character info"""
        characteristics = []
        
        if 'young' in description or any(str(age) in description for age in range(15, 25)):
            characteristics.append("youthful")
        
        if character_name.upper() == "LUCY":
            characteristics.append("feminine, concerned, brave")
        elif character_name.upper() == "ETHAN":
            characteristics.append("masculine, tormented, desperate")
        
        if 'scared' in description or 'frightened' in description:
            characteristics.append("fearful")
        
        if 'whisper' in description:
            characteristics.append("soft-spoken")
            
        if 'growl' in description:
            characteristics.append("rough, animalistic")
        
        return ", ".join(characteristics) if characteristics else "neutral"
    
    def _determine_atmosphere(self, scene_text: str) -> str:
        """Determine scene atmosphere from description"""
        scene_lower = scene_text.lower()
        
        atmospheres = []
        
        if any(word in scene_lower for word in ['night', 'dark', 'shadow', 'moonlight']):
            atmospheres.append("dark")
        
        if any(word in scene_lower for word in ['forest', 'clearing', 'trees']):
            atmospheres.append("natural")
            
        if any(word in scene_lower for word in ['moonlit', 'silver', 'pale']):
            atmospheres.append("mystical")
            
        if any(word in scene_lower for word in ['cold', 'still', 'silent']):
            atmospheres.append("eerie")
        
        return ", ".join(atmospheres) if atmospheres else "neutral"
    
    def _is_action_line(self, line: str) -> bool:
        """Determine if a line is an action/stage direction rather than dialogue"""
        
        line_lower = line.lower().strip()
        
        # Common action indicators
        action_indicators = [
            # Physical actions
            'doubles over', 'clutching', 'spine arches', 'muscles swelling',
            'fur bursts', 'hands twist', 'jaw elongates', 'throws his head back',
            'stumbles back', 'turns and sprints', 'branches whipping',
            'steps forward', 'takes a step back', 'avoiding her eyes',
            'breathing is uneven', 'trembling hand', 'slips from her grasp',
            
            # Sounds and effects
            'sickening crack', 'guttural growl', 'wet snap', 'bones cracking',
            'skin stretching', 'twig snaps', 'dull thud', 'howl becomes',
            
            # Descriptions of appearance/transformation
            'pupils shrink to slits', 'teeth lengthen', 'glistening fangs',
            'coarse black fur', 'nails like blackened steel', 'snarling muzzle',
            'face is pale', 'eyes sharp', 'shirt ripping apart',
            
            # Scene descriptions
            'silver moon hangs', 'bathing the forest', 'air is still',
            'breath fogs', 'narrow beam cutting', 'from the shadows',
            'moonlight', 'werewolf', 'no longer ethan', 'flashlight',
            
            # Camera/narrative directions
            'in the moonlight', 'behind her', 'chase begins',
            
            # Third person narrative
            'he looks up', 'she turns', 'lucy stands', 'ethan steps',
            'his face', 'her breath', 'his hands', 'her eyes'
        ]
        
        # Check for action indicators
        for indicator in action_indicators:
            if indicator in line_lower:
                return True
        
        # Check for third-person pronouns at start (common in stage directions)
        if re.match(r'^(he|she|his|her|ethan|lucy|the|a|an)\s', line_lower):
            return True
        
        # Check for descriptive sentences (usually actions, not dialogue)
        if any(word in line_lower for word in ['the ', 'a ', 'an ', 'his ', 'her ', 'its ']):
            # But exclude quoted speech
            if not (line.startswith('"') or line.endswith('"')):
                return True
        
        return False

    def _is_dialogue_context(self, line_number: int) -> bool:
        """Determine if current line is likely dialogue based on context"""
        # This is a simplified check - in practice, you'd track the previous element
        # For now, assume lines following character names are dialogue
        return True  # Simplified for this implementation
    
    def _generate_visual_moments(self, elements: List[ScriptElement]):
        """Generate visual moments for cinematic storytelling"""
        timestamp = 0.0
        character_states = {"LUCY": "normal", "ETHAN": "normal"}
        
        for element in elements:
            if element.type == ElementType.SCENE_HEADING:
                # Opening scene moment
                self.visual_moments.append(VisualMoment(
                    timestamp=timestamp,
                    description="Moonlit clearing scene establishment",
                    characters_present=[],
                    character_states=character_states.copy(),
                    action_type="scene_setting",
                    visual_focus="environment"
                ))
                timestamp += 3.0
                
            elif element.type == ElementType.ACTION:
                # Parse action descriptions for visual cues
                content_lower = element.content.lower()
                
                if "lucy" in content_lower and "flashlight" in content_lower:
                    character_states["LUCY"] = "searching_with_flashlight"
                    self.visual_moments.append(VisualMoment(
                        timestamp=timestamp,
                        description="Lucy searching with flashlight in the dark",
                        characters_present=["LUCY"],
                        character_states=character_states.copy(),
                        action_type="character_action",
                        visual_focus="lucy_flashlight"
                    ))
                    timestamp += 2.0
                
                elif "ethan" in content_lower and "shadows" in content_lower:
                    character_states["ETHAN"] = "emerging_from_shadows"
                    self.visual_moments.append(VisualMoment(
                        timestamp=timestamp,
                        description="Ethan emerging from the shadows, pale and trembling",
                        characters_present=["ETHAN", "LUCY"],
                        character_states=character_states.copy(),
                        action_type="character_entrance",
                        visual_focus="ethan_emergence"
                    ))
                    timestamp += 2.5
                
                elif "doubles over" in content_lower or "clutching" in content_lower:
                    character_states["ETHAN"] = "transformation_starting"
                    self.visual_moments.append(VisualMoment(
                        timestamp=timestamp,
                        description="Ethan doubles over in pain, transformation beginning",
                        characters_present=["ETHAN", "LUCY"],
                        character_states=character_states.copy(),
                        action_type="transformation_start",
                        visual_focus="ethan_pain"
                    ))
                    timestamp += 2.0
                
                elif "pupils shrink" in content_lower or "teeth lengthen" in content_lower:
                    character_states["ETHAN"] = "transformation_eyes_teeth"
                    self.visual_moments.append(VisualMoment(
                        timestamp=timestamp,
                        description="Close-up: Ethan's eyes turn predatory, fangs emerging",
                        characters_present=["ETHAN", "LUCY"],
                        character_states=character_states.copy(),
                        action_type="transformation_details",
                        visual_focus="ethan_face_transformation"
                    ))
                    timestamp += 2.0
                
                elif "spine arches" in content_lower or "muscles swelling" in content_lower:
                    character_states["ETHAN"] = "transformation_body"
                    self.visual_moments.append(VisualMoment(
                        timestamp=timestamp,
                        description="Ethan's body contorts, muscles expanding, shirt ripping",
                        characters_present=["ETHAN", "LUCY"],
                        character_states=character_states.copy(),
                        action_type="transformation_body",
                        visual_focus="ethan_body_transformation"
                    ))
                    timestamp += 3.0
                
                elif "black fur" in content_lower or "claws" in content_lower:
                    character_states["ETHAN"] = "transformation_fur_claws"
                    self.visual_moments.append(VisualMoment(
                        timestamp=timestamp,
                        description="Fur erupts from Ethan's skin, hands become claws",
                        characters_present=["ETHAN", "LUCY"],
                        character_states=character_states.copy(),
                        action_type="transformation_fur",
                        visual_focus="ethan_fur_claws"
                    ))
                    timestamp += 2.5
                
                elif "jaw elongates" in content_lower or "muzzle" in content_lower:
                    character_states["ETHAN"] = "transformation_muzzle"
                    self.visual_moments.append(VisualMoment(
                        timestamp=timestamp,
                        description="Ethan's jaw extends into a wolf muzzle with violent snapping sounds",
                        characters_present=["ETHAN", "LUCY"],
                        character_states=character_states.copy(),
                        action_type="transformation_muzzle",
                        visual_focus="ethan_muzzle_formation"
                    ))
                    timestamp += 2.5
                
                elif "werewolf" in content_lower and "howl" in content_lower:
                    character_states["ETHAN"] = "full_werewolf"
                    character_states["LUCY"] = "terrified"
                    self.visual_moments.append(VisualMoment(
                        timestamp=timestamp,
                        description="The werewolf throws back its head and howls at the moon",
                        characters_present=["ETHAN", "LUCY"],
                        character_states=character_states.copy(),
                        action_type="transformation_complete",
                        visual_focus="werewolf_howling"
                    ))
                    timestamp += 3.0
                
                elif "sprints" in content_lower or "chase begins" in content_lower:
                    character_states["LUCY"] = "running_away"
                    self.visual_moments.append(VisualMoment(
                        timestamp=timestamp,
                        description="Lucy runs through the forest as the werewolf gives chase",
                        characters_present=["ETHAN", "LUCY"],
                        character_states=character_states.copy(),
                        action_type="chase_sequence",
                        visual_focus="lucy_running"
                    ))
                    timestamp += 4.0
            
            elif element.type == ElementType.DIALOGUE and hasattr(element, 'character') and element.character:
                # Add dialogue moments with appropriate character states
                self.visual_moments.append(VisualMoment(
                    timestamp=timestamp,
                    description=f"{element.character} speaking: {element.content[:50]}...",
                    characters_present=[element.character],
                    character_states=character_states.copy(),
                    action_type="dialogue",
                    visual_focus=f"{element.character.lower()}_speaking"
                ))
                
                # Adjust timestamp based on dialogue length
                words = len(element.content.split())
                timestamp += max(2.0, words * 0.3)  # Roughly 200 words per minute