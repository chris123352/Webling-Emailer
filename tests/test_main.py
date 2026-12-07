from __future__ import annotations

from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock

from app import main as main_module


def test_diagnostic_mode_is_available() -> None:
    assert main_module.parse_args(["diagnostic"]).mode == "diagnostic"


def test_production_mode_is_available() -> None:
    assert main_module.parse_args(["production"]).mode == "production"


def test_birthday_test_mode_is_available() -> None:
    assert main_module.parse_args(["birthday-test"]).mode == "birthday-test"


def test_birthday_send_test_mode_is_available() -> None:
    assert main_module.parse_args(["birthday-send-test"]).mode == "birthday-send-test"


def test_weekly_report_mode_is_available() -> None:
    assert main_module.parse_args(["weekly-report"]).mode == "weekly-report"


def test_weekly_report_test_mode_is_available() -> None:
    assert main_module.parse_args(["weekly-report-test"]).mode == "weekly-report-test"


def test_weekly_report_test_uses_redirect_sender(monkeypatch) -> None:
    report = SimpleNamespace(week_start=date(2026, 9, 21), week_end=date(2026, 9, 27))
    smtp_settings = Mock()
    test_settings = Mock()
    sender = Mock()
    sender.send.return_value.actual_recipients = ("test@example.org",)
    monkeypatch.setattr(main_module, "SMTPSettings", Mock())
    main_module.SMTPSettings.from_config.return_value = smtp_settings
    monkeypatch.setattr(main_module, "MailTestSettings", Mock())
    main_module.MailTestSettings.from_config.return_value = test_settings
    monkeypatch.setattr(main_module, "MailSender", Mock(return_value=sender))
    monkeypatch.setattr(
        main_module, "render_weekly_report", Mock(return_value=("Text", "<p>HTML</p>"))
    )
    logger = Mock()
    config = {
        "weekly_report": {"enabled": True, "recipients": ["board@example.org"]},
        "smtp": {},
        "test": {},
    }

    main_module._send_weekly_report_test(report, config, logger)

    sender.send.assert_called_once()
    assert sender.send.call_args.kwargs["subject"].startswith("TEST")
    assert sender.send.call_args.kwargs["original_recipient"] == "board@example.org"
    logger.info.assert_called_once_with(
        "Wochenbericht-Testmail versendet. Testempfänger: %s", "test@example.org"
    )


def test_diagnostic_mode_starts_without_smtp_configuration(monkeypatch, tmp_path) -> None:
    config_file = tmp_path / "config.yml"
    config_file.write_text(
        """
webling:
  url: "https://verein.webling.ch"
  api_key_env: "WEBLING_API_KEY"
testmodus: true
logging: {}
module: {}
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("WEBLING_CONFIG_FILE", str(config_file))
    monkeypatch.setenv("WEBLING_API_KEY", "test-key")
    monkeypatch.setattr(main_module, "setup_logger", Mock(return_value=Mock()))
    monkeypatch.setattr(main_module, "WeblingClient", Mock(return_value=Mock()))
    monkeypatch.setattr(main_module, "run_diagnostics", Mock(return_value=Mock()))
    monkeypatch.setattr(main_module, "format_diagnostic_result", Mock(return_value="Diagnose"))

    assert main_module.main(["diagnostic"]) == 0
