"""One module per graph node. Each exposes make_<node>(deps) returning the async node.

Every node is plain code except generate_plans, which is the only LLM call.
"""
