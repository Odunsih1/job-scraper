import json

from jobscout.exporters.common import export_csv, export_excel, export_html, export_json


def test_exports(tmp_path, sample_job):
    csv_path = export_csv([sample_job], tmp_path / "jobs.csv")
    json_path = export_json([sample_job], tmp_path / "jobs.json")
    xlsx_path = export_excel([sample_job], tmp_path / "jobs.xlsx")
    html_path = export_html([sample_job], tmp_path / "jobs.html")
    assert csv_path.exists() and "Frontend Developer" in csv_path.read_text(encoding="utf-8-sig")
    assert json.loads(json_path.read_text(encoding="utf-8"))[0]["title"] == "Frontend Developer"
    assert xlsx_path.exists()
    assert "<article>" in html_path.read_text(encoding="utf-8")
