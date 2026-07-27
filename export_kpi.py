"""KPIダッシュボード用に投稿データをJSONへ書き出す。手動実行、またはcronで毎日実行する。
書き出し先はkpi_dashboard_site/（GitHub Pagesで公開しているリポジトリ）。
git remoteの認証が設定済みであれば、書き出し後にcommit&pushまで行う。"""
import sys, json, os, re, subprocess, time
from datetime import datetime, timezone, timedelta
sys.path.insert(0, os.path.dirname(__file__))
from main import HEADERS, DB_ID, THREADS_TOKEN, THREADS_API
from config import ACCT, SITE_DIR, KPI_DATA_PATH, require_env
import requests

OUTPUT_PATH = KPI_DATA_PATH


def fetch_follower_count():
    # 新規アカや権限未成熟だと400を返すことがある。失敗しても全体を止めずNoneを返す。
    try:
        r = requests.get(
            f"{THREADS_API}/me/threads_insights",
            params={"metric": "followers_count", "access_token": THREADS_TOKEN},
        )
        if r.status_code != 200:
            return None
        for item in r.json().get("data", []):
            if item.get("name") == "followers_count":
                return item.get("total_value", {}).get("value")
    except Exception:
        return None
    return None


def export_kpi():
    require_env("NOTION_API_KEY", "NOTION_DATABASE_ID")
    all_results = []
    payload = {
        "filter": {"property": "投稿済み", "checkbox": {"equals": True}},
        "sorts": [{"property": "投稿日", "direction": "ascending"}],
        "page_size": 100,
    }
    has_more = True
    cursor = None
    while has_more:
        if cursor:
            payload["start_cursor"] = cursor
        r = requests.post(f"https://api.notion.com/v1/databases/{DB_ID}/query", headers=HEADERS, json=payload)
        r.raise_for_status()
        data = r.json()
        all_results.extend(data.get("results", []))
        has_more = data.get("has_more", False)
        cursor = data.get("next_cursor")

    posts = []
    for page in all_results:
        props = page["properties"]
        date_val = props.get("投稿日", {}).get("date", {}) or {}
        start = date_val.get("start", "")
        date_key = start[:10] if start else "unknown"
        hour = int(start[11:13]) if "T" in start and len(start) >= 13 else None
        imp = props.get("インプレッション", {}).get("number")
        likes = props.get("いいね数", {}).get("number")
        comments = props.get("コメント数", {}).get("number")
        content_prop = props.get("投稿文", {}).get("rich_text", [])
        full = "".join(rt.get("text", {}).get("content", "") for rt in content_prop)
        content = full.replace("\n", " ")[:60]   # 一覧用の短いプレビュー

        memo_prop = props.get("メモ", {}).get("rich_text", [])
        memo = memo_prop[0]["text"]["content"] if memo_prop else ""
        reposts_match = re.search(r"リポスト:(\d+)", memo)
        shares_match = re.search(r"シェア:(\d+)", memo)
        reposts = int(reposts_match.group(1)) if reposts_match else None
        shares = int(shares_match.group(1)) if shares_match else None

        # インプレ未取得（投稿直後）でも件数に含める。数字は後の同期で入る
        posts.append({
            "date": date_key, "hour": hour, "imp": imp, "content": content,
            "text": full[:1500],
            "likes": likes, "comments": comments,
            "reposts": reposts, "shares": shares,
        })

    # フォロワー数はAPIが「現在値」しか返さないため、実行のたびに当日分を上書き保存して履歴を積み上げる
    followers = []
    if os.path.exists(OUTPUT_PATH):
        try:
            with open(OUTPUT_PATH, encoding="utf-8") as f:
                prev = json.load(f)
            followers = prev.get("followers", [])
        except Exception:
            followers = []

    today_key = datetime.now().strftime("%Y-%m-%d")
    follower_count = fetch_follower_count()
    if follower_count is not None:
        followers = [f for f in followers if f["date"] != today_key]
        followers.append({"date": today_key, "count": follower_count})
        followers.sort(key=lambda f: f["date"])

    output = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "posts": posts,
        "followers": followers,
    }
    os.makedirs(SITE_DIR, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False)

    print(f"✅ {len(posts)}件のデータを書き出しました（フォロワー{follower_count}人） → {OUTPUT_PATH}")

    # ダッシュボードrepoをまだ作っていない段階では push する先がない。
    # これは「デプロイ失敗」ではなく「未設定」なので、フラグを立てず正常終了させる。
    if not os.path.isdir(os.path.join(SITE_DIR, ".git")):
        print(f"⏭️ ダッシュボードrepo未設定のためpushをスキップ（{SITE_DIR} はgitリポジトリではありません）")
        return output, True

    # push失敗を黙って見逃さない: DEPLOY_FAILED.flag ＋ stderr ＋ 非ゼロ終了で可視化
    deploy_ok = False
    failure_marker = os.path.join(SITE_DIR, "DEPLOY_FAILED.flag")
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}

    def record_deploy_failure(detail):
        nonlocal deploy_ok
        deploy_ok = False
        summary = " ".join((detail or "詳細不明").split())[:500]
        jst = timezone(timedelta(hours=9))
        failed_at = datetime.now(jst).isoformat(timespec="seconds")
        message = (f"failed_at_jst={failed_at}\n" f"account={ACCT}\n" f"git_error={summary}\n")
        try:
            with open(failure_marker, "w", encoding="utf-8") as marker:
                marker.write(message)
        except OSError as marker_error:
            message += f"marker_error={marker_error}\n"
        print(f"❌ GitHubへのデプロイに失敗しました\n{message}", file=sys.stderr)

    try:
        fname = os.path.basename(OUTPUT_PATH)
        subprocess.run(["git", "add", fname], cwd=SITE_DIR, check=True,
                       capture_output=True, text=True, env=env)
        commit = subprocess.run(["git", "commit", "-m", f"update {ACCT} {output['generated_at']}"],
                                cwd=SITE_DIR, capture_output=True, text=True, env=env)
        commit_output = f"{commit.stdout}\n{commit.stderr}".lower()
        if commit.returncode == 0:
            print("✅ Git commit完了")
        elif "nothing to commit" in commit_output:
            print("ℹ️ 変更なし")
        else:
            record_deploy_failure(f"git commit failed: {commit.stderr or commit.stdout}")

        if commit.returncode == 0 or "nothing to commit" in commit_output:
            last_error = "詳細不明"
            for attempt in range(3):
                pull = subprocess.run(["git", "pull", "--rebase", "--autostash", "origin", "main"],
                                      cwd=SITE_DIR, capture_output=True, text=True, env=env)
                push = subprocess.run(["git", "push", "origin", "main"],
                                      cwd=SITE_DIR, capture_output=True, text=True, env=env)
                if pull.returncode == 0 and push.returncode == 0:
                    print("✅ GitHubへpush完了")
                    deploy_ok = True
                    if os.path.exists(failure_marker):
                        os.remove(failure_marker)
                    break
                last_error = (f"attempt={attempt + 1}/3; "
                              f"pull={pull.stderr or pull.stdout}; "
                              f"push={push.stderr or push.stdout}")
                if attempt < 2:
                    time.sleep(2 ** attempt)
            if not deploy_ok:
                record_deploy_failure(last_error)
    except Exception as exc:
        record_deploy_failure(f"git operation failed: {exc}")

    return output, deploy_ok


if __name__ == "__main__":
    _, deploy_ok = export_kpi()
    if not deploy_ok:
        sys.exit(1)
