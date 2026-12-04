"""check_child_call.py: one tiny model call from a child started as the hearth starts attend.py.

No test reaches a model: the child's run is stood in for, or the child is started with no
key, so it stops before any request. What is held: the child is handed child_env's
environment and nothing else, started from the repository by its own name; with --no-spend
each key is a stand-in; no key is ever printed; an error is told by its kind alone.
"""

import subprocess
import sys

import pytest

KEY = "sk-ant-a-real-looking-key-never-printed"
HOST_SECRETS = {"FOUNDER_KEY": "a founder key", "BACKUP_KEY": "a backup key",
                "HEARTH_SECRET": "a hearth secret", "RESEND_API_KEY": "an email key",
                "AWS_SECRET_ACCESS_KEY": "a bucket key", "GOOGLE_API_KEY": "a google key"}


@pytest.fixture
def checker(env, monkeypatch):
    sys.modules.pop("check_child_call", None)
    import check_child_call
    monkeypatch.setenv("ANTHROPIC_API_KEY", KEY)
    for name, value in HOST_SECRETS.items():
        monkeypatch.setenv(name, value)
    return check_child_call


def standing_in(stdout="", stderr="", code=0):
    seen = {}

    def run(command, **how):
        seen["command"], seen["how"] = command, how
        return subprocess.CompletedProcess(command, code, stdout, stderr)

    return run, seen


def test_the_child_is_handed_what_the_hearth_hands_attend(checker, env):
    import child_env
    run, seen = standing_in("claude-sonnet-4-5 (anthropic): Hello")
    code, lines = checker.check("first", env, run=run)
    assert code == 0
    assert seen["how"]["env"] == child_env.waking_environment("first", env)
    assert seen["how"]["env"]["ANTHROPIC_API_KEY"] == KEY
    for name in HOST_SECRETS:
        assert name not in seen["how"]["env"]
    assert seen["how"]["cwd"] == checker.REPO
    assert seen["command"][1:3] == ["check_child_call.py", checker.INSIDE]
    assert lines[-1] == "claude-sonnet-4-5 (anthropic): Hello"


def test_only_the_names_of_what_it_is_handed_are_printed(checker, env):
    run, _ = standing_in("m (anthropic): Hello")
    _, lines = checker.check("first", env, run=run)
    assert lines[0].startswith("The child is handed: ")
    assert "ANTHROPIC_API_KEY" in lines[0] and KEY not in lines[0]
    assert str(env) not in lines[0]


def test_a_key_in_what_the_child_says_is_never_printed(checker, env):
    run, _ = standing_in("m (anthropic): " + KEY)
    _, lines = checker.check("first", env, run=run)
    assert KEY not in "\n".join(lines)
    assert lines[-1] == "m (anthropic): (a key)"


def test_a_child_that_stops_early_is_told_by_its_error_s_kind_alone(checker, env):
    stderr = ("Traceback (most recent call last):\n  File \"x.py\", line 1\n"
              "ModuleNotFoundError: No module named 'something " + KEY + "'\n")
    run, _ = standing_in(stderr=stderr, code=1)
    code, lines = checker.check("first", env, run=run)
    assert code == 1
    assert lines[-1] == ("The child stopped with exit code 1 on ModuleNotFoundError, "
                         "before it said anything.")
    assert KEY not in "\n".join(lines) and "something" not in "\n".join(lines)


def test_no_spend_hands_a_stand_in_for_each_key(checker, env):
    run, seen = standing_in("m (anthropic): AuthenticationError", code=1)
    code, lines = checker.check("first", env, no_spend=True, run=run)
    assert seen["how"]["env"]["ANTHROPIC_API_KEY"] == checker.STAND_IN
    assert KEY not in seen["how"]["env"].values()
    assert code == 0
    assert lines[-1].startswith("The model's server refused the stand-in key")


def test_no_spend_where_the_call_went_nowhere(checker, env):
    run, _ = standing_in("m (anthropic): APIConnectionError", code=1)
    code, lines = checker.check("first", env, no_spend=True, run=run)
    assert code == 1
    assert lines[-1] == "The call did not reach the model's server as expected."


def test_an_agent_not_founded_here(checker, env):
    run, seen = standing_in()
    assert checker.check("no-such-agent", env, run=run) == (
        2, ["No agent of that id is founded here; nothing was tried."])
    assert seen == {}


def test_main_asks_for_one_agent_and_data_dir(checker, monkeypatch, capsys):
    assert checker.main([]) == 2
    assert "Say one agent" in capsys.readouterr().out
    monkeypatch.delenv("DATA_DIR")
    assert checker.main(["first"]) == 2
    assert "DATA_DIR is not set" in capsys.readouterr().out


def test_inside_prints_the_model_s_answer(checker, monkeypatch, capsys):
    import ping_model

    class Client:
        class messages:
            @staticmethod
            def create(**asked):
                assert asked["messages"] == [{"role": "user", "content": ping_model.ASKED}]

                class Reply:
                    content = [type("Text", (), {"text": " Hello. "})()]
                return Reply()

    monkeypatch.setattr(ping_model, "client_for", lambda provider: Client())
    assert checker.inside("claude-sonnet-4-5") == 0
    assert capsys.readouterr().out == "claude-sonnet-4-5 (anthropic): Hello.\n"


def test_a_real_child_starts_with_child_env_s_environment(checker, env, monkeypatch):
    # with no key on the host, the child is handed none and stops before any request:
    # the launch itself (the interpreter, the imports, DATA_DIR) is what is tried here
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    code, lines = checker.check("first", env)
    assert code == 1
    assert lines[-1] == "no key for anthropic in this window"
    assert "ANTHROPIC_API_KEY" not in lines[0]
