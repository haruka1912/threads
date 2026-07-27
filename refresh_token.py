import requests
import os
import re
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

THREADS_TOKEN = os.getenv("THREADS_ACCESS_TOKEN")
ENV_PATH = os.path.join(os.path.dirname(__file__), ".env")


def refresh_threads_token():
    r = requests.get(
        "https://graph.threads.net/refresh_access_token",
        params={
            "grant_type": "th_refresh_token",
            "access_token": THREADS_TOKEN,
        },
    )

    if r.status_code != 200:
        print(f"❌ リフレッシュ失敗: {r.status_code} {r.text}")
        return

    new_token = r.json().get("access_token")
    if not new_token:
        print(f"❌ トークン取得失敗: {r.text}")
        return

    # .envのトークンを更新
    with open(ENV_PATH, "r") as f:
        content = f.read()

    new_content = re.sub(
        r"THREADS_ACCESS_TOKEN=.*",
        f"THREADS_ACCESS_TOKEN={new_token}",
        content,
    )

    with open(ENV_PATH, "w") as f:
        f.write(new_content)

    print(f"✅ トークンリフレッシュ完了")


if __name__ == "__main__":
    refresh_threads_token()
