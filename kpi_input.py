"""手入力KPI（オプチャ参加数・アポ/相談数）を公開ダッシュボードに反映する。
Macで1コマンド叩くと kpi_manual_<アカウント>.json に記録し、GitHubへpushする。
ダッシュボードはこのファイルを読んで表示する（全端末・他人にも反映）。

使い方:
  python3 kpi_input.py <アカ識別子> <オプチャ数> <アポ数> [日付]
  ・アカ識別子は .env の ACCT（複数運用なら ACCTS にカンマ区切りで列挙）
  ・数字を変えたくない項目は「-」にする
  ・日付を省略すると今日
  例:
    python3 kpi_input.py A 42 3        # Aの今日を オプチャ42 / アポ3
    python3 kpi_input.py A 128 -       # Aの今日を オプチャ128（アポは変えない）
    python3 kpi_input.py A 50 5 2026-07-25
  確認だけ（pushしない）:
    python3 kpi_input.py A 42 3 --dry-run
"""
import sys, os, json, subprocess
from datetime import datetime

from config import SITE_DIR, ACCT as DEFAULT_ACCT

# 運用しているアカウント識別子。複数アカを回すなら .env の ACCTS にカンマ区切りで足す
ACCTS = {a.strip().upper() for a in os.getenv("ACCTS", DEFAULT_ACCT).split(",") if a.strip()}


def load(path):
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            return d if isinstance(d, list) else []
        except Exception:
            return []
    return []


def main(argv):
    dry = "--dry-run" in argv
    args = [a for a in argv if a != "--dry-run"]
    if len(args) < 3:
        print(__doc__)
        return 1
    acct = args[0].upper()
    if acct not in ACCTS:
        print(f"❌ アカウントは {' / '.join(sorted(ACCTS))} のいずれか（指定: {args[0]}）")
        return 1
    chat_in, appt_in = args[1], args[2]
    date = args[3] if len(args) >= 4 else datetime.now().strftime("%Y-%m-%d")

    os.makedirs(SITE_DIR, exist_ok=True)
    path = os.path.join(SITE_DIR, f"kpi_manual_{acct}.json")
    data = load(path)
    row = next((r for r in data if r.get("date") == date), None)
    if row is None:
        row = {"date": date}
        data.append(row)
    if chat_in != "-":
        row["chat"] = int(chat_in)
    if appt_in != "-":
        row["appt"] = int(appt_in)
    data.sort(key=lambda r: r.get("date", ""))

    print(f"[{acct}] {date} → オプチャ:{row.get('chat','据え置き')} / アポ:{row.get('appt','据え置き')}")
    if dry:
        print("（--dry-run のため保存・pushしません）")
        return 0

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)

    fname = f"kpi_manual_{acct}.json"
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        subprocess.run(["git", "add", fname], cwd=SITE_DIR, check=True, capture_output=True)
        commit = subprocess.run(["git", "commit", "-m", f"manual KPI {acct} {date}"],
                                cwd=SITE_DIR, capture_output=True, text=True)
        if commit.returncode != 0:
            print("ℹ️ 変更なし"); return 0
        for _ in range(2):
            subprocess.run(["git", "pull", "--rebase", "--autostash", "origin", "main"],
                           cwd=SITE_DIR, capture_output=True, text=True, env=env)
            push = subprocess.run(["git", "push", "origin", "main"],
                                  cwd=SITE_DIR, capture_output=True, text=True, env=env)
            if push.returncode == 0:
                print("✅ ダッシュボードに反映しました（GitHubへpush完了）"); return 0
        print(f"⚠️ push失敗: {push.stderr.strip()[:200]}")
    except Exception as e:
        print(f"⚠️ git操作をスキップ: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
