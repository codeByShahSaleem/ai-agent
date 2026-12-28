import json
import queue

import pytest
from fastapi.testclient import TestClient

import main
from agent.execute_tool import DENIED, execute_tool
from agent.tools import TOOLS, files
from agent.tools.tool import Tool


@pytest.fixture(autouse=True)
def workspace(tmp_path, monkeypatch):
    folder = (tmp_path / "workspace").resolve()
    folder.mkdir()
    (folder / "todo.txt").write_text("Buy milk")
    monkeypatch.setattr(files, "WORKSPACE", folder)
    return folder


def test_yes_runs_the_tool(workspace):
    execute_tool("delete_file", {"path": "todo.txt"}, approve=lambda name, args: True)

    assert not (workspace / "todo.txt").exists()


def test_no_changes_nothing(workspace):
    result = execute_tool("delete_file", {"path": "todo.txt"}, approve=lambda name, args: False)

    assert result == DENIED
    assert (workspace / "todo.txt").read_text() == "Buy milk"


def test_nobody_to_ask_means_no(workspace):
    assert execute_tool("delete_file", {"path": "todo.txt"}) == DENIED
    assert (workspace / "todo.txt").exists()


def test_the_person_sees_exactly_what_will_run():
    asked = []

    def approve(name, args):
        asked.append((name, args))
        return False

    execute_tool("write_file", {"path": "a.txt", "content": "Hello"}, approve=approve)

    assert asked == [("write_file", {"path": "a.txt", "content": "Hello"})]


def test_reading_never_asks():
    def approve(name, args):
        raise AssertionError("Reading should not ask")

    assert execute_tool("read_file", {"path": "todo.txt"}, approve=approve) == "Buy milk"


def test_invalid_arguments_never_ask():
    def approve(name, args):
        raise AssertionError("Invalid arguments should fail before asking")

    assert "Invalid arguments" in execute_tool("write_file", {"path": "a.txt"}, approve=approve)


# If someone adds a tool that changes things, they have to decide on purpose.
def test_which_tools_need_approval():
    assert {tool.name for tool in TOOLS.values() if tool.needs_approval} == {
        "write_file",
        "append_file",
        "delete_file",
    }


# Practice exercise 3: conditional needs_approval asks only when replacing an existing file.
def test_conditional_approval_skips_new_file_and_asks_on_overwrite(workspace):
    conditional_write = Tool(
        name="write_file",
        description=files.write_file_tool.description,
        args=files.WriteFileArgs,
        execute=files.write_file,
        needs_approval=files.overwrites_existing_file,
    )
    tools = {"write_file": conditional_write}

    def fail_if_asked(name, args):
        raise AssertionError("Creating a brand-new file should not ask")

    # New file: does not ask and writes cleanly
    created = execute_tool(
        "write_file",
        {"path": "new.txt", "content": "Fresh"},
        tools=tools,
        approve=fail_if_asked,
    )
    assert "Wrote" in created
    assert (workspace / "new.txt").read_text() == "Fresh"

    # Existing file: asks and refuses when denied
    denied = execute_tool(
        "write_file",
        {"path": "todo.txt", "content": "Overwritten"},
        tools=tools,
        approve=lambda name, args: False,
    )
    assert denied == DENIED
    assert (workspace / "todo.txt").read_text() == "Buy milk"

    # Outside workspace: safe_path raises inside needs_approval and becomes text for the model
    escaped = execute_tool(
        "write_file",
        {"path": "../secret.txt", "content": "x"},
        tools=tools,
        approve=fail_if_asked,
    )
    assert "outside the workspace" in escaped


def test_approval_endpoint_accepts_once_then_returns_404():
    answer_queue: queue.Queue = queue.Queue()
    main.waiting["req-123"] = answer_queue
    client = TestClient(main.app)
    try:
        first = client.post("/api/approvals/req-123", json={"approved": True})
        second = client.post("/api/approvals/req-123", json={"approved": True})
    finally:
        main.waiting.pop("req-123", None)

    assert first.status_code == 200
    assert first.json() == {"ok": True}
    assert answer_queue.get_nowait() is True
    assert second.status_code == 404
    assert "already answered" in second.json()["detail"]


def test_approval_timeout_defaults_to_deny(monkeypatch):
    monkeypatch.setattr(main, "APPROVAL_SECONDS", 0.05)

    def fake_run_agent(message, history, callbacks):
        approved = callbacks.on_approval("delete_file", {"path": "todo.txt"})
        answer = "allowed" if approved else "denied"
        callbacks.on_complete(answer)
        return answer

    monkeypatch.setattr(main, "run_agent", fake_run_agent)
    client = TestClient(main.app)

    response = client.post("/api/chat", json={"message": "Delete todo.txt"})
    events = [json.loads(line) for line in response.text.splitlines() if line]

    assert response.status_code == 200
    assert any(event["type"] == "approval" and event["name"] == "delete_file" for event in events)
    assert events[-1] == {"type": "complete", "answer": "denied"}
    assert main.waiting == {}
