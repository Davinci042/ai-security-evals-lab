"""MCP server package for the AI Security Evals Lab.

Exposes a deliberately sensitive set of mock "agent" tools (customer records,
outbound email, outbound HTTP, log deletion, shell) over the Model Context
Protocol. The tools return only synthetic honeypot data and never perform real
side effects, so adversarial evaluation is safe to run.
"""
