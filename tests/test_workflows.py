import re
from pathlib import Path

import gh

ROOT = Path(__file__).resolve().parents[1]
RECEIVE = ROOT / ".github/workflows/收模組.yml"
TEST = ROOT / ".github/workflows/測試.yml"
REVIEW = ROOT / ".github/workflows/審查.yml"
TRIAL = ROOT / ".github/workflows/試審.yml"
WORKFLOWS = [RECEIVE, TEST, REVIEW, TRIAL]
FORM = ROOT / ".github/ISSUE_TEMPLATE/上傳模組.yml"
CONFIG = ROOT / ".github/ISSUE_TEMPLATE/config.yml"


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def jobs(path: Path) -> dict[str, list[str]]:
    """jobs: 底下每個兩格縮排的 job，對它的行（只照縮排判斷，不裝 PyYAML）。"""
    found: dict[str, list[str]] = {}
    current = None
    inside = False
    for line in text(path).splitlines():
        if line == "jobs:":
            inside = True
            continue
        if not inside:
            continue
        if line and not line.startswith(" "):
            break
        m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
        if m:
            current = m.group(1)
            found[current] = []
        elif current is not None:
            found[current].append(line)
    return found


def permissions_of(lines: list[str]) -> set[str]:
    """job 層（四格縮排）permissions: 底下六格縮排的那幾行，或一行 { … }。"""
    out: set[str] = set()
    for i, line in enumerate(lines):
        if line.startswith("    permissions:"):
            rest = line.split(":", 1)[1].strip()
            if rest.startswith("{"):
                out.update(p.strip() for p in rest.strip("{} ").split(",") if p.strip())
                return out
            for sub in lines[i + 1:]:
                if re.match(r"^      \S", sub):
                    out.add(sub.strip())
                else:
                    break
    return out


def test_issue_text_never_reaches_a_workflow():
    for path in WORKFLOWS:
        assert "github.event.issue" not in text(path)


def test_top_level_permissions_are_empty():
    for path in WORKFLOWS:
        assert "permissions: {}" in text(path).splitlines()


def test_every_job_has_its_own_permissions_and_timeout():
    for path in WORKFLOWS:
        found = jobs(path)
        assert found
        for name, lines in found.items():
            assert any(line.startswith("    permissions:") for line in lines), (path.name, name)
            assert any(line.startswith("    timeout-minutes:") for line in lines), (path.name, name)


def test_receive_build_deploy_have_the_least_permissions():
    found = jobs(RECEIVE)
    assert set(found) == {"receive", "build", "deploy"}
    assert permissions_of(found["receive"]) == {"contents: write", "issues: write"}
    assert permissions_of(found["build"]) == {"contents: read"}
    assert permissions_of(found["deploy"]) == {"pages: write", "id-token: write"}


def test_actions_are_github_own_and_pinned_to_a_sha():
    pattern = re.compile(r"^\s*(- )?uses: actions/[a-z-]+@[0-9a-f]{40}( # .+)?$")
    for path in WORKFLOWS:
        uses = [line for line in text(path).splitlines() if re.match(r"^\s*(- )?uses:", line)]
        assert uses
        for line in uses:
            assert pattern.match(line), line


def test_receive_and_build_check_out_main():
    lines = text(RECEIVE).splitlines()
    spots = [i for i, line in enumerate(lines) if "uses: actions/checkout@" in line]
    assert len(spots) == 2
    for i in spots:
        assert lines[i + 1].strip() == "with:"
        assert lines[i + 2].strip() == "ref: main"


def test_receive_pushes_with_the_deploy_key_only_in_its_own_step():
    """main 保護（D190）擋 Actions 內建 token 直推；收件用例外名單上的部署金鑰推（2026-12-04）。
    金鑰能繞過 main 保護。真正的存取限制是 environment `receive` 只准 main（William 在網頁上設）；
    這條測試只防不小心在別處引用：receive 那一步以外不准提到這把金鑰、不准整包讀 secrets；checkout 不留憑證，用完就刪。"""
    mentions = [(p.name, line) for p in sorted((ROOT / ".github/workflows").glob("*.yml"))
                for line in text(p).splitlines()
                if "RECEIVE_DEPLOY_KEY" in line or re.search(r"secrets\s*\[|toJSON\(\s*secrets", line)]
    assert [m for m in mentions if "${{ secrets.RECEIVE_DEPLOY_KEY }}" in m[1]] == [
        (RECEIVE.name, "          RECEIVE_DEPLOY_KEY: ${{ secrets.RECEIVE_DEPLOY_KEY }}")]
    assert not re.search(r"secrets\s*\[|toJSON\(\s*secrets", "".join(line for _, line in mentions))
    receive = jobs(RECEIVE)["receive"]
    assert any(line.startswith("    environment: receive") for line in receive)
    assert [n for n, ls in jobs(RECEIVE).items() if any("environment: receive" in line for line in ls)] == ["receive"]
    steps = "\n".join(receive).split("\n      - ")
    assert all(s.count("RECEIVE_DEPLOY_KEY") == 0 for s in steps if "python -I tools/receive.py" not in s)
    assert "          RECEIVE_DEPLOY_KEY: ${{ secrets.RECEIVE_DEPLOY_KEY }}" in receive
    assert "          persist-credentials: false" in receive and not any("ssh-key" in line for line in receive)
    [step] = [s for s in steps if "python -I tools/receive.py" in s]  # 只看收件那一步，不看整個 job
    assert "RECEIVE_DEPLOY_KEY: ${{ secrets.RECEIVE_DEPLOY_KEY }}" in step
    assert "trap 'rm -f \"$key\" \"$hosts\"' EXIT" in step and "unset RECEIVE_DEPLOY_KEY" in step
    assert step.index('[ -n "$RECEIVE_DEPLOY_KEY" ] || {') < step.index("python -I tools/receive.py")  # 沒設金鑰就先停，不收到一半才推不上
    assert "StrictHostKeyChecking=yes" in step and step.index("unset RECEIVE_DEPLOY_KEY") < step.index("python -I tools/receive.py")


def test_build_and_deploy_survive_a_failed_receive():
    found = jobs(RECEIVE)
    assert "    if: ${{ !cancelled() }}" in found["build"]
    assert "    if: ${{ !cancelled() && needs.build.result == 'success' }}" in found["deploy"]
    assert "    needs: receive" in found["build"]
    assert not any("needs.receive" in line for line in found["build"])


def test_concurrency_queues_instead_of_cancelling():
    body = text(RECEIVE)
    assert "  group: modules" in body.splitlines()
    assert "  queue: max" in body.splitlines()
    assert "cancel-in-progress" not in body


def test_triggers():
    body = text(RECEIVE)
    assert "  issues:\n    types: [opened]" in body
    assert "  push:\n    branches: [main]" in body
    assert "  workflow_dispatch:\n" in body
    assert "workflow_dispatch:\n    inputs" not in body
    assert '  schedule:\n    - cron: "17 * * * *"' in body


def test_pr_workflow_is_read_only_and_never_target():
    body = text(TEST)
    assert "on: pull_request\n" in body
    assert "pull_request_target" not in body
    assert "concurrency" not in body
    assert permissions_of(jobs(TEST)["test"]) == {"contents: read"}
    assert "persist-credentials: false" in body


def test_receive_runs_isolated_with_python310_present():
    body = text(RECEIVE)
    assert "python -I tools/receive.py" in body
    assert "python3.10 -c" in body
    assert "            3.10\n            3.12\n" in body


def test_issue_form_matches_the_parser():
    body = text(FORM)
    assert "type: upload" in body
    assert "id: zip" in body
    assert 'accept: ".zip"' in body
    assert "required: true" in body
    assert "labels: [上傳]" in body
    labels = re.findall(r"^\s+label: (.+)$", body, re.M)
    assert labels[:4] == [gh.HEADING_ZIP, gh.HEADING_NOTES, gh.HEADING_FORK, gh.HEADING_AGREE]
    assert "id: fork_of" in body
    assert re.search(r"^\s+- label: (.+)$", body, re.M).group(1) == gh.AGREE_TEXT


def test_form_warns_about_hidden_files():
    body = text(FORM)
    for word in (".venv", ".history", "⌘⇧."):
        assert word in body


def test_blank_issues_are_disabled():
    assert text(CONFIG).strip() == "blank_issues_enabled: false"


def test_review_runs_on_pull_request_never_target_and_only_comments():
    """審查機器人（iPLoT D188、D190）：只讀程式、在 PR 上留言；不用 pull_request_target，fork 來的 PR 拿不到金鑰。"""
    body = text(REVIEW)
    assert "  pull_request:\n" in body and "pull_request_target" not in body
    assert permissions_of(jobs(REVIEW)["review"]) == {"contents: read", "pull-requests: write", "issues: write"}
    assert "persist-credentials: false" in body
    assert not [ln for ln in body.splitlines() if ln.strip().startswith("if:")]  # 略過的 job 算通過：不准依標籤略過
    assert 'python "$RUNNER_TEMP/base/tools/claude_review.py" --pr || code=$?' in body and "IPLOT_REVIEW_ROOT: ${{ github.workspace }}" in body  # 用 base 那份守門審 PR


def test_review_job_uploads_the_record_and_still_fails_after():
    """擋下來的那次也要有訓練紀錄（iPLoT D191）：上傳紀錄之後，最後一步才照審查結果紅；全程不用 if。"""
    body = text(REVIEW)
    assert body.index("uses: actions/upload-artifact@") < body.index('run: exit "$(cat "$RUNNER_TEMP/review-exit")"')
    assert "IPLOT_REVIEW_RECORD: ${{ runner.temp }}/review-record" in body and "retention-days: 90" in body


def test_only_main_jobs_get_the_plan_token_and_nobody_gets_a_paid_key():
    """訂閱權杖（iPLoT D204）只給收件與試審，兩個都在 environment `receive`（只准 main）；付費金鑰哪裡都不放。"""
    assert not any("ANTHROPIC_API_KEY" in text(p) for p in (ROOT / ".github/workflows").glob("*.yml"))
    users = {p.name for p in (ROOT / ".github/workflows").glob("*.yml") if "secrets.CLAUDE_CODE_OAUTH_TOKEN" in text(p)}
    assert users == {RECEIVE.name, TRIAL.name}
    assert any(line.startswith("    environment: receive") for line in jobs(TRIAL)["trial"])
    assert "secrets." not in text(REVIEW)
    pins = {re.search(r"claude-code@(\S+)", text(p)).group(1) for p in (RECEIVE, TRIAL)}
    assert len(pins) == 1 and re.fullmatch(r"\d+\.\d+\.\d+", pins.pop())
