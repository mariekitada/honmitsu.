# ジャンル・タグ・出版時期から推薦候補を決める。画面表示とは分離する。
"""画面やデータベースから独立した診断ロジック。"""

import random
from collections import Counter
from datetime import date

from services.reason_service import recommendation_reason


# 主ジャンルとサブジャンルの両方が一致する候補を抽出する。
def pool(books, genre, subgenre):
    return [
        b
        for b in books
        if b.get("genre") == genre and subgenre in (b.get("subgenres") or [])
    ]


# 候補内でタグを1冊につき1回数え、頻度順に上位10件と残りに分ける。
def tag_options(books, genre, subgenre):
    counts = Counter(
        t for b in pool(books, genre, subgenre) for t in set(b.get("tags") or [])
    )
    ordered = sorted(counts, key=lambda t: (-counts[t], t))
    return {"top": ordered[:10], "more": ordered[10:], "counts": dict(counts)}


# 出版日を優先し、なければ初版年から年を取得する。
def publication_year(book):
    value = book.get("published_date") or book.get("first_published_year")
    try:
        year = int(str(value)[:4])
        return year if 1 <= year <= 9999 else None
    except (ValueError, TypeError):
        return None


# 出版時期の希望に合うか判定する。希望なしはNoneを返す。
def period_match(book, years, as_of):
    if years is None:
        return None
    year = publication_year(book)
    return year is not None and as_of - years <= year <= as_of


# タグ一致数を最優先し、同数なら出版時期一致を優先して最上位候補を返す。
def leaders(books, genre, subgenre, tags=(), years=None, as_of=None):
    as_of = date.today().year if as_of is None else as_of
    tags = set(tags)
    options = tag_options(books, genre, subgenre)["counts"]
    if len(tags) > 3 or not tags <= options.keys():
        raise ValueError("Choose zero to three available tags")
    if years is not None and (type(years) is not int or years < 0):
        raise ValueError("Invalid publication preference")
    candidates = pool(books, genre, subgenre)

    # タプルの比較を利用する。例えば(2, False)は(1, True)より優先される。
    def rank(b):
        return (
            len(tags.intersection(b.get("tags") or [])),
            period_match(b, years, as_of) is True,
        )

    # 各候補の順位を計算し、最大値と同じ候補をすべて残す。
    ranked = [(rank(b), b) for b in candidates]
    best = max((score for score, _ in ranked), default=None)
    return [b for score, b in ranked if score == best]


# 同順位の本の一部だけにある未選択タグを追加質問に使う。
def tie_options(candidates, selected=()):
    if len(candidates) < 2:
        return []
    counts = Counter(t for b in candidates for t in set(b.get("tags") or []))
    return sorted(
        t for t, n in counts.items() if n < len(candidates) and t not in selected
    )


# 追加タグで絞り込み、残った候補から1冊を選び理由を作る。
def recommend(
    books, genre, subgenre, tags=(), years=None, as_of=None, tie_tag=None, rng=None
):
    as_of = date.today().year if as_of is None else as_of
    candidates = leaders(books, genre, subgenre, tags, years, as_of)
    if not candidates:
        return {"book": None, "matched_tags": [], "reason": "", "period_match": None}
    if tie_tag is not None:
        if tie_tag not in tie_options(candidates, tags):
            raise ValueError("Invalid tie-break tag")
        candidates = [b for b in candidates if tie_tag in (b.get("tags") or [])]
    # 同順位の中から選ぶ。テスト時は乱数生成器を指定できる。
    book = (rng or random).choice(candidates)
    # 選択したタグのうち実際に本に登録されているものだけを理由に使う。
    matched = sorted(set(tags).intersection(book.get("tags") or []))
    if tie_tag is not None:
        matched.append(tie_tag)
    reason = recommendation_reason(book, subgenre, matched)
    editorial = book.get("selection_reason")
    if editorial:
        reason += editorial
    # 出版時期の一致・不一致を確認し、推薦理由に追記する。
    # 希望と異なる場合は、タグの一致状況に応じて選んだ理由を伝える。
    match = period_match(book, years, as_of)
    if match is True:
        reason += "ご希望の出版時期にも合っています。"
    elif match is False:
        reason += (
            "出版時期を確認できていません。"
            if publication_year(book) is None
            else (
                "ご希望の出版時期とは異なりますが、興味のあるテーマとの共通点から選びました。"
                if matched
                else "ご希望の出版時期とは異なりますが、選択された分類から選びました。"
            )
        )
    return {
        "book": book,
        "matched_tags": matched,
        "reason": reason,
        "period_match": match,
    }
