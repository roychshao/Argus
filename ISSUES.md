# Argus Issues

## I-HERMES-GATEWAY-PLUGIN-DISCOVERY (2026-12-16)

**Problem**: The Hermes gateway does not load plugins on startup.

**Symptoms**:
- `hermes chat --oneshot` connects to the gateway via WebSocket
- The gateway processes the agent execution, but does not load the collector plugin
- Therefore the collector hooks never fire, and the DB stays empty

**Root cause**:
- `hermes_cli/main.py:2676` comment says "The TUI backend and the gateway (chat turns, plugin commands, pre_command) discover their own."
- `hermes_cli/cli_agent_setup_mixin.py:648` comment says "No deferred plugin discovery either: the gateway that runs the turn loads the plugins (PLG-7)."
- But `gateway/run_bootstrap.py` has NO `discover_plugins()` call at all
- So the gateway does not discover plugins on startup
- **This is a hermes bug**: the design intent is for the gateway to load plugins, but the implementation missed it

**Impact**:
- `--oneshot` mode cannot use the collector plugin
- Need to wait for hermes to fix it, or use another method

**Workaround**:
- Run the demo with another method (do not use `--oneshot`)

**Status**: pending bug report to the hermes team
