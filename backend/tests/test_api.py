from tests.conftest import BY_CATEGORY, TOTAL


def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"


def test_swagger_is_available(client):
    assert client.get("/docs").status_code == 200
    schema = client.get("/openapi.json").json()
    assert "/api/quiz/submit" in schema["paths"]


def test_frontend_is_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


# ------------------------------------------------------------------- patterns


def test_list_patterns(client):
    patterns = client.get("/api/patterns").json()
    assert len(patterns) == TOTAL
    assert {"slug", "name", "category", "color", "icon"} <= patterns[0].keys()


def test_search_modes(client):
    fuzzy = client.get("/api/patterns", params={"q": "singelton", "mode": "fuzzy"}).json()
    assert fuzzy[0]["slug"] == "singleton"

    by_name = client.get("/api/patterns", params={"q": "singelton", "mode": "name"}).json()
    assert by_name == []

    fulltext = client.get("/api/patterns", params={"q": "подписк"}).json()
    assert "observer" in [p["slug"] for p in fulltext]


def test_category_filter(client):
    patterns = client.get("/api/patterns", params={"category": "behavioral"}).json()
    assert len(patterns) == BY_CATEGORY["behavioral"]
    assert {p["category"] for p in patterns} == {"behavioral"}


def test_invalid_query_parameters(client):
    assert client.get("/api/patterns", params={"mode": "magic"}).status_code == 422
    assert client.get("/api/patterns", params={"category": "unknown"}).status_code == 422
    assert client.get("/api/patterns", params={"q": "x" * 61}).status_code == 422


def test_status_filter_requires_client_id(client):
    response = client.get("/api/patterns", params={"status": "new"})
    assert response.status_code == 400
    assert "X-Client-Id" in response.json()["detail"]


def test_pattern_detail(client):
    pattern = client.get("/api/patterns/chain-of-responsibility").json()
    assert pattern["name"] == "Chain of Responsibility"
    assert pattern["question_count"] == 3
    assert pattern["uses"]


def test_unknown_pattern_returns_404(client):
    response = client.get("/api/patterns/unknown")
    assert response.status_code == 404
    assert response.json() == {"detail": "Pattern 'unknown' not found"}


def test_categories(client):
    categories = {c["key"]: c for c in client.get("/api/patterns/categories").json()}
    assert categories["creational"]["total"] == BY_CATEGORY["creational"]
    assert categories["behavioral"]["color"] == "#b026ff"


# ----------------------------------------------------------------------- quiz


def test_quiz_does_not_leak_answers(client):
    quiz = client.get("/api/quiz", params={"pattern": "mediator"}).json()
    assert len(quiz["questions"]) == 3
    for question in quiz["questions"]:
        assert "correct_index" not in question
        assert question["pattern_slug"] == "mediator"


def test_mixed_quiz_by_category(client):
    quiz = client.get("/api/quiz", params={"category": "structural", "size": 6}).json()
    assert quiz["pattern_slug"] is None
    assert len(quiz["questions"]) == 6


def test_quiz_size_is_validated(client):
    assert client.get("/api/quiz", params={"size": 0}).status_code == 422
    assert client.get("/api/quiz", params={"size": 100}).status_code == 422


def test_submit_perfect_quiz(client, headers, correct_answers):
    quiz = client.get("/api/quiz", params={"pattern": "singleton"}).json()
    payload = {"pattern_slug": "singleton", "answers": correct_answers(quiz["questions"])}

    response = client.post("/api/quiz/submit", json=payload, headers=headers)

    assert response.status_code == 201
    result = response.json()
    assert result["correct"] == result["total"] == 3
    assert result["passed"] is True
    assert all(answer["is_correct"] for answer in result["answers"])


def test_submit_wrong_answers(client, headers, correct_answers):
    quiz = client.get("/api/quiz", params={"pattern": "builder"}).json()
    answers = [
        {"question_id": a["question_id"], "selected": (a["selected"] + 1) % 4}
        for a in correct_answers(quiz["questions"])
    ]
    result = client.post(
        "/api/quiz/submit", json={"pattern_slug": "builder", "answers": answers}, headers=headers
    ).json()
    assert result["correct"] == 0
    assert result["passed"] is False
    assert result["answers"][0]["explanation"]


def test_submit_validation(client, headers):
    def submit(payload, request_headers=headers):
        return client.post("/api/quiz/submit", json=payload, headers=request_headers)

    assert submit({"answers": []}).status_code == 422
    duplicate = [{"question_id": 1, "selected": 0}, {"question_id": 1, "selected": 1}]
    assert submit({"answers": duplicate}).status_code == 422
    assert submit({"answers": [{"question_id": 1, "selected": -1}]}).status_code == 422
    assert submit({"answers": [{"question_id": 99999, "selected": 0}]}).status_code == 400
    assert submit({"answers": [{"question_id": 1, "selected": 7}]}).status_code == 400
    assert submit({"pattern_slug": "nope", "answers": [{"question_id": 1, "selected": 0}]}).status_code == 404
    assert submit({"answers": [{"question_id": 1, "selected": 0}]}, {}).status_code == 401  # no identity
    assert submit({"answers": [{"question_id": 1, "selected": 0}]}, {"X-Client-Id": "abc"}).status_code == 422


def test_question_must_belong_to_pattern(client, headers):
    quiz = client.get("/api/quiz", params={"pattern": "singleton"}).json()
    payload = {
        "pattern_slug": "mediator",
        "answers": [{"question_id": quiz["questions"][0]["id"], "selected": 0}],
    }
    response = client.post("/api/quiz/submit", json=payload, headers=headers)
    assert response.status_code == 400


# ------------------------------------------------------------ progress & dash


def test_mark_studied_is_idempotent(client, headers):
    client.post("/api/progress/facade", headers=headers)
    progress = client.post("/api/progress/facade", headers=headers).json()
    assert progress["studied"] == 1
    assert progress["items"][0]["pattern_slug"] == "facade"


def test_mark_unknown_pattern(client, headers):
    assert client.post("/api/progress/unknown", headers=headers).status_code == 404


def test_progress_is_isolated_between_learners(client, headers):
    client.post("/api/progress/proxy", headers=headers)
    other = {"X-Client-Id": "11111111-2222-4333-8444-555555555555"}
    assert client.get("/api/progress", headers=other).json()["studied"] == 0


def test_status_filter(client, headers):
    client.post("/api/progress/adapter", headers=headers)
    studied = client.get("/api/patterns", params={"status": "studied"}, headers=headers).json()
    assert [p["slug"] for p in studied] == ["adapter"]
    new = client.get("/api/patterns", params={"status": "new"}, headers=headers).json()
    assert len(new) == TOTAL - 1


def test_quiz_updates_progress_and_dashboard(client, headers, correct_answers):
    client.post("/api/progress/state", headers=headers)
    quiz = client.get("/api/quiz", params={"pattern": "state"}).json()
    client.post(
        "/api/quiz/submit",
        json={"pattern_slug": "state", "answers": correct_answers(quiz["questions"])},
        headers=headers,
    )

    progress = client.get("/api/progress", headers=headers).json()
    assert progress["mastered"] == 1
    assert progress["items"][0]["best_score"] == 1.0

    dashboard = client.get("/api/dashboard", headers=headers).json()
    assert dashboard["studied"] == 1
    assert dashboard["mastered"] == 1
    assert dashboard["quiz_attempts"] == 1
    assert dashboard["quizzes_passed"] == 1
    assert dashboard["history"][0]["pattern_name"] == "State"
    assert [a["kind"] for a in dashboard["activity"]] == ["mastered", "quiz", "studied"]
    behavioral = next(c for c in dashboard["categories"] if c["key"] == "behavioral")
    assert behavioral["mastered"] == 1
    assert dashboard["recommendation"]["slug"] == "singleton"


def test_mixed_quiz_is_recorded_without_mastery(client, headers, correct_answers):
    quiz = client.get("/api/quiz", params={"size": 4}).json()
    client.post(
        "/api/quiz/submit", json={"answers": correct_answers(quiz["questions"])}, headers=headers
    )
    dashboard = client.get("/api/dashboard", headers=headers).json()
    assert dashboard["quiz_attempts"] == 1
    assert dashboard["mastered"] == 0
    assert dashboard["history"][0]["pattern_name"] == "Смешанный тест"


def test_reset_progress(client, headers):
    client.post("/api/progress/composite", headers=headers)
    reset = client.delete("/api/progress", headers=headers).json()
    assert reset["studied"] == 0
    dashboard = client.get("/api/dashboard", headers=headers).json()
    assert dashboard["activity"] == []
    assert dashboard["quiz_attempts"] == 0


def test_empty_dashboard(client, headers):
    dashboard = client.get("/api/dashboard", headers=headers).json()
    assert dashboard["completion"] == 0
    assert dashboard["average_score"] == 0
    assert dashboard["recommendation"]["slug"] == "singleton"
    assert dashboard["recommendation"]["action"] == "study"
    assert dashboard["pass_threshold"] == 0.7


# --------------------------------------------------------------- architecture


def test_architecture_returns_real_source(client):
    entries = {e["key"]: e for e in client.get("/api/architecture").json()}
    assert set(entries) == {
        "singleton", "factory", "strategy", "repository", "observer", "facade", "adapter"
    }
    categories = {e["category"] for e in entries.values()}
    assert {"creational", "structural", "behavioral"} <= categories
    singleton = entries["singleton"]["snippets"][0]
    assert singleton["file"] == "backend/app/config.py"
    assert "class SingletonMeta" in singleton["code"]


def test_structural_patterns_point_to_real_code(client):
    entries = {e["key"]: e for e in client.get("/api/architecture").json()}
    adapter = entries["adapter"]["snippets"][1]
    assert adapter["file"] == "backend/app/security.py"
    assert "class Pbkdf2PasswordHasher(PasswordHasher)" in adapter["code"]
    assert "def login" in entries["facade"]["snippets"][0]["code"]


def test_architecture_principles_cover_oop_and_solid(client):
    principles = client.get("/api/architecture/principles").json()
    keys = {p["key"] for p in principles}
    assert {"srp", "ocp", "lsp", "isp", "dip", "encapsulation", "inheritance", "abstraction"} <= keys
    assert all(snippet["code"] for p in principles for snippet in p["snippets"])


def test_architecture_decisions(client):
    decisions = client.get("/api/architecture/decisions").json()
    assert len(decisions) >= 5
    assert all(d["alternatives"] and d["reason"] for d in decisions)


def test_pattern_detail_includes_analysis(client):
    analysis = client.get("/api/patterns/visitor").json()["analysis"]
    assert analysis["pros"] and analysis["cons"] and analysis["alternatives"]
    assert "composite" in analysis["related"]
