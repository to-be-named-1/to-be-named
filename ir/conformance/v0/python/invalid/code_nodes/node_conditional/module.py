try:
    import shadouf.sdk.nodes as nodes
except ImportError:
    nodes = None


@nodes.node()
def through_a_module() -> None: ...
