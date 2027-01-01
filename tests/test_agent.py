from app.agent import Agent, extract_json


class FakeModel:
    def __init__(self, replies):
        self._replies = list(replies)
        self.messages_history = []

    def generate(self, messages, **kwargs):
        self.messages_history.append(messages)
        return self._replies.pop(0)


class FakeConnector:
    def __init__(self):
        self.calls = []

    def list_repos(self, username=None):
        self.calls.append(("list_repos", username))
        return [{"name": "demo"}]

    def create_issue(self, repo, title, body=""):
        self.calls.append(("create_issue", repo, title))
        return {"number": 42}


def test_extract_json_handles_surrounding_text():
    assert extract_json('Voici : {"answer": "salut"} merci') == {"answer": "salut"}
    assert extract_json("pas de json") is None


def test_agent_returns_final_answer():
    model = FakeModel(['{"answer": "Bonjour !"}'])
    agent = Agent(model, FakeConnector())
    assert agent.run("salut") == "Bonjour !"


def test_agent_executes_tool_then_answers():
    model = FakeModel(
        [
            '{"tool": "list_repos", "args": {}}',
            '{"answer": "Tu as un repo : demo."}',
        ]
    )
    connector = FakeConnector()
    agent = Agent(model, connector)
    answer = agent.run("Quels sont mes repos ?")
    assert answer == "Tu as un repo : demo."
    assert connector.calls == [("list_repos", None)]
    second_call_messages = model.messages_history[1]
    assert any("demo" in message["content"] for message in second_call_messages)


def test_unknown_tool_is_reported_to_model():
    model = FakeModel(
        [
            '{"tool": "delete_everything", "args": {}}',
            '{"answer": "Outil invalide, je corrige."}',
        ]
    )
    agent = Agent(model, FakeConnector())
    assert agent.run("fais quelque chose") == "Outil invalide, je corrige."
    assert len(model.messages_history) == 2


def test_write_tool_is_blocked_without_confirmation():
    connector = FakeConnector()
    model = FakeModel(
        [
            '{"tool": "create_issue", "args": {"repo": "o/r", "title": "Bug"}}',
            '{"answer": "Action annulee."}',
        ]
    )
    confirmations = []
    agent = Agent(
        model,
        connector,
        confirm_write=lambda summary: confirmations.append(summary) or False,
    )
    agent.run("crée une issue")
    assert connector.calls == []
    assert len(confirmations) == 1


def test_write_tool_executes_after_confirmation():
    connector = FakeConnector()
    model = FakeModel(
        [
            '{"tool": "create_issue", "args": {"repo": "o/r", "title": "Bug"}}',
            '{"answer": "Issue créée."}',
        ]
    )
    agent = Agent(model, connector, confirm_write=lambda summary: True)
    assert agent.run("crée une issue") == "Issue créée."
    assert connector.calls == [("create_issue", "o/r", "Bug")]


def test_write_tool_blocked_when_no_confirm_callback():
    connector = FakeConnector()
    model = FakeModel(
        [
            '{"tool": "create_issue", "args": {"repo": "o/r", "title": "Bug"}}',
            '{"answer": "Action annulee."}',
        ]
    )
    agent = Agent(model, connector)
    agent.run("crée une issue")
    assert connector.calls == []


def test_plain_text_reply_is_returned_as_answer():
    model = FakeModel(["Réponse en texte libre."])
    agent = Agent(model, FakeConnector())
    assert agent.run("salut") == "Réponse en texte libre."
