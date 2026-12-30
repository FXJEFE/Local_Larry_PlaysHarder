"""Tests for the Open WebUI disclaimer filter (openwebui/disclaimer_filter.py)."""
import asyncio
import copy
import importlib.util
from pathlib import Path

import pytest

PATH = Path(__file__).resolve().parents[1] / "openwebui" / "disclaimer_filter.py"


@pytest.fixture
def flt():
    spec = importlib.util.spec_from_file_location("disclaimer_filter", PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Filter()


def run(flt, body):
    return asyncio.run(flt.outlet(body))


def text_item(*texts):
    return {
        "type": "message",
        "content": [{"type": "output_text", "text": t} for t in texts],
    }


def test_always_on(flt):
    assert not getattr(flt, "toggle", False)


def test_content_only(flt):
    body = run(flt, {"messages": [{"role": "assistant", "content": "hi"}]})
    assert body["messages"][0]["content"] == "hi" + flt.valves.disclaimer


def test_content_and_output(flt):
    msg = {"role": "assistant", "content": "hi", "output": [text_item("hi")]}
    run(flt, {"messages": [msg]})
    assert msg["content"] == "hi" + flt.valves.disclaimer
    assert msg["output"][0]["content"][0]["text"] == "hi" + flt.valves.disclaimer


def test_tool_reply_gets_one_note_at_the_end(flt):
    msg = {
        "role": "assistant",
        "content": "checking\ndone",
        "output": [
            text_item("checking"),
            {"type": "function_call", "name": "x"},
            {"type": "function_call_output", "output": []},
            text_item("first", "done"),
        ],
    }
    run(flt, {"messages": [msg]})
    assert msg["output"][0] == text_item("checking")
    assert msg["output"][3] == text_item("first", "done" + flt.valves.disclaimer)


def test_empty_trailing_part_is_skipped(flt):
    msg = {"role": "assistant", "content": "a", "output": [text_item("a", "")]}
    run(flt, {"messages": [msg]})
    assert msg["output"][0] == text_item("a" + flt.valves.disclaimer, "")


def test_earlier_replies_unchanged(flt):
    old = {"role": "assistant", "content": "old", "output": [text_item("old")]}
    before = copy.deepcopy(old)
    new = {"role": "assistant", "content": "new"}
    run(flt, {"messages": [old, {"role": "user", "content": "q"}, new]})
    assert old == before
    assert new["content"].endswith(flt.valves.disclaimer)


def test_running_twice_adds_nothing(flt):
    body = {
        "messages": [{"role": "assistant", "content": "hi", "output": [text_item("hi")]}]
    }
    once = copy.deepcopy(run(flt, body))
    assert run(flt, body) == once


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"messages": None},
        {"messages": []},
        {"messages": [{"role": "user", "content": "q"}]},
        {"messages": [{"role": "assistant", "content": ""}]},
        {"messages": [{"role": "assistant", "content": None, "output": None}]},
    ],
)
def test_nothing_to_edit(flt, body):
    before = copy.deepcopy(body)
    assert run(flt, body) == before


def test_empty_disclaimer(flt):
    flt.valves.disclaimer = ""
    body = run(flt, {"messages": [{"role": "assistant", "content": "hi"}]})
    assert body["messages"][0]["content"] == "hi"
