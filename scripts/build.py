#!/usr/bin/env python3
"""Build a dependency-free static portfolio from content files and metadata."""

from __future__ import annotations

import argparse
import csv
import html
import json
import os
import re
import shutil
from datetime import date
from pathlib import Path
from urllib.parse import quote, urlparse

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
OUTPUT = ROOT / "dist"
SUPPORTED = {".pdf", ".mp3", ".m4a", ".wav", ".ogg", ".mp4", ".webm", ".mov", ".png", ".jpg", ".jpeg", ".webp", ".gif"}
TYPE_BY_FOLDER = {
    "academic-papers": ("academic-paper", "Academic paper"),
    "podcasts": ("podcast", "Podcast"),
    "videos": ("video", "Video"),
    "coding-projects": ("coding-project", "Coding project"),
    "other-work": ("other-work", "Other work"),
}


def parse_value(value: str):
    value = value.strip()
    if value.startswith(("'", '"')) and value.endswith(value[0]):
        return value[1:-1].replace("\\n", "\n")
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    if value.startswith("[") and value.endswith("]"):
        inside = value[1:-1].strip()
        if not inside:
            return []
        return [parse_value(item) for item in next(csv.reader([inside], skipinitialspace=True))]
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    if value in {"", "null", "~"}:
        return ""
    return value


def parse_markdown(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}, text
    boundary = re.search(r"(?m)^---\s*$", text[4:])
    if not boundary:
        return {}, text
    header_end = 4 + boundary.start()
    frontmatter = text[4:header_end]
    body = text[4 + boundary.end():].lstrip("\r\n")
    metadata: dict = {}
    lines = frontmatter.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        index += 1
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            continue
        key, raw = line.split(":", 1)
        key = key.strip()
        raw = raw.strip()
        if raw in {"|", ">"}:
            block = []
            while index < len(lines) and (not lines[index].strip() or lines[index].startswith((" ", "\t"))):
                block.append(lines[index].strip())
                index += 1
            metadata[key] = ("\n" if raw == "|" else " ").join(part for part in block if part)
        else:
            metadata[key] = parse_value(raw)
    return metadata, body


def markdown_html(text: str) -> str:
    """Render a small safe Markdown subset without requiring a package install."""
    output: list[str] = []
    paragraph: list[str] = []
    list_items: list[str] = []

    def inline(value: str) -> str:
        value = html.escape(value, quote=True)
        value = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', value)
        value = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", value)
        value = re.sub(r"\*(.+?)\*", r"<em>\1</em>", value)
        value = re.sub(r"`([^`]+)`", r"<code>\1</code>", value)
        return value

    def flush_paragraph() -> None:
        if paragraph:
            output.append(f"<p>{inline(' '.join(paragraph))}</p>")
            paragraph.clear()

    def flush_list() -> None:
        if list_items:
            output.append("<ul>" + "".join(f"<li>{inline(item)}</li>" for item in list_items) + "</ul>")
            list_items.clear()

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            flush_paragraph()
            flush_list()
            continue
        heading = re.match(r"^(#{1,3})\s+(.+)$", line)
        bullet = re.match(r"^[-*]\s+(.+)$", line)
        if heading:
            flush_paragraph()
            flush_list()
            level = len(heading.group(1))
            output.append(f"<h{level}>{inline(heading.group(2))}</h{level}>")
        elif bullet:
            flush_paragraph()
            list_items.append(bullet.group(1))
        else:
            flush_list()
            paragraph.append(line)
    flush_paragraph()
    flush_list()
    return "\n".join(output)


def within_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved != ROOT and ROOT not in resolved.parents:
        raise ValueError(f"Path must be inside the repository: {path}")
    return resolved


def resolve_file(value: str, relative_to: Path | None = None) -> Path | None:
    if not value:
        return None
    candidates = [ROOT / value.lstrip("/")]
    if relative_to:
        candidates.insert(0, relative_to / value)
    for candidate in candidates:
        resolved = within_root(candidate)
        if resolved.is_file():
            return resolved
    raise ValueError(f"Referenced file does not exist: {value}")


def public_path(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def safe_external(value: str) -> str:
    if not value:
        return ""
    parsed = urlparse(str(value))
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        raise ValueError(f"External links must use http or https: {value}")
    return str(value)


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "portfolio-entry"


def folder_details(folder: str) -> tuple[str, str]:
    return TYPE_BY_FOLDER.get(folder, (slugify(folder), folder.replace("-", " ").title()))


def entry_candidates() -> list[Path]:
    if not CONTENT.exists():
        return []
    candidates = []
    for path in sorted(CONTENT.rglob("*")):
        if not path.is_file() or any(part.startswith(".") for part in path.relative_to(CONTENT).parts):
            continue
        if path.suffix.lower() == ".md":
            category = path.relative_to(CONTENT).parts[0]
            sibling_media = category not in {"coding-projects", "other-work"} and any(path.with_suffix(ext).is_file() for ext in SUPPORTED)
            if sibling_media:
                continue
            candidates.append(path)
        elif path.suffix.lower() in SUPPORTED:
            candidates.append(path)
    return candidates


def render_detail_page(shell: str, entry: dict, base: str, site_url: str, profile: dict) -> str:
    title = html.escape(entry["title"])
    owner = html.escape(profile.get("name") or "Portfolio")
    description = html.escape((entry.get("description") or "Portfolio entry").replace("\n", " ")[:155], quote=True)
    slug = html.escape(entry["slug"], quote=True)
    canonical = html.escape(f"{site_url.rstrip('/')}/work/{quote(entry['slug'])}/", quote=True)
    content = []
    if entry.get("thumbnail"):
        content.append(f'<img class="detail-thumbnail" src="{html.escape(base + entry["thumbnail"], quote=True)}" alt="{html.escape(entry.get("thumbnail_alt", ""), quote=True)}">')
    if entry.get("type") in {"video", "podcast"} and entry.get("embed_url"):
        label = "Video" if entry["type"] == "video" else "Podcast"
        content.append(f'<iframe class="media-embed" title="{label}: {title}" src="{html.escape(entry["embed_url"], quote=True)}" loading="lazy" allowfullscreen></iframe>')
    elif entry.get("media_url") and entry.get("type") == "podcast":
        media_url = entry["media_url"] if entry["media_url"].startswith(("http://", "https://")) else base + entry["media_url"]
        content.append(f'<audio class="audio-embed" controls preload="metadata" src="{html.escape(media_url, quote=True)}">Your browser does not support audio playback.</audio>')
    elif entry.get("media_url") and entry.get("type") == "video":
        media_url = entry["media_url"] if entry["media_url"].startswith(("http://", "https://")) else base + entry["media_url"]
        content.append(f'<video class="media-embed" controls playsinline preload="metadata" src="{html.escape(media_url, quote=True)}">Your browser does not support video playback.</video>')
    if entry.get("reader_url"):
        pdf = html.escape(base + entry["reader_url"], quote=True)
        content.append(f'<iframe class="document-frame" title="PDF reader: {title}" src="{pdf}#view=FitH"></iframe>')
    if entry.get("body_html"):
        content.append(f'<div class="prose">{entry["body_html"]}</div>')
    if entry.get("transcript_html"):
        content.append(f'<section><h2>Transcript</h2><div class="prose">{entry["transcript_html"]}</div></section>')
    if not content:
        content.append('<p class="empty-state">Add a description or supporting content in this entry’s Markdown file.</p>')
    sidebar = []
    if entry.get("tags"):
        sidebar.append('<p class="eyebrow">TOPICS</p><div class="tag-list">' + "".join(f'<span class="tag">{html.escape(str(tag))}</span>' for tag in entry["tags"]) + "</div>")
    actions = []
    if entry.get("file_url") and entry["type"] == "podcast":
        actions.append(f'<a class="button" href="{html.escape(base + entry["file_url"], quote=True)}">Open audio file</a>')
    elif entry.get("reader_url") and entry.get("file_url") == entry["reader_url"]:
        actions.append(f'<a class="button button-dark" href="{pdf}">Open full PDF</a>')
    elif entry.get("file_url"):
        actions.append(f'<a class="button button-dark" href="{html.escape(base + entry["file_url"], quote=True)}" download>Download file</a>')
    if entry.get("external_link"):
        actions.append(f'<a class="button button-dark" href="{html.escape(entry["external_link"], quote=True)}" target="_blank" rel="noopener noreferrer">Visit external work</a>')
    for document in entry.get("documents", []):
        actions.append(f'<a class="button button-dark" href="{html.escape(base + document["path"], quote=True)}">{html.escape(document["title"])}</a>')
    if entry.get("reader_url"):
        actions.append(f'<a class="button" href="{pdf}" download>Download PDF</a>')
    if actions:
        sidebar.append('<div class="detail-actions">' + "".join(actions) + "</div>")
    rendered = shell.replace("__SITE_BASE__", base).replace("__ENTRY_SLUG__", slug)
    rendered = rendered.replace("__PAGE_TITLE__", f"{title} — {owner}")
    rendered = rendered.replace("__PAGE_DESCRIPTION__", description)
    rendered = rendered.replace("__ENTRY_TITLE__", title)
    rendered = rendered.replace("__ENTRY_DESCRIPTION__", description)
    rendered = rendered.replace("__ENTRY_CONTENT__", "".join(content))
    rendered = rendered.replace("__ENTRY_SIDEBAR__", "".join(sidebar))
    rendered = rendered.replace("__CANONICAL_URL__", canonical)
    social_image = entry.get("thumbnail") or profile.get("social_image") or "assets/social-card.svg"
    rendered = rendered.replace("__OG_IMAGE__", html.escape(f"{site_url.rstrip('/')}/{social_image}", quote=True))
    return rendered


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repository", default="", help="owner/repository for GitHub Pages URL detection")
    parser.add_argument("--base", default=None, help="site base path, e.g. /academic-portfolio/")
    parser.add_argument("--site-url", default="", help="canonical site URL, including a custom domain if configured")
    args = parser.parse_args()

    if args.base is not None:
        base = args.base.strip("/")
        base = f"/{base}/" if base else "/"
    else:
        repo_name = args.repository.split("/", 1)[-1]
        base = "/" if not repo_name or repo_name.endswith(".github.io") else f"/{repo_name}/"
    if base != "/" and not re.fullmatch(r"/[A-Za-z0-9._~/-]+/", base):
        raise ValueError(f"Invalid site base path: {base}")
    repo_owner, _, repo_name = args.repository.partition("/")
    site_url = (args.site_url or os.environ.get("SITE_URL", "")).rstrip("/")
    if site_url and args.base is None:
        base = "/"
    if not site_url and repo_owner:
        site_url = f"https://{repo_owner}.github.io" + ("" if repo_name.endswith(".github.io") else f"/{repo_name}")
    if not site_url:
        site_url = "https://example.github.io"

    profile_path = ROOT / "profile" / "profile.json"
    profile = json.loads(profile_path.read_text(encoding="utf-8")) if profile_path.exists() else {}
    entries = []
    published_sources: set[Path] = set()
    slugs: set[str] = set()
    for source in entry_candidates():
        folder = source.relative_to(CONTENT).parts[0] if source.is_relative_to(CONTENT) else "other-work"
        default_type, default_category = folder_details(folder)
        metadata_path = source if source.suffix.lower() == ".md" else source.with_suffix(".md")
        metadata, body = parse_markdown(metadata_path) if metadata_path.exists() else ({}, "")
        if metadata.get("published", True) is False:
            continue
        default_title = source.stem.replace("-", " ").replace("_", " ").title()
        title = str(metadata.get("title") or default_title)
        custom_slug = str(metadata.get("slug") or "")
        slug = slugify(custom_slug or source.stem)
        if slug in slugs:
            if custom_slug:
                raise ValueError(f"Duplicate entry URL slug '{slug}'. Set a unique slug in {metadata_path}")
            slug = slugify("-".join(source.relative_to(CONTENT).with_suffix("").parts))
        if slug in slugs:
            raise ValueError(f"Duplicate entry URL slug '{slug}'. Set a unique slug in {metadata_path}")
        slugs.add(slug)
        category = str(metadata.get("category") or default_category)
        entry_type = str(metadata.get("type") or default_type)
        entry = {
            "slug": slug,
            "title": title,
            "description": str(metadata.get("description") or ""),
            "date": str(metadata.get("date") or ""),
            "year": str(metadata.get("date") or "")[:4],
            "category": category,
            "subject": str(metadata.get("subject") or category),
            "type": entry_type,
            "institution": str(metadata.get("institution") or ""),
            "grade": str(metadata.get("grade") or ""),
            "tags": metadata.get("tags", []) if isinstance(metadata.get("tags", []), list) else [str(metadata["tags"])],
            "keywords": metadata.get("keywords", []) if isinstance(metadata.get("keywords", []), list) else [str(metadata["keywords"])],
            "featured": bool(metadata.get("featured", False)),
            "order": int(metadata.get("order", 0) or 0),
            "body_html": markdown_html(body),
            "external_link": safe_external(str(metadata.get("external_link") or "")),
        }
        source_asset = None
        if source.suffix.lower() != ".md":
            source_asset = source
        if metadata.get("file"):
            source_asset = resolve_file(str(metadata["file"]), metadata_path.parent)
        if source_asset:
            entry["file_url"] = public_path(source_asset)
            published_sources.add(source_asset)
            extension = source_asset.suffix.lower()
            if extension in {".mp3", ".m4a", ".wav", ".ogg", ".mp4", ".webm", ".mov"}:
                entry["media_url"] = public_path(source_asset)
        thumbnail = resolve_file(str(metadata.get("thumbnail") or ""), metadata_path.parent)
        if thumbnail:
            entry["thumbnail"] = public_path(thumbnail)
            entry["thumbnail_alt"] = str(metadata.get("thumbnail_alt") or f"Artwork for {title}")
            published_sources.add(thumbnail)
        direct_external = entry["external_link"]
        if entry_type in {"podcast", "video"} and direct_external:
            parsed = urlparse(direct_external)
            host = parsed.hostname or ""
            if host.endswith("youtube.com") or host == "youtu.be":
                video_id = parsed.path.strip("/").split("/")[-1] if host == "youtu.be" else (parsed.query.split("v=", 1)[1].split("&", 1)[0] if "v=" in parsed.query else parsed.path.strip("/").split("/")[-1])
                entry["embed_url"] = f"https://www.youtube-nocookie.com/embed/{quote(video_id)}"
            elif host.endswith("vimeo.com") and parsed.path.strip("/").split("/")[-1].isdigit():
                entry["embed_url"] = f"https://player.vimeo.com/video/{parsed.path.strip('/').split('/')[-1]}"
            elif host.endswith("spotify.com"):
                entry["embed_url"] = f"https://open.spotify.com/embed{parsed.path}"
            elif entry_type == "podcast" and parsed.path.lower().endswith((".mp3", ".m4a", ".wav", ".ogg")):
                entry["media_url"] = direct_external
            elif entry_type == "video" and parsed.path.lower().endswith((".mp4", ".webm", ".mov")):
                entry["media_url"] = direct_external
        transcript = resolve_file(str(metadata.get("transcript") or ""), metadata_path.parent)
        if transcript:
            _, transcript_body = parse_markdown(transcript) if transcript.suffix.lower() == ".md" else ({}, transcript.read_text(encoding="utf-8"))
            entry["transcript_html"] = markdown_html(transcript_body)
            published_sources.add(transcript)
        documents_value = metadata.get("documents", [])
        if isinstance(documents_value, str):
            documents_value = [part.strip() for part in documents_value.split(",") if part.strip()]
        documents = []
        for document in documents_value if isinstance(documents_value, list) else []:
            parts = str(document).split("|", 1)
            document_path = resolve_file(parts[0].strip(), metadata_path.parent)
            documents.append({"path": public_path(document_path), "title": parts[1].strip() if len(parts) > 1 else document_path.name})
            published_sources.add(document_path)
        entry["documents"] = documents
        if entry_type == "academic-paper" and entry.get("file_url", "").lower().endswith(".pdf"):
            entry["reader_url"] = entry["file_url"]
        elif entry_type == "podcast":
            for document in documents:
                if document["path"].lower().endswith(".pdf"):
                    entry["reader_url"] = document["path"]
                    break
        if not entry["description"]:
            entry["description"] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", entry["body_html"])).strip()[:240]
        if source.suffix.lower() == ".md" and source == metadata_path and not entry.get("file_url") and not entry["external_link"]:
            entry["body_html"] = markdown_html(body)
        entries.append(entry)

    entries.sort(key=lambda item: item["title"].lower())
    entries.sort(key=lambda item: item["date"] or "0000", reverse=True)
    entries.sort(key=lambda item: item["category"].lower())

    profile_sections = {}
    for section in ("about", "education", "experience", "skills", "interests"):
        path = ROOT / "profile" / f"{section}.md"
        if path.exists():
            _, body = parse_markdown(path)
            rendered = markdown_html(body)
            if rendered:
                profile_sections[section] = rendered
    if not profile.get("headshot"):
        portraits = [p for p in (ROOT / "assets" / "portrait").glob("*")
                     if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}]
        if len(portraits) == 1:
            profile["headshot"] = public_path(portraits[0])
    for key in ("headshot", "cv", "social_image"):
        asset = resolve_file(str(profile.get(key) or ""))
        if asset:
            profile[key] = quote(public_path(asset)) if key == "headshot" else public_path(asset)
            published_sources.add(asset)
    if not profile.get("social_image"):
        social_card = ROOT / "assets" / "social-card.svg"
        if social_card.is_file():
            profile["social_image"] = public_path(social_card)
            published_sources.add(social_card)

    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    OUTPUT.mkdir(parents=True)
    for asset in published_sources:
        destination = OUTPUT / public_path(asset)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(asset, destination)

    for static_file in ("app.js", "styles.css"):
        shutil.copy2(ROOT / static_file, OUTPUT / static_file)
    favicon = ROOT / "assets" / "favicon.svg"
    if favicon.is_file():
        shutil.copy2(favicon, OUTPUT / "favicon.svg")
    shell = (ROOT / "index.html").read_text(encoding="utf-8").replace("__SITE_BASE__", base)
    profile_name = html.escape(profile.get("name") or "Your Name")
    homepage_url = site_url.rstrip("/") + "/"
    social_image_url = f"{site_url.rstrip('/')}/{profile.get('social_image') or 'assets/social-card.svg'}"
    shell = shell.replace("<title>Portfolio — Your Name</title>", f"<title>{profile_name} — Portfolio</title>")
    shell = shell.replace("__PROFILE_NAME__", profile_name)
    shell = shell.replace("__SITE_URL__", html.escape(homepage_url, quote=True))
    shell = shell.replace("__OG_IMAGE__", html.escape(social_image_url, quote=True))
    (OUTPUT / "index.html").write_text(shell, encoding="utf-8")
    data_dir = OUTPUT / "data"
    data_dir.mkdir()
    (data_dir / "portfolio.json").write_text(
        json.dumps({"profile": profile, "profile_sections": profile_sections, "entries": entries}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    template = (ROOT / "detail-template.html").read_text(encoding="utf-8")
    for entry in entries:
        page = render_detail_page(template, entry, base, site_url, profile)
        target = OUTPUT / "work" / entry["slug"] / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page, encoding="utf-8")
    (OUTPUT / "404.html").write_text((ROOT / "404.html").read_text(encoding="utf-8").replace("__SITE_BASE__", base), encoding="utf-8")
    cname = ROOT / "CNAME"
    if not cname.exists():
        cname = ROOT / "assets" / "CNAME"
    if cname.is_file():
        shutil.copy2(cname, OUTPUT / "CNAME")
    (OUTPUT / ".nojekyll").touch()
    (OUTPUT / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
    sitemap = [f'<url><loc>{html.escape(site_url + "/")}</loc></url>']
    sitemap.extend(f'<url><loc>{html.escape(site_url + "/work/" + quote(entry["slug"]) + "/")}</loc></url>' for entry in entries)
    (OUTPUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(sitemap) + "</urlset>\n", encoding="utf-8")
    print(f"Built {len(entries)} published portfolio entries at {OUTPUT} (base path: {base})")


if __name__ == "__main__":
    main()
