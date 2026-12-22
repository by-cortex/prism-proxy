import importlib
import logging
import pkgutil
from typing import Callable

import plugins
from src.http import HTTPRequest, HTTPResponce

FILTER_PLUGINS = []
MIDDLEWARE_PLUGINS = []


def filter_rule(func: Callable) -> Callable:
    FILTER_PLUGINS.append(func)
    return func


def middleware_rule(func: Callable) -> Callable:
    MIDDLEWARE_PLUGINS.append(func)
    return func


def load_plugins() -> None:
    """
    Load all plugins from plugins folder
    """

    for module_info in pkgutil.iter_modules(plugins.__path__):
        if not module_info.ispkg and not module_info.name.startswith("_"):
            importlib.import_module(f"{plugins.__name__}.{module_info.name}")


def apply_filters(req: HTTPRequest) -> bool:
    """
    Apply all loaded filters plugins to request
    """

    for f in FILTER_PLUGINS:
        try:
            if not f(req):
                return False
        except Exception as e:
            logging.error(f"Plugin '{f.__name__}' crashed: {e}")
    return True


def apply_middlewares(req: HTTPRequest) -> HTTPRequest | HTTPResponce:
    """
    Apply all loaded middlewares plugins to request
    """

    for f in MIDDLEWARE_PLUGINS:
        try:
            req = f(req)
            if isinstance(req, HTTPResponce):
                return req
        except Exception as e:
            logging.error(f"Plugin '{f.__name__}' crashed: {e}")
    return req
