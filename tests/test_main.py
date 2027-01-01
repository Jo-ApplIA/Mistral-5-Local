from app import main as app_main


class FakeAgent:
    def __init__(self):
        self.messages = []

    def run(self, text):
        self.messages.append(text)
        return f"écho: {text}"


def test_cli_requires_token(capsys):
    assert app_main.run_cli(None, None) == 2
    assert "GITHUB_TOKEN" in capsys.readouterr().out


def test_cli_echo_and_quit(monkeypatch, capsys):
    agent = FakeAgent()
    monkeypatch.setattr(app_main, "build_agent", lambda *args, **kwargs: agent)
    inputs = iter(["bonjour", "quit"])
    code = app_main.run_cli(
        None, "token", input_fn=lambda prompt="": next(inputs), print_fn=print
    )
    assert code == 0
    assert agent.messages == ["bonjour"]
    assert "écho: bonjour" in capsys.readouterr().out


def test_cli_ignores_empty_input(monkeypatch):
    agent = FakeAgent()
    monkeypatch.setattr(app_main, "build_agent", lambda *args, **kwargs: agent)
    inputs = iter(["", "quit"])
    code = app_main.run_cli(
        None,
        "token",
        input_fn=lambda prompt="": next(inputs),
        print_fn=lambda *args: None,
    )
    assert code == 0
    assert agent.messages == []
