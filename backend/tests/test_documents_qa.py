"""Questions-réponses (§26.7): public corpus only, cited answers, refusal, local model only."""
import pytest

from apps.core.models import SiteSettings
from apps.documents import qa

from .doc_factories import make_doc

pytestmark = pytest.mark.django_db

TEXT = "graph neural networks recommend medication from patient records"


@pytest.fixture
def enabled(settings):
    settings.QA_MIN_SIM = 0.3
    s = SiteSettings.load()
    s.qa_active = True
    s.save()


@pytest.fixture
def llm(monkeypatch):
    """Fake local model: records the prompts it receives, returns a canned answer."""
    calls = {"prompts": [], "reply": "Graph neural networks recommend medication [1]."}

    def fake(prompt):
        calls["prompts"].append(prompt)
        return calls["reply"]

    monkeypatch.setattr(qa, "generate", fake)
    return calls


def ask(api, question=TEXT):
    return api.post("/api/search/ask/", {"question": question}, format="json")


def test_disabled_by_default(api):
    assert ask(api).status_code == 403


def test_cited_answer_with_warning(api, enabled, llm):
    doc = make_doc("GNN for medication", texte=TEXT, page=4)
    body = ask(api).json()
    assert body["statut"] == "reponse" and "[1]" in body["reponse"]
    assert body["avertissement"] == qa.WARNING
    assert [(s["document_id"], s["page"]) for s in body["sources"]] == [(doc.id, 4)]


def test_non_public_text_never_reaches_the_model(api, enabled, llm):
    make_doc("Public", texte=TEXT + " publicmarker")
    make_doc("Private", texte=TEXT + " privatemarker", visibilite="PRIVE")
    make_doc("Internal", texte=TEXT + " internalmarker", visibilite="INTERNE")
    make_doc("Abstract only", texte=TEXT + " resumemarker", visibilite="PUBLIC_RESUME")
    make_doc("Unpublished", texte=TEXT + " draftmarker", statut="A_VERIFIER")
    embargo = make_doc("Embargoed", texte=TEXT + " embargomarker", visibilite="PRIVE")
    embargo.visibilite_apres_embargo = "PUBLIC"
    embargo.save()
    llm["reply"] = "Answer [1] [2] [3]."
    body = ask(api).json()
    prompt = llm["prompts"][0]
    assert "publicmarker" in prompt
    for marker in ("private", "internal", "resume", "draft", "embargo"):
        assert f"{marker}marker" not in prompt
    assert {s["titre"] for s in body["sources"]} == {"Public"}
    assert "[2]" not in body["reponse"]  # citations of no retrieved source are dropped


def test_refuses_without_close_passage(api, enabled, llm):
    make_doc("GNN", texte=TEXT)
    body = ask(api, "volcanic eruption forecasting in iceland").json()
    assert body["statut"] == "refus" and body["sources"] == [] and not llm["prompts"]


def test_model_says_it_does_not_know(api, enabled, llm):
    make_doc("GNN", texte=TEXT)
    llm["reply"] = "JE NE SAIS PAS"
    assert ask(api).json()["statut"] == "refus"


@pytest.mark.parametrize("reply", [None, "An answer that cites nothing.", "Wrong source [7]."])
def test_falls_back_to_passages(api, enabled, llm, reply):
    make_doc("GNN", texte=TEXT, page=2)
    llm["reply"] = reply
    body = ask(api).json()
    assert body["statut"] == "extraits" and body["reponse"] == ""
    assert body["sources"][0]["page"] == 2 and TEXT in body["sources"][0]["extrait"]


def test_question_is_validated(api, enabled, llm):
    assert ask(api, "x").status_code == 400
    assert ask(api, "y" * 501).status_code == 400


def test_no_model_configured_means_no_network(settings):
    settings.LLM_URL = ""
    assert qa.generate("anything") is None


def test_follow_up_uses_the_conversation(api, enabled, llm):
    """A short follow-up is searched together with the previous question, and the model sees
    the earlier exchange (without its old [n] markers) before the sources."""
    make_doc("GNN", texte=TEXT)
    historique = [{"question": "graph neural networks for medication",
                   "reponse": "They recommend medication from patient records [1]."}]
    r = api.post("/api/search/ask/", {"question": "and from patient records?",
                                      "historique": historique}, format="json")
    assert r.status_code == 200 and r.json()["statut"] == "reponse"
    prompt = llm["prompts"][-1]
    assert prompt.index("Questions précédentes") < prompt.index("Sources")
    assert "graph neural networks for medication" in prompt
    assert "They recommend" not in prompt  # earlier answers are not fed back
    assert "Question : and from patient records?" in prompt


def test_history_is_bounded(api, enabled, llm):
    make_doc("GNN", texte=TEXT)
    too_long = [{"question": "q", "reponse": "r"}] * 11
    r = api.post("/api/search/ask/", {"question": TEXT, "historique": too_long}, format="json")
    assert r.status_code == 400
    many = [{"question": f"question {i}", "reponse": "x" * 3000} for i in range(6)]
    api.post("/api/search/ask/", {"question": TEXT, "historique": many}, format="json")
    prompt = llm["prompts"][-1]
    assert "question 2" not in prompt and "question 5" in prompt  # last 3 turns only
    assert "xxx" not in prompt
