# 画面操作と診断セッションの間をつなぐ。
"""診断画面とセッションをつなぎ、承認済みの出版時期設定を扱う。"""

import json
from datetime import date
from pathlib import Path

from .book_service import load_books
from .diagnosis_session import DiagnosisSession
from .genre_service import load_genre_master


# 固定の出版年下限を基準年からの年数に変換する。
def approved_periods(as_of=None):
    """固定の出版年下限を診断処理で使う相対年数に変換する。"""
    as_of = date.today().year if as_of is None else as_of
    config = json.loads(
        (Path(__file__).resolve().parents[1] / "data" / "q4_approved.json").read_text(
            encoding="utf-8"
        )
    )
    return {
        None if option["min_year"] is None else as_of - option["min_year"]: option[
            "label"
        ]
        for option in config["options"]
    }


class DiagnosisController:
    # 書籍・ジャンル・出版時期設定をセッションに渡す。
    def __init__(self, periods=None, books=None, master=None, **kwargs):
        self.period_labels = (
            approved_periods(kwargs.get("as_of")) if periods is None else {}
        )
        if periods is None:
            periods = self.period_labels
        self.session = DiagnosisSession(
            load_books() if books is None else books,
            load_genre_master() if master is None else master,
            periods,
            **kwargs
        )
        self.selected = []
        self.expanded = False

    # 有効なタグだけを最大3個まで選択できるようにする。
    def toggle_tag(self, tag):
        if self.session.step != 3 or tag not in self.session.options()["counts"]:
            raise ValueError("Invalid tag")
        if tag in self.selected:
            self.selected.remove(tag)
        elif len(self.selected) < 3:
            self.selected.append(tag)
        else:
            return False
        return True

    # 単一回答を診断セッションへ渡す。
    def answer(self, value):
        self.session.answer(value)

    # 選択済みタグをまとめて確定する。
    def submit_tags(self):
        self.session.answer(self.selected)

    # 回答と画面用のタグ選択状態を初期化する。
    def reset(self):
        self.session.reset()
        self.selected.clear()
        self.expanded = False

    # 現在の質問・選択肢・結果を画面用の辞書にまとめる。
    def view(self):
        step = self.session.step
        options = self.session.options()
        if step == 3:
            options = options["top"] + (
                options["more"]
                if self.expanded
                else [tag for tag in options["more"] if tag in self.selected]
            )
        return {
            "step": step,
            "options": options,
            "selected": list(self.selected),
            "result": self.session.result,
            "has_more": step == 3 and bool(self.session.options()["more"]),
        }
