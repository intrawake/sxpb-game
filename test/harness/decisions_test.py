import io
import json
import signal
import sys
import urllib.request

import pytest

from sxpb_game.harness import sxpb_game_main as server


@pytest.fixture
def play(monkeypatch, tmp_path):
    trace = tmp_path / "trace.jsonl"
    monkeypatch.setattr(signal, "signal", lambda *args: None)

    def run(game, players, turns, *flags):
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "server",
                "--game",
                game,
                "--players",
                "(()) " + players,
                "--model_by_name",
                "(pick (fullname local/decider) ((answer_as choice))) (talk (fullname chat) ((answer_as string)))",
                "--openai_api_url",
                "http://example.invalid/v1/chat/completions",
                "--trace_jsonl",
                str(trace),
                "--turn_limit",
                str(turns),
                *flags,
            ],
        )
        exits = []
        server.main(exit_func=exits.append)
        assert not exits
        return [json.loads(line) for line in trace.read_text().splitlines()]

    return run


def decisions(monkeypatch, *moves):
    requests = []
    replies = iter(moves)

    def serve(request, timeout):
        requests.append((request.full_url, json.loads(request.data)))
        answer = {"type": "choice", "name": "move", "choice": next(replies, None)}
        return io.BytesIO(json.dumps({"answers": [answer]}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", serve)
    return requests


def test_clue_then_two_operative_decisions(play, monkeypatch):
    words = ["ICE CREAM", "ICE", "SNOW"] + [f"W{i}" for i in range(22)]
    monkeypatch.setattr("random.sample", lambda population, k: words)
    monkeypatch.setattr("random.shuffle", lambda values: None)
    chat = []

    def give_clue(model, messages, **kwargs):
        chat.append((model, kwargs))
        return '```sxpb > /dev/stdout\n(answer "COLD 2")\n```', None, None

    monkeypatch.setattr(server, "call_api", give_clue)
    requests = decisions(monkeypatch, "ICE CREAM", ".")
    trace = play(
        "codenames",
        "(() (algorithm random)) (() (model talk)) (() (algorithm random)) (() (model pick)) (() (model pick))",
        3,
    )
    assert [row["txt"] for row in trace] == ["COLD 2", "ICE CREAM", "."]
    assert len(chat) == 1 and "answer_as" not in chat[0][1]
    (url, first), (_, second) = requests
    assert url == "http://example.invalid/v1/decisions"
    assert first["model"] == "local/decider"
    assert "COLD 2" in first["input"] and "assassin" not in first["input"]
    assert [c["value"] for c in second["questions"][0]["choices"]] == words[1:] + ["."]
    assert trace[1]["api_request"] == first
    assert trace[1]["api_response"]["answers"][0]["choice"] == "ICE CREAM"


def test_reject_unsupported_seat_before_play(play, capsys):
    with pytest.raises(SystemExit):
        play(
            "codenames",
            "(() (algorithm random)) (() (algorithm random)) (() (model pick)) (() (algorithm random)) (() (algorithm random))",
            1,
        )
    assert "Blue_Spymaster" in capsys.readouterr().err


def test_forced_square_needs_no_request_or_postgame_chat(play, monkeypatch):
    requests = decisions(monkeypatch)
    trace = play(
        "tictactoe",
        "(() (model pick) (premoves (()) a1 c1 a2 b3)) (() (algorithm random) (premoves (()) b1 b2 c2 a3))",
        9,
        "--postgame_on",
        "--openai_api_url",
        "",
    )
    assert requests == []
    forced = trace[-1]
    assert forced["txt"] == "c3" and forced["valid"]
    assert forced["model"] == "local/decider"
    assert forced["prompt"] is None and forced["response"] is None


def test_unoffered_column_shorthand_is_not_a_choice(play, monkeypatch):
    requests = decisions(monkeypatch, "a", "a2")
    trace = play(
        "connect_four",
        "(() (algorithm random) (premoves (()) a1)) (() (model pick))",
        2,
        "--retry_limit",
        "2",
    )
    assert [row["valid"] for row in trace] == [True, False, True]
    assert requests[0] == requests[1]
    assert trace[1]["api_response"]["answers"][0]["choice"] == "a"
    assert trace[-1]["txt"] == "a2"


def test_blackjack_hides_hole_card_and_drops_double_after_hit(play, monkeypatch):
    requests = decisions(monkeypatch, "hit", "stand")
    play(
        "blackjack",
        "(() (algorithm random) (premoves (()) S5 DA H4 C7 S8)) (() (model pick))",
        7,
    )
    (_, before), (_, after) = requests
    assert "C7" not in before["input"] and "C7" not in after["input"]
    assert {c["value"] for c in before["questions"][0]["choices"]} == {
        "hit",
        "stand",
        "double",
    }
    assert all(c["description"] for c in before["questions"][0]["choices"])
    assert {c["value"] for c in after["questions"][0]["choices"]} == {"hit", "stand"}
