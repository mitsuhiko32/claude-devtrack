#!/usr/bin/env python3
"""
claude-devtrack: Dashboard generator
Reads .devtrack/ diff + GitHub API → generates docs/index.html
Requirements: pip install requests
Credentials: GITHUB_TOKEN only (provided automatically by GitHub Actions)
"""

import os
import json
import subprocess
import requests
from datetime import datetime, timezone
from pathlib import Path

GITHUB_TOKEN = os.environ["GITHUB_TOKEN"]
REPO = os.environ["REPO"]
HEADERS = {"Authorization": f"Bearer {GITHUB_TOKEN}", "Accept": "application/vnd.github+json"}


def get_devtrack_diff():
    try:
        r = subprocess.run(["git", "diff", "HEAD~7", "--", ".devtrack/"], capture_output=True, text=True)
        return r.stdout
    except Exception:
        return ""


def get_devtrack_todos():
    todos = []
    for path in Path(".devtrack").rglob("*.md"):
        content = path.read_text(encoding="utf-8")
        in_todo = False
        for line in content.splitlines():
            if line.strip() == "## 要確認":
                in_todo = True
                continue
            if line.startswith("## ") and in_todo:
                break
            if in_todo and line.startswith("- ") and line[2:].strip():
                todos.append({
                    "text": line[2:].strip(),
                    "file": str(path).replace(".devtrack/", "").replace(".md", "")
                })
    return todos


def get_github_data():
    base = f"https://api.github.com/repos/{REPO}"
    prs = requests.get(f"{base}/pulls?state=open&per_page=20", headers=HEADERS).json()
    milestones = requests.get(f"{base}/milestones?state=open&per_page=10", headers=HEADERS).json()
    return prs, milestones


def render_dashboard(prs, milestones, todos):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    pr_rows = ""
    for pr in prs[:6]:
        number = pr.get("number", "")
        title = pr.get("title", "")[:45]
        user = pr.get("user", {}).get("login", "")
        draft = pr.get("draft", False)
        reviews = pr.get("requested_reviewers", [])
        if draft:
            status = '<span class="tag tag-gray">Draft</span>'
            dot = "dot-draft"
        elif reviews:
            status = '<span class="tag tag-amber">レビュー待ち</span>'
            dot = "dot-waiting"
        else:
            status = '<span class="tag tag-blue">オープン</span>'
            dot = "dot-open"
        pr_rows += f'<div class="pr-row"><span class="pr-num">#{number}</span><div class="pr-info"><div class="pr-title">{title}</div><div class="pr-meta">{user}</div></div><div style="display:flex;align-items:center;gap:6px"><div class="status-dot {dot}"></div>{status}</div></div>'

    ms_rows = ""
    for ms in milestones[:4]:
        title = ms.get("title", "")
        due = (ms.get("due_on") or "未設定")[:10]
        open_i = ms.get("open_issues", 0)
        closed_i = ms.get("closed_issues", 0)
        total = open_i + closed_i
        pct = int(closed_i / total * 100) if total > 0 else 0
        ms_rows += f'<div class="ms-row"><div class="ms-header"><span class="ms-name">{title}</span><span class="tag tag-blue">{pct}%</span></div><div class="ms-bar"><div class="ms-fill" style="width:{pct}%"></div></div><div class="ms-meta"><span>{closed_i}/{total} issues</span><span>期日 {due}</span></div></div>'

    todo_rows = ""
    for todo in todos[:8]:
        todo_rows += f'<div class="issue-row"><span class="tag tag-amber" style="flex-shrink:0;margin-top:2px">要確認</span><div><div class="issue-text">{todo["text"]}</div><div class="issue-meta">{todo["file"]}</div></div></div>'

    if not pr_rows:
        pr_rows = '<div class="empty">オープンPRなし</div>'
    if not ms_rows:
        ms_rows = '<div class="empty">マイルストーンなし</div>'
    if not todo_rows:
        todo_rows = '<div class="empty">未解決課題なし</div>'

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>claude-devtrack</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#F8F8F6;color:#1a1a18;padding:2rem}}
.wrap{{max-width:900px;margin:0 auto}}
.header{{display:flex;align-items:center;justify-content:space-between;margin-bottom:1.5rem}}
.title{{font-size:18px;font-weight:500}}
.badge{{font-size:12px;padding:3px 10px;border-radius:8px;border:0.5px solid #D3D1C7;color:#5F5E5A;background:#fff}}
.metrics{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-bottom:1rem}}
.metric{{background:#F1EFE8;border-radius:8px;padding:1rem}}
.metric-label{{font-size:13px;color:#5F5E5A;margin-bottom:6px}}
.metric-value{{font-size:24px;font-weight:500}}
.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin-bottom:1rem}}
.card{{background:#fff;border:0.5px solid #D3D1C7;border-radius:12px;padding:1rem 1.25rem;margin-bottom:1rem}}
.section-title{{font-size:13px;font-weight:500;color:#5F5E5A;text-transform:uppercase;letter-spacing:.05em;margin-bottom:.75rem}}
.tag{{font-size:11px;padding:2px 8px;border-radius:6px;white-space:nowrap}}
.tag-amber{{background:#FAEEDA;color:#633806}}
.tag-blue{{background:#E6F1FB;color:#0C447C}}
.tag-gray{{background:#F1EFE8;color:#444441}}
.pr-row{{display:flex;align-items:center;gap:12px;padding:.6rem 0;border-bottom:0.5px solid #D3D1C7}}
.pr-row:last-child{{border-bottom:none;padding-bottom:0}}
.pr-num{{font-size:13px;color:#5F5E5A;font-family:monospace;width:36px;flex-shrink:0}}
.pr-info{{flex:1;min-width:0}}
.pr-title{{font-size:14px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.pr-meta{{font-size:12px;color:#5F5E5A;margin-top:2px}}
.status-dot{{width:8px;height:8px;border-radius:50%;flex-shrink:0}}
.dot-waiting{{background:#BA7517}}.dot-draft{{background:#888780}}.dot-open{{background:#378ADD}}
.ms-row{{padding:.75rem 0;border-bottom:0.5px solid #D3D1C7}}
.ms-row:last-child{{border-bottom:none;padding-bottom:0}}
.ms-header{{display:flex;align-items:center;justify-content:space-between;margin-bottom:4px}}
.ms-name{{font-size:14px;font-weight:500}}
.ms-meta{{font-size:12px;color:#5F5E5A;margin-top:4px;display:flex;gap:12px}}
.ms-bar{{height:6px;background:#F1EFE8;border-radius:3px;margin:6px 0 2px}}
.ms-fill{{height:6px;border-radius:3px;background:#378ADD}}
.issue-row{{display:flex;gap:10px;padding:.6rem 0;border-bottom:0.5px solid #D3D1C7;align-items:flex-start}}
.issue-row:last-child{{border-bottom:none;padding-bottom:0}}
.issue-text{{font-size:14px;flex:1}}
.issue-meta{{font-size:12px;color:#5F5E5A;margin-top:2px}}
.empty{{font-size:14px;color:#5F5E5A;padding:.5rem 0}}
</style>
</head>
<body>
<div class="wrap">
  <div class="header">
    <div class="title">claude-devtrack</div>
    <span class="badge">{now} 週次更新</span>
  </div>
  <div class="metrics">
    <div class="metric"><div class="metric-label">オープンPR</div><div class="metric-value">{len(prs)}</div></div>
    <div class="metric"><div class="metric-label">マイルストーン</div><div class="metric-value">{len(milestones)}</div></div>
    <div class="metric"><div class="metric-label">未解決課題</div><div class="metric-value">{len(todos)}</div></div>
  </div>
  <div class="grid2">
    <div class="card"><div class="section-title">マイルストーン進捗</div>{ms_rows}</div>
    <div class="card"><div class="section-title">PRステータス</div>{pr_rows}</div>
  </div>
  <div class="card"><div class="section-title">未解決課題（.devtrack より）</div>{todo_rows}</div>
</div>
</body>
</html>"""


def main():
    Path("docs").mkdir(exist_ok=True)
    print("Fetching GitHub data...")
    prs, milestones = get_github_data()
    print("Reading .devtrack todos...")
    todos = get_devtrack_todos()
    print("Rendering dashboard...")
    html = render_dashboard(prs, milestones, todos)
    Path("docs/index.html").write_text(html, encoding="utf-8")
    print("Done: docs/index.html")


if __name__ == "__main__":
    main()
