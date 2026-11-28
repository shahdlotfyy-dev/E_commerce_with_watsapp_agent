"""The 10 tools the AI agent can call.

Each tool is a plain Python function with Type Hints and a Docstring.
Gemini reads the signature + docstring and builds the tool schema automatically.
Every tool talks to the FastAPI backend over HTTP and returns a dict / list.
Errors come back as {"error": "..."} so the agent can explain them to the customer.
"""

import functools
import logging
import os
from typing import Any, Callable

import requests
from dotenv import load_dotenv

load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
REQUEST_TIMEOUT = 10  # seconds

logger = logging.getLogger("tools")


def _request(method: str, path: str, **kwargs: Any) -> Any:
    """Send an HTTP request to the backend and return parsed JSON or an error dict."""
    try:
        response = requests.request(
            method, f"{API_BASE_URL}{path}", timeout=REQUEST_TIMEOUT, **kwargs
        )
    except requests.RequestException as exc:
        return {"error": f"Store backend is unreachable: {exc.__class__.__name__}"}

    try:
        data = response.json()
    except ValueError:
        data = {}

    if response.status_code >= 400:
        detail = data.get("detail", "Unknown error") if isinstance(data, dict) else data
        return {"error": detail, "status_code": response.status_code}
    return data


def _logged(func: Callable) -> Callable:
    """Log every tool call (useful in simulate_chat.py and for the demo video)."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        logger.info("%s(%s)", func.__name__, ", ".join(f"{k}={v!r}" for k, v in kwargs.items()))
        return func(*args, **kwargs)

    return wrapper


@_logged
def list_categories() -> list:
    """List all product categories available in the store.

    Returns:
        A list of categories, each with id, name and description.
    """
    return _request("GET", "/categories")


@_logged
def search_products(keyword: str = "", category_id: int = 0, in_stock_only: bool = False) -> list:
    """Search store products by name and/or category.

    Args:
        keyword: Part of the product name in English, e.g. "keyboard". Empty means all products.
        category_id: Category id to filter by. Use 0 for no category filter.
        in_stock_only: If True, return only products that are currently in stock.

    Returns:
        A list of products with id, name, description, price and stock.
    """
    params: dict = {"in_stock_only": in_stock_only}
    if keyword:
        params["search"] = keyword
    if category_id:
        params["category_id"] = category_id
    return _request("GET", "/products", params=params)


@_logged
def get_product_details(product_id: int) -> dict:
    """Get full details (description, price, remaining stock) of one product.

    Args:
        product_id: The numeric id of the product.

    Returns:
        The product data, or an error if it does not exist.
    """
    return _request("GET", f"/products/{product_id}")


@_logged
def get_customer_cart(customer_name: str) -> dict:
    """Show the items in a customer's shopping cart and the total price.

    Args:
        customer_name: The customer's WhatsApp ID (phone number).

    Returns:
        The cart items (each with its item id), total_items and total_price.
    """
    return _request("GET", f"/cart/{customer_name}")


@_logged
def add_item_to_cart(customer_name: str, product_id: int, quantity: int = 1) -> dict:
    """Add a quantity of a product to the customer's cart (stock is checked).

    Args:
        customer_name: The customer's WhatsApp ID (phone number).
        product_id: The numeric id of the product to add.
        quantity: How many units to add. Defaults to 1.

    Returns:
        The updated cart line, or an error (e.g. not enough stock).
    """
    return _request(
        "POST",
        "/cart/items",
        json={"customer_name": customer_name, "product_id": product_id, "quantity": quantity},
    )


@_logged
def remove_cart_item(item_id: int) -> dict:
    """Remove one line from the cart using its cart item id.

    Args:
        item_id: The cart item id (the "id" field returned by get_customer_cart).

    Returns:
        A confirmation message, or an error if the item does not exist.
    """
    return _request("DELETE", f"/cart/items/{item_id}")


@_logged
def clear_customer_cart(customer_name: str) -> dict:
    """Empty the customer's whole cart.

    Args:
        customer_name: The customer's WhatsApp ID (phone number).

    Returns:
        A confirmation message.
    """
    return _request("DELETE", f"/cart/{customer_name}")


@_logged
def checkout_cart(customer_name: str, shipping_address: str) -> dict:
    """Place the order: confirm the purchase, deduct real stock and create an order number.

    Args:
        customer_name: The customer's WhatsApp ID (phone number).
        shipping_address: The delivery address given by the customer.

    Returns:
        The created order (id, items, total_price, status), or an error
        (e.g. empty cart or insufficient stock).
    """
    return _request(
        "POST",
        "/orders/checkout",
        json={
            "customer_name": customer_name,
            "shipping_address": shipping_address,
            "customer_phone": customer_name,
        },
    )


@_logged
def track_order(order_id: int) -> dict:
    """Get the current status and details of an order.

    Args:
        order_id: The order number.

    Returns:
        The order with status, items, total and shipping address, or an error.
    """
    return _request("GET", f"/orders/{order_id}")


@_logged
def cancel_order(order_id: int) -> dict:
    """Cancel an active order and return its reserved quantities to stock.

    Args:
        order_id: The order number to cancel.

    Returns:
        The cancelled order, or an error (not found / already cancelled).
    """
    return _request("PUT", f"/orders/{order_id}/cancel")


# The list handed to Gemini (order matches the catalog in the project spec).
ALL_TOOLS = [
    list_categories,
    search_products,
    get_product_details,
    get_customer_cart,
    add_item_to_cart,
    remove_cart_item,
    clear_customer_cart,
    checkout_cart,
    track_order,
    cancel_order,
]