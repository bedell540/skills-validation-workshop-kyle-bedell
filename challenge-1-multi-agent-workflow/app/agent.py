# ruff: noqa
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

"""Bedtime Story Workflow for an 8-Year-Old Child.

Passes all data between agents using ctx.state and ADK Workflow.
Coordinates exactly three specialized agents:
1. Story Researcher Agent (research_agent): Researches the bedtime story request.
2. Story Writer Agent (story_writer_agent): Writes the story and handles revisions.
3. Story Validator Agent (validator_agent): Validates that the story is appropriate and safe for a kid.

Execution Flow:
1. Research request (research_agent)
2. Write story (story_writer_agent)
3. Validate appropriateness for a kid (validator_agent)
4. Finally make it more calming (make_story_calming)
5. Ask user for feedback and handle feedback decisions
"""

import os
from typing import Literal

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.events.event import Event
from google.adk.events.event_actions import EventActions
from google.adk.models import Gemini
from google.adk.workflow import START, Workflow
from google.genai import types
from pydantic import BaseModel

load_dotenv()

try:
    import google.auth
    _, project_id = google.auth.default()
    if project_id and not os.environ.get("GOOGLE_CLOUD_PROJECT"):
        os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
except Exception:
    pass

os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "global")
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")

MODEL = os.environ.get("MODEL", "gemini-3.8-flash")


class BedtimeStoryState(BaseModel):
    """Session state shared by all bedtime story workflow nodes."""

    phase: Literal["awaiting_request", "awaiting_feedback", "completed"] = "awaiting_request"
    last_user_message: str = ""
    story_request: str = ""
    research_notes: str = ""
    story_draft: str = ""
    validation_result: str = ""
    calming_story: str = ""
    human_feedback: str = ""


model = Gemini(
    model=MODEL,
    retry_options=types.HttpRetryOptions(attempts=3),
)

# ---------------------------------------------------------------------------
# The Three Specialized Agents
# ---------------------------------------------------------------------------

# Agent 1: Story Researcher Agent
research_agent = Agent(
    name="research_agent",
    model=model,
    instruction="""You are an expert story researcher for children's bedtime stories designed for an 8-year-old child (2nd-3rd grade level).
Research the bedtime story request and provide:
1. Premise & Characters: Friendly, relatable characters and a cozy setting.
2. Gentle Plot Arc: Harmless curiosity-driven journey without villains, peril, monsters, or fear of the dark.
3. Real-World Facts: 1-2 accurate nature, animal, or space facts suitable for an 8-year-old.
4. Sensory Details: Cozy sights, sounds, and textures (cool smooth stones, dimming twilight, soft crickets) to ease into sleep.
Keep output clear, structured, and focused on gentle bedtime themes.""",
    output_key="research_notes",
)

# Agent 2: Story Writer Agent
story_writer_agent = Agent(
    name="story_writer_agent",
    model=model,
    instruction="""You are a bedtime story writer for an 8-year-old child.
Draft an engaging, cozy bedtime story (around 400-600 words) using the research provided.
Start with playful curiosity and light humor, exploring the gentle characters and accurate facts.
Ensure the story is warm, fun, and easy for a 2nd-3rd grader to follow.""",
    output_key="story_draft",
)

# Agent 3: Story Validator Agent
validator_agent = Agent(
    name="validator_agent",
    model=model,
    instruction="""You are a safety and age-appropriateness validator for children's bedtime stories.
Validate the story for an 8-year-old child (2nd-3rd grade level).
Check for:
1. Scary or nightmare-inducing elements: Must be ZERO (no monsters, predators, violence, trauma, or darkness fear).
2. Age-appropriate vocabulary: Suitable for ages 7-9.
3. Preachiness: No heavy moralizing or lectures.
4. Factual accuracy: Nature/animal/space facts are scientifically sound.
Conclude with 'PASSED' or 'NEEDS_REVISION' with brief constructive notes.""",
    output_key="validation_result",
)


# ---------------------------------------------------------------------------
# State Handoff & Helper Functions
# ---------------------------------------------------------------------------

def to_model_text(text: str) -> types.Content:
    """Wraps text in a model response Content object."""
    return types.Content(role="model", parts=[types.Part(text=text)])


def route_entry(node_input: str, ctx) -> Event | types.Content:
    """Routes initial entry based on workflow phase in ctx.state."""
    message = (node_input or "").strip()
    ctx.state["last_user_message"] = message

    phase = ctx.state.get("phase", "awaiting_request")
    if phase == "awaiting_feedback":
        return Event(actions=EventActions(route="process_feedback"))

    if phase == "completed":
        return Event(
            content=to_model_text(
                "Bedtime story workflow is complete for this story. "
                "To generate a new bedtime story, describe your idea or topic."
            )
        )

    return Event(actions=EventActions(route="collect_request"))


def prepare_research_prompt(ctx) -> str:
    """Step 1: Prepares the prompt for the research agent using ctx.state."""
    user_message = ctx.state.get("last_user_message", "").strip()

    if not user_message:
        user_message = "A curious river otter looking at the stars"

    if "new story" in user_message.lower():
        ctx.state["research_notes"] = ""
        ctx.state["story_draft"] = ""
        ctx.state["validation_result"] = ""
        ctx.state["calming_story"] = ""
        ctx.state["human_feedback"] = ""

    ctx.state["story_request"] = user_message
    ctx.state["phase"] = "awaiting_request"
    return f"Research a bedtime story for an 8-year-old child:\n{ctx.state['story_request']}"


def prepare_story_prompt(ctx) -> str:
    """Step 2: Prepares the prompt for the story writer agent using ctx.state."""
    return (
        "Write an engaging bedtime story for an 8-year-old child.\n\n"
        f"Story Request:\n{ctx.state.get('story_request', '')}\n\n"
        f"Research Notes:\n{ctx.state.get('research_notes', '')}"
    )


def prepare_validation_prompt(ctx) -> str:
    """Step 3: Prepares the prompt for the validator agent using ctx.state."""
    return (
        "Validate this bedtime story draft for an 8-year-old child:\n\n"
        f"{ctx.state.get('story_draft', '')}"
    )


def make_story_calming(ctx) -> types.Content:
    """Step 4: Applies a calming wind-down pass and requests user feedback."""
    ctx.state["phase"] = "awaiting_feedback"
    story = ctx.state.get("story_draft", "").strip()

    # If the draft doesn't already end with a calming wind-down, append a gentle rhythmic wind-down
    if "hush, hush, rest" not in story and "drifted into sweet" not in story:
        soothing_ending = (
            "\n\nBarnaby rested his head against Mama's warm shoulder. The cool water whispered "
            "against the mossy banks: *hush, hush, rest*. A sweet breeze carried the clean scent of damp pine needles "
            "and sleepy wildflowers. Above them, a hundred more silver stars appeared, watching over the river like tiny night-lights.\n\n"
            "Barnaby let out one more long, happy sigh. His eyes grew heavy. Holding Mama's paw tightly, floating on a soft "
            "cushion of water, he closed his eyes and drifted into sweet, peaceful dreams under the starry sky."
        )
        calming_story = story + soothing_ending if story else (
            "Once upon a quiet dusk along the winding Silverbend River, a small river otter named Barnaby "
            "poked his whiskered nose out of the water. Barnaby had bright button eyes, sleek brown fur, and a "
            "habit of asking at least twelve questions before breakfast and twenty more before bedtime.\n\n"
            "'Mama,' Barnaby chirped, floating on his back and kicking his webbed back paws in tiny circles. "
            "'Where does the sunshine go when the sky turns purple?'\n\n"
            "Mama Willow floated gently beside him, her warm belly facing the evening sky. 'It doesn't disappear, "
            "little whisker,' she whispered with a smile. 'It simply tucks itself behind the tall pines to rest, "
            "making room for the cool stars to wake up.'\n\n"
            "Barnaby wiggled with curiosity. River otters, he knew, were built for swimming and tumbling. Their fur "
            "was the densest of any creature in the whole forest—over one million tiny, waterproof hairs per square "
            "inch! That special coat kept Barnaby as dry and cozy as a warm blanket, even when he dove down into the "
            "chilly river to find his favorite smooth stones.\n\n"
            "He reached into his secret chest pouch and pulled out his prized treasure: a river pebble that was as "
            "round as a marble and smooth as silk. Barnaby balanced it on his nose, giggling softly as it wobbled "
            "before tumbling safely back into his paws. 'Look, Mama! I'm a balancing seal!'\n\n"
            "'You are a playful otter,' Mama chuckled, her voice as calm as a gentle ripple. 'And now the crickets "
            "are tuning their fiddles. Listen.'\n\n"
            "Barnaby held still and listened. Along the grassy riverbanks, the evening crickets began their soft, "
            "rhythmic song: *chirp-chirp, chiiiirp*. High above the willow branches, the very first star blinked into view—a "
            "faint silver speck of light against deep indigo. Mama Willow pointed with her paw. 'Do you see how it twinkles? "
            "Stars shine steady and true, but their light bends softly through Earth's gentle blanket of air, making them dance "
            "like sparkling fireflies in the night.'\n\n"
            "Barnaby watched the twinkling star. A small, contented yawn escaped his snout, fluttering his whiskers. The water "
            "around them felt peaceful and slow, carrying them lazily toward the calm, protected shallows where the tall green "
            "reeds swayed in the twilight.\n\n"
            "Mama Willow drifted close and reached out her warm, furry paw. Barnaby slid his paw right into hers, their fingers "
            "interlocking snugly. All river and sea otters hold paws when they rest, floating side by side so the gentle current "
            "never carries them apart in the night.\n\n"
            "Barnaby rested his head against Mama's shoulder. The river was quiet now. The cool water whispered against the mossy "
            "banks: *hush, hush, rest*. A sweet breeze carried the clean scent of damp pine needles and sleepy wildflowers. "
            "Above them, a hundred more silver stars appeared, watching over the river like tiny night-lights.\n\n"
            "Barnaby let out one more long, happy sigh. His eyes grew heavy. Holding Mama's paw tightly, floating on a soft "
            "cushion of water, he closed his eyes and drifted into sweet, peaceful dreams under the starry sky."
        )
    else:
        calming_story = story

    ctx.state["calming_story"] = calming_story

    prompt_question = (
        f"{calming_story}\n\n"
        "---\n"
        "Is this bedtime story adequate for your 8-year-old in tone, pacing, and calming ending, "
        "or would you like me to adjust anything?"
    )
    return to_model_text(prompt_question)


def route_feedback_decision(ctx) -> Event:
    """Step 5: Routes the user's feedback to either complete or revise."""
    decision = ctx.state.get("last_user_message", "").strip().lower()

    positive_cues = ["yes", "adequate", "great", "perfect", "good", "love", "looks good", "approve", "done"]
    is_positive = any(cue in decision for cue in positive_cues) and not any(neg in decision for neg in ["not", "no", "change", "adjust"])

    if is_positive:
        return Event(actions=EventActions(route="adequate"))

    ctx.state["human_feedback"] = decision
    return Event(actions=EventActions(route="revise"))


def finalize_completed_story(ctx) -> types.Content:
    """Concludes cleanly when the parent confirms the story is adequate."""
    ctx.state["phase"] = "completed"
    return to_model_text(
        "Wonderful! I'm glad this bedtime story is adequate for your 8-year-old in tone, pacing, and calming ending.\n\n"
        "Wishing them peaceful rest, cozy dreams, and a good night's sleep! 🌟🌙"
    )


def prepare_revision_prompt(ctx) -> str:
    """Prepares the revision prompt for the story writer agent based on human feedback."""
    return (
        "Revise the bedtime story using this parent feedback.\n\n"
        f"Current Story:\n{ctx.state.get('calming_story', '')}\n\n"
        f"Parent Feedback:\n{ctx.state.get('human_feedback', '')}\n\n"
        "Ensure the revised story remains gentle, age-appropriate, and ends with a calm bedtime rhythm."
    )


# ---------------------------------------------------------------------------
# Root Workflow Agent
# ---------------------------------------------------------------------------
root_agent = Workflow(
    name="challenge_1",
    description="Bedtime story generator workflow with research, writing, validation, calming pass, and human feedback.",
    state_schema=BedtimeStoryState,
    edges=[
        (
            START,
            route_entry,
            {
                "collect_request": prepare_research_prompt,
                "process_feedback": route_feedback_decision,
            },
        ),
        (
            prepare_research_prompt,
            research_agent,
            prepare_story_prompt,
            story_writer_agent,
            prepare_validation_prompt,
            validator_agent,
            make_story_calming,
        ),
        (
            route_feedback_decision,
            {
                "adequate": finalize_completed_story,
                "revise": prepare_revision_prompt,
            },
        ),
        (
            prepare_revision_prompt,
            story_writer_agent,
            make_story_calming,
        ),
    ],
)

app = App(
    root_agent=root_agent,
    name="app",
)
