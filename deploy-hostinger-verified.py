"""FTPS release; fail closed when the actual public domain cannot be matched.
No DNS changes, credential output, remote deletion, or internal files.
"""
import ftplib, hashlib, io, os, pathlib, ssl, sys, urllib.request, urllib.parse, uuid

DOMAIN = "greatspaceinteriors.com"
ROOT = pathlib.Path("hostinger-release")
KEYS = ("FTP_SERVER", "FTP_USERNAME", "FTP_PASSWORD", "FTP_SERVER_DIR")
if not all(os.environ.get(k, "").strip() for k in KEYS):
    sys.exit("BLOCKED: Hostinger FTPS repository secrets are not completely configured. Configure them privately in GitHub Settings > Secrets and variables > Actions.")
if not (ROOT / "index.html").is_file() or not (ROOT / "robots.txt").is_file():
    sys.exit("BLOCKED: validated static release is missing.")
server, user, password, remote = (os.environ[k].strip() for k in KEYS)
if any(c in remote for c in ("\r", "\n")) or not remote or remote in ("/", ".", "./"):
    sys.exit("BLOCKED: explicit website document root is required.")
if "public_html" not in pathlib.PurePosixPath(remote).parts:
    sys.exit("BLOCKED: configured target must identify a public_html directory.")
try:
    request = urllib.request.Request("https://" + DOMAIN + "/index.html", headers={"User-Agent":"GSI-release-verification/1.0", "Cache-Control":"no-cache"})
    with urllib.request.urlopen(request, timeout=25) as response:
        if urllib.parse.urlsplit(response.geturl()).hostname not in (DOMAIN, "www."+DOMAIN):
            sys.exit("BLOCKED: public domain redirected away from the intended site.")
        published = response.read(4_000_000)
    if b"greatspaceinteriors.com" not in published.lower() or b"great space interiors" not in published.lower():
        sys.exit("BLOCKED: current public website does not match the existing GSI site.")
except Exception:
    sys.exit("BLOCKED: existing HTTPS website could not be verified. Use Hostinger hPanel to confirm the domain and document root before deploying.")
ctx = ssl.create_default_context()
try:
    ftp = ftplib.FTP_TLS(context=ctx, timeout=45)
    ftp.connect(server, 21)
    ftp.login(user, password)
    ftp.prot_p()
    ftp.cwd(remote)
    base = ftp.pwd()
    current = io.BytesIO()
    ftp.retrbinary("RETR index.html", current.write)
    if hashlib.sha256(current.getvalue()).digest() != hashlib.sha256(published).digest():
        ftp.quit()
        sys.exit("BLOCKED: FTPS target index.html differs from the live domain. No files changed.")
except Exception:
    sys.exit("BLOCKED: authenticated FTPS destination could not be verified. No files changed.")
# Upload only public release files, preserving all unrelated files.
# Each upload is staged under a temporary name in its target directory.
# The home page is published last. Hosting backups remain the rollback source.
files = [p for p in ROOT.rglob("*") if p.is_file()]
files.sort(key=lambda p: (p.relative_to(ROOT).as_posix()=="index.html", p.suffix==".html", p.relative_to(ROOT).as_posix()))
written = 0
try:
    for p in files:
        rel = p.relative_to(ROOT)
        ftp.cwd(base)
        for part in rel.parts[:-1]:
            try:
                ftp.cwd(part)
            except ftplib.error_perm:
                ftp.mkd(part)
                ftp.cwd(part)
        name = rel.name
        temporary = ".gsi-upload-" + uuid.uuid4().hex
        with p.open("rb") as f:
            ftp.storbinary("STOR " + temporary, f)
        # Rename on the server; never delete existing files to work around a rename error.
        ftp.rename(temporary, name)
        written += 1
    ftp.quit()
except Exception:
    sys.exit(f"DEPLOY FAILED after {written} file replacements. Inspect the Hostinger backup and release status; no unrelated files were deleted.")
try:
    request = urllib.request.Request("https://" + DOMAIN + "/?release-check=" + uuid.uuid4().hex, headers={"Cache-Control":"no-cache"})
    with urllib.request.urlopen(request,timeout=30) as response:
        body=response.read(4_000_000)
        if urllib.parse.urlsplit(response.geturl()).hostname not in (DOMAIN, "www."+DOMAIN) or b'content="3.0-signature"' not in body:
            sys.exit("FILES UPLOADED: public V3.0 marker not yet verified. Inspect production site and caching.")
except Exception:
    sys.exit("FILES UPLOADED: public HTTPS validation failed. Inspect production and cache.")
print(f"Verified V3.0 on the intended public domain; {written} static files published.")
