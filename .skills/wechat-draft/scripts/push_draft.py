#!/usr/bin/env python3
"""把博客 Markdown 推成微信公众号草稿。

链路：token → 封面永久素材 → 正文图片换 mmbiz 域名 → draft/add
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import markdown
import requests
import yaml
from bs4 import BeautifulSoup, Comment

API = "https://api.weixin.qq.com"
CACHE = Path.home() / ".cache" / "wechat-draft"
ENV_FILE = Path.home() / ".wechat-gzh.env"

UPLOADIMG_LIMIT = 1 * 1024 * 1024  # media/uploadimg 限 1MB
MATERIAL_LIMIT = 10 * 1024 * 1024  # material/add_material 限 10MB
CONTENT_LIMIT = 20000  # draft content 约 2 万字符

TITLE_MAX, AUTHOR_MAX, DIGEST_MAX = 32, 16, 120

ERR_HINT = {
    40164: "IP 不在白名单：把当前出口 IP 加进「开发密钥 → IP 白名单」。本机出口 IP 会漂移，见 references/troubleshooting.md",
    40001: "access_token 失效（多进程并发取 token 会互踢），加 --refresh-token 重跑",
    40013: "AppID 非法",
    40125: "AppSecret 非法",
    40007: "media_id 非法或素材类型不对，封面必须走 material/add_material 的永久素材",
    45009: "接口调用次数超限",
    45166: "content 非法：外链图未转存 / 含 <style> 块 / 非法标签",
    48001: "接口未授权：个人订阅号没有 freepublish 权限，只能建草稿",
    53404: "账号已被限制，无法调接口",
}

BASE_SECTION = (
    "font-size:16px;color:#333;line-height:1.75;"
    "letter-spacing:0.4px;word-break:break-word;"
)

STYLES = {
    "h1": "font-size:22px;font-weight:600;margin:32px 0 16px;line-height:1.4;",
    "h2": "font-size:20px;font-weight:600;margin:32px 0 16px;line-height:1.4;",
    "h3": "font-size:18px;font-weight:600;margin:24px 0 12px;line-height:1.4;",
    "h4": "font-size:16px;font-weight:600;margin:20px 0 12px;",
    "p": "margin:0 0 16px;line-height:1.75;font-size:16px;",
    "ul": "padding-left:24px;margin:0 0 16px;",
    "ol": "padding-left:24px;margin:0 0 16px;",
    "li": "margin:8px 0;line-height:1.75;font-size:16px;",
    "blockquote": (
        "border-left:3px solid #dfe2e5;padding:8px 16px;margin:16px 0;"
        "background:#f8f8f8;color:#555;"
    ),
    "pre": (
        "background:#f6f8fa;padding:14px 16px;border-radius:6px;margin:0 0 16px;"
        "overflow-x:auto;font-size:13px;line-height:1.6;"
    ),
    "code": (
        "background:#f2f3f5;padding:2px 5px;border-radius:3px;font-size:14px;"
        "color:#c7254e;font-family:Menlo,Consolas,monospace;"
    ),
    "table": "width:100%;border-collapse:collapse;margin:0 0 16px;font-size:14px;",
    "th": "border:1px solid #e4e6eb;padding:8px 10px;background:#f6f8fa;text-align:left;",
    "td": "border:1px solid #e4e6eb;padding:8px 10px;",
    "img": "max-width:100%;height:auto;display:block;margin:16px auto;",
    "hr": "border:none;border-top:1px solid #e4e6eb;margin:24px 0;",
    "a": "color:#576b95;text-decoration:none;",
    "strong": "font-weight:600;",
}

PRE_CODE_STYLE = (
    "background:transparent;padding:0;color:inherit;font-size:13px;"
    "font-family:Menlo,Consolas,monospace;"
)


def die(msg: str, code: int = 1):
    print(f"[error] {msg}", file=sys.stderr)
    sys.exit(code)


def wechat_error(resp: dict, action: str):
    errcode = resp.get("errcode")
    hint = ERR_HINT.get(errcode, "")
    msg = f"{action} 失败: errcode={errcode} errmsg={resp.get('errmsg')}"
    if errcode == 40164:
        msg += f"\n        当前出口 IP: {egress_ip()}"
    if hint:
        msg += f"\n        {hint}"
    die(msg)


def egress_ip() -> str:
    for url in ("https://ifconfig.me/ip", "https://api.ipify.org"):
        try:
            r = requests.get(url, timeout=6)
            if r.ok and r.text.strip():
                return r.text.strip()
        except requests.RequestException:
            continue
    return "未知"


def load_credentials() -> tuple[str, str]:
    appid, secret = None, None
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key, val = key.strip(), val.strip().strip("\"'")
            if key == "WECHAT_APPID":
                appid = appid or val
            elif key == "WECHAT_APPSECRET":
                secret = secret or val
    appid = appid or None
    if not (appid and secret):
        die(f"缺少凭据：在 {ENV_FILE} 写 WECHAT_APPID / WECHAT_APPSECRET（chmod 600）")
    return appid, secret


def get_token(appid: str, secret: str, refresh: bool = False) -> str:
    CACHE.mkdir(parents=True, exist_ok=True)
    cache_file = CACHE / f"token-{appid}.json"
    if not refresh and cache_file.exists():
        try:
            data = json.loads(cache_file.read_text())
            if data.get("expires_at", 0) - 300 > time.time():
                return data["access_token"]
        except (ValueError, KeyError):
            pass
    resp = requests.post(
        f"{API}/cgi-bin/stable_token",
        json={
            "grant_type": "client_credential",
            "appid": appid,
            "secret": secret,
            "force_refresh": False,
        },
        timeout=15,
    ).json()
    if "access_token" not in resp:
        wechat_error(resp, "获取 access_token")
    cache_file.write_text(
        json.dumps(
            {
                "access_token": resp["access_token"],
                "expires_at": time.time() + resp.get("expires_in", 7200),
            }
        )
    )
    cache_file.chmod(0o600)
    return resp["access_token"]


def convert_svg(src: Path) -> Path:
    dst = Path(tempfile.mkdtemp(prefix="wxdraft-")) / (src.stem + ".png")
    cmds = [
        ["rsvg-convert", "-w", "1600", "-o", str(dst), str(src)],
        ["cairosvg", str(src), "-o", str(dst), "--output-width", "1600"],
        ["inkscape", str(src), "--export-filename", str(dst), "-w", "1600"],
    ]
    for cmd in cmds:
        try:
            subprocess.run(cmd, check=True, capture_output=True)
            return dst
        except (FileNotFoundError, subprocess.CalledProcessError):
            continue
    die(f"SVG 无法转 PNG（缺 rsvg-convert / cairosvg / inkscape）: {src}")


def to_png(src: Path) -> Path:
    from PIL import Image

    dst = Path(tempfile.mkdtemp(prefix="wxdraft-")) / (src.stem + ".png")
    Image.open(src).save(dst, "PNG")
    return dst


def shrink(src: Path, limit: int) -> Path:
    from PIL import Image

    dst = src
    quality = 85
    for _ in range(6):
        with Image.open(dst) as im:
            if im.width > 1200:
                ratio = 1200 / im.width
                im = im.resize((1200, max(1, int(im.height * ratio))), Image.LANCZOS)
            out = Path(tempfile.mkdtemp(prefix="wxdraft-")) / f"shrink-{quality}.jpg"
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                bg = Image.new("RGB", im.size, (255, 255, 255))
                bg.paste(im, mask=im.split()[-1])
                im = bg
            im.convert("RGB").save(out, "JPEG", quality=quality, optimize=True)
        if out.stat().st_size <= limit:
            return out
        dst, quality = out, quality - 12
    die(f"图片压到 {limit // 1024}KB 以下失败: {src}")


def prepare_image(src: Path, limit: int) -> Path:
    suffix = src.suffix.lower()
    if suffix == ".svg":
        path = convert_svg(src)
    elif suffix in {".webp", ".bmp", ".tif", ".tiff"}:
        path = to_png(src)
    else:
        path = src
    return path if path.stat().st_size <= limit else shrink(path, limit)


def upload_body_image(token: str, path: Path) -> str:
    path = prepare_image(path, UPLOADIMG_LIMIT)
    with path.open("rb") as fh:
        resp = requests.post(
            f"{API}/cgi-bin/media/uploadimg",
            params={"access_token": token},
            files={"media": (path.name, fh)},
            timeout=120,
        ).json()
    if "url" not in resp:
        wechat_error(resp, f"上传正文图片 {path.name}")
    return resp["url"]


def upload_cover(token: str, path: Path, refresh: bool = False) -> str:
    CACHE.mkdir(parents=True, exist_ok=True)
    ledger = CACHE / "covers.json"
    records = json.loads(ledger.read_text()) if ledger.exists() else {}
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if not refresh and digest in records:
        print(f"[cover] 命中缓存 media_id={records[digest]}")
        return records[digest]
    prepared = prepare_image(path, MATERIAL_LIMIT)
    with prepared.open("rb") as fh:
        resp = requests.post(
            f"{API}/cgi-bin/material/add_material",
            params={"access_token": token, "type": "image"},
            files={"media": (prepared.name, fh)},
            timeout=120,
        ).json()
    if "media_id" not in resp:
        wechat_error(resp, "上传封面永久素材")
    records[digest] = resp["media_id"]
    ledger.write_text(json.dumps(records, indent=2))
    return resp["media_id"]


def find_draft_by_title(token: str, title: str) -> tuple[str, int] | None:
    offset = 0
    while offset < 200:
        resp = requests.post(
            f"{API}/cgi-bin/draft/batchget",
            params={"access_token": token},
            json={"offset": offset, "count": 20, "no_content": 1},
            timeout=20,
        ).json()
        if resp.get("errcode"):
            wechat_error(resp, "查询草稿列表")
        items = resp.get("item") or []
        for item in items:
            for news in item.get("content", {}).get("news_item") or []:
                if news.get("title", "").strip() == title.strip():
                    return item["media_id"], news.get("update_time", 0)
        if len(items) < 20:
            return None
        offset += 20
    return None


def parse_post(path: Path) -> tuple[dict, str]:
    raw = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", raw, re.S)
    if not match:
        return {}, raw
    return yaml.safe_load(match.group(1)) or {}, raw[match.end():]


def build_content(md_text: str, md_dir: Path, token, link_mode: str, probe: bool = False) -> str:
    html = markdown.Markdown(extensions=["extra", "sane_lists"]).convert(md_text)
    soup = BeautifulSoup(html, "html.parser")

    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        comment.extract()

    h1 = soup.find("h1")
    if h1:
        h1.decompose()

    for tag in soup.find_all(True):
        tag.attrs.pop("class", None)
        style = STYLES.get(tag.name)
        if not style:
            continue
        tag["style"] = style + tag.get("style", "")

    for code in soup.select("pre > code"):
        code["style"] = PRE_CODE_STYLE

    if link_mode == "footnote":
        refs: list[str] = []
        for link in soup.find_all("a"):
            href = link.get("href", "")
            if href.startswith(("http://", "https://")) and "mp.weixin.qq.com" not in href:
                refs.append(href)
                link.replace_with(f"{link.get_text()}[{len(refs)}]")
        if refs:
            items = "".join(f"<li>{url}</li>" for url in refs)
            soup.append(
                BeautifulSoup(
                    f'<section style="font-size:13px;color:#888;margin-top:24px;">'
                    f'<p style="margin:0 0 8px;">参考链接</p><ol style="padding-left:20px;">'
                    f"{items}</ol></section>",
                    "html.parser",
                )
            )

    for img in soup.find_all("img"):
        src = img.get("src", "")
        if src.startswith("data:"):
            die("正文含 base64 内联图片，先落盘成文件再推")
        if src.startswith(("http://", "https://")):
            resp = requests.get(src, timeout=60)
            if not resp.ok:
                die(f"下载远程图片失败 {resp.status_code}: {src}")
            suffix = Path(src.split("?")[0]).suffix or ".png"
            local = Path(tempfile.mkdtemp(prefix="wxdraft-")) / f"remote{suffix}"
            local.write_bytes(resp.content)
        else:
            local = (md_dir / src.lstrip("/")).resolve()
            if not local.exists():
                die(f"正文图片不存在: {local}")
        if token is None or probe:
            if not probe:
                print(f"[dry-run] 待上传 {local}")
            continue
        new_url = upload_body_image(token, local)
        img["src"] = new_url
        print(f"[img] {local.name} → {new_url}")

    return f'<section style="{BASE_SECTION}">{soup.decode_contents()}</section>'


def main():
    parser = argparse.ArgumentParser(description="推送博客 Markdown 到公众号草稿箱")
    parser.add_argument("post", type=Path, help="Markdown 文件路径")
    parser.add_argument("--cover", default="auto", help="封面图路径，auto=用正文第一张图")
    parser.add_argument("--title", help="覆盖标题（默认取正文 H1）")
    parser.add_argument("--author", help="作者（默认取 frontmatter authors[0]）")
    parser.add_argument("--digest", help="摘要（默认取 frontmatter description）")
    parser.add_argument(
        "--link-mode",
        choices=["keep", "footnote"],
        default="keep",
        help="外链处理：keep 保留 / footnote 转成文末参考列表（未认证号外链不可点）",
    )
    parser.add_argument("--no-comment", action="store_true", help="关闭留言")
    parser.add_argument("--refresh-token", action="store_true", help="强制重新获取 token")
    parser.add_argument("--refresh-cover", action="store_true", help="忽略封面缓存重新上传")
    parser.add_argument("--force", action="store_true", help="同名草稿已存在时仍然新建")
    parser.add_argument("--dry-run", action="store_true", help="只生成本地 HTML，不调接口")
    args = parser.parse_args()

    post = args.post.resolve()
    if not post.exists():
        die(f"文件不存在: {post}")

    meta, body = parse_post(post)
    title = args.title or ""
    if not title:
        match = re.search(r"^#\s+(.+)$", body, re.M)
        title = match.group(1) if match else str(meta.get("title") or post.stem)
    title = re.sub(r"[*_`\[\]]", "", title).strip()
    if len(title) > TITLE_MAX:
        die(f"标题 {len(title)} 字，超过 {TITLE_MAX} 字上限，用 --title 指定短标题：{title}")

    authors = meta.get("authors") or []
    author = (args.author or (authors[0] if authors else "cloaks"))[:AUTHOR_MAX]
    digest = (args.digest or str(meta.get("description") or "")).strip()
    if len(digest) > DIGEST_MAX:
        digest = digest[: DIGEST_MAX - 1] + "…"

    if not args.dry_run:
        appid, secret = load_credentials()
        token = get_token(appid, secret, args.refresh_token)
        existing = find_draft_by_title(token, title)
        if existing and not args.force:
            media_id, updated = existing
            print(f"[skip] 已存在同名草稿 media_id={media_id} 更新于 {time.strftime('%Y-%m-%d %H:%M', time.localtime(updated))}")
            print("       加 --force 可强行再建一条")
            return
    else:
        token = None

    parts = plan_parts(split_sections(body), post.parent, args.link_mode)

    if args.dry_run:
        out_dir = Path(tempfile.mkdtemp(prefix="wxdraft-"))
        for label, chunk in parts:
            content = build_content(chunk, post.parent, None, args.link_mode, probe=True)
            suffix = f"-{label}" if label else ""
            out = out_dir / f"{post.stem}{suffix}.html"
            out.write_text(content, encoding="utf-8")
            print(f"[dry-run] {label or '单篇'} {len(content)} 字符 → {out}")
        print(f"[dry-run] title={title} author={author} parts={len(parts)}")
        return

    thumb_id = None
    for index, (label, chunk) in enumerate(parts):
        part_title = title if len(parts) == 1 else f"{title}（{label}）"
        if len(part_title) > TITLE_MAX:
            die(f"标题加上分篇标记后 {len(part_title)} 字，超过 {TITLE_MAX}，用 --title 给个短标题")

        existing = find_draft_by_title(token, part_title)
        if existing and not args.force:
            print(f"[skip] 已存在草稿「{part_title}」media_id={existing[0]}")
            continue

        content = build_content(chunk, post.parent, token, args.link_mode)
        if thumb_id is None:
            thumb_id = resolve_cover(token, args, content)
        media_id = add_draft(token, part_title, author, digest if index == 0 else "",
                             content, thumb_id, args.no_comment)
        print(f"[ok] 「{part_title}」media_id={media_id}  正文 {len(content)} 字符")

    print("     去公众号后台「草稿箱」预览，手动点发表")


def split_sections(body: str) -> list[str]:
    sections = re.split(r"(?m)^(?=## )", body.strip())
    return [s for s in sections if s.strip()]


def part_label(index: int, total: int) -> str:
    if total == 1:
        return ""
    if total == 2:
        return ("上", "下")[index]
    if total == 3:
        return ("上", "中", "下")[index]
    return "一二三四五六七八九十"[index] if index < 10 else str(index + 1)


def plan_parts(sections: list[str], md_dir: Path, link_mode: str) -> list[tuple[str, str]]:
    chunks: list[str] = []
    current: list[str] = []
    for section in sections:
        candidate = "\n\n".join(current + [section])
        size = len(build_content(candidate, md_dir, None, link_mode, probe=True))
        if current and size > CONTENT_LIMIT:
            chunks.append("\n\n".join(current))
            current = [section]
        else:
            current.append(section)
            if len(current) == 1 and size > CONTENT_LIMIT:
                die(f"单个章节就有 {size} 字符，超过 {CONTENT_LIMIT} 上限，需要手工拆分该章节")
    if current:
        chunks.append("\n\n".join(current))
    total = len(chunks)
    return [(part_label(i, total), chunk) for i, chunk in enumerate(chunks)]


def resolve_cover(token: str, args, content: str) -> str:
    cover_path = args.cover
    if cover_path == "auto":
        first = BeautifulSoup(content, "html.parser").find("img")
        if not first:
            die("没给 --cover，正文也没有图片可用作封面")
        resp = requests.get(first["src"], timeout=60)
        auto_cover = Path(tempfile.mkdtemp(prefix="wxdraft-")) / "cover.png"
        auto_cover.write_bytes(resp.content)
        cover_path = str(auto_cover)
    cover_local = Path(cover_path).resolve()
    if not cover_local.exists():
        die(f"封面不存在: {cover_local}")
    return upload_cover(token, cover_local, args.refresh_cover)


def add_draft(token, title, author, digest, content, thumb_id, no_comment) -> str:
    payload = {
        "articles": [
            {
                "article_type": "news",
                "title": title,
                "author": author,
                "digest": digest,
                "content": content,
                "content_source_url": "",
                "thumb_media_id": thumb_id,
                "need_open_comment": 0 if no_comment else 1,
                "only_fans_can_comment": 0,
            }
        ]
    }
    resp = requests.post(
        f"{API}/cgi-bin/draft/add",
        params={"access_token": token},
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        timeout=60,
    ).json()
    if "media_id" not in resp:
        wechat_error(resp, "创建草稿")
    return resp["media_id"]


if __name__ == "__main__":
    main()
