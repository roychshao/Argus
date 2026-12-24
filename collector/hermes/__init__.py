"""argus-collector — Hermes native plugin (minimal standalone collector).

``register(ctx)`` is re-exported here at PACKAGE level: the native-plugin
guide is explicit that keeping register only in a submodule is a load-time
ImportError that no import test of your own catches. Side effects (hook
registration, the push thread) happen inside register(ctx), never at import.
"""
from .entry import register

__all__ = ["register"]