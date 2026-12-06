"""글자 수(공백 제외) 확인: python count_chars.py posts/X.html"""
import re, sys, html
t = open(sys.argv[1], encoding="utf-8").read()
t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
t = html.unescape(re.sub(r"<[^>]+>", "", t))
print("CHARS_NO_SPACE", len(re.sub(r"\s", "", t)))
