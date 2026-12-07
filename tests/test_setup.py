"""Tests for CalcX project setup and configuration."""

from config import (
    BASE_DIR,
    check_environment,
    load_app_config,
    load_database_config,
)


def test_project_folders_exist():
    required_folders = (
        "calculator",
        "interface",
        "ai",
        "database",
        "tests",
    )

    for folder in required_folders:
        assert (BASE_DIR / folder).is_dir(), (
            f"Missing project folder: {folder}"
        )


def test_packages_have_init_files():
    packages = (
        "calculator",
        "interface",
        "ai",
        "database",
    )

    for package in packages:
        init_file = BASE_DIR / package / "__init__.py"

        assert init_file.is_file(), (
            f"Missing __init__.py in {package}"
        )


def test_database_config_has_valid_values():
    cfg = load_database_config()

    assert cfg.host
    assert isinstance(cfg.port, int)
    assert 0 < cfg.port <= 65535
    assert cfg.name
    assert cfg.test_name
    assert cfg.name != cfg.test_name
    assert cfg.test_name.endswith("_test")


def test_check_environment_returns_list():
    result = check_environment()

    assert isinstance(result, list)

    assert all(
        isinstance(problem, str)
        for problem in result
    )


def test_app_config_falls_back_on_bad_values(monkeypatch):
    monkeypatch.setenv("ANGLE_MODE", "banana")
    monkeypatch.setenv("DECIMAL_PRECISION", "99")
    monkeypatch.setenv("THEME", "neon")

    cfg = load_app_config()

    assert cfg.default_angle_mode == "DEG"
    assert cfg.decimal_precision == 10
    assert cfg.theme == "dark"


def test_app_config_accepts_valid_values(monkeypatch):
    monkeypatch.setenv("ANGLE_MODE", "rad")
    monkeypatch.setenv("DECIMAL_PRECISION", "4")
    monkeypatch.setenv("THEME", "light")

    cfg = load_app_config()

    assert cfg.default_angle_mode == "RAD"
    assert cfg.decimal_precision == 4
    assert cfg.theme == "light"


def test_app_config_accepts_minimum_precision(monkeypatch):
    monkeypatch.setenv("DECIMAL_PRECISION", "0")

    cfg = load_app_config()

    assert cfg.decimal_precision == 0


def test_app_config_accepts_maximum_precision(monkeypatch):
    monkeypatch.setenv("DECIMAL_PRECISION", "15")

    cfg = load_app_config()

    assert cfg.decimal_precision == 15
