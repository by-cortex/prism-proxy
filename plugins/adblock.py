from src.http import HTTPRequest
from src.plugins import filter_rule


@filter_rule
def adblock(req: HTTPRequest) -> bool:
    if "ads" in req.headers["host"]:
        return False
    return True
