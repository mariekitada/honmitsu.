# 事前に確認したISBN別の気分割当を使って書籍を抽出する。
"""確認済みの気分分類を読み込み、推測や点数付けをせずに抽出する。"""

import json
from pathlib import Path


# 気分名とISBN別の割当をJSONから読み込む。
def load_moods(path=None):
    path = (
        path or Path(__file__).resolve().parents[1] / "data" / "mood_assignments.json"
    )
    with open(path, encoding="utf-8") as file:
        return json.load(file)


# 指定された気分に登録済みの書籍だけを返す。新たな推測や採点はしない。
def find_by_mood(books, mood, reviewed):
    if mood not in reviewed["titles"]:
        return []
    return [
        book
        for book in books
        if mood in reviewed["assignments"].get(book.get("isbn"), [])
    ]
