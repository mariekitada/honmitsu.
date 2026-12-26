# 書籍JSONの読み込みとジャンル絞り込みを担当する。
import json
from pathlib import Path


# 指定されたJSONを読み込む。完成版UIからはbooks_final.jsonを指定する。
def load_books(file_path=None):

    if file_path is None:
        file_path = Path(__file__).parent.parent / "data" / "books_final.json"

    with open(file_path, "r", encoding="utf-8") as file:
        books = json.load(file)

    return books


# 主ジャンルが一致する書籍を集める。
def filter_by_genre(books, genre):
    results = []

    for book in books:
        if book["genre"] == genre:
            results.append(book)

    return results


# 複数のサブジャンルの中に指定値がある書籍を集める。
def filter_by_subgenre(books, subgenre):
    results = []

    for book in books:
        if subgenre in book["subgenres"]:
            results.append(book)

    return results


# CLIとFletで同じ検索処理を使用する。
if __package__:
    from .search_service import search_books
else:
    from search_service import search_books

if __name__ == "__main__":
    books = load_books()

    keyword = input("検索キーワード: ")
    results = search_books(books, keyword)

    print(f"該当書籍数: {len(results)}冊")

    for book in results:
        print(book["title"])
