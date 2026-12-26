# 収集済み書籍からキーワードに一致する本を探す。外部APIは呼び出さない。
"""収集済み書籍を検索する。外部APIは使用しない。"""

import unicodedata

# 元の著者名と表示用著者名の両方を検索対象にする。
FIELDS = (
    "title",
    "authors",
    "display_authors",
    "genre",
    "subgenres",
    "tags",
    "description",
    "isbn",
)


# 全角・半角や大文字・小文字の違いを減らし、欠損値は空文字にする。
def normalize(value):
    return (
        unicodedata.normalize("NFKC", str(value)).casefold()
        if value is not None
        else ""
    )


# 検索対象の項目を取り出し、1冊分の検索文字列にまとめる。
def searchable_text(book):
    parts = []
    # リストの項目と単一の値を分けて文字列に変換する。
    for field in FIELDS:
        value = book.get(field)
        if isinstance(value, (list, tuple)):
            parts.extend(normalize(item) for item in value)
        elif isinstance(value, (str, int)):
            parts.append(normalize(value))
    return "\n".join(parts)


# 空白区切りの全キーワードが一致する本を元の順番で返す。
def search_books(books, query):
    """空白区切りの全キーワードが一致する書籍を元の順序で返す。"""
    terms = normalize(query).split()
    if not terms:
        return list(books)
    results = []
    for book in books:
        text = searchable_text(book)
        # 例：「Python 入門」は両方の語を含む場合だけ一致する。
        if all(term in text for term in terms):
            results.append(book)
    return results
