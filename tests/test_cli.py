import sys

import pytest

from pyme_analytics.cli import main


def _run_cli(monkeypatch, args):
    monkeypatch.setattr(sys, "argv", ["pyme-analytics", *args])
    main()


def test_cli_no_command_prints_help_and_exits_zero(monkeypatch, capsys):
    with pytest.raises(SystemExit) as exc:
        _run_cli(monkeypatch, [])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    for cmd in ("rfm", "abc", "basket", "rop", "report"):
        assert cmd in out


@pytest.mark.parametrize(
    "command, expected_header",
    [
        ("rfm", "SEGMENTACIÓN RFM DE CLIENTES"),
        ("abc", "CLASIFICACIÓN DE INVENTARIO ABC"),
        ("basket", "REGLAS DE ASOCIACIÓN"),
        ("rop", "PREVENCIÓN DE DESABASTO & REORDEN"),
        ("report", "REPORTE EJECUTIVO INTEGRAL"),
    ],
)
def test_cli_subcommands_output_expected_sections(monkeypatch, capsys, command, expected_header):
    _run_cli(monkeypatch, [command])
    out = capsys.readouterr().out
    assert expected_header in out


def test_cli_unknown_subcommand_exits_two(monkeypatch):
    with pytest.raises(SystemExit) as exc:
        _run_cli(monkeypatch, ["unknown"])
    assert exc.value.code == 2
