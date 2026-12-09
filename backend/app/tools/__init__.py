"""Tool module boundary — NOT IMPLEMENTED in Task 01.

Reserved for a future task that will add:

* ``BaseTool``    — contract for an executable capability (file I/O, shell,
                    git, tests, ...), with structured input/output schemas
                    and a declared risk level.
* ``ToolRegistry`` — independent registration/discovery of tools.
* Human-approval enforcement: sensitive tools (destructive file operations,
  deployments, secret access, network operations with security implications)
  must require an approval record checked by the backend before execution,
  not merely by prompts.

Rules for this package:
* Must not import from ``app.api`` or ``app.agents``.
"""
