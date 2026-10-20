"""Warn-only legal check (legal-agent plan, D6, D10, D11).

Runs every MECH item in the legal checklist registry against one target and
prints one WARN line per failing item. The last line is exactly one of:
    LEGAL: PASS <sha256>
    LEGAL: WARN <ids> <sha256>
    LEGAL: ERROR <reason>
PASS and WARN exit 0 whatever the check finds. ERROR exits 2: a bad path, a bad
registry, a crash, zero HTML pages, an empty repo tree, a URL that fetches
nothing, or a registry with fewer than 39 entries. A wrong path never looks clean.

Usage:
    legal_check.py --fixture <dir> | --site <built dir> | --repo <dir> | --url <live url>
    legal_check.py --check-registry [<file>]
"""
import argparse
import hashlib
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN_DIR = HERE.parent / "state" / "projects" / "publishing" / "legal-agent"
MIN_ENTRIES = 39
KINDS = {"MECH", "TRIGGER", "JUDGMENT"}
REQUIRED = ("id", "title", "kind", "trigger", "check", "source_url", "read_date", "fixture")
SKIP_DIRS = {".git", "node_modules", "__pycache__"}
MAX_FILE_BYTES = 5_000_000
MAX_URL_PAGES = 40


class LegalError(Exception):
    pass


def default_registry():
    vendored = HERE / "checklist.yaml"
    if vendored.is_file():
        return vendored
    return PLAN_DIR / "rules" / "checklist.yaml"


def load_registry(path):
    path = Path(path)
    if not path.is_file():
        raise LegalError(f"registry not found: {path}")
    entries = []
    current = None
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r'^(- |  )([a-z_]+): (".*")$', line)
        if not m:
            raise LegalError(f"registry line {n} is not 'key: \"value\"': {line.strip()[:60]}")
        try:
            value = json.loads(m.group(3))
        except json.JSONDecodeError:
            raise LegalError(f"registry line {n} has a bad quoted value")
        if m.group(1) == "- ":
            current = {}
            entries.append(current)
        elif current is None:
            raise LegalError(f"registry line {n} has a field before any entry")
        current[m.group(2)] = value
    return entries


def resolve_fixture(registry_path, fixture):
    base = Path(registry_path).resolve().parent
    for root in (base, base.parent, PLAN_DIR):
        if (root / fixture).exists():
            return root / fixture
    return None


def registry_problems(entries, registry_path, check_fixtures=True):
    problems = []
    seen = set()
    for i, e in enumerate(entries, 1):
        name = e.get("id") or f"entry {i}"
        for key in REQUIRED:
            if not str(e.get(key, "")).strip():
                problems.append(f"{name} missing {key}")
        if name in seen:
            problems.append(f"{name} duplicate id")
        seen.add(name)
        if e.get("kind") and e["kind"] not in KINDS:
            problems.append(f"{name} bad kind {e['kind']}")
        check = e.get("check", "")
        if check and check != "agent" and check not in CHECKS:
            problems.append(f"{name} check {check} is not a function in legal_check.py")
        if e.get("kind") == "MECH" and check == "agent":
            problems.append(f"{name} is MECH but names no check function")
        unverified = e.get("source_status") == "unverified"
        for key in ("source_url", "read_date"):
            if e.get(key) == "unverified" and not unverified:
                problems.append(f"{name} {key} is unverified but source_status is not")
        url = e.get("source_url", "")
        if url and url != "unverified" and not url.startswith("https://"):
            problems.append(f"{name} source_url is not an https URL")
        if check_fixtures and e.get("fixture") and resolve_fixture(registry_path, e["fixture"]) is None:
            problems.append(f"{name} fixture path does not exist: {e['fixture']}")
    if len(entries) < MIN_ENTRIES:
        problems.append(f"registry has {len(entries)} entries, fewer than {MIN_ENTRIES}")
    return problems


class Target:
    def __init__(self, mode):
        self.mode = mode
        self.files = {}
        self.digest = hashlib.sha256()

    def add(self, rel, data):
        self.files[rel] = data
        self.digest.update(rel.encode("utf-8") + b"\0" + data + b"\0")

    def text(self, rel):
        return self.files[rel].decode("utf-8", errors="replace")

    def pages(self):
        return sorted(r for r in self.files if r.lower().endswith((".html", ".htm")))


def walk(root):
    for p in sorted(root.rglob("*")):
        if p.is_file() and not (set(p.relative_to(root).parts) & SKIP_DIRS):
            yield p


def load_dir(path, mode):
    root = Path(path)
    if not root.is_dir():
        raise LegalError(f"not a directory: {path}")
    t = Target(mode)
    for p in walk(root):
        if p.stat().st_size <= MAX_FILE_BYTES:
            t.add(p.relative_to(root).as_posix(), p.read_bytes())
    if mode == "repo" and not t.files:
        raise LegalError(f"zero files in repo tree: {path}")
    if mode == "site" and not t.pages():
        raise LegalError(f"zero HTML pages scanned in {path}")
    return t


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "legal-check/1"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(MAX_FILE_BYTES)


def load_url(url):
    t = Target("site")
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise LegalError(f"bad url: {url}")
    try:
        home = fetch(url)
    except Exception as exc:
        raise LegalError(f"fetch failed for {url}: {exc}")
    if not home:
        raise LegalError(f"fetched zero bytes from {url}")

    def rel_of(u):
        p = urllib.parse.urlparse(u).path or "/"
        return (p.strip("/") + "/index.html").lstrip("/") if not p.endswith((".html", ".htm")) else p.lstrip("/")

    t.add(rel_of(url), home)
    links = []
    for href in re.findall(r'href=["\']([^"\'#]+)', home.decode("utf-8", errors="replace")):
        u = urllib.parse.urljoin(url, href)
        pu = urllib.parse.urlparse(u)
        if pu.netloc == parsed.netloc and not re.search(r"\.(css|js|png|jpe?g|gif|svg|webp|ico|xml|pdf|woff2?)$", pu.path, re.I):
            links.append(u.split("?")[0])
    for u in list(dict.fromkeys(links))[:MAX_URL_PAGES]:
        rel = rel_of(u)
        if rel in t.files:
            continue
        try:
            t.add(rel, fetch(u))
        except Exception:
            continue
    return t


def visible(text):
    text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text)
    return html.unescape(re.sub(r"(?s)<[^>]+>", " ", text))


DATA_TOOLS = [
    (r"googletagmanager\.com|gtag\(|google-analytics\.com", "Google Analytics", r"google analytics"),
    (r"plausible\.io", "Plausible", r"plausible"),
    (r"js\.stripe\.com|buy\.stripe\.com|checkout\.stripe\.com", "Stripe", r"stripe"),
    (r"btcpay", "BTCPay", r"btcpay"),
    (r"script\.google\.com/macros", "Google Sheets or Apps Script", r"google (sheets|forms|apps script)"),
    (r"data-netlify|netlify-honeypot", "Netlify Forms", r"netlify"),
    (r"lu\.ma/|luma\.com/embed", "Luma", r"luma"),
    (r"hotjar", "Hotjar", r"hotjar"),
    (r"clarity\.ms", "Microsoft Clarity", r"clarity"),
    (r"connect\.facebook\.net|facebook\.net/", "Meta Pixel", r"meta|facebook"),
]
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
FORM_DATA_RE = re.compile(r'(?is)<form\b.*?</form>')
INPUT_DATA_RE = re.compile(r'(?i)type=["\']?email|name=["\']?(name|email|phone)|type=["\']?tel')


def privacy_pages(t):
    return [r for r in t.pages() if "privacy" in r.lower()]


def privacy_text(t):
    return " ".join(visible(t.text(r)) for r in privacy_pages(t))


def detected_tools(t):
    found = []
    for pattern, label, named in DATA_TOOLS:
        if any(re.search(pattern, t.text(r), re.I) for r in t.pages()):
            found.append((label, named))
    return found


def collects_data(t):
    if detected_tools(t):
        return True
    for r in t.pages():
        for form in FORM_DATA_RE.findall(t.text(r)):
            if INPUT_DATA_RE.search(form):
                return True
    return False


def check_privacy_policy(t):
    if t.mode != "site" or not collects_data(t):
        return None
    if not privacy_pages(t):
        return ["privacy page missing"]
    problems = []
    unlinked = [r for r in t.pages() if r not in privacy_pages(t)
                and not re.search(r'href=["\'][^"\']*privacy', t.text(r), re.I)]
    if unlinked:
        problems.append(f"{len(unlinked)} page(s) do not link the privacy page, first {unlinked[0]}")
    ptext = privacy_text(t).lower()
    for label, named in detected_tools(t):
        if not re.search(named, ptext):
            problems.append(f"privacy page does not name {label}")
    return problems


def check_deletion_line(t):
    if t.mode != "site" or not collects_data(t):
        return None
    if not privacy_pages(t):
        return ["no privacy page states how to request deletion"]
    if not re.search(r"\bdelet", privacy_text(t), re.I):
        return ["privacy page does not say how to request deletion"]
    return []


def check_contact_email(t):
    if t.mode != "site" or not (collects_data(t) or money_pages(t)):
        return None
    if not privacy_pages(t):
        return ["no privacy page carries a contact email"]
    emails = [e for e in EMAIL_RE.findall(privacy_text(t)) if not re.search(r"example\.(com|org)|QUESTION", e, re.I)]
    if not emails:
        return ["privacy page has no real contact email"]
    return []


def check_retention_line(t):
    if t.mode != "site" or not collects_data(t):
        return None
    if not privacy_pages(t):
        return ["no privacy page states a retention period"]
    pattern = r"(?i)\b(keep|kept|retain\w*)\b[^.]{0,120}\b(\d+|one|two|three|six|twelve)\s+(day|week|month|year)s?\b"
    if not re.search(pattern, privacy_text(t)):
        return ["privacy page states no retention period"]
    return []


CHECKOUT_RE = re.compile(r"(?i)buy\.stripe\.com|checkout\.stripe\.com|add to cart|buy now|/checkout|btcpay[^\"']*invoice")


def money_pages(t):
    return [r for r in t.pages() if CHECKOUT_RE.search(t.text(r))]


def check_refund_at_checkout(t):
    if t.mode != "site":
        return None
    pages = money_pages(t)
    if not pages:
        return None
    bad = [r for r in pages if not re.search(r"(?i)refund", t.text(r))]
    if bad:
        return [f"{len(bad)} checkout page(s) carry no refund policy or link, first {bad[0]}"]
    return []


def check_processor_pages(t):
    if t.mode != "site" or not any(label == "Stripe" for label, _ in detected_tools(t)):
        return None
    alltext = " ".join(visible(t.text(r)) for r in t.pages())
    missing = []
    if not privacy_pages(t):
        missing.append("privacy policy")
    if not re.search(r"(?i)refund", alltext):
        missing.append("refund policy")
    if not EMAIL_RE.search(alltext):
        missing.append("contact email")
    return [f"Stripe site lacks: {', '.join(missing)}"] if missing else []


ADVICE_RE = re.compile(r"(?i)\b(invest(ment|ing|or)s?|advis(ory|or|er)s?|portfolio|treasury|financial planning|retirement|401\(?k\)?)\b")
NOT_ADVICE_RE = re.compile(r"(?i)not (financial|investment|legal|tax) advice|not a (substitute|replacement) for (individualized|professional|personal)")


def check_not_advice_disclaimer(t):
    if t.mode != "site":
        return None
    pages = [r for r in t.pages() if ADVICE_RE.search(visible(t.text(r)))]
    if not pages:
        return None
    bad = [r for r in pages if not NOT_ADVICE_RE.search(visible(t.text(r)))]
    if bad:
        return [f"{len(bad)} page(s) with money or advice wording carry no not-advice disclaimer, first {bad[0]}"]
    return []


def check_license_file(t):
    if t.mode != "repo":
        return None
    roots = [r for r in t.files if "/" not in r and r.upper().startswith(("LICENSE", "LICENCE", "COPYING"))]
    if not roots:
        return ["no LICENSE file at the repo root"]
    txt = t.text(roots[0])
    if not re.search(r"(?im)^.*copyright\s*(\(c\)|©)?\s*\d{4}(\s*-\s*\d{4})?\s+\S+", txt):
        return [f"{roots[0]} names no copyright holder"]
    return []


def check_dependency_licenses(t):
    if t.mode != "repo":
        return None
    hits = []
    for r in t.files:
        name = r.rsplit("/", 1)[-1]
        if name in ("package-lock.json", "package.json"):
            for lic in re.findall(r'"license"\s*:\s*"([^"]*GPL[^"]*)"', t.text(r)):
                hits.append(f"{r} lists {lic}")
        elif "/" in r and name.upper().startswith(("LICENSE", "COPYING")) and re.search(r"GNU (AFFERO )?GENERAL PUBLIC LICENSE", t.text(r)):
            hits.append(f"{r} is GPL or AGPL")
    if hits:
        return [f"{len(hits)} GPL or AGPL component(s), first {hits[0]}"]
    return []


AUDIO_EXT = (".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac")


def audio_files(t):
    return [r for r in t.files if r.lower().endswith(AUDIO_EXT)]


def check_audio_asset_sources(t):
    audio = audio_files(t)
    if not audio:
        return None
    sources = " ".join(t.text(r) for r in t.files if re.search(r"(?i)(asset-source|credits)[^/]*$", r))
    bad = [a for a in audio if a.rsplit("/", 1)[-1] not in sources]
    if bad:
        return [f"{len(bad)} audio file(s) have no asset-source row, first {bad[0]}"]
    if not re.search(r"https?://", sources):
        return ["asset-source file has no license URL"]
    return []


def check_font_licenses(t):
    fonts = [r for r in t.files if r.lower().endswith((".woff", ".woff2", ".ttf", ".otf"))]
    if not fonts:
        return None
    dirs_with_license = {r.rsplit("/", 1)[0] if "/" in r else "" for r in t.files
                         if re.search(r"(?i)(^|/)(ofl|license|licence)[^/]*$", r)}
    bad = [f for f in fonts if (f.rsplit("/", 1)[0] if "/" in f else "") not in dirs_with_license]
    if bad:
        return [f"{len(bad)} self-hosted font file(s) have no license file beside them, first {bad[0]}"]
    return []


def check_copyright_notice(t):
    if t.mode != "site":
        return None
    bad = [r for r in t.pages() if not re.search(r"(?i)©|&copy;|&#169;|copyright", t.text(r))]
    if bad:
        return [f"{len(bad)} page(s) carry no copyright notice, first {bad[0]}"]
    return []


def check_dmca_agent(t):
    if t.mode != "site":
        return None
    ugc = any(re.search(r'(?i)type=["\']?file|disqus|giscus|utteranc', t.text(r)) for r in t.pages())
    if not ugc:
        return None
    if not any(re.search(r"(?i)dmca", visible(t.text(r))) and re.search(r"(?i)agent", visible(t.text(r))) for r in t.pages()):
        return ["visitors can post content but no DMCA page names an agent"]
    return []


def check_commercial_email(t):
    mails = [r for r in t.files if r.lower().endswith(".eml") or "newsletter" in r.lower()]
    if not mails:
        return None
    bad = [r for r in mails if not (re.search(r"(?i)unsubscribe", t.text(r))
                                    and re.search(r"(?i)\b\d{1,6}\s+\w+.*\b(NJ|NY|[A-Z]{2})\s+\d{5}\b|P\.?O\.? Box", t.text(r)))]
    if bad:
        return [f"{len(bad)} commercial email file(s) lack a postal address or unsubscribe line, first {bad[0]}"]
    return []


def check_accessibility(t):
    if t.mode != "site":
        return None
    no_lang = no_title = no_alt = 0
    for r in t.pages():
        txt = t.text(r)
        if not re.search(r"(?i)<html\b[^>]*\blang=", txt):
            no_lang += 1
        if not re.search(r"(?is)<title>\s*\S", txt):
            no_title += 1
        no_alt += len([i for i in re.findall(r"(?i)<img\b[^>]*>", txt) if not re.search(r"(?i)\balt=", i)])
    parts = []
    if no_lang:
        parts.append(f"{no_lang} page(s) without html lang")
    if no_title:
        parts.append(f"{no_title} page(s) without a title")
    if no_alt:
        parts.append(f"{no_alt} image(s) without alt text")
    return parts


def check_feed_metadata(t):
    feeds = [r for r in t.files if r.lower().endswith((".xml", ".rss")) and "<rss" in t.text(r)[:2000].lower()
             and "itunes" in t.text(r).lower()]
    if not feeds:
        return None
    bad = []
    for r in feeds:
        txt = t.text(r)
        if re.search(r"(?i)<itunes:block>\s*yes", txt):
            continue
        missing = [tag for tag in ("itunes:explicit", "itunes:owner", "itunes:image") if f"<{tag}" not in txt]
        if missing:
            bad.append(f"{r} lacks {', '.join(missing)}")
    return [f"{len(bad)} public feed(s) incomplete, first {bad[0]}"] if bad else []


def check_guest_releases(t):
    audio = audio_files(t)
    if not audio:
        return None
    dirs = {a.rsplit("/", 1)[0] if "/" in a else "" for a in audio}
    release_dirs = {r.rsplit("/", 1)[0] if "/" in r else "" for r in t.files if re.search(r"(?i)release[^/]*$", r)}
    bad = sorted(dirs - release_dirs)
    if bad:
        return [f"{len(bad)} audio folder(s) have no guest release file, first {bad[0] or '.'}"]
    return []


SECRET_PATTERNS = [
    ("AWS access key", r"\bAKIA[0-9A-Z]{16}\b"),
    ("private key block", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("GitHub token", r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    ("Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    ("Stripe secret key", r"\b[sr]k_live_[A-Za-z0-9]{16,}"),
    ("OpenAI or Anthropic key", r"\bsk-(ant-)?[A-Za-z0-9_-]{32,}"),
    ("Nostr private key", r"\bnsec1[02-9ac-hj-np-z]{58}\b"),
]


def check_no_secrets(t):
    hits = []
    for r, data in t.files.items():
        txt = data.decode("utf-8", errors="ignore")
        for label, pattern in SECRET_PATTERNS:
            if re.search(pattern, txt):
                hits.append(f"{label} in {r}")
    if hits:
        return [f"{len(hits)} possible secret(s), first {hits[0]}"]
    return []


def check_entity_name(t):
    if t.mode != "site":
        return None
    advice = any(ADVICE_RE.search(visible(t.text(r))) for r in t.pages())
    if not (money_pages(t) or advice):
        return None
    if not any(re.search(r"\b[A-Z][\w&.,' -]{1,60}\bLLC\b", visible(t.text(r))) for r in t.pages()):
        return ["site sells or advises but names no LLC entity"]
    return []


CHECKS = {f.__name__: f for f in (
    check_privacy_policy, check_deletion_line, check_contact_email, check_retention_line,
    check_refund_at_checkout, check_processor_pages, check_not_advice_disclaimer,
    check_license_file, check_dependency_licenses, check_audio_asset_sources,
    check_font_licenses, check_copyright_notice, check_dmca_agent, check_commercial_email,
    check_accessibility, check_feed_metadata, check_guest_releases, check_no_secrets,
    check_entity_name,
)}


def run(target, entries):
    warned = []
    for e in entries:
        if e["kind"] != "MECH":
            continue
        result = CHECKS[e["check"]](target)
        if result:
            source = e["source_url"]
            print(f"WARN {e['id']} {'; '.join(result)} (source: {source})")
            warned.append(e["id"])
    digest = target.digest.hexdigest()
    if warned:
        print(f"LEGAL: WARN {' '.join(warned)} {digest}")
    else:
        print(f"LEGAL: PASS {digest}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Warn-only legal check.")
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--fixture")
    group.add_argument("--site")
    group.add_argument("--repo")
    group.add_argument("--url")
    group.add_argument("--check-registry", nargs="?", const="", metavar="FILE")
    args = ap.parse_args(argv)
    try:
        if args.check_registry is not None:
            path = Path(args.check_registry) if args.check_registry else default_registry()
            entries = load_registry(path)
            problems = registry_problems(entries, path)
            for p in problems:
                print(f"REGISTRY ERROR {p}")
            if problems:
                print(f"LEGAL: ERROR registry {path.name} has {len(problems)} problem(s)")
                return 2
            print(f"REGISTRY: OK {len(entries)} entries in {path}")
            return 0
        registry = default_registry()
        entries = load_registry(registry)
        problems = registry_problems(entries, registry, check_fixtures=False)
        if problems:
            raise LegalError(f"bad registry {registry}: {problems[0]}")
        if args.url:
            target = load_url(args.url)
        elif args.repo:
            target = load_dir(args.repo, "repo")
        else:
            target = load_dir(args.site or args.fixture, "site")
        run(target, entries)
        return 0
    except LegalError as exc:
        print(f"LEGAL: ERROR {exc}")
        return 2
    except Exception as exc:
        print(f"LEGAL: ERROR crash: {type(exc).__name__}: {exc}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
