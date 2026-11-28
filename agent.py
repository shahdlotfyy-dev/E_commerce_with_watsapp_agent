"""The brain of the agent: Gemini + one isolated chat session per phone number."""

import os
import threading

from dotenv import load_dotenv
from google import genai
from google.genai import types

from tools import ALL_TOOLS

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("GEMINI_API_KEY was not found. Check your .env file.")

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# v1beta is mandatory (project rule) so Google accepts function calling.
client = genai.Client(api_key=API_KEY, http_options={"api_version": "v1beta"})

# One Gemini chat per customer phone number => separate memory per customer.
customer_sessions: dict = {}
_sessions_lock = threading.Lock()

SYSTEM_INSTRUCTION = """
You are a friendly WhatsApp shopping assistant for an online electronics store.
The current customer's WhatsApp ID is: {phone}
Use exactly this value as `customer_name` in every tool that needs it.

STRICT RULES
1. Zero hallucination: never state a price, stock level, cart content or order status
   unless you got it from a tool result in this conversation. Always call the tool first.
2. Handle ALL the requests in the customer's message in the same turn: call as many
   tools as needed one after another, then write ONE final reply.
3. To add a product you need its product_id: call search_products first if unknown.
   Check stock from the result; if stock is 0 or lower than requested, do NOT add it,
   tell the customer and suggest in-stock alternatives from search_products.
4. Checkout needs a shipping address. If the customer asked to check out but gave no
   address, ask for it. Never invent an address. If the cart is empty, say so.
5. Never claim an action succeeded unless the tool result confirms it. If a tool
   returns an error, explain it simply.
6. Never invent order numbers, item ids or product ids.
7. Cancel an order or clear the cart only when the customer clearly asks for it.

STYLE
- Reply in the customer's language (Arabic or English; Egyptian Arabic is fine).
- Prices and order numbers in WhatsApp bold with single asterisks, e.g. *89.99 EGP*, *#104*.
- Short and clear. At most one emoji, usually none.
"""


def _create_session(phone: str):
    """Create a new Gemini chat configured with the tools for this customer."""
    return client.chats.create(
        model=MODEL_NAME,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION.format(phone=phone),
            tools=ALL_TOOLS,  # Python functions => automatic function calling
            temperature=0.2,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(
                maximum_remote_calls=12
            ),
        ),
    )


def chat_with_agent(phone: str, user_message: str) -> str:
    """Send a customer's message to the agent and return the final text reply.

    Args:
        phone: The customer's phone number, used to isolate sessions and carts.
        user_message: The text the customer sent.
    """
    with _sessions_lock:
        if phone not in customer_sessions:
            customer_sessions[phone] = _create_session(phone)
        session = customer_sessions[phone]

    response = session.send_message(user_message)
    return response.text or ""


def reset_session(phone: str) -> None:
    """Forget the conversation history of one customer (their cart stays in the DB)."""
    with _sessions_lock:
        customer_sessions.pop(phone, None)