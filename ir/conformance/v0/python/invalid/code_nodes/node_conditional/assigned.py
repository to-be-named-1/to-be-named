import sys

import shadouf.sdk.nodes

if sys.platform == "win32":
    task = shadouf.sdk.nodes.node
else:
    task = lambda function: function


@task()
def assigned() -> None: ...
