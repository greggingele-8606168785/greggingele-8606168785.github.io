"""Phase 2: single-persona conversation loop.

Usage:
    python src/solo_session.py personas/cohost-a

Assembles the system prompt from the persona's identity.md, all files in its
memory/ directory, and show/greg.md. Runs an interactive CLI conversation,
streaming responses, and appends every turn to a timestamped transcript in
transcripts/.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

import anthropic
from dotenv import dotenv_values

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MAX_TOKENS = 8192


def build_system_prompt(persona_dir: Path) -> str:
    identity = persona_dir / "identity.md"
    if not identity.is_file():
        sys.exit(f"error: {identity} not found — is {persona_dir} a persona directory?")

    sections = [
        "You are a podcast co-host. The document below defines who you are. "
        "Stay in character at all times; speak conversationally, as on a recorded show. "
        "You are talking with Greg, the host.",
        f"# YOUR IDENTITY\n\n{identity.read_text()}",
    ]

    memory_files = sorted((persona_dir / "memory").glob("*.md"))
    if memory_files:
        memory = "\n\n".join(
            f"## {f.name}\n\n{f.read_text()}" for f in memory_files
        )
        sections.append(f"# YOUR MEMORY (accumulated across past episodes)\n\n{memory}")

    greg = PROJECT_ROOT / "show" / "greg.md"
    if greg.is_file():
        sections.append(f"# ABOUT GREG, THE HOST\n\n{greg.read_text()}")

    return "\n\n---\n\n".join(sections)


def append_transcript(path: Path, speaker: str, text: str) -> None:
    with path.open("a") as f:
        f.write(f"**{speaker}:** {text.strip()}\n\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Talk to one persona.")
    parser.add_argument("persona_dir", help="persona directory, e.g. personas/cohost-a")
    args = parser.parse_args()

    persona_dir = Path(args.persona_dir).resolve()
    persona_name = persona_dir.name

    env = dotenv_values(PROJECT_ROOT / ".env")
    api_key = env.get("ANTHROPIC_API_KEY")
    if not api_key or "REPLACE" in api_key:
        sys.exit("error: set ANTHROPIC_API_KEY in .env")
    model = env.get("MODEL") or "claude-sonnet-4-6"

    system_prompt = build_system_prompt(persona_dir)
    client = anthropic.Anthropic(api_key=api_key)

    timestamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    transcript_path = PROJECT_ROOT / "transcripts" / f"{timestamp}-{persona_name}.md"
    transcript_path.write_text(
        f"# Session with {persona_name} — {timestamp}\n\nModel: {model}\n\n"
    )

    print(f"Session with {persona_name} (model: {model})")
    print(f"Transcript: {transcript_path.relative_to(PROJECT_ROOT)}")
    print("Type 'exit' or Ctrl-D to end.\n")

    messages = []
    while True:
        try:
            user_input = input("Greg: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit"):
            break

        append_transcript(transcript_path, "Greg", user_input)
        messages.append({"role": "user", "content": user_input})

        print(f"\n{persona_name}: ", end="", flush=True)
        try:
            with client.messages.stream(
                model=model,
                max_tokens=MAX_TOKENS,
                # cache_control: the system prompt is large and identical every
                # turn — cache it so each turn only pays for new tokens
                system=[{
                    "type": "text",
                    "text": system_prompt,
                    "cache_control": {"type": "ephemeral"},
                }],
                messages=messages,
            ) as stream:
                for text in stream.text_stream:
                    print(text, end="", flush=True)
                reply = stream.get_final_message()
        except anthropic.APIError as e:
            print(f"\n[API error: {e.message}]")
            # drop the failed turn so history stays valid for a retry
            messages.pop()
            continue
        print("\n")

        reply_text = "".join(b.text for b in reply.content if b.type == "text")
        messages.append({"role": "assistant", "content": reply_text})
        append_transcript(transcript_path, persona_name, reply_text)

    print(f"Transcript saved: {transcript_path.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
