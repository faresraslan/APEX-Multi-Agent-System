"""Agent module boundary — NOT IMPLEMENTED in Task 01.

Reserved for a future task that will add:

* ``BaseAgent``   — abstract contract every APEX agent implements
                    (typed input/output schemas, ``run`` entry point).
* ``AgentRegistry`` — registers agents by name so new agents can be added
                    without modifying core orchestration code.
* Concrete agents (planner, architect, coder, reviewer, tester, ...).
* LangGraph-based orchestration will consume agents through the registry.

Rules for this package:
* Must not import from ``app.api`` (no HTTP concerns inside agents).
* Must access LLMs only via ``app.providers`` and tools only via ``app.tools``.
"""
