from src.http import HTTPRequest
from src.plugins import filter_rule


@filter_rule
def adblock(req: HTTPRequest) -> bool:
    target = req.path if req.method == "CONNECT" else req.headers.get("host", "")
    if "ads.doubleclick" in target:
        return False
    return True
