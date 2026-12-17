# Argus Issues

## I-HERMES-GATEWAY-PLUGIN-DISCOVERY (2026-12-16)

**问题**：Hermes gateway 启动时不载 plugin。

**现象**：
- `hermes chat --oneshot` 通过 WebSocket 连到 gateway
- Gateway 处理 agent execution，但没载 collector plugin
- 因此 collector hooks 没 fire，DB 是空的

**根因**：
- `hermes_cli/main.py:2676` 的注释说「The TUI backend and the gateway (chat turns, plugin commands, pre_command) discover their own.」
- `hermes_cli/cli_agent_setup_mixin.py:648` 的注释说「No deferred plugin discovery either: the gateway that runs the turn loads the plugins (PLG-7).」
- 但 `gateway/run_bootstrap.py` 里**完全没有** `discover_plugins()` 的呼叫
- 所以 gateway 启动时不会 discover plugins
- **这是 hermes 的 bug**：设计意图是 gateway 載 plugin，但实作漏了

**影响**：
- `--oneshot` 模式无法使用 collector plugin
- 需要等 hermes 修复或改用其他方法

**Workaround**：
- 改用其他方法跑 demo（不用 `--oneshot`）

**Status**：待向 hermes 团队报 bug
