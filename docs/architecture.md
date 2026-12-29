# NOX architecture (initial scaffold)

## Request flow
1. `main.py` receives a prompt.
2. `Orchestrator` loads local conversation history.
3. The configured `ModelProvider` generates a response.
4. `JsonMemory` appends the user prompt and response.

## Extension points
- `core/providers/base.py`: common interface for cloud or local model adapters.
- `core/orchestrator.py`: routing and coordination logic.
- `core/memory.py`: replace the prototype JSON store with protected storage.
- `core/approval.py`: human confirmation for proposed changes.

## Current limitations
The demo provider is not an actual language model connection. Memory is stored as plain JSON on the device. There is no autonomous training, self-modifying code, or production-grade security in this scaffold.
