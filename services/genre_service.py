# ジャンルマスターの読み込み・形式検証・選択肢の取得を担当する。
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
GENRE_MASTER_PATH = BASE_DIR / "data" / "genre_master.json"
PUBLICATION_BASES = {"first_published_year", "published_date"}


# JSONの同名キーが上書きされないよう読み込み時に拒否する。
def reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"重複したキー: {key}")
        result[key] = value
    return result


# ジャンル名・サブジャンル・出版時期設定の形式を確認する。
def validate_genre_master(master):
    if not isinstance(master, dict) or not master:
        raise ValueError("ジャンルマスターの形式が正しくありません。")
    for genre, settings in master.items():
        if not isinstance(genre, str) or not genre.strip() or genre != genre.strip():
            raise ValueError("ジャンル名が正しくありません。")
        if not isinstance(settings, dict):
            raise ValueError(f"{genre}の設定が正しくありません。")
        subgenres = settings.get("subgenres")
        if not isinstance(subgenres, list):
            raise ValueError(f"{genre}のサブジャンル設定が正しくありません。")
        if any(
            not isinstance(name, str) or not name.strip() or name != name.strip()
            for name in subgenres
        ):
            raise ValueError(f"{genre}に不正なサブジャンル名があります。")
        if len(subgenres) != len(set(subgenres)):
            raise ValueError(f"{genre}に重複したサブジャンルがあります。")
        basis = settings.get("publication_basis")
        if not isinstance(basis, str) or basis not in PUBLICATION_BASES:
            raise ValueError(f"{genre}の出版時期設定が正しくありません。")
    return master


# 設定ファイルを読み込み、検証済みの辞書を返す。
def load_genre_master(file_path=None):
    path = Path(file_path) if file_path else GENRE_MASTER_PATH
    with path.open("r", encoding="utf-8") as file:
        master = json.load(file, object_pairs_hook=reject_duplicate_keys)
    return validate_genre_master(master)


# 登録された主ジャンルを順番どおり返す。
def get_genres(master):
    return list(master.keys())


# 指定ジャンルのサブジャンル一覧を返す。
def get_subgenres(master, genre):
    return list(master.get(genre, {}).get("subgenres", []))


# ジャンル設定に記録された出版時期の基準を取得する。
def get_publication_basis(master, genre):
    return master[genre]["publication_basis"]


# 主ジャンルが登録済みか確認する。
def is_valid_genre(master, genre):
    return genre in master


# 指定ジャンル内にサブジャンルがあるか確認する。
def is_valid_subgenre(master, genre, subgenre):
    return subgenre in get_subgenres(master, genre)


# 実際に書籍があるジャンルだけをマスター順に返す。
def get_available_genres(books, master):
    registered = {book.get("genre") for book in books}
    return [genre for genre in master if genre in registered]


# 実際に書籍があるサブジャンルだけをマスター順に返す。
def get_available_subgenres(books, master, genre):
    registered = {
        subgenre
        for book in books
        if book.get("genre") == genre
        for subgenre in book.get("subgenres", [])
    }
    return [
        subgenre for subgenre in get_subgenres(master, genre) if subgenre in registered
    ]


if __name__ == "__main__":
    master = load_genre_master()
    print("=== ジャンルマスター ===")
    print(f"登録ジャンル数: {len(master)}")
    for genre in get_genres(master):
        print(f"\nジャンル: {genre}")
        print(f"サブジャンル: {get_subgenres(master, genre)}")
        print(f"出版時期の基準: {get_publication_basis(master, genre)}")
