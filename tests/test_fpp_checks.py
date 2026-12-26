"""L61: tools/fpp.py rejects degenerate TRICERATOPS output and output without the background scenarios."""
import importlib.util, pathlib, pytest
pd = pytest.importorskip("pandas")
spec = importlib.util.spec_from_file_location("fpp", pathlib.Path(__file__).resolve().parents[1] / "tools" / "fpp.py")
fpp = importlib.util.module_from_spec(spec); spec.loader.exec_module(fpp)


def tab(names, probs): return pd.DataFrame(dict(scenario=names, prob=probs))


def test_ok_returns_background_sum():
    assert fpp.check_probs(tab(["TP", "EB", "DTP", "BEB"], [0.9, 0.05, 0.03, 0.02]), 1) == pytest.approx(0.05)


@pytest.mark.parametrize("t", [
    tab(["", "", ""], [0.3, 0.3, 0.4]),                      # blank names
    tab(["TP", "EB", "DTP"], [1 / 3, 1 / 3, 1 / 3]),        # uniform (the FPP = 20/21 case)
    tab(["TP", "EB", "DTP"], [0.5, float("nan"), 0.5]),     # non-finite
    tab(["TP", "EB", "PTP"], [0.8, 0.1, 0.1]),              # background scenarios missing
])
def test_rejects(t):
    with pytest.raises(SystemExit):
        fpp.check_probs(t, 1)
