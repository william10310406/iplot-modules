"""iPLoT 的規則放上工作坊（iPLoT D160，2026-11-23 William：別人遵不遵守是他們的事，但規矩要上傳）：
AGENTS.md 的「寫模組」一節、tools/check_deps.py、tools/deps_allow.json 都逐字抄自 iPLoT；
收件時跑同一支依賴檢查，維護者的模組有新違規就退回，別人的照收、在回覆裡警告。"""
from pathlib import Path

import check_deps
import receive
from say import refuse
from test_license import RA_ID, refused, upload

ROOT = Path(__file__).resolve().parents[1]
BAD = '"""示範。"""\nfrom core import scan\n\n\ndef run(app):\n    app.log(scan)\n'
PROBLEM = "import 了核心的內部（R2，iplot.py：core.scan）"


def section(text: str) -> str:
    return text[text.index("## 一、寫模組"):text.index("## ", text.index("## 一、寫模組") + 3)]


def test_copies_agree_with_iplot_next_door(iplot_next_door):
    for name in ("tools/check_deps.py", "tools/deps_allow.json", "tools/review.py", "tools/claude_review.py",
                 "tools/review_tests.py", "tools/module_map.py"):
        assert (ROOT / name).read_bytes() == (iplot_next_door / name).read_bytes(), name
    ours = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert section(ours) == section((iplot_next_door / "AGENTS.md").read_text(encoding="utf-8"))


def test_the_other_assistants_files_only_point_to_agents_md():
    for name in ("CLAUDE.md", "GEMINI.md", ".github/copilot-instructions.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "AGENTS.md" in text and len(text) < 200, name


def test_dependency_problems_are_one_sentence_each(tmp_path):
    folder = tmp_path / "整理桌面"
    folder.mkdir()
    (folder / "iplot.py").write_text(BAD, encoding="utf-8")
    assert receive.dependency_problems(folder, {}) == [PROBLEM]
    (folder / "iplot.py").write_text('"""示範。"""\n\n\ndef run(app):\n    app.log("好")\n', encoding="utf-8")
    assert receive.dependency_problems(folder, {}) == []


def test_the_maintainers_module_is_refused(repo, python310, tmp_path):
    refused(repo, python310, tmp_path, 1, refuse("deps", problems=PROBLEM).text, login="william10310406",
            user_id=RA_ID, iplot=BAD)


def test_someone_elses_module_is_received_with_a_warning(repo, python310, tmp_path):
    api, _ = upload(repo, python310, tmp_path, 1, iplot=BAD)
    assert receive.DEPS_REMARK.format(problems=PROBLEM) in api.comments[1][0]


def test_check_deps_reads_this_repos_modules_for_names():
    assert check_deps.ROOT == ROOT and (ROOT / "modules").is_dir()


def test_a_file_named_like_the_stdlib_is_named_in_one_sentence(tmp_path):
    folder = tmp_path / "整理桌面"
    folder.mkdir()
    (folder / "iplot.py").write_text('"""示範。"""\n\n\ndef run(app):\n    app.log("好")\n', encoding="utf-8")
    (folder / "calendar.py").write_text("", encoding="utf-8")
    assert receive.dependency_problems(folder, {}) == ["自己的檔跟標準庫或 core、ui 同名（R12，calendar.py：calendar）"]


# ---------- 審查機器人（iPLoT D188）：tools/review.py、tools/claude_review.py 逐字抄自 iPLoT ----------

RISKY = '"""示範。"""\nimport os\n\n\ndef run(app):\n    os.system("ls")\n'
RISKY_PROBLEM = "經過 shell 下指令（S3，iplot.py：run: os.system）"


def test_review_problems_are_one_sentence_each(tmp_path):
    folder = tmp_path / "整理桌面"
    folder.mkdir()
    (folder / "iplot.py").write_text(RISKY, encoding="utf-8")
    assert receive.review_problems(folder) == [RISKY_PROBLEM]


def test_review_looks_for_cycles_against_the_workshops_modules(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(receive.review, "review_folder", lambda folder, others: seen.append(others) or [])
    assert receive.review_problems(tmp_path) == [] and seen == [ROOT / "modules"]


def test_the_maintainers_risky_module_is_refused(repo, python310, tmp_path):
    refused(repo, python310, tmp_path, 1, refuse("deps", problems=RISKY_PROBLEM).text, login="william10310406",
            user_id=RA_ID, iplot=RISKY)


def test_someone_elses_risky_module_is_received_with_a_warning(repo, python310, tmp_path):
    api, _ = upload(repo, python310, tmp_path, 1, iplot=RISKY)
    assert receive.DEPS_REMARK.format(problems=RISKY_PROBLEM) in api.comments[1][0]


def test_claude_is_skipped_without_a_key(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("CLAUDE_CODE_OAUTH_TOKEN", raising=False)
    folder = tmp_path / "整理桌面"
    folder.mkdir()
    (folder / "iplot.py").write_text(RISKY, encoding="utf-8")
    assert receive.claude_problems(folder, []) == ([], True)


def test_claude_findings_become_sentences(tmp_path, monkeypatch):
    finding = {"category": "資訊安全", "file": "整理桌面/iplot.py", "line": 6, "why": "w", "fix": "f"}
    result = {"summary": "看了", "findings": [{**finding, "severity": "建議", "title": "路徑沒檢查"},
                                             {**finding, "severity": "小事", "title": "命名"}]}
    monkeypatch.setattr(receive.claude_review, "review_upload", lambda folder, rules: (result, []))
    assert receive.claude_problems(tmp_path, []) == (["Claude 審查（建議，iplot.py）：路徑沒檢查"], True)
    result["findings"][0]["severity"] = "嚴重"
    assert receive.claude_problems(tmp_path, []) == (["Claude 審查（嚴重，iplot.py）：路徑沒檢查"], True)


def _claude_says(monkeypatch, result):
    calls = []
    monkeypatch.setattr(receive.claude_review, "review_upload", lambda folder, rules: calls.append(folder) or (result, []))
    return calls


SEVERE = {"summary": "看了", "findings": [{"severity": "嚴重", "category": "資訊安全", "file": "整理桌面/iplot.py", "line": 6,
                                          "title": "偷送檔案", "why": "w", "fix": "f"}]}


def test_claude_reviews_other_peoples_uploads_only(repo, python310, tmp_path, monkeypatch):
    """Claude 只審別人上傳的（iPLoT D203）：維護者自己上傳的不叫，別人的照收、把 Claude 找到的寫在回覆裡。"""
    calls = _claude_says(monkeypatch, SEVERE)
    upload(repo, python310, tmp_path, 1, login="william10310406", user_id=RA_ID)
    assert calls == []
    api, _ = upload(repo, python310, tmp_path, 2, name="別人的")
    assert len(calls) == 1 and "Claude 審查（嚴重，iplot.py）：偷送檔案" in api.comments[2][0]


def test_a_review_that_did_not_happen_is_said_out_loud(repo, python310, tmp_path, monkeypatch, capsys):
    """用量到上限、權杖過期：以前靜靜收下、看起來像審過沒問題；現在回覆裡說沒審成，原因只留在 Actions 的紀錄。"""
    _claude_says(monkeypatch, {"summary": "Claude 審查失敗：session limit", "findings": [], "refused": True})
    api, _ = upload(repo, python310, tmp_path, 1)
    assert receive.CLAUDE_MISSED in api.comments[1][0] and "session limit" not in api.comments[1][0]
    assert "::warning::" in capsys.readouterr().out
