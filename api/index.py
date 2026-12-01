"""Vercel ASGI entrypoint; application initialization is delegated to the root module."""

from main import app

__all__ = ["app"]
