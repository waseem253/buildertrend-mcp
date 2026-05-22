"""Buildertrend <-> Claude MCP connector.

A Model Context Protocol server that wraps the Buildertrend construction-
management API and exposes it to Claude (Cowork desktop, Claude Desktop, or
any MCP client).
"""

from .client import BuildertrendClient
from .config import Config

__version__ = "0.1.0"
__all__ = ["BuildertrendClient", "Config", "__version__"]
