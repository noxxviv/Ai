# NOX

NOX is an early-stage, modular AI orchestration project. Its initial scaffold demonstrates how a local application can route requests through interchangeable model providers while keeping configuration explicit and requiring human approval before proposed changes are applied.

> Status: starter scaffold / prototype. Provider integrations, persistent memory, autonomous learning, and production security are not implemented yet.

## Current features
- Python command-line entry point
- Provider interface with a safe demo provider
- Simple request orchestrator
- JSON-based local conversation history
- Proposed-change workflow that requires explicit approval
- Environment-based configuration (no API keys stored in source)

## Requirements
- Python 3.10+

## Run
```bash
python main.py
```

The demo provider works without an API key. To add a real provider, implement the `ModelProvider` interface in `core/providers/base.py` and configure it in `config/settings.py`.

## Project structure
```text
NOX/
├── config/
├── core/
│   └── providers/
├── data/
├── docs/
├── tests/
├── main.py
└── requirements.txt
```

## Safety and scope
NOX does not modify its own source code. The approval module only demonstrates a proposal-and-confirmation flow; it does not execute arbitrary code or apply patches. Do not put secrets, tokens, or personal data in GitHub.

## Roadmap
1. Add and test a real model-provider adapter.
2. Add encrypted or otherwise appropriately protected persistent storage.
3. Add automated tests and structured logging.
4. Document provider-specific setup and deployment.
