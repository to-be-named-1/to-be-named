import requests
import requests.sessions as sessions
from sdk.nodes import node


@node()
def fetch(*, session: requests.Session, other: sessions.Session) -> None: ...
