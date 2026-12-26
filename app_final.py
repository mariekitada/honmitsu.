# Fletで画面を組み立て、検索・診断などのサービスとユーザー操作をつなぐ。
"""完成版の画面表示と操作を担当する。旧app.pyとは独立して起動する。"""

import asyncio
import json
import random
from pathlib import Path

import flet as ft

from services.book_detail_service import DISCLAIMER
from services.book_service import load_books, search_books
from services.diagnosis_controller import DiagnosisController
from services.genre_service import load_genre_master
from services.mood_service import find_by_mood, load_moods
from services.reason_service import mood_reason

# ブランドの配色を定数にまとめ、画面間の統一感を保つ。
BG = "#FAF8F3"
SIDE = "#F0EBE2"
PAPER = "#FFFDFA"
INK = "#514437"
MUTED = "#817465"
ACCENT = "#8C927A"
BORDER = "#DED7CB"
# 気分カードごとの色と短い説明を設定する。
MOOD_COLORS = ["#E3E9DD", "#EFE1D3", "#E1E6EB", "#E8DFE9", "#F0E7CC", "#DFE7E5"]
MOOD_SHELF_COLOR = "#A98C6B"
MOOD_DESCS = [
    "穏やかな読書を楽しむ",
    "物語の世界に入り込む",
    "自分の価値観や気持ちを見つめる",
    "人の心や行動を知る",
    "知らなかった世界を発見する",
    "知識やスキルを身につける",
]


# 書誌データの著者名から生年などを除き、表示用の名前に整える。
def format_author_name(name):

    import re

    if name is None:
        return ""

    name = str(name).strip()

    name = re.sub(r"[,，]\s*\d{4}\s*[-–－]\s*(?:\d{4})?", "", name)

    parts = [p.strip() for p in re.split(r"[,，]", name) if p.strip()]

    if len(parts) == 2:

        if all(re.fullmatch(r"[A-Za-zÀ-ž .'\-]+", p) for p in parts):
            name = f"{parts[1]} {parts[0]}"

        else:
            name = " ".join(parts)

    if name == "Guido VanRossum":
        name = "Guido van Rossum"

    return name


# 複数の著者名を展開し、重複を除いて一覧にする。
def author_names(authors):

    import re

    if authors is None:
        return []

    if isinstance(authors, (list, tuple)):

        names = []

        for author in authors:
            names.extend(author_names(author))

        return list(dict.fromkeys(names))

    raw = str(authors).strip()

    raw = re.sub(r"[,，]\s*\d{4}\s*[-–－]\s*(?:\d{4})?", "", raw)

    # 連結された書誌上の著者名を分割する。
    if "," in raw or "，" in raw:
        parts = raw.split()

        if all(
            "," in p or "，" in p or re.search(r"[ぁ-んァ-ヶ一-龯]", p) for p in parts
        ):
            return [format_author_name(p) for p in parts if p]

    # 空白で区切られた日本語の著者名を分割する。
    parts = raw.split()

    if len(parts) > 1 and all(re.fullmatch(r"[ぁ-んァ-ヶ一-龯々]+", p) for p in parts):
        return parts

    return [format_author_name(raw)] if raw else []


# カードでは先頭の著者を表示し、詳細では全員を表示するための文字列を作る。
def format_authors(authors, short=False):

    names = author_names(authors)

    if not names:
        return "著者名不明"

    if short and len(names) > 1:
        return names[0] + " / 他"

    return "、".join(names)


# 書誌タイトルの記号を整え、カードでは副題などを省略する。
def format_title(title, short=False):

    import re

    title = str(title or "").strip()

    title = re.sub(r"\s+", " ", title)

    # 巻数の前にある書誌データの区切り記号を除く。
    title = re.sub(r"\.\s+(?=\d|上巻|下巻|第)", " ", title)

    if short:

        # カードでは並列タイトルや副題を省略する。
        title = re.split(r"\s+[=:：]\s+", title, maxsplit=1)[0]

    return title


# 出版年月を日本語表記に変換する。不正な日付は元の値を残す。
def format_publication_date(value):

    import re
    from datetime import date

    if not value:
        return "出版年月不明"

    value = str(value).strip()

    match = re.fullmatch(r"(\d{4})[-/]?(\d{2})?[-/]?(\d{2})?", value)

    if not match:
        return value

    year, month, day = match.groups()

    try:
        date(int(year), int(month or 1), int(day or 1))
    except ValueError:
        return value

    result = f"{year}年"

    if month:
        result += f"{int(month)}月"

    if day:
        result += f"{int(day)}日"

    return result


# 取得済みの書影寸法を読み込み、起動時に画像サイズを再調査しない。
COVER_DIMENSIONS_PATH = Path(__file__).parent / "data" / "cover_dimensions.json"

COVER_DIMENSIONS = (
    json.loads(COVER_DIMENSIONS_PATH.read_text(encoding="utf-8"))
    if COVER_DIMENSIONS_PATH.exists()
    else {}
)


# ISBNと画像URLが一致する寸法を使い、縦横比を保ったまま指定枠に収める。
def calculate_cover_size(book, max_width, max_height):

    info = COVER_DIMENSIONS.get(str(book["isbn"]), {})

    if info.get("cover_url") != book.get("cover_url"):
        info = {}

    width = info.get("width", 2)
    height = info.get("height", 3)

    scale = min(max_width / width, max_height / height)

    return width * scale, height * scale


# 書籍と設定を読み込み、画面状態・診断状態・共通部品を初期化する。
def main(page):
    # 完成版の120冊を読み込む。
    books = load_books(Path(__file__).parent / "data" / "books_final.json")
    master = load_genre_master()
    moods = load_moods()
    titles = list(moods["titles"])
    hero = random.sample(books, 3)
    page.title = "honmitsu."
    page.bgcolor = BG
    page.padding = 0
    page.window.width = 1440
    page.window.height = 900
    page.window.min_width = 1024
    page.window.min_height = 768
    # 画面名・検索条件・閲覧元などを辞書で保持する。
    state = {
        "route": "ホーム",
        "genre": None,
        "sub": None,
        "mood": None,
        "query": "",
        "searched": False,
        "offset": 0,
        "book": None,
        "back": "ホーム",
    }
    # 診断の内部状態と戻る操作用の履歴を準備する。
    diag = DiagnosisController(books=books, master=master)
    history = []
    hero_books = []
    hero_animation_id = 0
    content = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=0)

    content_inner = ft.Column(spacing=24)
    sidebar = ft.Column(width=220, spacing=8)

    # 共通の文字色とフォントでテキスト部品を作る。
    def text(s, size=15, color=INK):
        return ft.Text(str(s), size=size, color=color, font_family="Yu Gothic")

    # 外部書影を表示する。取得できない場合はタイトル入りの代替表示にする。
    def cover(b, w=112, h=160):
        placeholder = ft.Container(
            width=w,
            height=h,
            bgcolor=SIDE,
            border_radius=8,
            padding=10,
            content=ft.Column(
                [
                    text(b["title"], 13),
                    text(format_authors(b.get("authors", [])), 11, MUTED),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
        )
        if b.get("cover_url"):
            return ft.Image(
                src=b["cover_url"],
                width=w,
                height=h,
                fit=ft.BoxFit.CONTAIN,
                error_content=placeholder,
            )
        return placeholder

    # 整数の参考価格を円表記に整える。
    def price(b):
        return f"¥{b['price']:,}" if isinstance(b.get("price"), int) else "—"

    # 閲覧元を保存してから書籍詳細へ移動する。
    def detail(b):
        state.update(book=b, back=state["route"])
        go("書籍詳細")

    # マウスがカードに入った時と離れた時の表示を切り替える。
    def book_card_hover(e):

        hovering = str(e.data).lower() == "true"

        e.control.offset = ft.Offset(0, -0.012 if hovering else 0)

        e.control.shadow = (
            ft.BoxShadow(
                blur_radius=8,
                spread_radius=0,
                color="#30514437",
                offset=ft.Offset(0, 5),
            )
            if hovering
            else None
        )

        e.control.update()

    # 書影・タイトル・著者などをまとめた書籍カードを作る。
    def card(b):

        book_width = 112
        book_height = 168

        book_display = ft.Container(
            height=190,
            bgcolor=SIDE,
            border_radius=8,
            alignment=ft.Alignment.CENTER,
            content=ft.Container(
                width=book_width,
                height=book_height,
                shadow=ft.BoxShadow(
                    blur_radius=3,
                    spread_radius=0,
                    color="#40514437",
                    offset=ft.Offset(3, 3),
                ),
                content=(
                    ft.Image(
                        src=b["cover_url"],
                        width=book_width,
                        height=book_height,
                        fit=ft.BoxFit.FILL,
                        error_content=ft.Container(
                            bgcolor=PAPER,
                            alignment=ft.Alignment.CENTER,
                            content=text(format_title(b["title"]), 12),
                        ),
                    )
                    if b.get("cover_url")
                    else cover(b, book_width, book_height)
                ),
            ),
        )

        return ft.Container(
            width=240,
            height=400,
            padding=12,
            bgcolor=PAPER,
            border_radius=12,
            border=ft.Border.all(1, "#DED7CB"),
            offset=ft.Offset(0, 0),
            animate=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
            animate_offset=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
            on_hover=book_card_hover,
            on_click=lambda e: detail(b),
            content=ft.Column(
                [
                    book_display,
                    ft.Text(
                        format_title(b["title"], short=True),
                        size=16,
                        color=INK,
                        font_family="Noto Serif JP",
                        max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    ft.Text(
                        format_authors(
                            b.get("display_authors") or b.get("authors", []), short=True
                        ),
                        size=13,
                        color="#817465",
                        font_family="Noto Sans JP",
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    ft.Container(
                        bgcolor=SIDE,
                        border_radius=5,
                        padding=6,
                        content=ft.Text(
                            b["genre"], size=11, color=INK, font_family="Noto Sans JP"
                        ),
                    ),
                    ft.Container(expand=True),
                    ft.Row(
                        [
                            ft.Text("参考価格", size=11, color="#817465"),
                            ft.Text(
                                price(b), size=18, color=INK, font_family="Noto Sans JP"
                            ),
                            ft.Text("（税込）", size=10, color="#817465"),
                        ],
                        spacing=4,
                    ),
                    ft.Divider(height=1, thickness=1, color="#DED7CB"),
                    ft.Container(
                        height=30,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Text(
                            "詳しく見る →",
                            size=13,
                            color="#685443",
                            font_family="Noto Sans JP",
                        ),
                    ),
                ],
                spacing=6,
            ),
        )

    # 複数の部品を並べる共通レイアウトを作る。
    def grid(items):

        return ft.Row(
            items,
            wrap=True,
            spacing=12,
            run_spacing=12,
            alignment=ft.MainAxisAlignment.START,
            vertical_alignment=ft.CrossAxisAlignment.START,
        )

    # 書籍カードを一覧として配置する。
    def book_grid(items):

        card_width = 240
        gap = 12

        available_width = (page.width or 1440) - 356

        columns = max(1, int((available_width + gap) / (card_width + gap)))

        columns = min(columns, max(1, len(items)))

        grid_width = columns * card_width + (columns - 1) * gap

        return ft.Container(
            alignment=ft.Alignment.TOP_CENTER,
            content=ft.Container(
                width=grid_width,
                content=ft.Row(
                    items,
                    wrap=True,
                    spacing=gap,
                    run_spacing=gap,
                    alignment=ft.MainAxisAlignment.START,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                ),
            ),
        )

    # 現在の画面を切り替えて再描画する。
    def go(route):
        state["route"] = route
        render()

    # 選択したジャンルを保存し、サブジャンル選択を初期化する。
    def genre(g):
        state.update(genre=g, sub=None)
        go("ジャンルから探す")

    # 選択した気分を保存して気分検索画面へ移動する。
    def mood(m):
        state["mood"] = m
        go("気分から探す")

    # 診断を開始するために回答状態を初期化する。
    def start():

        diagnosis_animation["last_step"] = None

        restored_answer["step"] = None
        restored_answer["value"] = None

        diag.reset()
        history.clear()

        go("おすすめ診断")

    # ナビゲーションからの画面移動を処理する。
    def nav(route):
        if route == "おすすめ診断":
            start()
            return
        if route == "ジャンルから探す":
            state.update(genre=None, sub=None)
        if route == "気分から探す":
            state["mood"] = None
        go(route)

    # 各気分の候補からホーム用の書影を選び、できるだけ重複を避ける。
    def build_mood_previews():

        candidates = {}
        previews = {m: [] for m in titles}
        owners = {}

        # 気分ごとの対象書籍を集める。
        for m in titles:
            seen = set()
            candidates[m] = []

            for book in find_by_mood(books, m, moods):
                isbn = str(book["isbn"])

                if isbn not in seen:
                    candidates[m].append(book)
                    seen.add(isbn)

        # 書影URLがある本を優先する。
        for m in titles:
            candidates[m].sort(key=lambda b: not bool(b.get("cover_url")))

        # 候補の少ない気分を優先する。
        ordered_moods = sorted(titles, key=lambda m: len(candidates[m]))

        # 必要に応じて割当を変更し、重複しない本を選ぶ。
        # 他の気分への割当を調整しながら、未使用の書籍を確保する。
        def allocate(m, visited):

            for book in candidates[m]:

                isbn = str(book["isbn"])

                if isbn in visited:
                    continue

                visited.add(isbn)
                previous = owners.get(isbn)

                if previous is None or allocate(previous, visited):
                    if previous is not None:
                        previews[previous] = [
                            b for b in previews[previous] if str(b["isbn"]) != isbn
                        ]

                    owners[isbn] = m
                    previews[m].append(book)
                    return True

            return False

        # 各気分に最大3冊の異なる本を割り当てる。
        for _ in range(3):
            for m in ordered_moods:
                if len(previews[m]) < 3:
                    allocate(m, set())

        # 必要な場合だけ重複を許す。
        for m in titles:

            existing = {str(b["isbn"]) for b in previews[m]}

            for book in candidates[m]:

                if len(previews[m]) >= 3:
                    break

                isbn = str(book["isbn"])

                if isbn not in existing:
                    previews[m].append(book)
                    existing.add(isbn)

        return previews

    mood_previews = build_mood_previews()

    print("\n=== MOOD PREVIEW CHECK ===")

    preview_ids = []

    for m, selected_books in mood_previews.items():
        print(f"\n{m}")

        for book in selected_books:
            print(f"  - {book['title']}")
            preview_ids.append(str(book["isbn"]))

    print(f"\nTotal previews: {len(preview_ids)}")
    print(f"Unique books: {len(set(preview_ids))}")
    print(f"Duplicates: " f"{len(preview_ids) - len(set(preview_ids))}")

    # 書影を横並びにして気分カードのプレビューを作る。
    def layered_mood_books(preview, factor=1.0, shelf=False):

        controls = []

        for book in preview[:3]:

            book_width = 80 * factor
            book_height = 120 * factor

            # ホームの気分カードでは書影の縦横比に合わせてサイズを調整する。
            if shelf:
                book_width, book_height = calculate_cover_size(
                    book, book_width, book_height
                )

            book_image = ft.Container(
                width=book_width,
                height=book_height,
                shadow=ft.BoxShadow(
                    blur_radius=3,
                    spread_radius=0,
                    color="#60514437",
                    # 本が棚から浮いて見えないように、ホームでは下側の影を抑える。
                    offset=ft.Offset(2, -3 if shelf else 3),
                ),
                content=(
                    ft.Image(
                        src=book["cover_url"],
                        width=book_width,
                        height=book_height,
                        fit=ft.BoxFit.CONTAIN,
                        error_content=ft.Container(
                            bgcolor=SIDE, content=text(book["title"], 10)
                        ),
                    )
                    if book.get("cover_url")
                    else cover(book, book_width, book_height)
                ),
            )

            controls.append(book_image)

        # 書影を中央に並べ、棚がある場合は本の下端を揃える。
        row = ft.Row(
            controls,
            spacing=18 * factor,
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=(
                ft.CrossAxisAlignment.END if shelf else ft.CrossAxisAlignment.CENTER
            ),
        )
        if not shelf:
            return ft.Container(
                height=150 * factor,
                alignment=ft.Alignment.CENTER,
                content=row,
            )

        # ホームだけに棚板と細い手前のバーを追加する。
        # 左右の余白を等しくして、書影と棚を中央に配置する。
        shelf_width = (80 * len(controls) + 18 * max(0, len(controls) - 1) + 8) * factor
        return ft.Container(
            height=150 * factor,
            alignment=ft.Alignment.CENTER,
            content=ft.Stack(
                [
                    ft.Container(
                        left=0,
                        right=0,
                        top=8 * factor,
                        height=120 * factor,
                        alignment=ft.Alignment.CENTER,
                        content=row,
                    ),
                    ft.Container(
                        left=0,
                        right=0,
                        top=128 * factor,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Container(
                            width=shelf_width,
                            height=4 * factor,
                            gradient=ft.LinearGradient(
                                begin=ft.Alignment.TOP_CENTER,
                                end=ft.Alignment.BOTTOM_CENTER,
                                colors=["#C6AD90", "#A98C6B", "#8E7155"],
                            ),
                            border_radius=2,
                        ),
                    ),
                    ft.Container(
                        left=0,
                        right=0,
                        top=124 * factor,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Container(
                            width=shelf_width,
                            height=2 * factor,
                            bgcolor=MOOD_SHELF_COLOR,
                            border_radius=1,
                        ),
                    ),
                ],
            ),
        )

    # 気分カードのホバー表示を更新する。
    def mood_card_hover(e):
        hovering = str(e.data).lower() == "true"

        e.control.offset = ft.Offset(0, -0.035 if hovering else 0)

        e.control.scale = 1.025 if hovering else 1.0

        e.control.shadow = (
            ft.BoxShadow(
                blur_radius=6,
                spread_radius=0,
                color="#40514437",
                offset=ft.Offset(0, 6),
            )
            if hovering
            else None
        )

        e.control.update()

    # 気分名・説明・書影をまとめた選択カードを作る。
    def moodcard(m):

        i = titles.index(m)
        preview = mood_previews[m]

        selected = state["route"] != "ホーム" and state["mood"] == m

        # 気分カードに使える幅を計算する。
        window_width = page.width or 1440

        card_width = (window_width - 480) / 3

        factor = max(0.3, min(1.0, (card_width - 36) / 276))

        title_size = max(14, 18 * factor)
        description_size = max(11, 13 * factor)

        return ft.Container(
            expand=True,
            height=240,
            padding=18,
            bgcolor=MOOD_COLORS[i],
            border_radius=12,
            border=ft.Border.all(2, ACCENT if selected else MOOD_COLORS[i]),
            offset=ft.Offset(0, 0),
            scale=1.0,
            animate=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
            animate_offset=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
            on_hover=mood_card_hover,
            on_click=lambda e: mood(m),
            content=ft.Column(
                [
                    ft.Text(
                        m,
                        size=title_size,
                        color=INK,
                        font_family="Noto Serif JP",
                        weight=ft.FontWeight.NORMAL,
                    ),
                    ft.Text(
                        MOOD_DESCS[i],
                        size=description_size,
                        color=INK,
                        font_family="Noto Sans JP",
                    ),
                    ft.Container(expand=True),
                    layered_mood_books(preview, factor, shelf=True),
                ],
                spacing=6,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
        )

    # 検索語と検索済み状態を保存して検索画面へ移動する。
    def search(q):
        state.update(query=q, searched=True)
        go("本を探す")

    # 閲覧元に応じて戻るボタンの文言と移動先を決める。
    def detail_back_button():

        origin = state.get("back")

        labels = {
            "ホーム": "ホームに戻る",
            "本を探す": "検索結果に戻る",
            "気分から探す": "気分から探すに戻る",
            "ジャンルから探す": "ジャンル一覧に戻る",
            "おすすめ診断": "診断結果に戻る",
        }

        return ft.Row(
            [
                ft.TextButton(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.ARROW_BACK, size=18, color="#685443"),
                            ft.Text(
                                labels.get(origin, "戻る"),
                                size=14,
                                color="#685443",
                                font_family="Noto Sans JP",
                            ),
                        ],
                        spacing=6,
                    ),
                    on_click=lambda e: go(origin or "ホーム"),
                )
            ]
        )

    # 詳細画面の項目名と値を表示する。
    def detail_label(label, value):

        return ft.Row(
            [
                ft.Text(
                    label,
                    width=100,
                    size=14,
                    color="#817465",
                    font_family="Noto Sans JP",
                ),
                ft.Text(
                    str(value),
                    size=14,
                    color=INK,
                    font_family="Noto Sans JP",
                    expand=True,
                ),
            ],
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.START,
        )

    # 書籍のタグを共通の見た目で表示する。
    def detail_tag(label):

        return ft.Container(
            bgcolor=SIDE,
            border_radius=6,
            padding=ft.Padding(left=12, top=6, right=12, bottom=6),
            content=ft.Text(label, size=12, color=INK, font_family="Noto Sans JP"),
        )

    # 書誌情報・書影・理由文・外部リンクを詳細表示にまとめる。
    def detail_body(b, reason=None, matched=()):

        if not b:
            return [text("該当する本がありません。")]

        # 書影
        book_width, book_height = calculate_cover_size(b, 200, 300)

        book_display = ft.Container(
            width=290,
            height=350,
            bgcolor=SIDE,
            border_radius=12,
            alignment=ft.Alignment.CENTER,
            content=ft.Container(
                width=book_width,
                height=book_height,
                shadow=ft.BoxShadow(
                    blur_radius=4,
                    spread_radius=0,
                    color="#40514437",
                    offset=ft.Offset(3, 4),
                ),
                content=cover(b, book_width, book_height),
            ),
        )

        # ジャンルとサブジャンル
        category = " / ".join([b["genre"], "・".join(b.get("subgenres", []))])

        # 書籍情報
        meta = [
            ft.Text(category, size=13, color="#817465", font_family="Noto Sans JP"),
            ft.Text(
                format_title(b["title"]),
                size=30,
                color=INK,
                font_family="Noto Serif JP",
            ),
            ft.Text(
                format_authors(b.get("display_authors") or b.get("authors", [])),
                size=16,
                color=INK,
                font_family="Noto Sans JP",
            ),
            ft.Divider(height=16, thickness=1, color="#DED7CB"),
            detail_label("出版社", b.get("publisher") or "不明"),
            detail_label("出版年月", format_publication_date(b.get("published_date"))),
            detail_label("ISBN", b["isbn"]),
        ]

        # シリーズ情報
        if b.get("latest_volume"):

            volume = b.get("volume_label") or b.get("volume_number") or ""

            series = f"{volume} / " f"既刊{b['latest_volume']}巻"

            if b.get("series_status"):
                series += f"・{b['series_status']}"

            meta.append(detail_label("シリーズ情報", series))

        # 参考価格
        meta.extend(
            [
                ft.Container(height=8),
                ft.Row(
                    [
                        ft.Text("参考価格", size=13, color="#817465"),
                        ft.Text(
                            price(b), size=26, color=INK, font_family="Noto Sans JP"
                        ),
                        ft.Text("（税込）", size=12, color="#817465"),
                    ],
                    spacing=8,
                    vertical_alignment=(ft.CrossAxisAlignment.CENTER),
                ),
                ft.Row(
                    [detail_tag(tag) for tag in b.get("tags", [])],
                    spacing=8,
                    run_spacing=8,
                    wrap=True,
                ),
            ]
        )

        # 書籍情報のメインカード
        information_card = ft.Container(
            bgcolor=PAPER,
            border_radius=16,
            padding=20,
            border=ft.Border.all(1, "#DED7CB"),
            content=ft.Row(
                [book_display, ft.Column(meta, expand=True, spacing=10)],
                spacing=28,
                vertical_alignment=(ft.CrossAxisAlignment.START),
            ),
        )

        items = [information_card]

        # 推薦時の情報
        origin = state.get("back")

        recommendation = None
        recommendation_heading = None

        if reason:
            recommendation = reason
            recommendation_heading = "あなたへのおすすめ理由"

        elif (
            state["route"] == "書籍詳細"
            and origin == "気分から探す"
            and state.get("mood")
        ):

            selected_mood = state["mood"]

            suitable_books = find_by_mood(books, selected_mood, moods)

            if any(str(item["isbn"]) == str(b["isbn"]) for item in suitable_books):
                recommendation_heading = "今の気分に合う理由"

                recommendation = mood_reason(b, selected_mood)

        # おすすめ理由の表示欄
        if recommendation:

            recommendation_controls = [
                ft.Text(
                    recommendation_heading,
                    size=22,
                    color=INK,
                    font_family="Noto Serif JP",
                ),
                ft.Text(recommendation, size=15, color=INK, font_family="Noto Sans JP"),
            ]

            if matched:
                recommendation_controls.append(
                    ft.Text("あなたの興味との共通点", size=13, color="#685443")
                )

                recommendation_controls.append(
                    ft.Row(
                        [detail_tag(tag) for tag in matched],
                        spacing=8,
                        run_spacing=8,
                        wrap=True,
                    )
                )

            items.extend(
                [
                    ft.Container(height=8),
                    ft.Container(
                        width=float("inf"),
                        bgcolor="#E3E9DD",
                        border_radius=16,
                        padding=22,
                        content=ft.Column(recommendation_controls, spacing=12),
                    ),
                ]
            )

        # 書籍の概要
        items.extend(
            [
                ft.Container(height=8),
                ft.Container(
                    bgcolor=PAPER,
                    border_radius=16,
                    padding=28,
                    border=ft.Border.all(1, "#DED7CB"),
                    content=ft.Column(
                        [
                            ft.Text(
                                "ABOUT THE BOOK",
                                size=12,
                                color="#817465",
                                font_family="Playfair Display",
                            ),
                            ft.Text(
                                "本の概要",
                                size=24,
                                color=INK,
                                font_family="Noto Serif JP",
                            ),
                            ft.Container(
                                width=48, height=3, bgcolor=ACCENT, border_radius=2
                            ),
                            ft.Container(height=6),
                            ft.Text(
                                b.get("description") or "概要はありません。",
                                size=15,
                                color=INK,
                                font_family="Noto Sans JP",
                            ),
                        ],
                        spacing=10,
                    ),
                ),
                ft.Container(height=4),
                ft.Text(
                    DISCLAIMER, size=12, color="#817465", font_family="Noto Sans JP"
                ),
            ]
        )

        return items

    restored_answer = {"step": None, "value": None}

    # 回答履歴を保存して診断を進め、画面を更新する。
    def answer(v):

        restored_answer["step"] = None
        restored_answer["value"] = None

        history.append((diag.session.step, v))

        diag.answer(v)
        render()

    # 回答履歴から診断状態を再構築し、前の質問の選択を復元する。
    def back_question():

        if not history:
            return

        previous_step, previous = history.pop()

        old = list(history)

        diag.reset()

        for _, v in old:
            diag.answer(v)

        restored_answer["step"] = None
        restored_answer["value"] = None

        if diag.session.step == previous_step:

            if previous_step == 3:

                diag.selected = list(previous) if isinstance(previous, list) else []

            else:

                restored_answer["step"] = previous_step
                restored_answer["value"] = previous

        render()

    # タグの選択状態を変更して再描画する。
    def toggle(t):
        diag.toggle_tag(t)
        render()

    # 追加タグを表示する状態に切り替える。
    def expand_tags():
        diag.expanded = True
        render()

    diagnosis_animation = {"last_step": None, "card": None, "id": 0}

    # 診断カードの表示アニメーションを進める。
    async def animate_diagnosis(card, animation_id):

        import asyncio

        await asyncio.sleep(0.05)

        if animation_id != diagnosis_animation["id"]:
            return

        if state["route"] != "おすすめ診断":
            return

        card.opacity = 1.0
        card.offset = ft.Offset(0, 0)
        card.update()

    # 現在の質問番号に応じて質問画面または診断結果を作る。
    def diagnosis():

        v = diag.view()
        step = v["step"]
        opts = v["options"]

        # 既存の診断結果画面を使用する。
        if step == 6:

            r = v["result"]

            diagnosis_animation["last_step"] = 6

            # 結果画面のボタンのホバー表示を更新する。
            def result_button_hover(e):

                hovering = str(e.data).lower() == "true"

                e.control.scale = 1.025 if hovering else 1.0

                e.control.update()

            # 診断結果の見出し
            result_heading = ft.Container(
                padding=ft.Padding(left=0, top=24, right=0, bottom=24),
                alignment=ft.Alignment.CENTER,
                content=ft.Column(
                    [
                        ft.Text(
                            "SELECTED FOR YOU",
                            size=12,
                            color=ACCENT,
                            font_family="Playfair Display",
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Container(
                            padding=ft.Padding(left=24, top=0, right=0, bottom=0),
                            content=ft.Text(
                                "本、みつけた。",
                                size=40,
                                color=INK,
                                font_family="Noto Serif JP",
                                text_align=ft.TextAlign.CENTER,
                            ),
                        ),
                        ft.Text(
                            "あなたの興味に寄り添う一冊を見つけました。",
                            size=15,
                            color=MUTED,
                            font_family="Noto Sans JP",
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Container(
                            width=48, height=3, bgcolor=ACCENT, border_radius=2
                        ),
                    ],
                    spacing=12,
                    horizontal_alignment=(ft.CrossAxisAlignment.CENTER),
                ),
            )

            # 回答内容の振り返り
            review_button = ft.Container(
                padding=10,
                content=ft.Row(
                    [
                        ft.Icon(ft.Icons.ARROW_BACK, size=18, color="#685443"),
                        ft.Text(
                            "回答を見直す",
                            size=14,
                            color="#685443",
                            font_family="Noto Sans JP",
                        ),
                    ],
                    spacing=6,
                ),
                on_click=lambda e: back_question(),
            )

            # 枠線付きのホームボタン
            home_button = ft.Container(
                width=165,
                height=46,
                border_radius=8,
                border=ft.Border.all(1, "#B6A18C"),
                alignment=ft.Alignment.CENTER,
                scale=1.0,
                animate_scale=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                on_hover=result_button_hover,
                on_click=lambda e: go("ホーム"),
                content=ft.Text(
                    "ホームに戻る", size=14, color="#685443", font_family="Noto Sans JP"
                ),
            )

            # 診断をやり直すボタン
            restart_button = ft.Container(
                width=200,
                height=46,
                bgcolor="#685443",
                border_radius=8,
                alignment=ft.Alignment.CENTER,
                scale=1.0,
                animate_scale=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                on_hover=result_button_hover,
                on_click=lambda e: start(),
                content=ft.Text(
                    "もう一度診断する",
                    size=14,
                    color="#FFFFFF",
                    font_family="Noto Sans JP",
                ),
            )

            # 下部のナビゲーション
            result_navigation = ft.Row(
                [review_button, ft.Row([home_button, restart_button], spacing=12)],
                alignment=(ft.MainAxisAlignment.SPACE_BETWEEN),
                vertical_alignment=(ft.CrossAxisAlignment.CENTER),
            )

            return [
                result_heading,
                *detail_body(r["book"], r["reason"], r["matched_tags"]),
                ft.Container(height=8),
                ft.Divider(height=1, thickness=1, color="#DED7CB"),
                ft.Container(height=8),
                result_navigation,
                ft.Container(height=20),
            ]

        # 承認済みのデザインB
        questions = [
            "どんなジャンルの本を読みたいですか？",
            "どんなテーマに惹かれますか？",
            "どんなキーワードが気になりますか？",
            "本の新しさにこだわりはありますか？",
            "最後に、あなたの興味をもう少し教えてください。",
        ]

        genre_icons = {
            "小説": ft.Icons.MENU_BOOK_OUTLINED,
            "漫画": ft.Icons.BOOK_OUTLINED,
            "心理学": ft.Icons.PSYCHOLOGY_OUTLINED,
            "ビジネス・経済": ft.Icons.SHOW_CHART,
            "教養": ft.Icons.ACCOUNT_BALANCE_OUTLINED,
            "学習・スキル": ft.Icons.SCHOOL_OUTLINED,
        }

        pending = {
            "value": restored_answer["value"],
            "chosen": (restored_answer["step"] == step),
        }

        option_controls = []

        # 次へボタンのホバー処理
        # 次へ進むボタンのホバー表示を更新する。
        def next_hover(e):

            hovering = str(e.data).lower() == "true"

            enabled = step == 3 or pending["chosen"]

            if not enabled:
                return

            e.control.bgcolor = "#514437" if hovering else "#685443"

            e.control.scale = 1.025 if hovering else 1.0

            e.control.update()

        # 次へボタン
        next_button = ft.Container(
            width=200,
            height=45,
            bgcolor=("#685443" if step == 3 or pending["chosen"] else "#DAD6CC"),
            border_radius=8,
            alignment=ft.Alignment.CENTER,
            scale=1.0,
            animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            on_hover=next_hover,
            content=ft.Text(
                "診断結果を見る" if step == 5 else "次の質問へ →",
                size=14,
                color="#FFFFFF",
                font_family="Noto Sans JP",
            ),
        )

        # 現在の回答を確定して次の処理へ進める。
        def submit(e):

            if step == 3:
                answer(list(diag.selected))

            elif pending["chosen"]:
                answer(pending["value"])

        next_button.on_click = submit

        # 単一選択の処理
        # 選択肢のクリックを処理する。
        def select_option(value):

            pending["value"] = value
            pending["chosen"] = True

            for option_value, control in option_controls:

                selected = option_value == value

                control.bgcolor = "#E3E9DD" if selected else SIDE

                control.border = ft.Border.all(1, ACCENT if selected else SIDE)

                control.update()

            next_button.bgcolor = "#685443"
            next_button.update()

        # 共通の回答タイル
        # 診断の選択肢をタイルとして表示する。
        def option_tile(value):

            label = (
                diag.period_labels.get(value, str(value)) if step == 4 else str(value)
            )

            if value is None:
                label = "特にこだわらない"

            selected = (
                value in v["selected"]
                if step == 3
                else (pending["chosen"] and value == pending["value"])
            )

            controls = []

            if step == 1:
                controls.append(
                    ft.Icon(
                        genre_icons.get(str(value), ft.Icons.MENU_BOOK_OUTLINED),
                        size=28,
                        color=INK,
                    )
                )

            controls.append(
                ft.Text(
                    label,
                    size=15,
                    color=INK,
                    font_family="Noto Sans JP",
                    text_align=ft.TextAlign.CENTER,
                )
            )

            tile = ft.Container(
                expand=True,
                height=90 if step == 1 else 54,
                padding=10,
                bgcolor=("#E3E9DD" if selected else SIDE),
                border_radius=10,
                border=ft.Border.all(1, ACCENT if selected else SIDE),
                offset=ft.Offset(0, 0),
                scale=1.0,
                animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                animate_offset=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                animate_scale=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                on_hover=mood_card_hover,
                on_click=(
                    lambda e: toggle(value) if step == 3 else select_option(value)
                ),
                content=ft.Column(
                    controls,
                    spacing=8,
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=(ft.CrossAxisAlignment.CENTER),
                ),
            )

            option_controls.append((value, tile))

            return tile

        # 回答数に応じた配置
        values = list(opts)

        if step == 5 and None not in values:
            values.append(None)

        columns = 4 if step == 3 else 3

        answer_rows = []

        for start_index in range(0, len(values), columns):

            row_values = values[start_index : start_index + columns]

            row_controls = [option_tile(value) for value in row_values]

            while len(row_controls) < columns:
                row_controls.append(ft.Container(expand=True))

            answer_rows.append(ft.Row(row_controls, spacing=12))

        # 質問の表示内容
        question_controls = [
            ft.Text(
                f"QUESTION {step:02d} / 05",
                size=13,
                color=MUTED,
                font_family="Playfair Display",
            ),
            ft.Container(height=6),
            ft.Text(
                questions[step - 1], size=26, color=INK, font_family="Noto Serif JP"
            ),
            ft.Container(height=8),
            ft.Column(answer_rows, spacing=12),
        ]

        # Q3の選択数を示すドット
        if step == 3:

            selected_count = len(v["selected"])

            selection_counter = ft.Row(
                [
                    *[
                        ft.Container(
                            width=10,
                            height=10,
                            border_radius=5,
                            bgcolor=(ACCENT if i < selected_count else "#DED7CB"),
                        )
                        for i in range(3)
                    ],
                    ft.Container(width=4),
                    ft.Text(
                        f"{selected_count} / 3",
                        size=14,
                        color="#685443",
                        font_family="Playfair Display",
                    ),
                ],
                spacing=7,
                vertical_alignment=(ft.CrossAxisAlignment.CENTER),
            )

            question_controls.append(
                ft.Row(
                    [
                        ft.Text(
                            "気になるものを、最大3つまで。",
                            size=13,
                            color=MUTED,
                            font_family="Noto Sans JP",
                        ),
                        selection_counter,
                    ],
                    alignment=(ft.MainAxisAlignment.SPACE_BETWEEN),
                )
            )

            # その他のキーワード
            if v["has_more"] and not diag.expanded:

                question_controls.append(
                    ft.Row(
                        [
                            ft.Container(
                                padding=8,
                                content=ft.Row(
                                    [
                                        ft.Text(
                                            "もっと見る",
                                            size=13,
                                            color="#685443",
                                            font_family="Noto Sans JP",
                                        ),
                                        ft.Icon(
                                            ft.Icons.EXPAND_MORE,
                                            size=18,
                                            color="#685443",
                                        ),
                                    ],
                                    spacing=4,
                                ),
                                on_click=lambda e: expand_tags(),
                            )
                        ],
                        alignment=(ft.MainAxisAlignment.CENTER),
                    )
                )

        # 茶色の戻るボタン
        back_button = ft.Container(
            padding=10,
            content=ft.Row(
                [
                    ft.Icon(
                        ft.Icons.ARROW_BACK,
                        size=18,
                        color=("#B6ADA0" if step == 1 else "#685443"),
                    ),
                    ft.Text(
                        "戻る",
                        size=14,
                        color=("#B6ADA0" if step == 1 else "#685443"),
                        font_family="Noto Sans JP",
                    ),
                ],
                spacing=6,
            ),
            on_click=(None if step == 1 else lambda e: back_question()),
        )

        # 画面移動の操作欄
        navigation = ft.Row(
            [back_button, next_button], alignment=(ft.MainAxisAlignment.SPACE_BETWEEN)
        )

        # 表示領域の最小サイズを計算する。
        row_height = 90 if step == 1 else 54

        answer_height = (
            len(answer_rows) * row_height + max(0, len(answer_rows) - 1) * 12
        )

        extra_height = 0

        if step == 3:
            extra_height = 35

            if v["has_more"] and not diag.expanded:
                extra_height += 45

        minimum_space = max(24, 260 - answer_height - extra_height)

        question_card = ft.Container(
            width=920,
            padding=32,
            bgcolor=PAPER,
            border_radius=16,
            opacity=1.0,
            offset=ft.Offset(0, 0),
            animate_opacity=ft.Animation(350, ft.AnimationCurve.EASE_OUT),
            animate_offset=ft.Animation(350, ft.AnimationCurve.EASE_OUT),
            border=ft.Border.all(1, "#DED7CB"),
            content=ft.Column(
                [*question_controls, ft.Container(height=minimum_space), navigation],
                spacing=12,
            ),
        )

        # 質問が変わったときだけアニメーションを実行する。
        if diagnosis_animation["last_step"] != step:

            question_card.opacity = 0.0
            question_card.offset = ft.Offset(0, 0.02)

            diagnosis_animation["card"] = question_card

        diagnosis_animation["last_step"] = step

        # 進捗表示
        progress = ft.Container(
            width=820,
            content=ft.Row(
                [
                    ft.Container(
                        expand=True,
                        height=7,
                        border_radius=5,
                        bgcolor=(ACCENT if i <= step else "#DAD6CC"),
                    )
                    for i in range(1, 6)
                ],
                spacing=12,
            ),
        )

        # 診断画面の共通レイアウト
        return [
            home_back_button(),
            ft.Container(
                alignment=ft.Alignment.CENTER,
                padding=ft.Padding(left=0, top=0, right=0, bottom=24),
                content=ft.Column(
                    [
                        ft.Text(
                            "あなたに合う一冊を。",
                            size=36,
                            color=INK,
                            font_family="Noto Serif JP",
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Text(
                            "いくつかの質問から、あなたに合う本を見つけます。",
                            size=15,
                            color=MUTED,
                            font_family="Noto Sans JP",
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Container(height=12),
                        progress,
                        ft.Container(height=12),
                        question_card,
                    ],
                    spacing=12,
                    horizontal_alignment=(ft.CrossAxisAlignment.CENTER),
                ),
            ),
        ]

    # 気分の選択と該当書籍の一覧を表示する。
    def page_moods():

        mood_icons = [
            ft.Icons.COFFEE_OUTLINED,
            ft.Icons.MENU_BOOK_OUTLINED,
            ft.Icons.FAVORITE_BORDER,
            ft.Icons.PEOPLE_OUTLINE,
            ft.Icons.LIGHTBULB_OUTLINE,
            ft.Icons.SCHOOL_OUTLINED,
        ]

        # 気分検索用の選択部品を作る。
        def mood_selector(m, i):

            selected = state.get("mood") == m

            return ft.Container(
                expand=True,
                height=100,
                padding=10,
                bgcolor=MOOD_COLORS[i],
                border_radius=12,
                border=ft.Border.all(2, ACCENT if selected else MOOD_COLORS[i]),
                offset=ft.Offset(0, 0),
                scale=1.0,
                animate=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
                animate_offset=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
                animate_scale=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
                on_hover=mood_card_hover,
                on_click=lambda e: mood(m),
                content=ft.Column(
                    [
                        ft.Icon(mood_icons[i], size=26, color=INK),
                        ft.Text(
                            m,
                            size=14,
                            color=INK,
                            font_family="Noto Serif JP",
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                    spacing=8,
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=(ft.CrossAxisAlignment.CENTER),
                ),
            )

        items = [
            page_heading("気分から探す", "今のあなたの気持ちに寄り添う、一冊を。"),
            ft.Row(
                [mood_selector(m, i) for i, m in enumerate(titles)],
                spacing=10,
                wrap=False,
            ),
        ]

        selected_mood = state.get("mood")

        # 気分が未選択の場合
        if selected_mood not in titles:

            items.append(
                ft.Container(
                    padding=30,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        "今の気分を選んでみましょう。",
                        size=18,
                        color=MUTED,
                        font_family="Noto Serif JP",
                    ),
                )
            )

            return items

        i = titles.index(selected_mood)

        preview = mood_previews[selected_mood]

        found = find_by_mood(books, selected_mood, moods)

        # 選択した気分の書籍表示
        showcase = ft.Container(
            padding=28,
            bgcolor=MOOD_COLORS[i],
            border_radius=16,
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text(
                                "YOUR MOOD",
                                size=12,
                                color=MUTED,
                                font_family="Playfair Display",
                            ),
                            ft.Text(
                                selected_mood,
                                size=30,
                                color=INK,
                                font_family="Noto Serif JP",
                            ),
                            ft.Text(
                                MOOD_DESCS[i],
                                size=15,
                                color=INK,
                                font_family="Noto Sans JP",
                            ),
                            ft.Container(
                                width=48, height=3, bgcolor=ACCENT, border_radius=2
                            ),
                        ],
                        expand=True,
                        spacing=12,
                    ),
                    layered_mood_books(preview),
                ],
                spacing=24,
                vertical_alignment=(ft.CrossAxisAlignment.CENTER),
            ),
        )

        items.extend(
            [
                ft.Container(height=4),
                showcase,
                ft.Container(height=12),
                ft.Row(
                    [
                        ft.Text(
                            "気分に合う本",
                            size=24,
                            color=INK,
                            font_family="Noto Serif JP",
                        ),
                        ft.Text(
                            f"{len(found)}冊の本をご紹介",
                            size=13,
                            color=MUTED,
                            font_family="Noto Sans JP",
                        ),
                    ],
                    alignment=(ft.MainAxisAlignment.SPACE_BETWEEN),
                ),
            ]
        )

        if found:
            items.append(book_grid([card(b) for b in found]))

        else:
            items.append(text("該当する本がありません。"))

        return items

    # ジャンルとサブジャンルの選択・書籍一覧を表示する。
    def page_genres():

        g = state["genre"]
        s = state["sub"]

        genre_icons = {
            "小説": ft.Icons.MENU_BOOK_OUTLINED,
            "漫画": ft.Icons.BOOK_OUTLINED,
            "心理学": ft.Icons.PSYCHOLOGY_OUTLINED,
            "ビジネス・経済": ft.Icons.SHOW_CHART,
            "教養": ft.Icons.ACCOUNT_BALANCE_OUTLINED,
            "学習・スキル": ft.Icons.SCHOOL_OUTLINED,
        }

        # 主ジャンルのボタン
        # ジャンル選択用のタイルを作る。
        def genre_tile(value):

            selected = value == g

            return ft.Container(
                expand=True,
                height=76,
                padding=10,
                bgcolor=("#E3E9DD" if selected else SIDE),
                border_radius=10,
                border=ft.Border.all(1, ACCENT if selected else SIDE),
                offset=ft.Offset(0, 0),
                scale=1.0,
                animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                animate_offset=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                animate_scale=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                on_hover=mood_card_hover,
                on_click=lambda e: genre(value),
                content=ft.Column(
                    [
                        ft.Icon(
                            genre_icons.get(value, ft.Icons.MENU_BOOK_OUTLINED),
                            size=26,
                            color=INK,
                        ),
                        ft.Text(
                            value,
                            size=14,
                            color=INK,
                            font_family="Noto Sans JP",
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                    spacing=6,
                    alignment=(ft.MainAxisAlignment.CENTER),
                    horizontal_alignment=(ft.CrossAxisAlignment.CENTER),
                ),
            )

        # 見出しとジャンル選択欄
        out = [
            page_heading("ジャンルから探す", "興味のあるジャンルから、新しい一冊を。"),
            ft.Row([genre_tile(value) for value in master], spacing=10),
        ]

        # ジャンルが未選択の場合
        if not g:

            out.append(
                ft.Container(
                    padding=32,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        "気になるジャンルを選んでみましょう。",
                        size=17,
                        color=MUTED,
                        font_family="Noto Serif JP",
                    ),
                )
            )

            return out

        # サブジャンルの選択
        # サブジャンルの選択状態を更新する。
        def sub(value):

            state["sub"] = None if value == "すべて" else value

            render()

        # 角丸のサブジャンルボタン
        # サブジャンルの選択部品を作る。
        def subgenre_tile(value):

            selected = value == (s or "すべて")

            # サブジャンルのホバー表示を更新する。
            def subgenre_hover(e):

                hovering = str(e.data).lower() == "true"

                if selected:

                    e.control.bgcolor = "#514437" if hovering else "#685443"

                else:

                    e.control.bgcolor = "#DDD6C9" if hovering else SIDE

                e.control.update()

            return ft.Container(
                padding=ft.Padding(left=16, top=9, right=16, bottom=9),
                bgcolor=("#685443" if selected else SIDE),
                border_radius=24,
                animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
                on_hover=subgenre_hover,
                on_click=lambda e: sub(value),
                content=ft.Text(
                    value,
                    size=13,
                    color=("#FFFFFF" if selected else INK),
                    font_family="Noto Sans JP",
                ),
            )

        # サブジャンルの表示領域
        out.extend(
            [
                ft.Container(height=8),
                ft.Text(
                    "サブジャンル", size=17, color=INK, font_family="Noto Serif JP"
                ),
                ft.Row(
                    [
                        subgenre_tile(value)
                        for value in ["すべて", *master[g]["subgenres"]]
                    ],
                    spacing=8,
                    run_spacing=8,
                    wrap=True,
                ),
                ft.Container(height=12),
            ]
        )

        # 既存の絞り込み処理
        found = [b for b in books if b["genre"] == g and (not s or s in b["subgenres"])]

        # 検索結果の見出し
        out.append(
            ft.Row(
                [
                    ft.Text(
                        f"{s or g}の本", size=24, color=INK, font_family="Noto Serif JP"
                    ),
                    ft.Text(
                        f"{len(found)}冊の本をご紹介",
                        size=13,
                        color=MUTED,
                        font_family="Noto Sans JP",
                    ),
                ],
                alignment=(ft.MainAxisAlignment.SPACE_BETWEEN),
                vertical_alignment=(ft.CrossAxisAlignment.CENTER),
            )
        )

        # 共通の書籍カード
        if found:

            out.append(book_grid([card(b) for b in found]))

        else:

            out.append(
                ft.Container(
                    padding=30,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        "該当する本がありません。",
                        size=15,
                        color=MUTED,
                        font_family="Noto Sans JP",
                    ),
                )
            )

        return out

    # ホームへ戻る共通ボタンを作る。
    def home_back_button():

        return ft.Row(
            [
                ft.TextButton(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.ARROW_BACK, size=18, color="#685443"),
                            ft.Text(
                                "ホームに戻る",
                                size=14,
                                color="#685443",
                                font_family="Noto Sans JP",
                            ),
                        ],
                        spacing=6,
                    ),
                    on_click=lambda e: go("ホーム"),
                )
            ]
        )

    # 各画面の見出しと補足文を作る。
    def page_heading(title, subtitle=None):

        controls = [
            home_back_button(),
            ft.Container(height=8),
            ft.Text(title, size=30, color=INK, font_family="Noto Serif JP"),
        ]

        if subtitle:
            controls.append(
                ft.Text(subtitle, size=14, color="#817465", font_family="Noto Sans JP")
            )

        return ft.Container(
            padding=ft.Padding(left=0, top=8, right=0, bottom=24),
            content=ft.Column(controls, spacing=8),
        )

    # 検索入力と検索結果を表示する。
    def page_search():

        field = ft.TextField(
            value=state["query"],
            hint_text="タイトル・著者名・キーワードから検索",
            expand=True,
            text_size=16,
            color=INK,
            cursor_color=INK,
            text_style=ft.TextStyle(font_family="Noto Sans JP", color=INK),
            border=ft.NoInputBorder(),
            content_padding=12,
            on_submit=lambda e: search(e.control.value),
        )

        search_button = ft.Container(
            width=90,
            height=44,
            bgcolor="#685443",
            border_radius=8,
            alignment=ft.Alignment.CENTER,
            animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            scale=1.0,
            on_hover=hero_button_hover,
            on_click=lambda e: search(field.value),
            content=ft.Text(
                "検索", size=15, color="#FFFFFF", font_family="Noto Sans JP"
            ),
        )

        search_bar = ft.Container(
            width=1000,
            padding=10,
            bgcolor=PAPER,
            border_radius=14,
            border=ft.Border.all(1, "#D5CEC3"),
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.SEARCH, size=22, color="#817465"),
                    field,
                    ft.IconButton(
                        icon=ft.Icons.CLOSE,
                        icon_size=20,
                        icon_color="#817465",
                        tooltip="クリア",
                        on_click=lambda e: clear_search(),
                    ),
                    search_button,
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

        items = [
            page_heading("本を探す", "気になる言葉から、本との出会いを。"),
            ft.Container(alignment=ft.Alignment.CENTER, content=search_bar),
            ft.Container(height=24),
        ]

        if state["searched"] and state["query"].strip():

            found = search_books(books, state["query"])

            items.append(
                ft.Row(
                    [
                        ft.Text(
                            "検索結果", size=23, color=INK, font_family="Noto Serif JP"
                        ),
                        ft.Text(
                            f"{len(found)}冊の本が見つかりました。" if found else "",
                            size=13,
                            color="#817465",
                            font_family="Noto Sans JP",
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                )
            )

            if found:
                items.append(book_grid([card(b) for b in found]))

            else:
                items.append(
                    ft.Text(
                        "条件に合う本が見つかりませんでした。",
                        size=15,
                        color=INK,
                        font_family="Noto Sans JP",
                    )
                )

        return items

    # 検索語と検索済み状態を初期化する。
    def clear_search():
        state.update(query="", searched=False)
        render()

    # ヒーロー書影のホバー表示を更新する。
    def hero_book_hover(e):
        hovering = str(e.data).lower() == "true"

        e.control.offset = ft.Offset(0, -0.04 if hovering else 0)

        e.control.scale = 1.04 if hovering else 1.0

        e.control.shadow = ft.BoxShadow(
            blur_radius=5 if hovering else 3,
            spread_radius=0,
            color="#80514437",
            offset=ft.Offset(4 if hovering else 3, 9 if hovering else 3),
        )

        e.control.update()

    # 書影の位置や大きさを調整してヒーロー用の部品を作る。
    def hero_arch(book, index, factor=1.0):

        book_width, book_height = calculate_cover_size(book, 118 * factor, 177 * factor)

        animated_book = ft.Container(
            width=book_width,
            height=book_height,
            on_click=lambda e: detail(book),
            on_hover=hero_book_hover,
            scale=1.0,
            animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            opacity=0,
            offset=ft.Offset(0, -0.12),
            animate_opacity=ft.Animation(600, ft.AnimationCurve.EASE_OUT),
            animate_offset=ft.Animation(600, ft.AnimationCurve.EASE_OUT),
            shadow=ft.BoxShadow(
                blur_radius=3,
                spread_radius=0,
                color="#80514437",
                offset=ft.Offset(3, 3),
            ),
            content=(
                ft.Image(
                    src=book["cover_url"],
                    width=book_width,
                    height=book_height,
                    fit=ft.BoxFit.CONTAIN,
                    error_content=ft.Container(
                        bgcolor=SIDE,
                        alignment=ft.Alignment.CENTER,
                        content=text(book["title"], 13),
                    ),
                )
                if book.get("cover_url")
                else cover(book, book_width, book_height)
            ),
        )

        hero_books.append(animated_book)

        colors = ["#E3E9DD", "#EFE1D3", "#E1E6EB"]

        inner_colors = ["#CFD8C9", "#E2D1BF", "#CED7E0"]

        edge_colors = ["#BCC7B6", "#D2BDA8", "#BCC7D2"]

        if index == 1:
            radius = ft.BorderRadius(
                top_left=0,
                top_right=0,
                bottom_left=90 * factor,
                bottom_right=90 * factor,
            )

            inner_radius = ft.BorderRadius(
                top_left=0,
                top_right=0,
                bottom_left=78 * factor,
                bottom_right=78 * factor,
            )

        else:
            radius = ft.BorderRadius(
                top_left=90 * factor,
                top_right=90 * factor,
                bottom_left=0,
                bottom_right=0,
            )

            inner_radius = ft.BorderRadius(
                top_left=78 * factor,
                top_right=78 * factor,
                bottom_left=0,
                bottom_right=0,
            )

        return ft.Container(
            width=180 * factor,
            height=300 * factor,
            bgcolor=colors[index],
            border_radius=radius,
            alignment=ft.Alignment.CENTER,
            # アーチの影
            shadow=ft.BoxShadow(
                blur_radius=4,
                spread_radius=0,
                color="#40514437",
                offset=ft.Offset(4, 5),
            ),
            # 内側のアーチ
            content=ft.Container(
                width=156 * factor,
                height=276 * factor,
                border_radius=inner_radius,
                border=ft.Border.all(1, edge_colors[index]),
                gradient=ft.LinearGradient(
                    begin=ft.Alignment.TOP_LEFT,
                    end=ft.Alignment.BOTTOM_RIGHT,
                    colors=[edge_colors[index], inner_colors[index], colors[index]],
                ),
                alignment=ft.Alignment.CENTER,
                # 動きのある書籍と木製の棚
                content=ft.Column(
                    [
                        ft.Container(
                            width=140 * factor,
                            height=177 * factor,
                            alignment=ft.Alignment.BOTTOM_CENTER,
                            content=animated_book,
                        ),
                        # 木製の本棚
                        ft.Container(
                            width=132 * factor,
                            height=7 * factor,
                            border_radius=1,
                            gradient=ft.LinearGradient(
                                begin=ft.Alignment.TOP_CENTER,
                                end=ft.Alignment.BOTTOM_CENTER,
                                colors=["#C6AD90", "#A98C6B", "#8E7155"],
                            ),
                            shadow=ft.BoxShadow(
                                blur_radius=4,
                                spread_radius=0,
                                color="#60514437",
                                offset=ft.Offset(2, 4),
                            ),
                        ),
                    ],
                    spacing=0,
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ),
        )

    # ヒーローのボタンのホバー表示を更新する。
    def hero_button_hover(e):
        hovering = str(e.data).lower() == "true"

        e.control.bgcolor = "#514437" if hovering else "#685443"

        e.control.scale = 1.025 if hovering else 1.0
        e.control.update()

    # ウィンドウ幅に応じてヒーローの縮尺を求める。
    def hero_scale_factor():

        window_width = page.width or 1440

        # サイドバー・余白・スクロールバーの幅を考慮する。
        available_width = window_width - 390

        # 全画面時のサイズを維持する。
        preferred_factor = max(1.0, min(1.3, 1 + (window_width - 1440) / 1600))

        # 文章と行間の表示領域を確保する。
        arch_space = available_width - 300 - 60

        fitting_factor = arch_space / 540

        return max(0.35, min(preferred_factor, fitting_factor))

    # 現在の縮尺に合わせてヒーロー書影を組み立てる。
    def responsive_hero_arch(book, index):

        factor = hero_scale_factor()

        return hero_arch(book, index, factor)

    # キャッチコピーと書影、診断への導線をまとめる。
    def hero_section():

        factor = hero_scale_factor()

        heading_size = max(26, min(40, 40 * factor))

        return ft.Row(
            [
                ft.Column(
                    [
                        ft.Text(
                            "次に読む本と、\n出会う場所。",
                            size=heading_size,
                            color=INK,
                            font_family="Noto Serif JP",
                        ),
                        ft.Text(
                            "まだ知らない、お気に入りの一冊を見つけよう。",
                            size=17,
                            color=INK,
                            font_family="Noto Sans JP",
                        ),
                        ft.Container(height=8),
                        ft.Container(
                            width=265,
                            height=45,
                            bgcolor="#685443",
                            on_hover=hero_button_hover,
                            scale=1.0,
                            animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                            animate_scale=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                            border_radius=8,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Text(
                                "おすすめ診断をはじめる →",
                                size=15,
                                color="#FFFFFF",
                                font_family="Noto Sans JP",
                            ),
                            on_click=lambda e: start(),
                        ),
                    ],
                    expand=True,
                    spacing=12,
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                ft.Row(
                    [responsive_hero_arch(b, i) for i, b in enumerate(hero)], spacing=18
                ),
            ],
            spacing=24,
            wrap=False,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    # ホームのジャンルタイルのホバー表示を更新する。
    def genre_tile_hover(e):
        hovering = str(e.data).lower() == "true"

        e.control.bgcolor = "#E0D8CA" if hovering else "#EEE9DF"

        e.control.offset = ft.Offset(0, -0.045 if hovering else 0)

        e.control.shadow = (
            ft.BoxShadow(
                blur_radius=5,
                spread_radius=0,
                color="#20514437",
                offset=ft.Offset(0, 4),
            )
            if hovering
            else None
        )

        e.control.update()

    # ジャンル選択用のタイルを作る。
    def genre_tile(label):
        icons = {
            "小説": ft.Icons.MENU_BOOK_OUTLINED,
            "漫画": ft.Icons.AUTO_STORIES_OUTLINED,
            "心理学": ft.Icons.PSYCHOLOGY_OUTLINED,
            "ビジネス・経済": ft.Icons.SHOW_CHART,
            "教養": ft.Icons.ACCOUNT_BALANCE_OUTLINED,
            "学習・スキル": ft.Icons.SCHOOL_OUTLINED,
        }

        return ft.Container(
            expand=True,
            height=68,
            bgcolor="#EEE9DF",
            border_radius=12,
            offset=ft.Offset(0, 0),
            animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            animate_offset=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            on_hover=genre_tile_hover,
            on_click=lambda e: genre(label),
            content=ft.Column(
                [
                    ft.Icon(icons[label], size=24, color=INK),
                    ft.Text(label, size=14, color=INK, font_family="Noto Sans JP"),
                ],
                spacing=4,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

    # ホームの気分カードを切り替えて表示する。
    def home_mood_carousel():

        mood_row = ft.Row(spacing=12, expand=True, wrap=False)

        page_indicator = ft.Text(size=14, color=INK, font_family="Playfair Display")

        # 現在の表示位置に合わせて気分カードを更新する。
        def refresh_moods():
            mood_row.controls = [
                moodcard(titles[(state["offset"] + i) % len(titles)]) for i in range(3)
            ]

            page_indicator.value = f'{state["offset"] // 3 + 1} / 2'

        # 気分カードの表示ページを切り替える。
        def change_page(direction):
            state["offset"] = (state["offset"] + direction * 3) % len(titles)

            refresh_moods()
            mood_row.update()
            page_indicator.update()

        refresh_moods()

        return ft.Column(
            [
                ft.Row(
                    [
                        ft.IconButton(
                            icon=ft.Icons.CHEVRON_LEFT,
                            icon_size=26,
                            icon_color=INK,
                            on_click=lambda e: change_page(-1),
                        ),
                        mood_row,
                        ft.IconButton(
                            icon=ft.Icons.CHEVRON_RIGHT,
                            icon_size=26,
                            icon_color=INK,
                            on_click=lambda e: change_page(1),
                        ),
                    ],
                    spacing=6,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Row([page_indicator], alignment=ft.MainAxisAlignment.CENTER),
            ],
            spacing=10,
        )

    # ホーム画面の各セクションを組み立てる。
    def home():
        return [
            ft.Container(
                content=hero_section(),
                padding=24,
                border_radius=16,
                gradient=ft.LinearGradient(
                    begin=ft.Alignment.TOP_LEFT,
                    end=ft.Alignment.BOTTOM_RIGHT,
                    colors=["#FFFDFA", "#EEE8DF"],
                ),
            ),
            ft.Text(
                "好きなジャンルから", size=24, color=INK, font_family="Noto Serif JP"
            ),
            ft.Row([genre_tile(g) for g in master], spacing=12, wrap=False),
            ft.Text(
                "今の気分から探してみる",
                size=24,
                color=INK,
                font_family="Noto Serif JP",
            ),
            home_mood_carousel(),
        ]

    # アプリの概要・制作情報・出典を表示する。
    def page_about():

        # 紹介ページの節見出しを作る。
        def section_heading(number, english, japanese):

            return ft.Column(
                [
                    ft.Text(
                        f"{number} — {english}",
                        size=12,
                        color=MUTED,
                        font_family="Playfair Display",
                    ),
                    ft.Text(japanese, size=26, color=INK, font_family="Noto Serif JP"),
                ],
                spacing=6,
            )

        # 紹介文の共通テキスト部品を作る。
        def paragraph(value):

            return ft.Text(value, size=15, color=INK, font_family="Noto Sans JP")

        # 紹介ページの区切り線を作る。
        def separator():

            return ft.Divider(height=32, thickness=1, color=BORDER)

        # 機能紹介用のカードを作る。
        def feature_card(icon, title, description, color):

            return ft.Container(
                expand=True,
                padding=20,
                bgcolor=color,
                border_radius=12,
                content=ft.Column(
                    [
                        ft.Icon(icon, size=28, color="#685443"),
                        ft.Text(title, size=19, color=INK, font_family="Noto Serif JP"),
                        paragraph(description),
                    ],
                    spacing=10,
                ),
            )

        # 出典名・説明・リンクを表示する。
        def credit_row(name, description, url):

            return ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text(
                                name, size=16, color=INK, font_family="Noto Sans JP"
                            ),
                            ft.Text(
                                description,
                                size=13,
                                color=MUTED,
                                font_family="Noto Sans JP",
                            ),
                        ],
                        expand=True,
                        spacing=4,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.OPEN_IN_NEW,
                        icon_size=18,
                        icon_color="#685443",
                        tooltip="公式サイトを開く",
                        url=url,
                    ),
                ],
                vertical_alignment=(ft.CrossAxisAlignment.CENTER),
            )

        # 補足情報を項目ごとに表示する。
        def information(label, description):

            return ft.Column(
                [
                    ft.Text(
                        label,
                        size=16,
                        color=INK,
                        weight=ft.FontWeight.W_500,
                        font_family="Noto Sans JP",
                    ),
                    paragraph(description),
                ],
                spacing=6,
            )

        # 制作情報を項目と値の組で表示する。
        def project_row(label, value):

            return ft.Row(
                [
                    ft.Text(
                        label,
                        width=110,
                        size=14,
                        color=MUTED,
                        font_family="Noto Sans JP",
                    ),
                    ft.Text(
                        value,
                        expand=True,
                        size=14,
                        color=INK,
                        font_family="Noto Sans JP",
                    ),
                ],
                spacing=12,
            )

        # ヘッダー
        header = ft.Container(
            padding=ft.Padding(left=0, top=24, right=0, bottom=32),
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                [
                    ft.Text(
                        "ABOUT HONMITSU", size=13, color=MUTED, font_family="Playfair Display"
                    ),
                    brand_header(),
                    ft.Container(height=8),
                    ft.Text(
                        "次に読む本と、出会う場所。",
                        size=30,
                        color=INK,
                        font_family="Noto Serif JP",
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Container(width=48, height=3, bgcolor=ACCENT, border_radius=2),
                ],
                spacing=12,
                horizontal_alignment=(ft.CrossAxisAlignment.CENTER),
            ),
        )

        # メインコンテンツ
        sections = [
            # 01 — Concept
            section_heading("01", "CONCEPT", "honmitsu. について"),
            paragraph(
                "honmitsu. は、あなたの興味や気分を"
                "きっかけに、新しい本との出会いを"
                "楽しむための書籍発見アプリです。"
            ),
            paragraph(
                "小説、漫画、心理学、ビジネス・経済、"
                "教養、学習・スキルの6つのジャンルから、"
                "120冊の書籍をセレクトしています。"
            ),
            paragraph(
                "まだ知らない一冊との出会いが、"
                "あなたの世界を広げる"
                "きっかけになりますように。"
            ),
            separator(),
            # 02 — Features
            section_heading("02", "FEATURES", "honmitsu. でできること"),
            ft.Row(
                [
                    feature_card(
                        ft.Icons.SEARCH,
                        "本を探す",
                        "タイトルや著者名、" "キーワードから本を探す。",
                        "#F0EBE2",
                    ),
                    feature_card(
                        ft.Icons.FAVORITE_BORDER,
                        "気分から探す",
                        "今の気分に寄り添う" "一冊を見つける。",
                        "#E3E9DD",
                    ),
                ],
                spacing=12,
            ),
            ft.Row(
                [
                    feature_card(
                        ft.Icons.MENU_BOOK_OUTLINED,
                        "ジャンルから探す",
                        "興味のある分野から" "本の世界を広げる。",
                        "#E1E6EB",
                    ),
                    feature_card(
                        ft.Icons.ASSIGNMENT_OUTLINED,
                        "おすすめ診断",
                        "いくつかの質問から、" "自分に合う一冊を見つける。",
                        "#EFE1D3",
                    ),
                ],
                spacing=12,
            ),
            separator(),
            # 03 — Credits
            section_heading("03", "CREDITS", "データ提供・クレジット"),
            paragraph(
                "本アプリの書籍情報は、以下のサービス"
                "および各出版社・書店の公開情報を"
                "参考にしています。"
            ),
            ft.Container(
                padding=20,
                bgcolor=PAPER,
                border_radius=12,
                border=ft.Border.all(1, BORDER),
                content=ft.Column(
                    [
                        credit_row(
                            "openBD", "書誌情報・書影・出版情報", "https://openbd.jp/"
                        ),
                        credit_row(
                            "Google Books",
                            "書誌情報・書影・内容紹介",
                            "https://books.google.com/",
                        ),
                        credit_row(
                            "国立国会図書館サーチ",
                            "書誌情報・ISBN",
                            "https://ndlsearch.ndl.go.jp/",
                        ),
                        credit_row(
                            "出版書誌データベース",
                            "出版情報・書誌情報",
                            "https://www.books.or.jp/",
                        ),
                        credit_row(
                            "版元ドットコム",
                            "書籍情報・出版情報",
                            "https://www.hanmoto.com/",
                        ),
                    ],
                    spacing=16,
                ),
            ),
            information(
                "その他の参考情報・書影提供元",
                "各出版社公式サイト、日経BOOKプラス、"
                "サイエンス社、東洋経済STORE、"
                "楽天ブックス、紀伊國屋書店など。",
            ),
            ft.Text(
                "書影・書籍情報に関する権利は、" "それぞれの権利者に帰属します。",
                size=12,
                color=MUTED,
                font_family="Noto Sans JP",
            ),
            separator(),
            # 04 — Information
            section_heading("04", "INFORMATION", "ご利用にあたって"),
            information(
                "書籍情報・参考価格",
                "掲載情報は収集・確認時点のものです。"
                "実際の販売価格や在庫状況は、"
                "購入先によって異なる場合があります。",
            ),
            information(
                "おすすめ診断",
                "診断結果は回答内容と書籍の特徴に"
                "基づく提案であり、読書体験や満足度を"
                "保証するものではありません。",
            ),
            information(
                "書影について",
                "外部サービスの画像を参照しているため、"
                "提供元の状況によって"
                "表示できない場合があります。",
            ),
            separator(),
            # 05 — Project information
            section_heading("05", "APP INFORMATION", "アプリ情報"),
            project_row("アプリ名", "honmitsu."),
            project_row("制作者", "Marie Kitada"),
            project_row("バージョン", "1.0.0"),
            separator(),
            # フッター
            ft.Container(
                padding=20,
                alignment=ft.Alignment.CENTER,
                content=ft.Column(
                    [
                        ft.Text(
                            "honmitsu.",
                            size=24,
                            color="#685443",
                            font_family="Playfair Display",
                        ),
                        ft.Text("© 2026 honmitsu.", size=12, color=MUTED),
                    ],
                    spacing=6,
                    horizontal_alignment=(ft.CrossAxisAlignment.CENTER),
                ),
            ),
        ]

        return [
            home_back_button(),
            header,
            ft.Container(
                alignment=ft.Alignment.CENTER,
                content=ft.Container(
                    width=900, padding=24, content=ft.Column(sections, spacing=16)
                ),
            ),
        ]

    # ブランド名の表示部品を作る。
    def brand_logo():
        return ft.Row(
            [
                ft.Container(width=8, height=30, bgcolor="#685443", border_radius=2),
                ft.Container(width=8, height=36, bgcolor="#8C927A", border_radius=2),
                ft.Container(
                    width=8, height=30, bgcolor="#B6A18C", border_radius=2, rotate=-0.15
                ),
            ],
            spacing=3,
            vertical_alignment=ft.CrossAxisAlignment.END,
        )

    # サイドバーのブランド表示を作る。
    def brand_header():
        return ft.Row(
            [
                brand_logo(),
                ft.Column(
                    [
                        ft.Text(
                            "honmitsu.",
                            size=30,
                            font_family="Playfair Display",
                            color=INK,
                        ),
                        ft.Text(
                            "本、みつけた。",
                            size=12,
                            font_family="Noto Serif JP",
                            color=INK,
                        ),
                    ],
                    spacing=2,
                ),
            ],
            spacing=10,
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    # 現在の画面に応じて選択状態を示すナビゲーションを作る。
    def nav_button(label, route):
        icons = {
            "ホーム": ft.Icons.HOME_OUTLINED,
            "本を探す": ft.Icons.SEARCH,
            "気分から探す": ft.Icons.FAVORITE_BORDER,
            "おすすめ診断": ft.Icons.ASSIGNMENT_OUTLINED,
            "ジャンルから探す": ft.Icons.MENU_BOOK_OUTLINED,
            "アプリについて": ft.Icons.INFO_OUTLINE,
        }

        selected = label == route
        base_color = "#E0D8CA" if selected else SIDE

        # マウス操作に応じて部品の見た目を更新する。
        def on_hover(e):
            hovering = str(e.data).lower() == "true"

            e.control.bgcolor = "#E8E1D5" if hovering and not selected else base_color
            e.control.update()

        return ft.Container(
            width=220,
            height=48,
            bgcolor=base_color,
            border_radius=7,
            animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
            on_hover=on_hover,
            on_click=lambda e: nav(label),
            content=ft.Row(
                [
                    ft.Container(
                        width=3,
                        height=28,
                        bgcolor=("#685443" if selected else "transparent"),
                        border_radius=2,
                    ),
                    ft.Icon(icons[label], size=20, color=INK),
                    text(label, 15),
                ],
                spacing=12,
            ),
        )

    # 書影を順に表示する。画面移動後は古いアニメーションを中断する。
    async def animate_hero(animation_id, controls):

        await asyncio.sleep(0.08)

        for book_control in controls:

            if state["route"] != "ホーム" or animation_id != hero_animation_id:
                return

            book_control.opacity = 1
            book_control.offset = ft.Offset(0, 0)

            book_control.update()

            await asyncio.sleep(0.12)

    # 画面状態から表示内容を組み直し、必要なアニメーションを開始する。
    def render():
        nonlocal hero_animation_id

        hero_animation_id += 1
        hero_books.clear()

        diagnosis_animation["id"] += 1
        diagnosis_animation["card"] = None

        if state["route"] != "おすすめ診断":
            diagnosis_animation["last_step"] = None

        route = state["route"]
        sidebar.controls = [
            brand_header(),
            ft.Container(height=12),
            ft.Divider(
                height=1,
                thickness=1,
                color="#CFC5B6",
                leading_indent=8,
                trailing_indent=8,
            ),
            ft.Container(height=12),
            *[
                nav_button(r, route)
                for r in [
                    "ホーム",
                    "本を探す",
                    "気分から探す",
                    "おすすめ診断",
                    "ジャンルから探す",
                ]
            ],
            ft.Container(expand=True),
            ft.Divider(height=1, color="#DED7CB"),
            nav_button("アプリについて", route),
        ]
        if route == "書籍詳細":
            items = [detail_back_button(), *detail_body(state["book"])]
        elif route == "アプリについて":
            items = page_about()
        else:
            items = {
                "ホーム": home,
                "本を探す": page_search,
                "気分から探す": page_moods,
                "ジャンルから探す": page_genres,
                "おすすめ診断": diagnosis,
            }[route]()
        global_search.visible = route != "本を探す"
        content_inner.controls = items

        content.controls = [
            ft.Container(
                padding=ft.Padding(left=0, top=0, right=16, bottom=0),
                content=content_inner,
            )
        ]

        page.update()

        if state["route"] == "ホーム":
            page.run_task(animate_hero, hero_animation_id, list(hero_books))

        if state["route"] == "おすすめ診断" and diagnosis_animation["card"] is not None:
            page.run_task(
                animate_diagnosis,
                diagnosis_animation["card"],
                diagnosis_animation["id"],
            )

    # 共通検索欄を作り、Enterで検索処理へ渡す。
    global_search = ft.TextField(
        hint_text="タイトル・著者名などで検索",
        width=370,
        height=44,
        text_size=14,
        color=INK,
        cursor_color=INK,
        bgcolor=PAPER,
        prefix_icon=ft.Icons.SEARCH,
        border=ft.OutlineInputBorder(
            border_radius=24, side=ft.BorderSide(width=1, color=BORDER)
        ),
        content_padding=12,
        on_submit=lambda e: search(e.control.value),
    )
    page.add(
        ft.Row(
            [
                ft.Container(sidebar, bgcolor=SIDE, padding=16),
                ft.Container(
                    ft.Column(
                        [
                            ft.Row([global_search], alignment=ft.MainAxisAlignment.END),
                            content,
                        ],
                        expand=True,
                        spacing=12,
                    ),
                    padding=ft.Padding(left=32, top=18, right=32, bottom=32),
                    expand=True,
                ),
            ],
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        )
    )

    # ホーム表示中のサイズ変更に合わせて再描画する。
    async def handle_resize(e):

        if state["route"] == "ホーム":
            render()

    # ウィンドウサイズ変更時のイベントを登録する。
    page.on_resize = handle_resize

    render()


# このファイルを直接実行した場合だけFletを起動する。
if __name__ == "__main__":
    ft.run(main)
