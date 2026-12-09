from confy import load
from confy.interp import interpolate
from confy.merge import deep_merge


def test_flat_override():
    assert deep_merge({"a": 1, "b": 2}, {"b": 3}) == {"a": 1, "b": 3}


def test_nested_override_keeps_siblings():
    merged = deep_merge({"db": {"port": 1, "user": "u"}}, {"db": {"port": 2}})
    assert merged == {"db": {"port": 2, "user": "u"}}


def test_placeholder_from_env():
    assert interpolate("x-${NAME}-y", {"NAME": "wert"}) == "x-wert-y"


def test_simple_default():
    assert interpolate("${MODE:-dev}", {}) == "dev"


def test_load_uses_env():
    cfg = load(env={"DB_PASSWORD": "geheim", "MODE": "prod"})
    assert cfg["mode"] == "prod"
    assert cfg["db"]["password"] == "geheim"
