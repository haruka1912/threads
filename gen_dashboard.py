"""B用KPIダッシュボードの index.html を生成する（再実行可）。
スキルの dashboard_template.html を読み、アカウント固有値を差し替え、
<!doctype>骨格でラップして SITE_DIR/index.html に書き出す。
GitHubへのpushは deploy_dashboard.py もしくは手動で行う（初回のGitHub認証はユーザー作業）。
"""
import os
import sys
from datetime import datetime

# ── アカウント固有の設定は config.py（＝.env）に集約 ──
from config import DASHBOARD_TEMPLATE as TEMPLATE, SITE_DIR, BRAND, TITLE, RAW_DATA_URL
from config import LS_PREFIX as LS_PREFIX_TO

LS_PREFIX_FROM = "cw_kpi_"          # テンプレの既定プレフィックス
APPT_LABEL_FROM = "アポ取り数"
APPT_LABEL_TO   = os.getenv("DASHBOARD_APPT_LABEL", "無料相談数")
# ────────────────────────────────────────────

HEAD = ('<!doctype html>\n<html lang="ja">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n</head>\n<body>\n')
FOOT = "\n</body>\n</html>\n"


def build():
    if not os.path.exists(TEMPLATE):
        sys.exit(
            f"❌ ダッシュボードのひな型が見つかりません: {TEMPLATE}\n"
            "   sns-kpi-dashboard スキルを入れるか、.env の DASHBOARD_TEMPLATE で\n"
            "   dashboard_template.html の場所を指定してください。"
        )
    if not RAW_DATA_URL:
        sys.exit(
            "❌ RAW_DATA_URL が未設定です。\n"
            "   .env の GITHUB_USER / GITHUB_DASHBOARD_REPO（または RAW_DATA_URL）を埋めてください。"
        )
    html = open(TEMPLATE, encoding="utf-8").read()
    html = html.replace("__POSTS_JSON__", "[]")
    html = html.replace("__FOLLOWERS_JSON__", "[]")
    html = html.replace("__GENERATED_AT__", datetime.now().strftime("%Y-%m-%d %H:%M"))
    html = html.replace("__RAW_DATA_URL__", RAW_DATA_URL)
    html = html.replace(LS_PREFIX_FROM, LS_PREFIX_TO)
    html = html.replace("いけ｜クラウドワークスの裏側", BRAND)
    html = html.replace("<title>Threads運用アナリティクス</title>", f"<title>{TITLE}</title>")
    html = html.replace(APPT_LABEL_FROM, APPT_LABEL_TO)

    if html.lstrip().lower().startswith("<!doctype"):
        wrapped = html
    else:
        wrapped = HEAD + html + FOOT

    os.makedirs(SITE_DIR, exist_ok=True)
    dest = os.path.join(SITE_DIR, "index.html")
    with open(dest, "w", encoding="utf-8") as f:
        f.write(wrapped)
    print(f"✅ 生成: {dest}（{len(wrapped)}文字）")
    # 差し替え漏れチェック
    leftovers = [p for p in ["__POSTS_JSON__", "__FOLLOWERS_JSON__", "__GENERATED_AT__",
                             "__RAW_DATA_URL__", "cw_kpi_", "いけ｜クラウドワークス"] if p in wrapped]
    print("⚠️ 未置換:", leftovers if leftovers else "なし")


if __name__ == "__main__":
    build()
