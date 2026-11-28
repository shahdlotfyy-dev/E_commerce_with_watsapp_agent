# WhatsApp E-Commerce AI Agent by Shahd lotfy

An autonomous WhatsApp shopping assistant (Arabic / English). It uses Gemini function calling
to run several tools in a single turn (search, add to cart, checkout...) against a real
FastAPI + SQLite store.

```
WhatsApp (neonize) -> agent.py (Gemini, one session per phone) -> tools.py (HTTP) -> backend/ (FastAPI + SQLite)
```

## Setup

```bash
python -m venv venv
venv\Scripts\activate            # Windows (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env           # Mac/Linux: cp .env.example .env
```

Open `.env` and set your `GEMINI_API_KEY` (get one at https://aistudio.google.com/apikey).

> Model note: the spec mentions Gemini 2.5, but `gemini-2.5-flash` returns
> "no longer available to new users" for new accounts, so the model name is configurable
> via `GEMINI_MODEL` in `.env`.

## Run (3 terminals, activate the venv in each)

1. **Backend**
   ```bash
   cd backend
   python seed_data.py            # first time only: creates ecommerce.db with products
   python -m uvicorn main:app --reload
   ```
   API docs: http://127.0.0.1:8000/docs

2. **Terminal simulator** (no phone needed)
   ```bash
   python simulate_chat.py
   ```
   Commands: `/reset` clears memory, `/phone <number>` switches customer, `exit` quits.

3. **WhatsApp bot**
   ```bash
   python bot.py
   ```
   Scan the QR code: WhatsApp > Linked devices > Link a device.

### Optional: restrict the bot to test numbers
Set `ALLOWED_PHONES` in `.env` (comma separated, no spaces). Empty means the bot answers everyone.
WhatsApp may send an internal ID instead of the phone number; the bot prints
`[incoming] sender=...` so you can copy the exact value.

## Example

> "Is the mechanical keyboard and gaming mouse available? Add one of each and check out to Cairo - Maadi"

The agent calls `search_products` x2, `add_item_to_cart` x2, `checkout_cart`, then replies once.

## The 10 tools (`tools.py`)

`list_categories`, `search_products`, `get_product_details`, `get_customer_cart`,
`add_item_to_cart`, `remove_cart_item`, `clear_customer_cart`, `checkout_cart`,
`track_order`, `cancel_order`. Each has Type Hints and a Docstring and calls the backend over HTTP.

## Engineering rules implemented

- Gemini client uses `http_options={"api_version": "v1beta"}`
- Zero hallucination: prices and stock only come from tool results
- Sessions isolated per phone: `customer_sessions[phone]`
- Replies in the customer's language, prices and order numbers in *bold*
- Checkout deducts stock; cancelling an order restores it
- Secrets in `.env` (ignored by git)

## Project layout

```
backend/            FastAPI store (main, models, database, schemas, seed_data)
tools.py            the 10 tools
agent.py            Gemini brain + sessions
bot.py              WhatsApp gateway (neonize)
simulate_chat.py    terminal chat simulator
```

## Known limitations

- `track_order` and `cancel_order` take only an order id (as in the spec), so they do not check
  who owns the order.
- Sessions are kept in memory and are lost when the bot restarts (carts and orders stay in the DB).