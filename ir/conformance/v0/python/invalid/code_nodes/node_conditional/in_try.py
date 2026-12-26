from shadouf.sdk.nodes import ArrowStream

try:
    from shadouf.sdk.nodes import node
except ImportError:

    def node(**arguments):
        return lambda function: function


@node()
def in_a_try(*, limit: int = "ten") -> None:
    """Reported for its other errors as well."""
