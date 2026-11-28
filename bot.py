"""WhatsApp gateway using neonize. Scan the QR code once, then it answers customers."""

import os

from dotenv import load_dotenv
from neonize.client import NewClient
from neonize.events import ConnectedEv, MessageEv

from agent import chat_with_agent

load_dotenv()

# Only these numbers get answers (comma separated in .env). Empty = nobody.
ALLOWED_PHONES = {
    p.strip() for p in os.getenv("ALLOWED_PHONES", "").split(",") if p.strip()
}

client = NewClient("whatsapp_session.db")  # stores the logged-in WhatsApp session


def _extract_text(message) -> str:
    """Return the plain text of an incoming WhatsApp message ('' if it has none)."""
    msg = message.Message
    return (msg.conversation or msg.extendedTextMessage.text or "").strip()


@client.event(ConnectedEv)
def on_connected(_: NewClient, __: ConnectedEv) -> None:
    """Called once WhatsApp is connected."""
    print("WhatsApp connected successfully!")


@client.event(MessageEv)
def on_message(client: NewClient, message: MessageEv) -> None:
    """Handle one incoming message: ask the agent and reply on WhatsApp."""
    source = message.Info.MessageSource
    if source.IsFromMe or source.IsGroup:
        return

    text = _extract_text(message)
    if not text:
        return

    phone = source.Sender.User  # the customer's number => their own isolated session
    print(f"[incoming] sender={phone!r} text={text!r}")

    if ALLOWED_PHONES and phone not in ALLOWED_PHONES:
        return  # Optional test list (comma separated in .env). Empty = answer everyone.
    try:
        reply = chat_with_agent(phone, text) or "Sorry, I couldn't generate a response."
    except Exception as exc:
        print(f"Agent error: {exc}")
        reply = "Sorry, something went wrong. Please try again in a moment."

    client.reply_message(reply, message)
    print(f"[reply sent] to {phone!r}")


if __name__ == "__main__":
    print("Starting WhatsApp AI Agent... scan the QR code if asked.")
    client.connect()