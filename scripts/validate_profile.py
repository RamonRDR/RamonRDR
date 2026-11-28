"""Offline checks for the public profile's documentation and local assets."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import re
import sys
import xml.etree.ElementTree as ET

READMES = {
    "en": "README.md",
    "pt-br": "docs/README.pt-BR.md",
    "es": "docs/README.es.md",
}
BADGES = {lang: f"assets/badges/language-{lang}-v2.svg" for lang in READMES}
SELF = "/RamonRDR/RamonRDR/blob/main/"
MD_LINK = re.compile(r"(!?)\[([^\]\n]*)\]\(\s*<?([^\s)>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
SECRET_PATTERNS = {
    "private-key": r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
    "github-token": r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b",
    "aws-key": r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    "api-key": r"\bsk-(?:proj-)?[A-Za-z0-9_-]{24,}\b",
}


class References(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.images = []
        self.pairs = []
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "a":
            self.anchor = data.get("href", "")
            self.links.append(self.anchor)
        elif tag == "img":
            src, alt = data.get("src", ""), data.get("alt", "")
            self.images.append((src, alt))
            if self.anchor:
                self.pairs.append((self.anchor, src))

    def handle_endtag(self, tag):
        if tag == "a":
            self.anchor = None


def resolve_local(root, source, value, image=False):
    """Return a repository-relative path, or None for external/fragment URLs."""
    if not value or value != value.strip() or "\\" in value:
        raise ValueError("empty or malformed reference")
    try:
        url = urlsplit(value)
    except ValueError as exc:
        raise ValueError("malformed URL") from exc
    if url.scheme or url.netloc:
        if url.scheme == "https" and url.hostname and not url.username and not url.password:
            if url.hostname.lower() == "github.com" and url.path.startswith(SELF):
                candidate = root / unquote(url.path[len(SELF):])
            else:
                return None
        elif url.scheme == "mailto" and not image and url.path:
            return None
        else:
            raise ValueError("unsupported URL scheme")
    else:
        if not url.path and url.fragment and not image:
            return None
        if not url.path or url.path.startswith("/"):
            raise ValueError("invalid relative path")
        candidate = source.parent / unquote(url.path)
    path = candidate.resolve()
    if not path.is_relative_to(root):
        raise ValueError("reference escapes repository")
    if not path.exists() or (image and not path.is_file()):
        raise ValueError("missing local target")
    return path.relative_to(root).as_posix()


def svg_errors(text):
    if re.search(r"<!DOCTYPE|<!ENTITY|<\?xml-stylesheet", text, re.I):
        return ["prohibited SVG declaration"]
    try:
        tree = ET.fromstring(text)
    except ET.ParseError:
        return ["invalid SVG XML"]
    if tree.tag != "{http://www.w3.org/2000/svg}svg":
        return ["invalid SVG root"]
    issues = []
    for node in tree.iter():
        name = node.tag.rsplit("}", 1)[-1].lower()
        if name in {"script", "foreignobject", "image", "style", "iframe", "a",
                    "animate", "animatecolor", "animatemotion", "animatetransform",
                    "set", "discard", "mpath"}:
            issues.append("prohibited SVG element")
        for key, value in node.attrib.items():
            attr = key.rsplit("}", 1)[-1].lower()
            if attr.startswith("on") or (attr == "href" and not value.startswith("#")):
                issues.append("prohibited SVG reference")
            if re.search(r"javascript:|data:|@import", value, re.I):
                issues.append("prohibited SVG attribute")
            for target in re.findall(r"url\(([^)]*)\)", value, re.I):
                if not target.strip(" '\"").startswith("#"):
                    issues.append("external SVG resource")
    return issues


def validate(root):
    root = root.resolve()
    errors = []
    expected = set(READMES.values()) | set(BADGES.values())
    for rel in sorted(expected):
        if not (root / rel).is_file():
            errors.append(f"{rel}: required file missing")
    docs = sorted(set(root.glob("*.md")) | set((root / "docs").rglob("*.md")))
    svg_files = sorted((root / "assets").rglob("*.svg"))
    for path in docs + svg_files:
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            errors.append("unsafe documentation or asset path")
            continue
        rel = path.relative_to(root).as_posix()
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeError, OSError):
            errors.append(f"{rel}: unreadable UTF-8 file")
            continue
        for label, pattern in SECRET_PATTERNS.items():
            if re.search(pattern, content):
                errors.append(f"{rel}: suspected {label} (value withheld)")
        if path.suffix == ".svg":
            errors.extend(f"{rel}: {issue}" for issue in svg_errors(content))
            continue
        parser = References()
        parser.feed(content)
        parser.close()
        for image, alt, value in MD_LINK.findall(content):
            if image:
                parser.images.append((value, alt))
            else:
                parser.links.append(value)
        for value in parser.links:
            try:
                resolve_local(root, path, value)
            except ValueError as exc:
                errors.append(f"{rel}: link: {exc}")
        for value, alt in parser.images:
            if not alt.strip():
                errors.append(f"{rel}: image missing alt text")
            try:
                resolve_local(root, path, value, image=True)
            except ValueError as exc:
                errors.append(f"{rel}: image: {exc}")
        if rel in READMES.values():
            found = set()
            for href, src in parser.pairs:
                try:
                    found.add((resolve_local(root, path, href), resolve_local(root, path, src, True)))
                except ValueError:
                    pass
            for lang, target in READMES.items():
                if (target, BADGES[lang]) not in found:
                    errors.append(f"{rel}: missing or mismatched {lang} language selector")
    return errors


if __name__ == "__main__":
    problems = validate(Path(__file__).resolve().parents[1])
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print("Profile quality: PASS (structure, language selectors, local links, images, SVG, secret patterns)")
