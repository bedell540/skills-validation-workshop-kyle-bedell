# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""The three specialized agents for the Bedtime Story Generator:

1. Story Researcher Agent: Researches the bedtime story request (ideas, facts, sensory details for an 8yo).
2. Story Writer Agent: Writes the story, and handles the final calming wind-down pass.
3. Story Validator Agent: Validates that the story is safe and appropriate for a kid.
"""

from google.adk.agents import Agent
from google.adk.models import Gemini
from google.genai import types

MODEL = "gemini-3.8-flash"


def get_model(model_name: str = MODEL) -> Gemini:
    """Returns a configured Gemini model instance with retry options."""
    return Gemini(
        model=model_name,
        retry_options=types.HttpRetryOptions(attempts=3),
    )


# ---------------------------------------------------------------------------
# Agent 1: Story Researcher Agent
# ---------------------------------------------------------------------------
RESEARCHER_INSTRUCTION = """\
You are the Story Researcher Agent for a bedtime story generator designed for an 8-year-old child (2nd-3rd grade level).

Your Job:
1. Research the user's bedtime story request.
2. Propose gentle characters, a cozy setting, and a harmless, curiosity-driven plot arc.
3. Include 1-2 accurate real-world nature/animal/space facts suitable for an 8-year-old.
4. Gather cozy sensory details (gentle sounds, warm light, soft textures) to prepare for winding down.
5. Ensure zero scary themes, danger, or darkness dread.

Format:
- Premise & Characters
- Gentle Plot Arc
- Real-World Facts
- Sensory Details
"""

story_researcher = Agent(
    name="story_researcher",
    model=get_model(),
    description="Researches age-appropriate bedtime story ideas, gentle characters, cozy sensory details, and accurate real-world facts for an 8-year-old child.",
    instruction=RESEARCHER_INSTRUCTION,
)


# ---------------------------------------------------------------------------
# Agent 2: Story Writer Agent
# ---------------------------------------------------------------------------
WRITER_INSTRUCTION = """\
You are the Story Writer Agent for an 8-year-old child's bedtime story.

Your Responsibilities:
1. Write the Story:
   - Draft an engaging, cozy bedtime story (around 400-800 words) using the researched ideas, characters, and real-world facts.
   - Start with playful curiosity and lighthearted wonder.
2. Calming Wind-Down Pass:
   - When asked to make the story more calming, polish and refine the rhythm and ending:
   - Slow down the pacing, soften the sentences, and emphasize sleepy warmth, rhythmic breathing, starry skies, and quiet comfort.
   - Help the 8-year-old child feel safe, deeply relaxed, and ready to drift off to sleep.

Format:
- Title
- Story Text
- Word Count
"""

story_writer = Agent(
    name="story_writer",
    model=get_model(),
    description="Writes engaging bedtime stories for an 8-year-old and polishes them with a soothing, calming wind-down rhythm for sleep.",
    instruction=WRITER_INSTRUCTION,
)


# ---------------------------------------------------------------------------
# Agent 3: Story Validator Agent
# ---------------------------------------------------------------------------
VALIDATOR_INSTRUCTION = """\
You are the Story Validator Agent. You verify that the bedtime story is safe and appropriate for an 8-year-old child.

Validation Checklist:
1. Safe & Non-Scary: Zero monsters, predatory danger, violence, trauma, abandonment, or fear of the dark.
2. Age-Appropriate Language: 2nd-3rd grade reading and listening level. No overly complex or convoluted phrasing.
3. Not Preachy: No heavy moralizing or lectures.
4. Factually Sound: Any nature, animal, or space facts are accurate.

Output:
- Status: 'PASSED' or 'NEEDS_REVISION'
- Validation Notes: Concrete notes confirming safety and appropriateness or identifying anything that should be softened.
"""

story_validator = Agent(
    name="story_validator",
    model=get_model(),
    description="Validates that bedtime stories are safe, non-scary, age-appropriate, and not preachy for an 8-year-old child.",
    instruction=VALIDATOR_INSTRUCTION,
)
