from loop_ai.hardware import recommended_profile


def test_unknown_memory_uses_conservative_profile() -> None:
    assert recommended_profile({"memory_total_bytes": None}) == "conservative"


def test_low_resource_profile() -> None:
    assert recommended_profile({"memory_total_bytes": 3 * 1024**3, "cpu_logical_cores": 8}) == "mobile_or_low_resource"


def test_balanced_profile() -> None:
    assert recommended_profile({"memory_total_bytes": 6 * 1024**3, "cpu_logical_cores": 4}) == "balanced"


def test_high_throughput_profile() -> None:
    assert recommended_profile({"memory_total_bytes": 16 * 1024**3, "cpu_logical_cores": 8}) == "high_throughput"
