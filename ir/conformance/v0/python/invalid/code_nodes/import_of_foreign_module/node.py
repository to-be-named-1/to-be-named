import requests
import requests.sessions as sessions
from shadouf.sdk.nodes import node


@node()
def fetch(*, session: requests.Session, other: sessions.Session) -> None: ...
