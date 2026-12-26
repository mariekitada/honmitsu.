# 書籍詳細用の項目と参考価格の注意文を管理する。
"""書籍詳細の表示用データを整える。未取得の情報は補わない。"""

DISCLAIMER = (
    "掲載している価格は参考価格です。"
    "実際の販売価格や在庫状況は購入先や時期によって異なります。"
    "最新の情報は各販売店でご確認ください。"
)


# 値がある書誌項目だけを表示用の組にまとめる。
def detail_fields(book):
    sources = book.get("sources") or {}
    price_source = sources.get("price") if isinstance(sources, dict) else None
    # 一般の確認日が価格の確認日とは限らない。
    price_date = None
    if type(book.get("price")) is int and book["price"] > 0:
        if isinstance(price_source, dict):
            price_date = price_source.get("verification_date") or price_source.get(
                "retrieval_date"
            )
        price_date = price_date or book.get("price_verified_date")
    fields = [
        ("著者", "・".join(book.get("authors") or [])),
        ("出版社", book.get("publisher")),
        ("出版年月", book.get("published_date")),
        (
            "初版年",
            (
                book.get("first_published_year")
                if book.get("genre") in ("小説", "漫画")
                else None
            ),
        ),
        ("版", book.get("edition")),
        ("シリーズ", book.get("series_title")),
        ("巻", book.get("volume_label") or book.get("volume_number")),
        ("最新巻", book.get("latest_volume")),
        ("シリーズ状況", book.get("series_status")),
        ("巻数確認日", book.get("volume_verified_date")),
        ("価格確認日", price_date),
    ]
    return [(label, str(value)) for label, value in fields if value]


# 個別理由を優先し、理由と概要の表示項目を返す。
def detail_sections(book, personalized_reason=None):
    return [
        (
            "おすすめ理由",
            personalized_reason or book.get("selection_reason") or "準備中",
        ),
        ("概要", book.get("description") or "準備中"),
    ]
