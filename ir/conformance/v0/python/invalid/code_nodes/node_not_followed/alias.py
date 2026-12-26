from shadouf.sdk.nodes import node

task = node


@task()
def aliased() -> None: ...
