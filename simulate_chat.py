"""Terminal chat simulator: test the agent and tools without a phone.

Run:  python simulate_chat.py
Commands:  /reset  clear memory,  /phone <number>  switch customer,  exit  quit
"""

import logging
import sys

from agent import chat_with_agent, reset_session

DEFAULT_PHONE = "201000000000"


def main() -> None:
    """Run the interactive loop."""
    logging.basicConfig(level=logging.INFO, format="   [tool call] %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("google_genai").setLevel(logging.WARNING)

    phone = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PHONE
    print(f"Simulating WhatsApp customer: {phone}")
    print("Commands: /reset, /phone <number>, exit\n")

    while True:
        text = input("You: ").strip()
        if not text:
            continue
        if text.lower() in ("exit", "quit"):
            break
        if text == "/reset":
            reset_session(phone)
            print("Conversation memory cleared.\n")
            continue
        if text.startswith("/phone "):
            phone = text.split(maxsplit=1)[1].strip()
            print(f"Now chatting as {phone}\n")
            continue
        try:
            print(f"\nAgent: {chat_with_agent(phone, text)}\n")
        except Exception as exc:  # keep the simulator alive on API errors
            print(f"\nError: {exc}\n")


if __name__ == "__main__":
    main()