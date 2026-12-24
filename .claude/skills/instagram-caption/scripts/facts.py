"""홈페이지 두 쪽의 글자만 뽑아 가게 정보로 보여준다."""
import pathlib
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parents[4]


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lines, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "svg"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "svg"):
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.lines.append(" ".join(data.split()))


def site_text():
    pages = []
    for name in ("index.html", "menu.html"):
        parser = Text()
        parser.feed((ROOT / name).read_text(encoding="utf-8"))
        pages.append(f"[{name}]\n" + "\n".join(parser.lines))
    return "\n\n".join(pages)


if __name__ == "__main__":
    print(site_text())
