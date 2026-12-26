"""Choose which existing namespace members start loaded in a Codex App Server client.

Run this on an authorized inventory after applying access policy, before thread/start.
The client still owns all tool handlers, approval checks and discovery. The input
and its entries are never mutated. Never use a loading preference as access control.
"""
from copy import deepcopy

def initial_tools(namespaces, *, eager):
    """Require an explicit set of (namespace, function) pairs to keep eager."""
    result=deepcopy(namespaces)
    always=set(eager)
    groups=set()
    seen=set()
    for group in result:
        if group.get("type")!="namespace" or not group.get("description","").strip():
            raise ValueError("Require named namespaces with discovery descriptions")
        name=group["name"]
        if not name or name in groups:
            raise ValueError("Missing or duplicate namespace")
        groups.add(name)
        for tool in group["tools"]:
            if tool.get("type")!="function" or "inputSchema" not in tool or not tool.get("name"):
                raise ValueError("Require namespace functions with an input schema")
            key=(name,tool["name"])
            if key in seen:raise ValueError("Duplicate function in namespace")
            seen.add(key)
            tool["deferLoading"]=key not in always
    if always-seen:
        raise ValueError("Eager set contains unknown tools")
    return result
