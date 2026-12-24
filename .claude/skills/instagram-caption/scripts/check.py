"""피드글 하나(본문 + 해시태그)를 표준 입력으로 받아 길이, 해시태그 수, 가격을 점검한다."""
import re
import sys

from facts import site_text

MAX_CHARS, MAX_TAGS = 300, 5


def prices(text):
    return {int(p.replace(",", "")) for p in re.findall(r"(\d[\d,]*)\s*원", text)}


def problems(caption):
    tags = re.findall(r"#\w+", caption)
    body = re.sub(r"#\w+", "", caption).strip()
    if not body:
        yield "본문이 비어 있음"
    if len(body) > MAX_CHARS:
        yield f"본문 {len(body)}자: {MAX_CHARS}자 이내로 줄이기"
    if not 1 <= len(tags) <= MAX_TAGS:
        yield f"해시태그 {len(tags)}개: 1~{MAX_TAGS}개로 맞추기"
    for p in sorted(prices(caption) - prices(site_text())):
        yield f"{p:,}원: 홈페이지에 없는 가격"


if __name__ == "__main__":
    found = list(problems(sys.stdin.read()))
    print("\n".join(found) or "통과")
    sys.exit(bool(found))
