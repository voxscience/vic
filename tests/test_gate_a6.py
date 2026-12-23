"""Decision 0060 A6: the gate fails when more than 5% of its known-planet reviews ran without a Gaia answer."""
import importlib.util, pathlib
spec = importlib.util.spec_from_file_location("gate", pathlib.Path(__file__).resolve().parents[1] / "tools" / "gate.py")

def test_degraded_threshold():
    g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
    assert g.review_degraded(166, 168) and g.review_degraded(9, 168)
    assert not g.review_degraded(8, 168) and not g.review_degraded(0, 168)
