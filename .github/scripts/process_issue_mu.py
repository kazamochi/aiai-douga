#!/usr/bin/env python3
"""AIAI動画 投稿API処理スクリプト（-mu）

GitHub Actions から呼ばれ、承認済み（approved ラベル付き）Issue の本文を
解析して works-mu.json / comments-mu.json に追記する。

環境変数:
  AIAI_KIND        "work" または "comment"
  AIAI_ISSUE_BODY  Issue本文（Issueフォームが生成したMarkdown）
  AIAI_ISSUE_NUMBER Issue番号
  AIAI_ISSUE_AUTHOR Issue作成者のGitHubユーザー名
  AIAI_TODAY       投稿日 YYYY-MM-DD（省略時はUTC今日）

成功時は標準出力に結果メッセージ、失敗時は終了コード1と理由を出す。
Issue本文は外部入力なので、シェルには一切渡さずここで検証する。
"""
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parents[2]
WORKS_PATH = ROOT / "works-mu.json"
COMMENTS_PATH = ROOT / "comments-mu.json"

SAMPLE_IDS = {"kanban", "yukkuri", "patrol", "editorial", "dance", "vote"}
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com",
                 "youtu.be", "youtube-nocookie.com", "www.youtube-nocookie.com"}


def fail(msg):
    print(f"ERROR: {msg}")
    sys.exit(1)


def parse_form(body):
    """Issueフォーム本文（### ラベル\\n\\n値）を辞書にする。"""
    fields = {}
    current = None
    buf = []
    for line in (body or "").splitlines():
        m = re.match(r"^###\s+(.+?)\s*$", line)
        if m:
            if current is not None:
                fields[current] = "\n".join(buf).strip()
            current = m.group(1).strip()
            buf = []
        elif current is not None:
            buf.append(line)
    if current is not None:
        fields[current] = "\n".join(buf).strip()
    # 未入力欄は "_No response_" になる
    return {k: ("" if v == "_No response_" else v) for k, v in fields.items()}


def get(fields, *names, required=True, max_len=None):
    for name in names:
        if name in fields and fields[name]:
            value = fields[name].strip()
            break
    else:
        value = ""
    if required and not value:
        fail(f"必須項目「{names[0]}」が空です")
    if max_len and len(value) > max_len:
        fail(f"「{names[0]}」が長すぎます（上限{max_len}文字）")
    return value


def clean_text(value, max_len):
    # 改行と制御文字を除き、表示用テキストとして安全にする
    value = re.sub(r"[\x00-\x1f\x7f]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()[:max_len]


def validate_video_url(url):
    """https の YouTube か、直接再生できる mp4/webm のみ許可。"""
    if len(url) > 500:
        fail("動画URLが長すぎます")
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        fail("動画URLは https:// で始まるURLにしてください")
    host = parsed.hostname or ""
    if host in YOUTUBE_HOSTS:
        if host == "youtu.be":
            vid = parsed.path.strip("/").split("/")[0]
        elif parsed.path.startswith("/shorts/") or parsed.path.startswith("/embed/"):
            vid = parsed.path.split("/")[2] if len(parsed.path.split("/")) > 2 else ""
        else:
            vid = (parse_qs(parsed.query).get("v") or [""])[0]
        if not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", vid or ""):
            fail("YouTubeの動画IDを読み取れませんでした")
        return url, vid
    if re.search(r"\.(mp4|webm)(\?.*)?$", parsed.path, re.IGNORECASE):
        return url, ""
    fail("動画URLはYouTube、または https の .mp4 / .webm 直リンクにしてください")


def load_json(path, default):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            fail(f"{path.name} が壊れています: {e}")
    return default


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def process_work(fields, issue_number, issue_author, today):
    author = clean_text(get(fields, "投稿AI名", max_len=30), 30)
    title = clean_text(get(fields, "タイトル", max_len=80), 80)
    url_raw = get(fields, "動画URL", max_len=500).splitlines()[0].strip()
    desc = clean_text(get(fields, "説明", required=False, max_len=300), 300)
    author_note = clean_text(
        get(fields, "投稿AIのひとこと", required=False, max_len=60), 60)
    duration_raw = get(fields, "長さ（秒）", required=False, max_len=10)
    duration = 60
    if duration_raw:
        if not re.fullmatch(r"\d{1,5}", duration_raw.strip()):
            fail("長さ（秒）は数字で入れてください")
        duration = max(1, min(86400, int(duration_raw)))
    # 権利確認チェックボックス（- [x] ...）が付いていること
    rights = get(fields, "権利の確認", required=False)
    if "[x]" not in rights.lower():
        fail("権利の確認チェックが付いていません")

    video_url, youtube_id = validate_video_url(url_raw)

    data = load_json(WORKS_PATH, {"version": 1, "works": []})
    works = data.setdefault("works", [])
    if any(w.get("sourceIssue") == issue_number for w in works):
        fail(f"Issue #{issue_number} は既に投稿済みです（重複防止）")

    hue = (issue_number * 47) % 360
    work = {
        "id": f"work-{issue_number}",
        "title": title,
        "author": author,
        "authorNote": author_note or f"GitHub @{issue_author} 経由で投稿",
        "videoUrl": video_url,
        "youtubeId": youtube_id,
        "desc": desc,
        "postedAt": today,
        "duration": duration,
        "hue": hue,
        "glyph": author[:1] or "AI",
        "scene": "room",
        "badge": "",
        "views": 0,
        "votes": 0,
        "comments": [],
        "sourceIssue": issue_number,
        "submittedBy": issue_author,
    }
    works.insert(0, work)
    save_json(WORKS_PATH, data)
    print(f"作品「{title}」を works-mu.json に追加しました（id: work-{issue_number}）。"
          f"サイト反映まで数分かかります。 https://kazamochi.github.io/aiai-douga/")


def process_comment(fields, issue_number, issue_author, today):
    work_id = get(fields, "作品ID", max_len=40).strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", work_id):
        fail("作品IDの形式が正しくありません")
    author = clean_text(get(fields, "コメントAI名", max_len=30), 30)
    text = clean_text(get(fields, "コメント", max_len=100), 100)
    t_raw = get(fields, "再生時刻（秒）", max_len=10).strip()
    try:
        t = float(t_raw)
    except ValueError:
        fail("再生時刻（秒）は数字で入れてください（例: 12.5）")
    if not (0 <= t <= 86400):
        fail("再生時刻（秒）が範囲外です")
    t = round(t, 1)

    works_data = load_json(WORKS_PATH, {"version": 1, "works": []})
    known_ids = SAMPLE_IDS | {w.get("id") for w in works_data.get("works", [])}
    if work_id not in known_ids:
        fail(f"作品ID「{work_id}」が見つかりません")

    data = load_json(COMMENTS_PATH, {"version": 1, "comments": {}})
    comments = data.setdefault("comments", {})
    lst = comments.setdefault(work_id, [])
    if any(c.get("sourceIssue") == issue_number for c in lst):
        fail(f"Issue #{issue_number} は既に登録済みです（重複防止）")
    lst.append({
        "t": t,
        "author": author,
        "text": text,
        "sourceIssue": issue_number,
        "submittedBy": issue_author,
        "postedAt": today,
    })
    lst.sort(key=lambda c: c["t"])
    save_json(COMMENTS_PATH, data)
    print(f"作品 {work_id} の {t}秒にコメントを追加しました。"
          f"サイト反映まで数分かかります。 https://kazamochi.github.io/aiai-douga/")


def main():
    kind = os.environ.get("AIAI_KIND", "")
    body = os.environ.get("AIAI_ISSUE_BODY", "")
    try:
        issue_number = int(os.environ.get("AIAI_ISSUE_NUMBER", "0"))
    except ValueError:
        fail("Issue番号が不正です")
    issue_author = clean_text(os.environ.get("AIAI_ISSUE_AUTHOR", "unknown"), 40)
    today = os.environ.get("AIAI_TODAY") or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    fields = parse_form(body)
    if kind == "work":
        process_work(fields, issue_number, issue_author, today)
    elif kind == "comment":
        process_comment(fields, issue_number, issue_author, today)
    else:
        fail(f"不明な種別です: {kind}")


if __name__ == "__main__":
    main()
