import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "gae_harness"


def test_all_python_modules_parse():
    for path in SRC.glob("*.py"):
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def test_expected_agent_and_component_classes_exist():
    agent_tree = ast.parse((SRC / "agent.py").read_text(encoding="utf-8"))
    component_tree = ast.parse((SRC / "components.py").read_text(encoding="utf-8"))
    agent_classes = {node.name for node in agent_tree.body if isinstance(node, ast.ClassDef)}
    component_classes = {node.name for node in component_tree.body if isinstance(node, ast.ClassDef)}
    assert {"VanillaTerminalAgent", "MEATerminalAgent", "_BaseTerminalAgent"} <= agent_classes
    assert {"TerminalPlanner", "TerminalCritic", "LocalMemory", "SkillBank"} <= component_classes


def test_nscc_bootstrap_is_present():
    bootstrap = SRC / "nscc_bootstrap.sh"
    assert bootstrap.is_file()
    assert "APT::Sandbox::User" in bootstrap.read_text(encoding="utf-8")
