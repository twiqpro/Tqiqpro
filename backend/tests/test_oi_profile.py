from app.indicators.oi_profile import build_oi_profile


def test_build_oi_profile_strikes_and_resistance() -> None:
    chain = {
        "last_price": 23606.0,
        "oc": {
            "23550.000000": {"ce": {"oi": 100}, "pe": {"oi": 500}},
            "23600.000000": {"ce": {"oi": 200}, "pe": {"oi": 300}},
            "23700.000000": {"ce": {"oi": 9000}, "pe": {"oi": 8000}},
            "23800.000000": {"ce": {"oi": 50}, "pe": {"oi": 40}},
        },
    }
    out = build_oi_profile(chain, spot=23606, step=50, range_strikes=8)
    strikes = [s["strike"] for s in out["strikes"]]
    assert 23700 in strikes
    assert out["resistance"] is not None
    assert out["resistance"]["level"] == 23700
    assert out["support"] is not None
    assert out["support"]["level"] == 23550
