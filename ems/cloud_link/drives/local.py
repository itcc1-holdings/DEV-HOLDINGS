from odoo.http import request
from werkzeug.local import LocalStack
import contextlib

_env_stack = LocalStack()
_env = _env_stack()


def get_env():
    try:
        return request.env
    except RuntimeError:
        return _env


@contextlib.contextmanager
def local_env(env):
    try:
        _env_stack.push(env)
        yield None
    finally:
        _env_stack.pop()
