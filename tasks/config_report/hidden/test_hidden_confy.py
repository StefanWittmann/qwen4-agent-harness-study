import copy

import pytest

from confy import ConfigError, load
from confy import loader
from confy.interp import interpolate
from confy.merge import deep_merge

ENV = {"DB_PASSWORD": "pw"}


@pytest.fixture(autouse=True)
def pristine_defaults():
    """Jeder Test startet mit den Standardwerten, wie sie in loader.py stehen müssen."""
    assert loader.DEFAULTS["db"]["port"] == 5432 and loader.DEFAULTS["db"]["hosts"] == ["localhost"]
    snapshot = copy.deepcopy(loader.DEFAULTS)
    yield
    loader.DEFAULTS.clear()
    loader.DEFAULTS.update(snapshot)


def test_overrides_do_not_leak_into_next_load():
    load({"db": {"hosts": ["stg1", "stg2"], "port": 6000}}, ENV)
    local = load(env=ENV)
    assert local["db"]["port"] == 5432
    assert local["db"]["hosts"] == ["localhost"]


def test_mutating_result_does_not_leak():
    first = load(env=ENV)
    first["db"]["hosts"].append("fremd")
    first["cache"]["backend"]["size"] = 1
    second = load(env=ENV)
    assert second["db"]["hosts"] == ["localhost"]
    assert second["cache"]["backend"]["size"] == 1000


def test_deep_merge_leaves_inputs_alone():
    base = {"a": {"b": [1, 2], "c": {"d": 1}}}
    override = {"a": {"c": {"e": [3]}}}
    before = copy.deepcopy((base, override))
    merged = deep_merge(base, override)
    assert merged == {"a": {"b": [1, 2], "c": {"d": 1, "e": [3]}}}
    merged["a"]["b"].append(9)
    merged["a"]["c"]["e"].append(9)
    assert (base, override) == before


def test_default_with_special_characters():
    assert interpolate("${DB_URL:-postgres://localhost:5432/app}", {}) == "postgres://localhost:5432/app"
    assert interpolate("${DB_URL:-postgres://localhost:5432/app}", {"DB_URL": "sqlite://"}) == "sqlite://"
    assert interpolate("a ${X:-1 2-3} b ${Y:-}", {}) == "a 1 2-3 b "


def test_missing_variable_raises_with_name():
    with pytest.raises(ConfigError, match="DB_PASSWORD"):
        load()
    with pytest.raises(ConfigError, match="TOKEN"):
        interpolate({"auth": ["${TOKEN}"]}, {})


def test_existing_behaviour_still_works():
    cfg = load({"cache": {"backend": {"kind": "redis"}}}, {"DB_PASSWORD": "pw", "MODE": "prod"})
    assert cfg["cache"] == {"ttl": 300, "backend": {"kind": "redis", "size": 1000}}
    assert cfg["mode"] == "prod" and cfg["db"]["port"] == 5432
    assert interpolate(["${A}", 5, None, True], {"A": "x"}) == ["x", 5, None, True]
