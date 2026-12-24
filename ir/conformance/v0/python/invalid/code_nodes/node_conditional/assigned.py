import sys

import sdk.nodes

if sys.platform == "win32":
    task = sdk.nodes.node
else:
    task = lambda function: function


@task()
def assigned() -> None: ...
