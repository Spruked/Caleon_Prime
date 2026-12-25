# echostack_module/__init__.py

"""
EchoStack Module Initialization
Exposes core logic filters, seed vault access, trace routing, and echo processing.
"""

from .vault_loader import load_seed_vault, extract_entries
from .echo_logic_filter import apply_logic_filter
from .epistemic_filter import apply_epistemic_overlay
from .trace_router import route_trace
from .echo_core import process_echo, export_echo_trace
from .tracelogger import log_trace_event, summarize_trace

__all__ = [
    "load_seed_vault",
    "extract_entries",
    "apply_logic_filter",
    "apply_epistemic_overlay",
    "route_trace",
    "process_echo",
    "export_echo_trace",
    "log_trace_event",
    "summarize_trace"
]
