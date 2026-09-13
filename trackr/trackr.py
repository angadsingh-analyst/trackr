"""Trackr Reflex application entry point."""

import reflex as rx

from trackr import pages  # noqa: F401
from trackr.health import health_app

app = rx.App(api_transformer=health_app())
