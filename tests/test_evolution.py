"""اختبارات بسيطة لآلية التطوير الذاتي وإدارة القواعد (evolution.py)."""

from pathlib import Path

from evolution import EvolutionManager


def test_add_list_and_delete_rule(tmp_path: Path) -> None:
    rules_file = tmp_path / "system_rules.json"
    manager = EvolutionManager(rules_file=rules_file)

    assert manager.get_state()["version"] == 1
    assert manager.list_rules() == []

    rule = manager.add_rule("اكتب أمثلة Python قصيرة ومباشرة", source_feedback="الرد طويل جداً")
    assert rule["id"] == 1
    assert manager.get_state()["version"] == 2
    assert len(manager.list_rules()) == 1
    assert "اكتب أمثلة Python" in manager.format_rules_for_prompt()

    deleted = manager.delete_rule(1)
    assert deleted is True
    assert manager.get_state()["version"] == 3
    assert manager.list_rules() == []
    assert len(manager.get_state()["history"]) == 2


def test_delete_missing_rule_returns_false(tmp_path: Path) -> None:
    rules_file = tmp_path / "system_rules.json"
    manager = EvolutionManager(rules_file=rules_file)

    assert manager.delete_rule(99) is False
    assert manager.get_state()["version"] == 1


def test_evolve_from_feedback_heuristic_without_ollama(tmp_path: Path) -> None:
    rules_file = tmp_path / "system_rules.json"
    manager = EvolutionManager(rules_file=rules_file)

    rule = manager.evolve_from_feedback("اجعل الشرح بالعربية الفصحى المبسطة", client=None)
    assert rule["id"] == 1
    assert "اجعل الشرح بالعربية" in rule["text"]
    assert manager.get_state()["version"] == 2
