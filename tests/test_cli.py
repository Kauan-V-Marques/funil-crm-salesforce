import sys

from crm_funnel import __main__
from crm_funnel.generate import generate


def run(monkeypatch, *arguments):
    monkeypatch.setattr(sys, "argv", ["crm_funnel", *map(str, arguments)])
    __main__.main()


def test_generated_sample_is_labelled_as_synthetic(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    run(monkeypatch)
    assert "Synthetic data." in (tmp_path / "out/report.html").read_text(encoding="utf-8")


def test_own_export_is_not_labelled_as_synthetic(tmp_path, monkeypatch):
    generate(tmp_path / "export", n=50)
    output = tmp_path / "report.html"
    run(monkeypatch, "--input", tmp_path / "export", "--output", output)
    assert "Synthetic data" not in output.read_text(encoding="utf-8")
