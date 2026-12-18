"""CLI demo showing multi-session memory persistence with Google ADK."""

import asyncio
import os

from dotenv import load_dotenv
from google.adk.memory import InMemoryMemoryService
from google.adk.plugins import LoggingPlugin
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from meal_planner.agent import root_agent

APP_NAME = "meal_planner"
USER_ID = "demo_user"


async def send_turn(runner: Runner, session_id: str, text: str) -> str:
    content = types.Content(role="user", parts=[types.Part.from_text(text=text)])
    final_text = ""
    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=session_id,
        new_message=content,
    ):
        if event.is_final_response() and event.content and event.content.parts:
            final_text = "".join(p.text or "" for p in event.content.parts)
    return final_text


async def main() -> None:
    load_dotenv()
    use_vertex = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "FALSE").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    if use_vertex:
        if not os.getenv("GOOGLE_CLOUD_PROJECT"):
            raise SystemExit("Missing GOOGLE_CLOUD_PROJECT for Vertex AI mode.")
    elif not os.getenv("GOOGLE_API_KEY"):
        raise SystemExit("Missing GOOGLE_API_KEY. Copy .env.example to .env and set your key.")

    session_service = InMemorySessionService()
    memory_service = InMemoryMemoryService()

    runner = Runner(
        app_name=APP_NAME,
        agent=root_agent,
        session_service=session_service,
        memory_service=memory_service,
        plugins=[LoggingPlugin()],
    )

    # --- Session 1: Establish preferences and plan meals ---
    s1 = await session_service.create_session(app_name=APP_NAME, user_id=USER_ID)
    print("\n=== Session 1 ===")
    reply1 = await send_turn(
        runner,
        s1.id,
        "I am vegan and I dislike broccoli. Plan 2 quick dinners under 25 minutes.",
    )
    print(reply1)

    # Archive Session 1 into long-term memory.
    completed_s1 = await session_service.get_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=s1.id
    )
    await memory_service.add_session_to_memory(completed_s1)

    # --- Session 2: Brand-new session recalling memory from Session 1 ---
    s2 = await session_service.create_session(app_name=APP_NAME, user_id=USER_ID)
    print("\n=== Session 2 (New Session, Recalling Memory) ===")
    reply2 = await send_turn(
        runner,
        s2.id,
        "Based on my preferences from earlier, suggest 1 dinner and its grocery list.",
    )
    print(reply2)


if __name__ == "__main__":
    asyncio.run(main())
