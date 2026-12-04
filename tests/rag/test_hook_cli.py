"""pg_common.knowledge picks up pg_rag; the CLI works."""
from pg_common.knowledge import BaselineKnowledgeAssistant, KnowledgeAssistant, get_knowledge_assistant
from pg_rag.assistant import RagKnowledgeAssistant
from pg_rag.cli import main


def test_knowledge_hook(monkeypatch):
    ka = get_knowledge_assistant()
    assert isinstance(ka, RagKnowledgeAssistant) and isinstance(ka, KnowledgeAssistant)
    monkeypatch.setenv("PG_KNOWLEDGE", "baseline")
    assert isinstance(get_knowledge_assistant(), BaselineKnowledgeAssistant)


def test_cli_ask_and_guards(capsys):
    assert main(["ask", "How often must the EL camera lens be cleaned?", "--as", "mp.vikram"]) == 0
    out = capsys.readouterr().out
    assert "7 days" in out and "MNT-EL-020 rev A" in out
    assert main(["benchmark", "--split", "heldout"]) == 2
    assert main(["checklist"]) == 0
    assert "| pdf | structured | 8 | 0 | - |" in capsys.readouterr().out


def test_cli_experiment_rejects_unknown_setting():
    """Day 2 M4 'If it breaks': a wrong setting name must raise ValidationError, not be dropped silently."""
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        main(["experiment", "--change", "topk=6"])
