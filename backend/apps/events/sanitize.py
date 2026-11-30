"""Allow-list HTML sanitizer for rich text written with the Tiptap editor (stdlib only)."""

from html import escape
from html.parser import HTMLParser

ALLOWED = {"p", "br", "strong", "b", "em", "i", "u", "s", "h2", "h3", "h4", "ul", "ol", "li",
           "blockquote", "a", "code", "pre", "hr"}
VOID = {"br", "hr"}


class _Cleaner(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip = 0  # depth inside <script>/<style>

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
            return
        if tag not in ALLOWED or self.skip:
            return
        extra = ""
        if tag == "a":
            href = dict(attrs).get("href") or ""
            if href.startswith(("http://", "https://", "mailto:", "/")):
                extra = f' href="{escape(href)}" rel="noopener noreferrer"'
        self.out.append(f"<{tag}{extra}>")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        elif tag in ALLOWED and tag not in VOID and not self.skip:
            self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(escape(data))


def clean_html(value: str) -> str:
    cleaner = _Cleaner()
    cleaner.feed(value or "")
    cleaner.close()
    return "".join(cleaner.out)
