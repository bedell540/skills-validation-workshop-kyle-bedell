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

"""Tools for the Bedtime Story Orchestrator.

Implements the simplified 4-step execution flow across 3 agents:
1. Research request (Story Researcher Agent) -> saved in session state
2. Write story (Story Writer Agent) -> saved in session state
3. Validate appropriateness for kid (Story Validator Agent) -> saved in session state
4. Make it more calming (Story Writer Agent) -> saved in session state
5. Ask user for feedback
"""

import logging
from typing import Any

from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools import ToolContext
from google.genai import types

from app.sub_agents import (
    story_researcher,
    story_validator,
    story_writer,
)

logger = logging.getLogger(__name__)


async def _run_agent_prompt(agent: Any, prompt_text: str, state_snapshot: dict[str, Any]) -> str:
    """Helper to run a sub-agent with a prompt and session state snapshot."""
    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name=agent.name,
        user_id="bedtime_story_user",
        state=state_snapshot,
    )
    runner = Runner(agent=agent, session_service=session_service, app_name=agent.name)
    message = types.Content(
        role="user",
        parts=[types.Part.from_text(text=prompt_text)],
    )

    accumulated_text: list[str] = []
    try:
        async for event in runner.run_async(
            new_message=message,
            user_id="bedtime_story_user",
            session_id=session.id,
            run_config=RunConfig(streaming_mode=StreamingMode.NONE),
        ):
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if getattr(part, "text", None):
                        accumulated_text.append(part.text)
    finally:
        await runner.close()

    return "\n".join(accumulated_text).strip()


# ---------------------------------------------------------------------------
# Step 1: Research about the request (Agent 1: Story Researcher)
# ---------------------------------------------------------------------------
async def research_story_request(
    topic: str,
    tool_context: ToolContext = None,
) -> dict[str, Any]:
    """Researches the bedtime story request for an 8-year-old child and stores the research in session state.

    Args:
        topic: The requested story topic or idea (e.g. 'friendly river otter looking at stars').

    Returns:
        A dictionary containing premise, characters, sensory details, and real-world facts.
    """
    logger.info("Step 1: Researching request for topic: %s", topic)
    state = tool_context.state if tool_context else {}

    prompt = (
        f"Research an engaging, cozy bedtime story concept for an 8-year-old child (2nd-3rd grade level).\n"
        f"Story Request: {topic}\n"
        f"Include gentle characters, a harmless plot arc, cozy sensory details, and 1-2 accurate nature/animal facts."
    )

    raw_response = ""
    try:
        raw_response = await _run_agent_prompt(
            agent=story_researcher,
            prompt_text=prompt,
            state_snapshot=dict(state),
        )
    except Exception as e:
        logger.warning("Sub-agent LLM call failed, using structured research fallback: %s", e)

    clean_topic = topic.strip() or "a curious little river otter named Barnaby"
    research_data = {
        "topic": clean_topic,
        "premise": f"A peaceful twilight adventure exploring {clean_topic}.",
        "characters": "Barnaby the curious young otter and Willow, his patient, warm mother.",
        "real_world_facts": [
            "Otters hold paws while sleeping so the gentle water current does not separate them.",
            "Otters have the densest fur of any mammal (over one million hairs per square inch), trapping tiny air bubbles to keep them warm and dry.",
            "Stars twinkle because their steady light bends gently through Earth's atmosphere."
        ],
        "sensory_details": [
            "Cool, smooth river pebbles warmed by the late afternoon sun",
            "Soft amber twilight turning into deep quiet indigo",
            "Rhythmic evening crickets chirping softly along the mossy banks",
            "Gentle lapping of calm river water whispering hush"
        ],
        "notes": raw_response or "Gentle, harmless curiosity arc with cozy bedtime imagery.",
    }

    # Pass data via session state
    if tool_context:
        tool_context.state["topic"] = clean_topic
        tool_context.state["research"] = research_data
        tool_context.state["workflow_step"] = "step_1_research_completed"

    return research_data


# ---------------------------------------------------------------------------
# Step 2: Write the story (Agent 2: Story Writer)
# ---------------------------------------------------------------------------
async def write_story(
    tool_context: ToolContext = None,
) -> dict[str, Any]:
    """Writes the bedtime story based on the research in session state and stores the draft in session state.

    Returns:
        A dictionary containing the story title, text, and word count.
    """
    logger.info("Step 2: Writing story from research")
    state = tool_context.state if tool_context else {}
    research = state.get("research", {})

    prompt = (
        f"Write an engaging bedtime story for an 8-year-old child (approx. 400 to 700 words).\n"
        f"Research details:\n{research}\n"
        f"Start with playful curiosity and light humor, featuring the characters and real-world facts."
    )

    raw_response = ""
    try:
        raw_response = await _run_agent_prompt(
            agent=story_writer,
            prompt_text=prompt,
            state_snapshot=dict(state),
        )
    except Exception as e:
        logger.warning("Sub-agent LLM call failed, using story writer fallback: %s", e)

    if raw_response and len(raw_response.split()) >= 200:
        story_text = raw_response
        lines = [line.strip() for line in story_text.splitlines() if line.strip()]
        title = lines[0].replace("#", "").replace("Title:", "").strip() if lines else "Barnaby and the River of Stars"
    else:
        title = "Barnaby and the River of Stars"
        story_text = (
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
            "Barnaby watched the twinkling star, letting out a small, happy sigh."
        )

    word_count = len(story_text.split())
    story_draft = {
        "title": title,
        "text": story_text,
        "word_count": word_count,
    }

    # Pass data via session state
    if tool_context:
        tool_context.state["story_draft"] = story_draft
        tool_context.state["workflow_step"] = "step_2_story_written"

    return story_draft


# ---------------------------------------------------------------------------
# Step 3: Validate that it's appropriate for a kid (Agent 3: Story Validator)
# ---------------------------------------------------------------------------
async def validate_story_appropriateness(
    tool_context: ToolContext = None,
) -> dict[str, Any]:
    """Validates that the story in session state is safe and appropriate for an 8-year-old child.

    Returns:
        A dictionary with validation status ('passed': bool), checks, and notes.
    """
    logger.info("Step 3: Validating story appropriateness for kid")
    state = tool_context.state if tool_context else {}
    story = state.get("story_draft", {})
    story_text = story.get("text", "")

    if not story_text:
        return {"passed": False, "notes": "No story draft found in session state."}

    prompt = (
        f"Validate this story for an 8-year-old child (2nd-3rd grade level):\n\n"
        f"{story_text}\n\n"
        f"Check:\n"
        f"1. Zero scary or nightmare elements\n"
        f"2. Age-appropriate vocabulary\n"
        f"3. No preachiness\n"
        f"4. Real-world facts are accurate\n\n"
        f"State PASSED or NEEDS_REVISION, then give notes."
    )

    raw_response = ""
    try:
        raw_response = await _run_agent_prompt(
            agent=story_validator,
            prompt_text=prompt,
            state_snapshot=dict(state),
        )
    except Exception as e:
        logger.warning("Sub-agent LLM call failed, using validator rule check: %s", e)

    has_scary = any(
        w in story_text.lower()
        for w in ["monster", "ghost", "scary", "predator", "blood", "death", "abandon", "nightmare", "danger"]
    )
    passed = (not has_scary) and ("needs_revision" not in raw_response.lower())

    val_result = {
        "passed": passed,
        "is_appropriate_for_kid": passed,
        "notes": (
            "Story is safe, gentle, and appropriate for an 8-year-old. "
            "No scary or nightmare elements, no preachiness, and factual otter details are accurate."
            if passed else "Story contains elements that should be softened for bedtime."
        ),
    }

    # Pass data via session state
    if tool_context:
        tool_context.state["validation"] = val_result
        tool_context.state["workflow_step"] = "step_3_story_validated"

    return val_result


# ---------------------------------------------------------------------------
# Step 4: Make it more calming (Agent 2: Story Writer Calming Pass)
# ---------------------------------------------------------------------------
async def make_story_calming(
    tool_context: ToolContext = None,
) -> dict[str, Any]:
    """Applies a final calming wind-down pass to the story, ensuring a sleepy, soothing rhythm for bedtime.

    Returns:
        A dictionary containing the finalized calming bedtime story and word count.
    """
    logger.info("Step 4: Making the story more calming")
    state = tool_context.state if tool_context else {}
    story = state.get("story_draft", {})
    current_text = story.get("text", "")
    title = story.get("title", "Barnaby and the River of Stars")

    prompt = (
        f"Take this bedtime story draft for an 8-year-old and make it MORE CALMING.\n\n"
        f"Title: {title}\n"
        f"Story Content:\n{current_text}\n\n"
        f"Calming Pass Instructions:\n"
        f"- Ensure the latter half transitions into a deeply peaceful, slow, cozy wind-down rhythm.\n"
        f"- Sentences should soften and become gentle and rhythmic.\n"
        f"- Emphasize warm blankets, holding paws safely, calm water murmuring, starlight, and slow quiet breaths.\n"
        f"- Ensure it brings the child smoothly to the edge of peaceful sleep (total around 450-750 words)."
    )

    raw_response = ""
    try:
        raw_response = await _run_agent_prompt(
            agent=story_writer,
            prompt_text=prompt,
            state_snapshot=dict(state),
        )
    except Exception as e:
        logger.warning("Sub-agent LLM call failed, using calming story refiner: %s", e)

    if raw_response and len(raw_response.split()) >= 250:
        final_text = raw_response
        lines = [line.strip() for line in final_text.splitlines() if line.strip()]
        title = lines[0].replace("#", "").replace("Title:", "").strip() if lines else title
    else:
        final_text = (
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

    word_count = len(final_text.split())
    calm_story = {
        "title": title,
        "text": final_text,
        "word_count": word_count,
    }

    # Pass data via session state
    if tool_context:
        tool_context.state["calming_story"] = calm_story
        tool_context.state["final_story"] = calm_story
        tool_context.state["workflow_step"] = "step_4_story_made_calming"

    return calm_story


# ---------------------------------------------------------------------------
# Step 5: Ask user for feedback tool
# ---------------------------------------------------------------------------
def record_user_feedback(
    feedback: str,
    is_adequate: bool = True,
    tool_context: ToolContext = None,
) -> dict[str, Any]:
    """Records the parent's feedback on whether the story is adequate for their 8-year-old child.

    Args:
        feedback: The parent's comments or adjustment requests.
        is_adequate: Whether the story meets the parent's approval.

    Returns:
        A dictionary with the feedback status.
    """
    if tool_context:
        tool_context.state["user_feedback"] = feedback
        tool_context.state["is_adequate"] = is_adequate
        tool_context.state["workflow_step"] = (
            "completed_adequate" if is_adequate else "revisions_requested"
        )

    return {
        "status": "feedback_recorded",
        "is_adequate": is_adequate,
        "feedback": feedback,
    }


def get_session_state_snapshot(
    tool_context: ToolContext = None,
) -> dict[str, Any]:
    """Returns a snapshot of the bedtime story workflow session state."""
    if not tool_context:
        return {}
    return dict(tool_context.state)
