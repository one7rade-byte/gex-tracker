"""STRONG_BUY RSI leg (research P8(c), 2026-11-28). Run: python3 -m pytest tests/ or python3 tests/test_strong_buy_rsi.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from regime_analyzer import get_regime_signal, STRONG_BUY_RSI_MAX

# composite, hyg, gex, rsi, skew, vix
LEGS = dict(composite=4.7, hyg=79.0, gex=-12.0, skew=145.0, vix=20.0)


def sig(rsi, **kw):
    a = dict(LEGS, **kw)
    return get_regime_signal(a["composite"], a["hyg"], a["gex"], rsi, a["skew"], a["vix"])


def test_threshold_value():
    assert STRONG_BUY_RSI_MAX == 40


def test_rsi_below_40_is_strong_buy():
    assert sig(38.1) == "STRONG_BUY"   # live 2026-10-26
    assert sig(39.99) == "STRONG_BUY"


def test_rsi_40_to_50_demoted_to_buy_watch():
    assert sig(40.0) == "BUY_WATCH"
    assert sig(47.6) == "BUY_WATCH"    # live 2026-10-16 first fire
    assert sig(49.9) == "BUY_WATCH"


def test_other_legs_unchanged():
    assert sig(35.0, skew=130.0) == "BUY_WATCH"      # SKEW leg still required
    assert sig(35.0, gex=-8.0) == "BUY_WATCH"        # GEX < -10 still required
    assert sig(35.0, composite=0.5) == "BUY_WATCH"   # composite >= 1 still required
    assert sig(35.0, composite=-3.5) == "DEFENSIVE"
    assert sig(55.0) == "BUY_WATCH"


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
    print("ok")
