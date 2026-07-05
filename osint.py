#!/usr/bin/env python3
# ╔══════════════════════════════════════════════════════════════════╗
#  VYAS OSINT TOOL  v2.0.0                    NOT OPEN SOURCE
#  ──────────────────────────────────────────────────────────────────
#  Developer  : Mr.GB
#  Telegram   : @imxnito  |  @imxnito666
#  Email      : parsasedghi90@gmail.com
#   Get helped by rami my dear firend in idea and coding 
#  ──────────────────────────────────────────────────────────────────
#  Unauthorised copying, distribution or modification is prohibited.
#  For access: dm @imxnito or @imxnito666 on Telegram (t.me)
# ╚══════════════════════════════════════════════════════════════════╝

import sys, os, re, time, socket, logging, argparse, hashlib
import subprocess, shutil, json, urllib.parse
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlsplit

# ──────────────────────────────────────────────────────────────────
#  PASSKEY SYSTEM
#  Rule: 3 wrong → file locks.  4th CORRECT attempt unlocks.
# ──────────────────────────────────────────────────────────────────
_KEYS: List[str] = [
    hashlib.sha256(b"whyuneedthisshet").hexdigest(),
    hashlib.sha256(b"madebymrgb").hexdigest(),
]
_LOCK_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".vyas_lock")

def _auth() -> None:
    import getpass
    wrong = 0
    locked = False

    if os.path.isfile(_LOCK_FILE):
        try:
            parts   = open(_LOCK_FILE).read().strip().split(":")
            wrong   = int(parts[0])
            lock_ts = float(parts[1])
            locked  = True
        except Exception:
            wrong, lock_ts, locked = 3, time.time(), True

    if locked and wrong >= 3:
        elapsed   = time.time() - lock_ts
        cooldown  = 300
        remaining = int(cooldown - elapsed)
        if remaining > 0:
            print(f"\n  🔒  LOCKED — {remaining}s remaining. Enter correct passkey on 4th try to unlock.\n")
        # Still allow attempts even while locked — 4th correct unlocks

    max_tries = 4 if locked else 3
    attempt   = 0

    while attempt < max_tries:
        attempt += 1
        try:
            entered = getpass.getpass(f"  🔑  Passkey (attempt {attempt}): ")
        except (EOFError, KeyboardInterrupt):
            print("\n  [!] Aborted.")
            sys.exit(1)

        if hashlib.sha256(entered.encode()).hexdigest() in _KEYS:
            if os.path.isfile(_LOCK_FILE):
                os.remove(_LOCK_FILE)
            print("  ✅  Access granted.\n")
            return

        remaining_tries = max_tries - attempt
        if remaining_tries > 0:
            print(f"\n  ❌  Wrong passkey — {remaining_tries} attempt(s) left.\n")
        else:
            print("\n  🚨  Access denied. File locked for 5 minutes.\n")
            with open(_LOCK_FILE, "w") as f:
                f.write(f"3:{time.time()}")
            sys.exit(1)

    sys.exit(1)


# ──────────────────────────────────────────────────────────────────
#  DEPENDENCY CHECK
# ──────────────────────────────────────────────────────────────────
REQUIRED: Dict[str, str] = {
    "requests":     "requests",
    "phonenumbers": "phonenumbers",
    "rich":         "rich",
    "instaloader":  "instaloader",
    "httpx":        "httpx[socks]",
    "bs4":          "beautifulsoup4",
    "PIL":          "Pillow",
    "mutagen":      "mutagen",
}

def check_deps() -> None:
    missing = []
    for mod, pkg in REQUIRED.items():
        try:
            __import__(mod)
        except ImportError:
            missing.append(pkg)
    if missing:
        print(f"[!] Missing: {', '.join(missing)}")
        print(f"[*] Run:  pip install {' '.join(missing)}")
        sys.exit(1)

check_deps()

# ──────────────────────────────────────────────────────────────────
#  IMPORTS
# ──────────────────────────────────────────────────────────────────
import requests, httpx, phonenumbers
from phonenumbers import geocoder, carrier, timezone as pn_tz
import instaloader
from bs4 import BeautifulSoup
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.rule import Rule

console = Console()
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("instaloader").setLevel(logging.WARNING)

# ──────────────────────────────────────────────────────────────────
#  OUTPUT HELPERS
# ──────────────────────────────────────────────────────────────────

def _esc(val: object) -> str:
    """Escape rich markup brackets. Always use on external data."""
    return str(val or "N/A").replace("[", "\\[")

_output_file: Optional[str] = None   # set per-run if user chose .txt output

def _set_output(choice: str, default_name: str) -> None:
    global _output_file, console
    if choice == "2":
        ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = f"vyas_{default_name}_{ts}.txt"
        _output_file = path
        console = Console(record=True)
        print(f"  [>] Output will be saved to: {path}")
    else:
        _output_file = None
        console = Console()

def _flush_output() -> None:
    if _output_file and hasattr(console, "export_text"):
        text = console.export_text()
        with open(_output_file, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"\n  [✓] Saved to: {_output_file}")

def _ask_output(name: str) -> None:
    print("\n  Output format:")
    print("  1. Terminal (default)")
    print("  2. Save to .txt file")
    choice = input("  Choose [1/2]: ").strip()
    _set_output(choice, name)

HEADERS: Dict[str, str] = {
    "User-Agent": (
        "Mozilla/5.0 (Linux; Android 13; Pixel 7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Mobile Safari/537.36"
    )
}


# ──────────────────────────────────────────────────────────────────
#  BANNER
# ──────────────────────────────────────────────────────────────────

def print_banner() -> None:
    art = [
        r"",
        r"  ██╗   ██╗██╗   ██╗ █████╗ ███████╗",
        r"  ██║   ██║╚██╗ ██╔╝██╔══██╗██╔════╝",
        r"  ██║   ██║ ╚████╔╝ ███████║███████╗",
        r"  ╚██╗ ██╔╝  ╚██╔╝  ██╔══██║╚════██║",
        r"   ╚████╔╝    ██║   ██║  ██║███████║",
        r"mrgb╚═══╝ rami╚═╝   ╚═╝  ╚═╝╚══════╝",
        r"",
    ]
    for line in art:
        console.print(line, style="bold cyan", markup=False)
    console.print(Rule(style="cyan"))
    console.print(
        "  Developer : [bold white]Mr.GB [/bold white]"
        "   Telegram : [bold cyan]@imxnito[/bold cyan] / [bold cyan]@imxnito666[/bold cyan]"
    )
    console.print("  [dim]Get helped by rami   |   v2.0.0   |   NOT OPEN SOURCE[/dim]")
    console.print(Rule(style="cyan"))
    console.print()

# ──────────────────────────────────────────────────────────────────
#  MODULE 1 — PHONE LOOKUP  (single + bulk)
# ──────────────────────────────────────────────────────────────────

def phone_lookup(number: str) -> None:
    console.print(Panel(f"[bold green]📞 Phone:[/bold green] [white]{_esc(number)}[/white]", box=box.ROUNDED))
    try:
        p = phonenumbers.parse(number, None)
    except phonenumbers.NumberParseException as e:
        console.print("[red]Invalid: " + _esc(str(e)) + "[/red]")
        return

    valid  = phonenumbers.is_valid_number(p)
    region = phonenumbers.region_code_for_number(p)
    geo    = geocoder.description_for_number(p, "en")
    carr   = carrier.name_for_number(p, "en")
    tzones = list(pn_tz.time_zones_for_number(p))
    intl   = phonenumbers.format_number(p, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
    e164   = phonenumbers.format_number(p, phonenumbers.PhoneNumberFormat.E164)
    ntype  = int(phonenumbers.number_type(p))
    tmap   = {0:"FIXED_LINE",1:"MOBILE",2:"FIXED/MOBILE",3:"TOLL_FREE",
              4:"PREMIUM",6:"VOIP",7:"PERSONAL",99:"UNKNOWN"}

    t = Table(box=box.SIMPLE_HEAVY, show_header=False, padding=(0,1))
    t.add_column("F", style="bold green", width=22)
    t.add_column("V", style="white")
    t.add_row("International", _esc(intl))
    t.add_row("E.164",         _esc(e164))
    t.add_row("Country Code",  f"+{p.country_code}")
    t.add_row("Region",        _esc(region))
    t.add_row("Location",      _esc(geo))
    t.add_row("Carrier",       _esc(carr))
    t.add_row("Timezones",     _esc(", ".join(tzones) if tzones else None))
    t.add_row("Type",          tmap.get(ntype, "UNKNOWN"))
    t.add_row("Valid",         "[green]Yes[/green]" if valid else "[red]No[/red]")
    console.print(t)

    # Free API enrichment
    try:
        r = requests.get(f"https://api.telnyx.com/v1/phone_number/{urllib.parse.quote(e164)}", timeout=5)
        if r.status_code == 200:
            d = r.json()
            console.print(f"  [dim]Telnyx: carrier={_esc(d.get('carrier'))} line={_esc(d.get('line_type'))}[/dim]")
    except Exception:
        pass

    # Cross-check on HLR-like free endpoint
    try:
        r = requests.get(f"https://phonevalidation.abstractapi.com/v1/?api_key=free&phone={urllib.parse.quote(e164)}", timeout=5)
        if r.status_code == 200:
            d = r.json()
            if isinstance(d, dict) and d.get("valid") is not None:
                console.print(f"  [dim]AbstractAPI: valid={d.get('valid')} type={_esc(d.get('type'))}[/dim]")
    except Exception:
        pass


def phone_bulk(filepath: str) -> None:
    console.print(Panel(f"[bold green]📞 Bulk Phone:[/bold green] [white]{_esc(filepath)}[/white]", box=box.ROUNDED))
    if not os.path.isfile(filepath):
        console.print(f"[red]File not found: {_esc(filepath)}[/red]")
        return
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        numbers = [ln.strip() for ln in f if ln.strip()][:1000]
    console.print(f"[cyan]  {len(numbers)} numbers loaded[/cyan]\n")
    tmap = {0:"FIXED",1:"MOBILE",2:"FIXED/MOB",3:"TOLL_FREE",6:"VOIP",99:"UNK"}
    t = Table(box=box.SIMPLE_HEAVY, show_header=True, header_style="bold green")
    t.add_column("#",        style="dim",    width=5)
    t.add_column("Number",   style="white",  width=20)
    t.add_column("Country",  style="cyan",   width=8)
    t.add_column("Location", style="white",  width=22)
    t.add_column("Carrier",  style="yellow", width=18)
    t.add_column("Type",     style="dim",    width=12)
    t.add_column("Valid",    width=6)
    with Progress(SpinnerColumn(), TextColumn("{task.description}"), transient=True) as prog:
        task = prog.add_task("Processing...", total=None)
        for i, num in enumerate(numbers, 1):
            prog.update(task, description=f"  [{i}/{len(numbers)}]")
            try:
                p     = phonenumbers.parse(num, None)
                valid = phonenumbers.is_valid_number(p)
                t.add_row(str(i), _esc(num),
                          _esc(phonenumbers.region_code_for_number(p)),
                          _esc(geocoder.description_for_number(p,"en")),
                          _esc(carrier.name_for_number(p,"en")),
                          tmap.get(int(phonenumbers.number_type(p)),"UNK"),
                          "[green]✓[/green]" if valid else "[red]✗[/red]")
            except Exception:
                t.add_row(str(i), _esc(num), "?", "Parse error", "?", "?", "[red]✗[/red]")
    console.print(t)


# ──────────────────────────────────────────────────────────────────
#  MODULE 2 — INSTAGRAM LOOKUP  (+ find by email/phone)
# ──────────────────────────────────────────────────────────────────

def instagram_lookup(username: str, session_file: Optional[str] = None) -> None:
    console.print(Panel(f"[bold magenta]📸 Instagram:[/bold magenta] @{_esc(username)}", box=box.ROUNDED))
    L = instaloader.Instaloader(
        quiet=True, download_pictures=False, download_videos=False,
        download_video_thumbnails=False, download_geotags=False,
        download_comments=False, save_metadata=False, post_metadata_txt_pattern="")
    if session_file and os.path.exists(session_file):
        try:
            L.load_session_from_file(username, session_file)
            console.print("[green][+] Session loaded[/green]")
        except Exception as e:
            console.print("[yellow]Session error: " + _esc(str(e)) + "[/yellow]")
    with Progress(SpinnerColumn(), TextColumn("{task.description}"), transient=True) as prog:
        prog.add_task("Fetching...", total=None)
        try:
            profile = instaloader.Profile.from_username(L.context, username)
        except instaloader.exceptions.ProfileNotExistsException:
            console.print(f"[red]@{_esc(username)} not found[/red]"); return
        except instaloader.exceptions.LoginRequiredException:
            console.print("[red]Login required. Use --session[/red]"); return
        except Exception as e:
            console.print("[red]Error: " + _esc(str(e)) + "[/red]"); return
    t = Table(box=box.SIMPLE_HEAVY, show_header=False, padding=(0,1))
    t.add_column("F", style="bold magenta", width=22)
    t.add_column("V", style="white")
    t.add_row("Username",    _esc(profile.username))
    t.add_row("Full Name",   _esc(profile.full_name))
    t.add_row("User ID",     str(profile.userid))
    t.add_row("Bio",         _esc((profile.biography or "").replace("\n"," ")))
    t.add_row("URL",         _esc(profile.external_url))
    t.add_row("Followers",   f"{profile.followers:,}")
    t.add_row("Following",   f"{profile.followees:,}")
    t.add_row("Posts",       str(profile.mediacount))
    t.add_row("Private",     "[red]Yes[/red]" if profile.is_private else "[green]No[/green]")
    t.add_row("Verified",    "[cyan]Yes[/cyan]" if profile.is_verified else "No")
    t.add_row("Business",    "Yes" if profile.is_business_account else "No")
    t.add_row("Pic URL",     _esc(profile.profile_pic_url))
    if profile.is_business_account:
        t.add_row("Biz Email", _esc(profile.business_email))
        t.add_row("Biz Phone", _esc(profile.business_phone_number))
    console.print(t)
    console.print(f"[dim]  https://www.instagram.com/{username}/[/dim]")
    if not profile.is_private:
        try:
            t2 = Table(box=box.SIMPLE, show_header=True, header_style="bold magenta")
            t2.add_column("Date", style="cyan", width=12)
            t2.add_column("Likes", style="green", width=8)
            t2.add_column("Comments", style="yellow", width=10)
            t2.add_column("Type", width=8)
            t2.add_column("Code", style="dim", width=14)
            count = 0
            for post in profile.get_posts():
                if count >= 5: break
                t2.add_row(post.date_local.strftime("%Y-%m-%d"),
                           f"{post.likes:,}", f"{post.comments:,}",
                           "Video" if post.is_video else "Photo",
                           _esc(post.shortcode))
                count += 1
                time.sleep(0.4)
            if count: console.print(t2)
        except Exception as e:
            console.print("[yellow]Posts: " + _esc(str(e)) + "[/yellow]")


def instagram_find_by(query: str, query_type: str = "email") -> None:
    """Search for Instagram accounts associated with an email / phone.
    Uses public search + dork methods — no private API access."""
    console.print(Panel(
        f"[bold magenta]📸 Instagram Find by {query_type.upper()}:[/bold magenta] {_esc(query)}",
        box=box.ROUNDED))

    console.print("\n[bold magenta][*] Method 1 — Search Engine Dorks:[/bold magenta]")
    q_enc = urllib.parse.quote(f'"{query}" site:instagram.com', safe="")
    for eng, base in [("Google","https://www.google.com/search?q="),
                      ("Bing","https://www.bing.com/search?q="),
                      ("DuckDuckGo","https://duckduckgo.com/?q=")]:
        console.print(f"  [cyan]{eng}:[/cyan]  [dim]{base + q_enc}[/dim]")

    console.print("\n[bold magenta][*] Method 2 — Username from email prefix:[/bold magenta]")
    if "@" in query:
        prefix = query.split("@")[0]
        console.print(f"  [dim]Trying username: {_esc(prefix)}[/dim]")
        L = instaloader.Instaloader(quiet=True, download_pictures=False,
                                    save_metadata=False, post_metadata_txt_pattern="")
        try:
            profile = instaloader.Profile.from_username(L.context, prefix)
            console.print(f"  [green]Found: @{profile.username} — {profile.full_name}[/green]")
            console.print(f"  ID: {profile.userid} | Followers: {profile.followers:,}")
        except Exception:
            console.print(f"  [dim]@{_esc(prefix)} not found on Instagram[/dim]")

    console.print("\n[bold magenta][*] Method 3 — Public profile search API:[/bold magenta]")
    try:
        r = requests.get(
            f"https://www.instagram.com/web/search/topsearch/?query={urllib.parse.quote(query)}",
            headers=HEADERS, timeout=8)
        if r.status_code == 200:
            data = r.json()
            users = data.get("users", [])
            if users:
                for u in users[:5]:
                    udata = u.get("user", {})
                    console.print(
                        f"  [green]@{_esc(udata.get('username'))}[/green] — "
                        f"{_esc(udata.get('full_name'))} "
                        f"(ID: {_esc(str(udata.get('pk')))})"
                    )
            else:
                console.print("  [dim]No results from public search API.[/dim]")
    except Exception as e:
        console.print("  [yellow]Search API error: " + _esc(str(e)) + "[/yellow]")

    console.print("\n[bold magenta][*] Method 4 — Breach DB cross-check:[/bold magenta]")
    if "@" in query:
        breach_check(query)


# ──────────────────────────────────────────────────────────────────
#  MODULE 3 — USERNAME HUNT  (100+ platforms)
# ──────────────────────────────────────────────────────────────────

PLATFORMS_GLOBAL: Dict[str, str] = {
    # Social media
    "Instagram":    "https://www.instagram.com/{}",
    "Twitter/X":    "https://twitter.com/{}",
    "Facebook":     "https://www.facebook.com/{}",
    "TikTok":       "https://www.tiktok.com/@{}",
    "Snapchat":     "https://www.snapchat.com/add/{}",
    "Pinterest":    "https://www.pinterest.com/{}",
    "Tumblr":       "https://{}.tumblr.com",
    "Reddit":       "https://www.reddit.com/user/{}",
    "LinkedIn":     "https://www.linkedin.com/in/{}",
    "Telegram":     "https://t.me/{}",
    "Discord":      "https://discord.com/users/{}",
    "Mastodon":     "https://mastodon.social/@{}",
    "Bluesky":      "https://bsky.app/profile/{}",
    "Threads":      "https://www.threads.net/@{}",
    # Video
    "YouTube":      "https://www.youtube.com/@{}",
    "Twitch":       "https://www.twitch.tv/{}",
    "Vimeo":        "https://vimeo.com/{}",
    "Dailymotion":  "https://www.dailymotion.com/{}",
    "Rumble":       "https://rumble.com/c/{}",
    "Odysee":       "https://odysee.com/@{}",
    # Music
    "SoundCloud":   "https://soundcloud.com/{}",
    "Spotify":      "https://open.spotify.com/user/{}",
    "Bandcamp":     "https://{}.bandcamp.com",
    "Mixcloud":     "https://www.mixcloud.com/{}",
    "Last.fm":      "https://www.last.fm/user/{}",
    # Tech / Dev
    "GitHub":       "https://github.com/{}",
    "GitLab":       "https://gitlab.com/{}",
    "Codepen":      "https://codepen.io/{}",
    "Replit":       "https://replit.com/@{}",
    "DevTo":        "https://dev.to/{}",
    "HackerNews":   "https://news.ycombinator.com/user?id={}",
    "Keybase":      "https://keybase.io/{}",
    "StackOverflow":"https://stackoverflow.com/users/{}",
    "Kaggle":       "https://www.kaggle.com/{}",
    # Blogging
    "Medium":       "https://medium.com/@{}",
    "WordPress":    "https://{}.wordpress.com",
    "Blogger":      "https://{}.blogspot.com",
    "Substack":     "https://{}.substack.com",
    "Ghost":        "https://{}.ghost.io",
    # Gaming
    "Steam":        "https://steamcommunity.com/id/{}",
    "Xbox":         "https://account.xbox.com/en-US/Profile?gamertag={}",
    "PSN":          "https://psnprofiles.com/{}",
    "Roblox":       "https://www.roblox.com/user.aspx?username={}",
    "Minecraft":    "https://namemc.com/profile/{}",
    # Design / Creative
    "Behance":      "https://www.behance.net/{}",
    "Dribbble":     "https://dribbble.com/{}",
    "DeviantArt":   "https://www.deviantart.com/{}",
    "ArtStation":   "https://www.artstation.com/{}",
    "Flickr":       "https://www.flickr.com/people/{}",
    "500px":        "https://500px.com/p/{}",
    # Business / Professional
    "AngelList":    "https://angel.co/u/{}",
    "Crunchbase":   "https://www.crunchbase.com/person/{}",
    "ProductHunt":  "https://www.producthunt.com/@{}",
    "About.me":     "https://about.me/{}",
    "Gravatar":     "https://gravatar.com/{}",
    # Other
    "VK":           "https://vk.com/{}",
    "Patreon":      "https://www.patreon.com/{}",
    "Ko-fi":        "https://ko-fi.com/{}",
    "OnlyFans":     "https://onlyfans.com/{}",
    "Fansly":       "https://fansly.com/{}",
    "ManyVids":     "https://www.manyvids.com/Profile/{}/Store/Videos/",
    "Chaturbate":   "https://chaturbate.com/{}",
    "MyFreeCams":   "https://profiles.myfreecams.com/{}",
    "Gab":          "https://gab.com/{}",
    "Minds":        "https://www.minds.com/{}",
    "MeWe":         "https://mewe.com/i/{}",
    "Parler":       "https://parler.com/{}",
    "Odnoklassniki":"https://ok.ru/{}",
    "Taringa":      "https://www.taringa.net/{}",
    "Skyrock":      "https://{}.skyrock.com",
    "Vero":         "https://www.vero.co/{}",
    "Ello":         "https://ello.co/{}",
}

PLATFORMS_IRAN: Dict[str, str] = {
    "Aparat":       "https://www.aparat.com/{}",
    "Filimo":       "https://www.filimo.com/u/{}",
    "Namasha":      "https://www.namasha.com/{}",
    "Telewebion":   "https://telewebion.com/profile/{}",
    "Virgool":      "https://virgool.io/@{}",
    "Blogfa":       "https://www.{}.blogfa.com",
    "ParsiBlog":    "https://{}.parsiblog.com",
    "Blogsky":      "https://www.{}.blogsky.com",
    "Digikala":     "https://www.digikala.com/user/profile/{}",
    "Cafebazaar":   "https://cafebazaar.ir/profile/{}",
    "Myket":        "https://myket.ir/developer/{}",
    "Divar":        "https://divar.ir/profile/{}",
    "Sheypoor":     "https://www.sheypoor.com/u/{}",
    "Rubika":       "https://rubika.ir/{}",
    "Eitaa":        "https://eitaa.com/{}",
    "Bale":         "https://bale.ai/{}",
    "Gap":          "https://gap.im/{}",
    "Soroush":      "https://splus.ir/{}",
    "iGap":         "https://igap.net/{}",
    "Namnak":       "https://www.namnak.com/{}",
    "Ninisite":     "https://www.ninisite.com/p/{}",
    "Chetor":       "https://www.chetor.com/author/{}",
    "Hidoctor":     "https://www.hidoctor.ir/user/{}",
    "Tebna":        "https://tebna.com/{}",
    "Azar":         "https://azar.dating/{}",
}

PLATFORMS_ISRAEL: Dict[str, str] = {
    "Walla":        "https://mywalla.co.il/{}",
    "Tapuz":        "https://www.tapuz.co.il/profile/{}",
    "Rotter":       "https://rotter.net/forum/scoops1/{}",
    "Ynet":         "https://www.ynet.co.il/community/article/{}",
    "Mako":         "https://www.mako.co.il/profile/{}",
    "Xtra":         "https://www.xtra.co.il/member/{}",
    "SuperPharm":   "https://www.super-pharm.co.il/profile/{}",
    "Zap":          "https://www.zap.co.il/profile/{}",
}

PLATFORMS_INTL: Dict[str, str] = {
    "Weibo":        "https://weibo.com/{}",
    "Line":         "https://line.me/ti/p/{}",
    "KakaoTalk":    "https://open.kakao.com/o/{}",
    "Zalo":         "https://zalo.me/{}",
    "Diaspora":     "https://diaspora.social/u/{}",
    "Mixi":         "https://mixi.jp/show_profile.pl?id={}",
    "Xing":         "https://www.xing.com/profile/{}",
    "Viadeo":       "https://www.viadeo.com/p/{}",
    "LiveJournal":  "https://{}.livejournal.com",
    "Badoo":        "https://badoo.com/profile/{}",
    "Tinder":       "https://www.gotinder.com/@{}",
    "Bumble":       "https://bumble.com/en/profile/{}",
}

ALL_PLATFORMS: Dict[str, str] = {
    **PLATFORMS_GLOBAL,
    **PLATFORMS_IRAN,
    **PLATFORMS_ISRAEL,
    **PLATFORMS_INTL,
}

NOT_FOUND_PHRASES: List[str] = [
    "page not found","user not found","doesn't exist","not exist",
    "this account doesn't exist","sorry, this page isn't available",
    "profile not found","no user found","isn't available",
    "account suspended","this page doesn't exist","account deleted",
    "\u0635\u0641\u062d\u0647 \u067e\u06cc\u062f\u0627 \u0646\u0634\u062f",
    "\u06cc\u0627\u0641\u062a \u0646\u0634\u062f",
    "\u067e\u0631\u0648\u0641\u0627\u06cc\u0644 \u06cc\u0627\u0641\u062a \u0646\u0634\u062f",
]


def username_hunt(username: str, mode: str = "all") -> None:
    pmap = {"all": ALL_PLATFORMS, "global": PLATFORMS_GLOBAL,
            "iran": PLATFORMS_IRAN, "israel": PLATFORMS_ISRAEL,
            "intl": PLATFORMS_INTL}
    platforms = pmap.get(mode, ALL_PLATFORMS)
    label = {"all":"All (~110)","global":"Global","iran":"Iranian",
             "israel":"Israeli","intl":"International"}.get(mode,"All")

    console.print(Panel(
        f"[bold yellow]🔍 Username Hunt [{label}]:[/bold yellow] {_esc(username)}",
        box=box.ROUNDED))

    t = Table(box=box.SIMPLE_HEAVY, show_header=True, header_style="bold yellow")
    t.add_column("Platform", style="bold white", width=16)
    t.add_column("Region",   style="dim",        width=7)
    t.add_column("Status",   width=14)
    t.add_column("URL",      style="dim cyan")
    found_count = 0

    with Progress(SpinnerColumn(), TextColumn("{task.description}"), transient=True) as prog:
        task = prog.add_task(f"Checking {len(platforms)}...", total=len(platforms))
        for platform, tpl in platforms.items():
            url   = tpl.format(username)
            found, _ = _check_url(url)
            prog.advance(task)
            if platform in PLATFORMS_IRAN:      region = "IR"
            elif platform in PLATFORMS_ISRAEL:  region = "IL"
            elif platform in PLATFORMS_INTL:    region = "+"
            else:                               region = "INT"
            if found:
                found_count += 1
                t.add_row(platform, region, "[green]✓ Found[/green]", url)
            else:
                t.add_row(platform, region, "[red]✗ Not Found[/red]", url)

    console.print(t)
    console.print(f"\n[bold green]  Found on {found_count}/{len(platforms)} platforms.[/bold green]")


def _check_url(url: str) -> Tuple[bool, str]:
    try:
        r = requests.get(url, headers=HEADERS, timeout=8, allow_redirects=True)
        if r.status_code == 200:
            body = r.text.lower()
            for phrase in NOT_FOUND_PHRASES:
                if phrase in body:
                    return False, "Not Found"
            return True, "Found"
        return False, f"HTTP {r.status_code}"
    except requests.exceptions.Timeout:
        return False, "Timeout"
    except requests.exceptions.RequestException:
        return False, "Error"


# ──────────────────────────────────────────────────────────────────
#  MODULE 4 — BREACH / LEAKED DATABASE SEARCH
# ──────────────────────────────────────────────────────────────────

def breach_check(query: str) -> None:
    """Search public breach notification services for an email or username."""
    console.print(Panel(
        f"[bold red]🔓 Breach Check:[/bold red] {_esc(query)}",
        box=box.ROUNDED))

    # ── HIBP (HaveIBeenPwned) — free public API ───────────────
    console.print("\n[bold red][1] HaveIBeenPwned (HIBP):[/bold red]")
    try:
        r = requests.get(
            f"https://haveibeenpwned.com/api/v3/breachedaccount/{urllib.parse.quote(query)}",
            headers={**HEADERS,
                     "hibp-api-key": "free",
                     "user-agent":   "VYAS-OSINT"},
            timeout=10)
        if r.status_code == 200:
            breaches = r.json()
            console.print(f"  [red]Found in {len(breaches)} breach(es)![/red]")
            t = Table(box=box.SIMPLE, show_header=True, header_style="bold red")
            t.add_column("Breach",      style="white",  width=22)
            t.add_column("Date",        style="cyan",   width=12)
            t.add_column("Pwn Count",   style="yellow", width=14)
            t.add_column("Data Types",  style="dim")
            for b in breaches[:15]:
                t.add_row(
                    _esc(b.get("Name")),
                    _esc(b.get("BreachDate","")),
                    f"{b.get('PwnCount',0):,}",
                    _esc(", ".join(b.get("DataClasses",[])[:5])),
                )
            console.print(t)
        elif r.status_code == 404:
            console.print("  [green]Not found in HIBP breaches.[/green]")
        elif r.status_code == 401:
            console.print("  [yellow]HIBP requires API key (https://haveibeenpwned.com/API/Key)[/yellow]")
        else:
            console.print(f"  [yellow]HIBP HTTP {r.status_code}[/yellow]")
    except Exception as e:
        console.print("  [yellow]HIBP error: " + _esc(str(e)) + "[/yellow]")

    # ── Dehashed (public search — no key, rate limited) ───────
    console.print("\n[bold red][2] DeHashed public search:[/bold red]")
    try:
        r = requests.get(
            f"https://api.dehashed.com/search?query={urllib.parse.quote(query)}&size=5",
            headers={**HEADERS, "Accept": "application/json"},
            timeout=10)
        if r.status_code == 200:
            d = r.json()
            entries = d.get("entries", [])
            if entries:
                console.print(f"  [red]DeHashed: {d.get('total',0)} total results[/red]")
                for e in entries[:5]:
                    console.print(
                        f"  email={_esc(e.get('email'))} "
                        f"username={_esc(e.get('username'))} "
                        f"source={_esc(e.get('database_name'))}"
                    )
            else:
                console.print("  [green]No DeHashed results.[/green]")
        elif r.status_code == 401:
            console.print("  [yellow]DeHashed: sign in at https://dehashed.com for full results[/yellow]")
        else:
            console.print(f"  [yellow]DeHashed HTTP {r.status_code}[/yellow]")
    except Exception as e:
        console.print("  [yellow]DeHashed error: " + _esc(str(e)) + "[/yellow]")

    # ── IntelX search (public tier) ───────────────────────────
    console.print("\n[bold red][3] IntelligenceX (public):[/bold red]")
    try:
        r = requests.post(
            "https://2.intelx.io/intelligent/search",
            json={"term": query, "maxresults": 5, "media": 0, "sort": 4, "terminate": []},
            headers={**HEADERS, "x-key": "00000000-0000-0000-0000-000000000000"},
            timeout=10)
        if r.status_code == 200:
            d = r.json()
            sid = d.get("id","")
            if sid:
                console.print(f"  [cyan]IntelX search ID: {_esc(sid)}[/cyan]")
                console.print(f"  [dim]View: https://intelx.io/?s={urllib.parse.quote(query)}[/dim]")
            else:
                console.print("  [dim]No IntelX results.[/dim]")
        else:
            console.print(f"  [yellow]IntelX HTTP {r.status_code}[/yellow]")
    except Exception as e:
        console.print("  [yellow]IntelX error: " + _esc(str(e)) + "[/yellow]")

    # ── Ahmia (dark web mentions) ─────────────────────────────
    console.print("\n[bold red][4] Ahmia dark web mentions:[/bold red]")
    _scan_ahmia(query)


# ──────────────────────────────────────────────────────────────────
#  MODULE 5 — WEB SEARCH
# ──────────────────────────────────────────────────────────────────

PASTE_SITES = [
    "https://pastebin.com/search?q={}",
    "https://paste.ee/search?q={}",
    "https://ghostbin.com/search?q={}",
    "https://controlc.com/search?query={}",
]
PASTE_NOT_FOUND = ["no results","no pastes found","nothing found","0 results","not found","no matches"]
DORK_ENGINES = {
    "Google":     "https://www.google.com/search?q=",
    "Bing":       "https://www.bing.com/search?q=",
    "DuckDuckGo": "https://duckduckgo.com/?q=",
    "Yahoo":      "https://search.yahoo.com/search?p=",
}
DORK_QUERIES: List[Tuple[str,str]] = [
    ("Social",        '"{}" site:instagram.com OR site:twitter.com OR site:facebook.com'),
    ("GitHub",        '"{}" site:github.com'),
    ("LinkedIn",      '"{}" site:linkedin.com'),
    ("Pastes",        '"{}" site:pastebin.com OR site:paste.ee'),
    ("Forums",        '"{}" site:reddit.com OR site:stackoverflow.com'),
    ("Dark Web",      '"{}" site:ahmia.fi'),
    ("Email Leaks",   '"{}" email OR mail'),
    ("Phone Mentions",'"{}" phone OR mobile OR contact'),
    ("Iranian Sites", '"{}" site:virgool.io OR site:aparat.com OR site:divar.ir'),
    ("Israeli Sites", '"{}" site:walla.co.il OR site:ynet.co.il OR site:tapuz.co.il'),
    ("Crypto",        '"{}" bitcoin OR ethereum OR wallet'),
    ("Documents",     '"{}" filetype:pdf OR filetype:docx'),
]


def web_search(query: str) -> None:
    console.print(Panel(f"[bold blue]🌐 Web Search:[/bold blue] {_esc(query)}", box=box.ROUNDED))
    engines = list(DORK_ENGINES.items())
    console.print("\n[bold blue][1] Dork Links:[/bold blue]")
    for idx, (label, qtpl) in enumerate(DORK_QUERIES):
        eng, base = engines[idx % len(engines)]
        url = base + urllib.parse.quote(qtpl.format(query), safe="")
        console.print(f"  [cyan]{label}[/cyan] → [dim]{url}[/dim]")

    console.print("\n[bold blue][2] Paste Sites:[/bold blue]")
    _scan_paste_sites(query)

    console.print("\n[bold blue][3] Ahmia:[/bold blue]")
    _scan_ahmia(query)

    console.print("\n[bold blue][4] GitHub:[/bold blue]")
    _scan_github(query)

    console.print("\n[bold blue][5] HackerNews:[/bold blue]")
    _scan_hackernews(query)


def _scan_paste_sites(q: str) -> None:
    t = Table(box=box.SIMPLE, show_header=True, header_style="bold blue")
    t.add_column("Site",   style="cyan", width=18)
    t.add_column("Status", width=14)
    t.add_column("URL",    style="dim")
    for tpl in PASTE_SITES:
        url  = tpl.format(urllib.parse.quote(q, safe=""))
        site = urlsplit(url).netloc
        try:
            r = requests.get(url, headers=HEADERS, timeout=8, allow_redirects=True)
            if r.status_code == 200:
                hit = not any(p in r.text.lower() for p in PASTE_NOT_FOUND)
                s   = "[green]Possible Hit[/green]" if hit else "[dim]Not Found[/dim]"
            else:
                s = f"[yellow]HTTP {r.status_code}[/yellow]"
        except Exception as e:
            s = "[red]Err: " + _esc(str(e)) + "[/red]"
        t.add_row(site, s, url)
    console.print(t)


def _scan_ahmia(q: str) -> None:
    try:
        url = "https://ahmia.fi/search/?q=" + urllib.parse.quote(q, safe="")
        r   = requests.get(url, headers=HEADERS, timeout=10)
        if r.status_code == 200:
            soup    = BeautifulSoup(r.text, "html.parser")
            results = soup.select("li.result")
            if results:
                console.print(f"  [red]Ahmia: {len(results)} result(s)[/red]")
                for res in results[:5]:
                    tt = res.select_one("h4")
                    lt = res.select_one("a")
                    console.print(f"  [dim cyan]\u2022 {_esc(tt.get_text(strip=True) if tt else '')}[/dim cyan]")
                    console.print(f"    [dim]{_esc(lt['href'] if lt else 'N/A')}[/dim]")
            else:
                console.print("  [dim]No Ahmia results.[/dim]")
    except Exception as e:
        console.print("  [yellow]Ahmia: " + _esc(str(e)) + "[/yellow]")


def _scan_github(q: str) -> None:
    t = Table(box=box.SIMPLE, show_header=True, header_style="bold blue")
    t.add_column("Field", style="cyan", width=16)
    t.add_column("Value", style="white")
    try:
        r = requests.get(f"https://api.github.com/users/{q}",
                         headers={"Accept":"application/vnd.github.v3+json"}, timeout=8)
        if r.status_code == 200:
            d = r.json()
            for k, v in [("Status","[green]Exists[/green]"),("Name",_esc(d.get("name"))),
                         ("Bio",_esc(d.get("bio"))),("Location",_esc(d.get("location"))),
                         ("Repos",str(d.get("public_repos",0))),
                         ("Followers",str(d.get("followers",0))),
                         ("Email",_esc(d.get("email"))),("URL",_esc(d.get("html_url")))]:
                t.add_row(k, v)
        else:
            t.add_row("Status","[dim]Not found[/dim]")
    except Exception as e:
        t.add_row("Error", "[red]" + _esc(str(e)) + "[/red]")
    console.print(t)


def _scan_hackernews(q: str) -> None:
    try:
        r = requests.get(f"https://hacker-news.firebaseio.com/v0/user/{q}.json", timeout=8)
        if r.status_code == 200 and r.json():
            d = r.json()
            t = Table(box=box.SIMPLE, show_header=False)
            t.add_column("F", style="bold cyan", width=14)
            t.add_column("V", style="white")
            t.add_row("Username",   _esc(d.get("id")))
            t.add_row("Karma",      str(d.get("karma",0)))
            t.add_row("About",      _esc(d.get("about"))[:100])
            console.print(t)
        else:
            console.print("  [dim]No HN account.[/dim]")
    except Exception as e:
        console.print("  [yellow]HN: " + _esc(str(e)) + "[/yellow]")


# ──────────────────────────────────────────────────────────────────
#  MODULE 6 — IP & DOMAIN INTELLIGENCE
# ──────────────────────────────────────────────────────────────────

def ip_lookup(target: str) -> None:
    console.print(Panel(f"[bold red]🌐 IP/Domain:[/bold red] {_esc(target)}", box=box.ROUNDED))
    ip = target
    hostname = None
    if not re.match(r"^\d{1,3}(\.\d{1,3}){3}$", target):
        try:
            ip = socket.gethostbyname(target)
            hostname = target
            console.print(f"  [green]Resolved: {target} → {ip}[/green]")
        except Exception as e:
            console.print("[red]DNS error: " + _esc(str(e)) + "[/red]"); return
    else:
        try: hostname = socket.gethostbyaddr(ip)[0]
        except Exception: pass

    t = Table(box=box.SIMPLE_HEAVY, show_header=False, padding=(0,1))
    t.add_column("F", style="bold red",  width=22)
    t.add_column("V", style="white")
    try:
        r = requests.get(f"http://ip-api.com/json/{ip}?fields=66846719", timeout=8)
        if r.status_code == 200:
            d = r.json()
            if d.get("status") == "success":
                for k,v in [("IP",ip),("Hostname",hostname),("Country",d.get("country")),
                             ("Region",d.get("regionName")),("City",d.get("city")),
                             ("ZIP",d.get("zip")),("Lat",str(d.get("lat",""))),
                             ("Lon",str(d.get("lon",""))),("Timezone",d.get("timezone")),
                             ("ISP",d.get("isp")),("Org",d.get("org")),
                             ("AS",d.get("as")),
                             ("Mobile","Yes" if d.get("mobile") else "No"),
                             ("Proxy/VPN","Yes" if d.get("proxy") else "No"),
                             ("Hosting","Yes" if d.get("hosting") else "No")]:
                    t.add_row(k, _esc(v))
                gmaps = f"https://maps.google.com/?q={d.get('lat')},{d.get('lon')}"
                t.add_row("Maps", _esc(gmaps))
    except Exception as e:
        t.add_row("GeoIP", "[red]" + _esc(str(e)) + "[/red]")
    console.print(t)

    _dns_lookup(hostname or ip)
    _whois_lookup(hostname or ip)
    if hostname: _cert_transparency(hostname)
    _port_scan(ip)


def _dns_lookup(domain: str) -> None:
    console.print("\n[bold red][*] DNS:[/bold red]")
    t = Table(box=box.SIMPLE, show_header=True, header_style="bold red")
    t.add_column("Type", style="cyan", width=8)
    t.add_column("Record", style="white")
    for rtype in ["A","AAAA","MX","NS","TXT","CNAME","SOA"]:
        try:
            r = requests.get(
                f"https://dns.google/resolve?name={urllib.parse.quote(domain)}&type={rtype}",
                timeout=6)
            if r.status_code == 200:
                for ans in r.json().get("Answer",[])[:3]:
                    t.add_row(rtype, _esc(str(ans.get("data",""))))
        except Exception:
            pass
    console.print(t)


def _whois_lookup(target: str) -> None:
    console.print("\n[bold red][*] WHOIS:[/bold red]")
    try:
        r = requests.get(
            f"https://api.domainsdb.info/v1/domains/search?domain={urllib.parse.quote(target)}&zone=com",
            timeout=8)
        if r.status_code == 200:
            domains = r.json().get("domains", [])
            if domains:
                d = domains[0]
                t = Table(box=box.SIMPLE, show_header=False)
                t.add_column("F", style="cyan", width=14)
                t.add_column("V", style="white")
                t.add_row("Domain",  _esc(d.get("domain")))
                t.add_row("Created", _esc(d.get("create_date")))
                t.add_row("Updated", _esc(d.get("update_date")))
                t.add_row("Country", _esc(d.get("country")))
                console.print(t)
            else:
                console.print("  [dim]No WHOIS data.[/dim]")
    except Exception as e:
        console.print("  [yellow]WHOIS: " + _esc(str(e)) + "[/yellow]")


def _cert_transparency(domain: str) -> None:
    console.print("\n[bold red][*] Certificates (crt.sh):[/bold red]")
    try:
        r = requests.get(
            f"https://crt.sh/?q=%25.{urllib.parse.quote(domain)}&output=json",
            timeout=10)
        if r.status_code == 200:
            certs = r.json()[:8]
            if certs:
                t = Table(box=box.SIMPLE, show_header=True, header_style="bold red")
                t.add_column("Issued",   style="cyan", width=12)
                t.add_column("Expires",  style="dim",  width=12)
                t.add_column("Common Name", style="white")
                for c in certs:
                    t.add_row(_esc(str(c.get("not_before",""))[:10]),
                              _esc(str(c.get("not_after",""))[:10]),
                              _esc(c.get("common_name")))
                console.print(t)
    except Exception as e:
        console.print("  [yellow]crt.sh: " + _esc(str(e)) + "[/yellow]")


def _port_scan(ip: str) -> None:
    console.print("\n[bold red][*] Port Scan:[/bold red]")
    common = [21,22,23,25,53,80,110,143,443,465,587,993,995,
              3306,3389,5432,6379,8080,8443,27017]
    svc = {21:"FTP",22:"SSH",23:"Telnet",25:"SMTP",53:"DNS",80:"HTTP",
           110:"POP3",143:"IMAP",443:"HTTPS",465:"SMTPS",587:"SMTP",
           993:"IMAPS",995:"POP3S",3306:"MySQL",3389:"RDP",
           5432:"PgSQL",6379:"Redis",8080:"HTTP-Alt",8443:"HTTPS-Alt",27017:"MongoDB"}
    t = Table(box=box.SIMPLE, show_header=True, header_style="bold red")
    t.add_column("Port",    style="cyan",  width=7)
    t.add_column("Service", style="dim",   width=12)
    t.add_column("Status",  width=10)
    open_ports = []
    with Progress(SpinnerColumn(), TextColumn("{task.description}"), transient=True) as p:
        task = p.add_task(f"Scanning {len(common)} ports...", total=None)
        for port in common:
            p.update(task, description=f"  Port {port}...")
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(1)
                if s.connect_ex((ip, port)) == 0:
                    open_ports.append(port)
                    t.add_row(str(port), svc.get(port,"?"), "[green]OPEN[/green]")
                else:
                    t.add_row(str(port), svc.get(port,"?"), "[dim]closed[/dim]")
                s.close()
            except Exception:
                t.add_row(str(port), svc.get(port,"?"), "[dim]err[/dim]")
    console.print(t)
    console.print(f"  [bold green]{len(open_ports)} open[/bold green] / {len(common)} scanned")


# ──────────────────────────────────────────────────────────────────
#  MODULE 7 — NMAP  (requires nmap installed on system)
# ──────────────────────────────────────────────────────────────────

def nmap_scan(target: str, scan_type: str = "basic") -> None:
    console.print(Panel(f"[bold red]🗺  Nmap Scan [{scan_type}]:[/bold red] {_esc(target)}", box=box.ROUNDED))

    if not shutil.which("nmap"):
        console.print("[red][!] nmap not found. Install:[/red]")
        console.print("  [dim]Linux : sudo apt install nmap[/dim]")
        console.print("  [dim]Termux : pkg install nmap[/dim]")
        return

    profiles: Dict[str, List[str]] = {
        "basic":    ["nmap", "-sV", "--open", "-T4", target],
        "full":     ["nmap", "-sV", "-sC", "-O", "--open", "-T4", "-p-", target],
        "stealth":  ["nmap", "-sS", "-sV", "--open", "-T2", target],
        "udp":      ["nmap", "-sU", "-sV", "--open", "-T4", "--top-ports", "100", target],
        "vuln":     ["nmap", "-sV", "--script=vuln", "--open", "-T4", target],
        "http":     ["nmap", "-sV", "--script=http-enum,http-title,http-methods", "-p", "80,443,8080,8443", target],
        "ssl":      ["nmap", "--script=ssl-enum-ciphers,ssl-cert", "-p", "443,8443", target],
        "smb":      ["nmap", "-sV", "--script=smb-vuln*,smb-security-mode", "-p", "445,139", target],
    }

    cmd = profiles.get(scan_type, profiles["basic"])
    console.print(f"  [dim]Running: {' '.join(cmd)}[/dim]\n")

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        output = result.stdout or result.stderr
        console.print(output, markup=False)
        if _output_file:
            console.print(f"\n[dim]  Output will be saved to {_output_file}[/dim]")
    except subprocess.TimeoutExpired:
        console.print("[red]Nmap timed out (5min limit)[/red]")
    except Exception as e:
        console.print("[red]Nmap error: " + _esc(str(e)) + "[/red]")


def nmap_help() -> None:
    console.print(Panel("[bold red]🗺  Nmap — Step by Step Guide[/bold red]", box=box.ROUNDED))
    guide = [
        ("Basic scan",         "nmap -sV --open -T4 TARGET",
         "Detect open ports + service versions"),
        ("Full scan",          "nmap -sV -sC -O -p- TARGET",
         "All ports, scripts, OS detection (slow)"),
        ("Stealth SYN scan",   "sudo nmap -sS -T2 TARGET",
         "Half-open scan — less likely to be logged"),
        ("UDP scan",           "sudo nmap -sU --top-ports 100 TARGET",
         "Check top 100 UDP ports"),
        ("Vulnerability scan", "nmap --script=vuln TARGET",
         "Run NSE vuln detection scripts"),
        ("HTTP enum",          "nmap --script=http-enum -p80,443 TARGET",
         "Find web directories and CMS info"),
        ("SSL/TLS check",      "nmap --script=ssl-enum-ciphers -p443 TARGET",
         "Check cipher suites and cert info"),
        ("SMB vuln check",     "nmap --script=smb-vuln* -p445 TARGET",
         "Check for EternalBlue and other SMB vulns"),
        ("OS detection",       "sudo nmap -O TARGET",
         "Guess operating system"),
        ("Save to file",       "nmap -sV TARGET -oN result.txt",
         "Save normal output to file"),
        ("Aggressive",         "nmap -A TARGET",
         "OS+version+scripts+traceroute (noisy)"),
    ]
    t = Table(box=box.SIMPLE_HEAVY, show_header=True, header_style="bold red")
    t.add_column("Name",        style="bold white", width=22)
    t.add_column("Command",     style="cyan")
    t.add_column("Description", style="dim")
    for name, cmd, desc in guide:
        t.add_row(name, cmd, desc)
    console.print(t)
    console.print("\n[dim]  Install: sudo apt install nmap  |  pkg install nmap (Termux)[/dim]")


# ──────────────────────────────────────────────────────────────────
#  MODULE 8 — METADATA EXTRACTOR
# ──────────────────────────────────────────────────────────────────

def metadata_extract(filepath: str) -> None:
    console.print(Panel(f"[bold yellow]🔬 Metadata:[/bold yellow] {_esc(filepath)}", box=box.ROUNDED))
    if not os.path.isfile(filepath):
        console.print(f"[red]Not found: {_esc(filepath)}[/red]"); return

    ext  = os.path.splitext(filepath)[1].lower()
    stat = os.stat(filepath)
    t = Table(box=box.SIMPLE_HEAVY, show_header=False, padding=(0,1))
    t.add_column("F", style="bold yellow", width=26)
    t.add_column("V", style="white")
    t.add_row("File",     _esc(os.path.basename(filepath)))
    t.add_row("Size",     f"{stat.st_size:,} bytes ({stat.st_size/1024:.1f} KB)")
    t.add_row("Modified", datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"))

    if ext in (".jpg",".jpeg",".png",".tiff",".bmp",".webp"):
        try:
            from PIL import Image
            from PIL.ExifTags import TAGS, GPSTAGS
            img = Image.open(filepath)
            t.add_row("Format", _esc(img.format))
            t.add_row("Size",   f"{img.width} x {img.height} px")
            exif = img._getexif() if hasattr(img, "_getexif") else None
            if exif:
                gps: Dict = {}
                for tid, val in exif.items():
                    tag = TAGS.get(tid, str(tid))
                    if tag == "GPSInfo":
                        for gt, gv in val.items():
                            gps[GPSTAGS.get(gt, gt)] = gv
                    elif tag in ("Make","Model","Software","DateTime","Artist",
                                 "Copyright","DateTimeOriginal","HostComputer",
                                 "LensMake","LensModel"):
                        t.add_row(tag, _esc(str(val)[:80]))
                if gps:
                    try:
                        def dms(d): return float(d[0])+float(d[1])/60+float(d[2])/3600
                        lat = dms(gps["GPSLatitude"])
                        lon = dms(gps["GPSLongitude"])
                        if gps.get("GPSLatitudeRef","N")  == "S": lat = -lat
                        if gps.get("GPSLongitudeRef","E") == "W": lon = -lon
                        t.add_row("GPS Lat",  f"{lat:.6f}")
                        t.add_row("GPS Lon",  f"{lon:.6f}")
                        t.add_row("Maps",     f"https://maps.google.com/?q={lat},{lon}")
                    except Exception:
                        t.add_row("GPS Raw", _esc(str(gps)[:100]))
        except Exception as e:
            t.add_row("Error", "[red]" + _esc(str(e)) + "[/red]")

    elif ext in (".mp3",".mp4",".flac",".ogg",".wav",".m4a"):
        try:
            import mutagen
            audio = mutagen.File(filepath)
            if audio and audio.tags:
                for k, v in list(audio.tags.items())[:15]:
                    t.add_row(_esc(str(k)[:22]), _esc(str(v)[:80]))
            if audio and hasattr(audio.info,"length"):
                m, s = divmod(int(audio.info.length), 60)
                t.add_row("Duration", f"{m}m {s}s")
        except Exception as e:
            t.add_row("Error", "[red]" + _esc(str(e)) + "[/red]")

    elif ext == ".pdf":
        try:
            with open(filepath,"rb") as f:
                content = f.read(8192).decode("latin-1", errors="ignore")
            for tag in ("Author","Title","Subject","Creator","Producer","CreationDate"):
                m = re.search(rf"/{tag}\s*\(([^)]*)\)", content)
                if m: t.add_row(tag, _esc(m.group(1)[:80]))
        except Exception as e:
            t.add_row("Error", "[red]" + _esc(str(e)) + "[/red]")

    console.print(t)


# ──────────────────────────────────────────────────────────────────
#  MODULE 9 — CRYPTO WALLET
# ──────────────────────────────────────────────────────────────────

def crypto_lookup(address: str) -> None:
    console.print(Panel(f"[bold yellow]₿ Crypto Wallet:[/bold yellow] {_esc(address)}", box=box.ROUNDED))
    coin = _detect_coin(address)
    console.print(f"  [cyan]Detected: {coin}[/cyan]")
    t = Table(box=box.SIMPLE_HEAVY, show_header=False, padding=(0,1))
    t.add_column("F", style="bold yellow", width=22)
    t.add_column("V", style="white")
    try:
        if coin == "BTC":
            r = requests.get(f"https://blockstream.info/api/address/{address}", timeout=10)
            if r.status_code == 200:
                d = r.json()
                ch  = d.get("chain_stats",{})
                bal = (ch.get("funded_txo_sum",0) - ch.get("spent_txo_sum",0)) / 1e8
                t.add_row("Coin",     "Bitcoin (BTC)")
                t.add_row("Address",  _esc(address))
                t.add_row("Balance",  f"{bal:.8f} BTC")
                t.add_row("Received", f"{ch.get('funded_txo_sum',0)/1e8:.8f} BTC")
                t.add_row("Spent",    f"{ch.get('spent_txo_sum',0)/1e8:.8f} BTC")
                t.add_row("Tx Count", str(ch.get("tx_count",0)))
                t.add_row("Explorer", f"https://blockstream.info/address/{address}")
        elif coin == "ETH":
            t.add_row("Coin",    "Ethereum (ETH)")
            t.add_row("Address", _esc(address))
            t.add_row("Explorer",f"https://etherscan.io/address/{address}")
            t.add_row("Note",    "[dim]Register free Etherscan API key for balance[/dim]")
        elif coin in ("LTC","DOGE"):
            slug = "ltc" if coin == "LTC" else "doge"
            r = requests.get(f"https://api.blockcypher.com/v1/{slug}/main/addrs/{address}/balance", timeout=10)
            if r.status_code == 200:
                d   = r.json()
                bal = d.get("balance",0) / 1e8
                t.add_row("Coin",    coin)
                t.add_row("Balance", f"{bal:.8f} {coin}")
                t.add_row("Tx Count",str(d.get("n_tx",0)))
        else:
            t.add_row("Note","[yellow]Unknown coin — showing address only[/yellow]")
            t.add_row("Address", _esc(address))
    except Exception as e:
        t.add_row("Error", "[red]" + _esc(str(e)) + "[/red]")
    console.print(t)


def _detect_coin(addr: str) -> str:
    if re.match(r"^(1|3|bc1)[a-zA-HJ-NP-Z0-9]{25,62}$", addr): return "BTC"
    if re.match(r"^0x[a-fA-F0-9]{40}$",                   addr): return "ETH"
    if re.match(r"^L[a-zA-HJ-NP-Z0-9]{25,34}$",           addr): return "LTC"
    if re.match(r"^D[a-zA-HJ-NP-Z0-9]{25,34}$",           addr): return "DOGE"
    return "UNKNOWN"


# ──────────────────────────────────────────────────────────────────
#  MODULE 10 — TELEGRAM LOOKUP
# ──────────────────────────────────────────────────────────────────

def telegram_lookup(username: str) -> None:
    console.print(Panel(f"[bold cyan]✈  Telegram:[/bold cyan] @{_esc(username)}", box=box.ROUNDED))
    url = f"https://t.me/{username}"
    try:
        r    = requests.get(url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(r.text, "html.parser")
        t = Table(box=box.SIMPLE_HEAVY, show_header=False, padding=(0,1))
        t.add_column("F", style="bold cyan",  width=18)
        t.add_column("V", style="white")
        t.add_row("Username", _esc(username))
        t.add_row("URL",      _esc(url))
        for cls, label in [("tgme_page_title","Name"),
                            ("tgme_page_description","Bio"),
                            ("tgme_page_extra","Extra")]:
            el = soup.find("div", class_=cls)
            if el: t.add_row(label, _esc(el.get_text(strip=True)[:200]))
        photo = soup.find("img", class_="tgme_page_photo_image")
        if photo and photo.get("src"):
            t.add_row("Photo", _esc(photo["src"]))
        btn = soup.find("a", class_="tgme_action_button_new")
        t.add_row("Type", "Channel/Bot" if btn else "User/Group")
        console.print(t)
    except Exception as e:
        console.print("[red]Error: " + _esc(str(e)) + "[/red]")


# ──────────────────────────────────────────────────────────────────
#  MODULE 10b — TELEGRAM DEEP LOOKUP  (mFB)
#  Extracts every bit of public information from Telegram
#  using t.me scraping + public APIs + search engines
# ──────────────────────────────────────────────────────────────────

def telegram_deep(query: str) -> None:
    """Deep Telegram intel — works on username, numeric ID, phone prefix,
    or channel name. Extracts everything publicly accessible."""

    console.print(Panel(
        f"[bold cyan]🐻 Telegram Deep Lookup:[/bold cyan] [white]{_esc(query)}[/white]",
        box=box.ROUNDED,
    ))

    # ── Detect input type ─────────────────────────────────────
    is_numeric = re.match(r"^\d+$", query)
    is_phone   = re.match(r"^\+\d{7,15}$", query)
    username   = query.lstrip("@").lstrip("https://t.me/").split("/")[0] if not is_numeric and not is_phone else None

    # ── 1. t.me page scrape ───────────────────────────────────
    console.print("\n[bold cyan][1] t.me Public Profile Scrape[/bold cyan]")
    _tg_scrape_profile(username or query)

    # ── 2. Telegram public search API (fragment.telegram.org) ─
    console.print("\n[bold cyan][2] Fragment.telegram.org (Username Auction / Info)[/bold cyan]")
    _tg_fragment(username or query)

    # ── 3. t.me/s/ — public channel posts ────────────────────
    if username:
        console.print("\n[bold cyan][3] Public Channel Posts (last 5)[/bold cyan]")
        _tg_channel_posts(username)

    # ── 4. Numeric ID resolution via public bots ─────────────
    if is_numeric:
        console.print("\n[bold cyan][4] Numeric ID Lookup[/bold cyan]")
        _tg_numeric_id(query)

    # ── 5. Phone number → Telegram account cross-check ───────
    if is_phone:
        console.print("\n[bold cyan][5] Phone → Telegram Account[/bold cyan]")
        _tg_phone_lookup(query)

    # ── 6. Search engine dorks ───────────────────────────────
    console.print("\n[bold cyan][6] Search Engine Dorks[/bold cyan]")
    _tg_dorks(username or query)

    # ── 7. Cross-platform username check ─────────────────────
    if username:
        console.print("\n[bold cyan][7] Same username on other platforms[/bold cyan]")
        cross = {k: v for k, v in list(PLATFORMS_GLOBAL.items())[:10]}
        for platform, tpl in cross.items():
            url   = tpl.format(username)
            found, _ = _check_url(url)
            status   = "[green]✓[/green]" if found else "[dim]✗[/dim]"
            console.print(f"  {status} [cyan]{platform}[/cyan]: [dim]{url}[/dim]")

    # ── 8. Linked accounts via Google ────────────────────────
    console.print("\n[bold cyan][8] Linked Accounts / Mentions[/bold cyan]")
    _tg_linked(username or query)

    # ── 9. Breach check on related email/username ────────────
    if username:
        console.print("\n[bold cyan][9] Breach Check for Username[/bold cyan]")
        breach_check(username)

    # ── 10. OSINT aggregator links ────────────────────────────
    console.print("\n[bold cyan][10] OSINT Aggregator Links[/bold cyan]")
    _tg_aggregator_links(username or query)

    console.print(f"\n[bold green]  Deep Telegram lookup complete for: {_esc(query)}[/bold green]")
    console.print("[dim]  VYAS OSINT — Mr.GB @imxnito @imxnito666[/dim]")


def _tg_scrape_profile(query: str) -> None:
    """Scrape t.me/{query} and extract everything possible."""
    url = f"https://t.me/{query}"
    try:
        r    = requests.get(url, headers=HEADERS, timeout=12)
        soup = BeautifulSoup(r.text, "html.parser")

        t = Table(box=box.SIMPLE_HEAVY, show_header=False, padding=(0, 1))
        t.add_column("Field", style="bold cyan", width=22)
        t.add_column("Value", style="white")

        t.add_row("Query",   _esc(query))
        t.add_row("URL",     _esc(url))
        t.add_row("HTTP",    str(r.status_code))

        # Name
        name_el = soup.find("div", class_="tgme_page_title")
        if name_el:
            t.add_row("Name / Title", _esc(name_el.get_text(strip=True)))

        # Description / Bio
        desc_el = soup.find("div", class_="tgme_page_description")
        if desc_el:
            bio = desc_el.get_text(strip=True)
            t.add_row("Bio / Description", _esc(bio[:300]))
            # Look for phone numbers in bio
            phones = re.findall(r"\+\d[\d\s\-]{6,14}\d", bio)
            if phones:
                t.add_row("Phone in Bio", _esc(", ".join(phones)))
            # Look for emails in bio
            emails = re.findall(r"[\w.\-]+@[\w.\-]+\.[a-zA-Z]{2,}", bio)
            if emails:
                t.add_row("Email in Bio", _esc(", ".join(emails)))
            # Look for other usernames / links
            links = re.findall(r"t\.me/[\w]+", bio)
            if links:
                t.add_row("Links in Bio", _esc(", ".join(links)))

        # Extra (member count / subscriber count)
        extra_el = soup.find("div", class_="tgme_page_extra")
        if extra_el:
            t.add_row("Members / Extra", _esc(extra_el.get_text(strip=True)))

        # Profile photo
        photo = soup.find("img", class_="tgme_page_photo_image")
        if photo and photo.get("src"):
            t.add_row("Photo URL", _esc(photo["src"]))

        # Action button type
        btn = soup.find("a", class_="tgme_action_button_new")
        if btn:
            t.add_row("Type",     "Channel / Bot")
            t.add_row("Join URL", _esc(btn.get("href", "N/A")))
        else:
            t.add_row("Type",     "User / Group")

        # Meta tags (og: tags often expose extra info)
        og_tags = {
            meta.get("property", meta.get("name", "")): meta.get("content", "")
            for meta in soup.find_all("meta")
            if meta.get("property", "").startswith("og:") or meta.get("name","").startswith("twitter:")
        }
        for key, val in list(og_tags.items())[:6]:
            if val:
                t.add_row(_esc(key[:20]), _esc(val[:120]))

        console.print(t)

    except Exception as e:
        console.print("  [red]Scrape error: " + _esc(str(e)) + "[/red]")


def _tg_fragment(query: str) -> None:
    """Check Fragment.telegram.org for username availability / sale info."""
    try:
        url = f"https://fragment.com/username/{urllib.parse.quote(query)}"
        r   = requests.get(url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(r.text, "html.parser")

        t = Table(box=box.SIMPLE_HEAVY, show_header=False, padding=(0, 1))
        t.add_column("F", style="bold cyan", width=20)
        t.add_column("V", style="white")
        t.add_row("Fragment URL", _esc(url))

        # Price / status
        price = soup.find(class_=re.compile("tm-value|price"))
        if price:
            t.add_row("Price / Status", _esc(price.get_text(strip=True)))

        # Available / taken
        status = soup.find(class_=re.compile("status|available|sold"))
        if status:
            t.add_row("Status", _esc(status.get_text(strip=True)))

        # Any username info
        uinfo = soup.find(class_=re.compile("username"))
        if uinfo:
            t.add_row("Username Info", _esc(uinfo.get_text(strip=True)[:100]))

        title = soup.find("title")
        if title:
            t.add_row("Page Title", _esc(title.get_text(strip=True)))

        console.print(t)

    except Exception as e:
        console.print("  [yellow]Fragment: " + _esc(str(e)) + "[/yellow]")


def _tg_channel_posts(username: str) -> None:
    """Fetch last posts from a public Telegram channel via t.me/s/{username}."""
    try:
        url  = f"https://t.me/s/{username}"
        r    = requests.get(url, headers=HEADERS, timeout=12)
        soup = BeautifulSoup(r.text, "html.parser")

        posts = soup.select(".tgme_widget_message")
        if not posts:
            console.print("  [dim]No public posts found (may be private or user account).[/dim]")
            return

        console.print(f"  [green]Found {len(posts)} public post(s) — showing last 5:[/green]")
        t = Table(box=box.SIMPLE, show_header=True, header_style="bold cyan")
        t.add_column("Date",    style="cyan",  width=18)
        t.add_column("Views",   style="dim",   width=8)
        t.add_column("Text",    style="white")

        for post in posts[-5:]:
            date_el  = post.select_one(".tgme_widget_message_date time")
            text_el  = post.select_one(".tgme_widget_message_text")
            views_el = post.select_one(".tgme_widget_message_views")

            date  = _esc(date_el["datetime"][:16]  if date_el and date_el.get("datetime") else "N/A")
            views = _esc(views_el.get_text(strip=True) if views_el else "?")
            text  = _esc((text_el.get_text(strip=True)[:120] if text_el else "[media/no text]"))
            t.add_row(date, views, text)

        console.print(t)

        # Also extract any phone numbers / emails / links from posts
        full_text = soup.get_text()
        phones = re.findall(r"\+\d[\d\s\-]{6,14}\d", full_text)
        emails = re.findall(r"[\w.\-]+@[\w.\-]+\.[a-zA-Z]{2,}", full_text)
        links  = re.findall(r"https?://[^\s\"'<>]{10,80}", full_text)

        if phones: console.print(f"  [yellow]Phones found in posts:[/yellow] {_esc(', '.join(set(phones)[:5]))}")
        if emails: console.print(f"  [yellow]Emails found in posts:[/yellow] {_esc(', '.join(set(emails)[:5]))}")
        if links:  console.print(f"  [yellow]URLs in posts:[/yellow] {_esc(', '.join(set(links)[:5]))}")

    except Exception as e:
        console.print("  [yellow]Posts error: " + _esc(str(e)) + "[/yellow]")


def _tg_numeric_id(num_id: str) -> None:
    """Look up a numeric Telegram ID via public resolver services."""
    t = Table(box=box.SIMPLE_HEAVY, show_header=False, padding=(0, 1))
    t.add_column("Source", style="bold cyan", width=20)
    t.add_column("Info",   style="white")

    # TGStat public API
    try:
        r = requests.get(
            f"https://tgstat.ru/en/channel/@id{num_id}",
            headers=HEADERS, timeout=10)
        if r.status_code == 200:
            soup = BeautifulSoup(r.text, "html.parser")
            title = soup.find("title")
            t.add_row("TGStat", _esc(title.get_text(strip=True)[:80] if title else "Found"))
            t.add_row("TGStat URL", f"https://tgstat.ru/en/channel/@id{num_id}")
    except Exception as e:
        t.add_row("TGStat", "[yellow]" + _esc(str(e)) + "[/yellow]")

    # Telemetr
    try:
        r = requests.get(
            f"https://telemetr.me/en/channels/{num_id}",
            headers=HEADERS, timeout=10)
        if r.status_code == 200:
            soup = BeautifulSoup(r.text, "html.parser")
            title = soup.find("title")
            t.add_row("Telemetr", _esc(title.get_text(strip=True)[:80] if title else "Found"))
            t.add_row("Telemetr URL", f"https://telemetr.me/en/channels/{num_id}")
    except Exception as e:
        t.add_row("Telemetr", "[yellow]" + _esc(str(e)) + "[/yellow]")

    t.add_row("Note", f"[dim]Numeric IDs: users start with ~100000000, channels with -100[/dim]")
    console.print(t)


def _tg_phone_lookup(phone: str) -> None:
    """Cross-check phone number for Telegram account using public methods."""
    t = Table(box=box.SIMPLE_HEAVY, show_header=False, padding=(0, 1))
    t.add_column("Method", style="bold cyan", width=24)
    t.add_column("Result", style="white")

    t.add_row("Phone",        _esc(phone))
    t.add_row("Note",         "[dim]Direct phone→Telegram requires official API & mutual contact — only possible via Telegram client[/dim]")

    # phoneinfoga-style enrichment
    try:
        import phonenumbers as _pn
        parsed = _pn.parse(phone, None)
        t.add_row("Country",  _esc(phonenumbers.region_code_for_number(parsed)))
        t.add_row("Carrier",  _esc(carrier.name_for_number(parsed, "en")))
        t.add_row("Valid",    "[green]Yes[/green]" if _pn.is_valid_number(parsed) else "[red]No[/red]")
    except Exception:
        pass

    # Truecaller-style public check
    t.add_row("Truecaller",   f"https://www.truecaller.com/search/in/{urllib.parse.quote(phone)}")
    t.add_row("GetContact",   f"https://www.getcontact.com/en/search?phone={urllib.parse.quote(phone)}")
    t.add_row("NumLookupURL", f"https://sync.me/search/?number={urllib.parse.quote(phone)}")

    # Breach check on phone
    t.add_row("Breach Search", f"Search: site:pastebin.com {phone}")

    console.print(t)

    # Dork links
    console.print(f"\n  [dim]Google dork: \"{phone}\" site:t.me[/dim]")
    enc = urllib.parse.quote(f'"{phone}" site:t.me', safe="")
    console.print(f"  [dim]https://www.google.com/search?q={enc}[/dim]")


def _tg_dorks(query: str) -> None:
    """Generate search engine dorks for this Telegram target."""
    enc = urllib.parse.quote(query, safe="")
    dorks = [
        ("t.me direct",          f"https://t.me/{enc}"),
        ("Google t.me",          f'https://www.google.com/search?q=site:t.me+"{enc}"'),
        ("Bing t.me",            f'https://www.bing.com/search?q=site:t.me+"{enc}"'),
        ("TGStat search",        f"https://tgstat.ru/en/search?q={enc}"),
        ("Telemetr search",      f"https://telemetr.me/en/channels?search={enc}"),
        ("Combot search",        f"https://combot.org/telegram/search?q={enc}"),
        ("IntelX search",        f"https://intelx.io/?s={enc}"),
        ("Google mentions",      f"https://www.google.com/search?q=%22t.me%2F{enc}%22"),
        ("Username + Telegram",  f'https://www.google.com/search?q="{enc}"+telegram'),
        ("Phone + Telegram",     f'https://www.google.com/search?q="{enc}"+telegram+phone'),
        ("Fragment",             f"https://fragment.com/username/{enc}"),
    ]
    t = Table(box=box.SIMPLE, show_header=True, header_style="bold cyan")
    t.add_column("Source",  style="cyan",  width=22)
    t.add_column("URL",     style="dim")
    for name, url in dorks:
        t.add_row(name, url)
    console.print(t)


def _tg_linked(query: str) -> None:
    """Find linked accounts and mentions via search engines."""
    links = [
        f'https://www.google.com/search?q="t.me/{urllib.parse.quote(query)}"',
        f'https://www.google.com/search?q="{urllib.parse.quote(query)}"+telegram+account',
        f'https://www.google.com/search?q="{urllib.parse.quote(query)}"+instagram+OR+twitter+OR+github',
        f'https://www.bing.com/search?q="@{urllib.parse.quote(query)}"',
    ]
    for url in links:
        console.print(f"  [dim]{url}[/dim]")


def _tg_aggregator_links(query: str) -> None:
    """OSINT aggregator links for this Telegram target."""
    enc = urllib.parse.quote(query, safe="")
    aggregators = [
        ("TGStat",         f"https://tgstat.ru/en/channel/@{enc}"),
        ("Telemetr",       f"https://telemetr.me/en/channels/{enc}"),
        ("Combot",         f"https://combot.org/telegram/channel/@{enc}"),
        ("TelegramDB",     f"https://telegramdb.org/search?q={enc}"),
        ("Lyzem",          f"https://lyzem.com/search?q={enc}&l=en"),
        ("TgDev",          f"https://tgdev.ru/channel/{enc}"),
        ("Social Blade",   f"https://socialblade.com/telegram/channel/{enc}"),
        ("Nitter mirror",  f"https://nitter.net/search?q=t.me/{enc}"),
        ("IntelX",         f"https://intelx.io/?s={enc}"),
    ]
    t = Table(box=box.SIMPLE, show_header=True, header_style="bold cyan")
    t.add_column("Service", style="cyan",  width=18)
    t.add_column("URL",     style="dim")
    for name, url in aggregators:
        t.add_row(name, url)
    console.print(t)


# ──────────────────────────────────────────────────────────────────
#  MODULE 11 — EMAIL OSINT
# ──────────────────────────────────────────────────────────────────

def email_osint(email: str) -> None:
    console.print(Panel(f"[bold magenta]📧 Email OSINT:[/bold magenta] {_esc(email)}", box=box.ROUNDED))
    if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        console.print("[red]Invalid email[/red]"); return
    domain = email.split("@")[1]
    t = Table(box=box.SIMPLE_HEAVY, show_header=False, padding=(0,1))
    t.add_column("F", style="bold magenta", width=20)
    t.add_column("V", style="white")
    t.add_row("Email",  _esc(email))
    t.add_row("Domain", _esc(domain))

    # MX check
    try:
        r = requests.get(f"https://dns.google/resolve?name={urllib.parse.quote(domain)}&type=MX", timeout=6)
        if r.status_code == 200:
            mx = ", ".join(a.get("data","") for a in r.json().get("Answer",[])[:2])
            t.add_row("MX", _esc(mx) if mx else "None")
    except Exception: pass

    # Gravatar
    import hashlib as _h
    gh = _h.md5(email.strip().lower().encode()).hexdigest()
    try:
        r = requests.get(f"https://www.gravatar.com/avatar/{gh}?d=404", timeout=6)
        t.add_row("Gravatar", "[green]Exists[/green]" if r.status_code == 200 else "[dim]No[/dim]")
    except Exception: pass

    console.print(t)
    console.print("\n[bold magenta][*] Breach check:[/bold magenta]")
    breach_check(email)
    console.print("\n[bold magenta][*] Username hunt from email prefix:[/bold magenta]")
    username_hunt(email.split("@")[0], mode="global")


# ──────────────────────────────────────────────────────────────────
#  MODULE 12 — URL CRAWLER
# ──────────────────────────────────────────────────────────────────

def crawl_url(target: str, use_tor: bool = False,
              tor_host: str = "127.0.0.1", tor_port: int = 9050,
              depth: int = 1) -> None:
    console.print(Panel(f"[bold red]🕷  Crawler:[/bold red] {_esc(target)}", box=box.ROUNDED))
    mounts = None
    if use_tor:
        px = f"socks5://{tor_host}:{tor_port}"
        mounts = {"http://": httpx.HTTPTransport(proxy=px),
                  "https://": httpx.HTTPTransport(proxy=px)}
    try:
        client = httpx.Client(timeout=30, mounts=mounts, headers=HEADERS, follow_redirects=True)
    except Exception as e:
        console.print("[red]Client error: " + _esc(str(e)) + "[/red]"); return
    with client:
        if use_tor: _show_tor_ip(client)
        _crawl_site_info(client, target)
        _crawl_links(client, target, depth)


def _show_tor_ip(c: httpx.Client) -> None:
    try:
        soup = BeautifulSoup(c.get("https://check.torproject.org/").text, "html.parser")
        ct   = soup.find("div", {"class":"content"})
        if ct:
            h = ct.find("h1"); b = ct.find("p")
            if h: console.print(h.get_text().strip(), style="green", markup=False)
            if b: console.print(b.get_text().strip(), style="cyan",  markup=False)
    except Exception as e:
        console.print("[yellow]Tor: " + _esc(str(e)) + "[/yellow]")


def _crawl_site_info(c: httpx.Client, url: str) -> None:
    base = "{0.scheme}://{0.netloc}".format(urlsplit(url))
    t = Table(box=box.SIMPLE, show_header=True, header_style="bold red")
    t.add_column("Check",  style="cyan", width=22)
    t.add_column("Result", style="white")
    t.add_row("robots.txt",   _get_robots(c, base))
    t.add_row(".git",         _get_dot_git(c, base))
    t.add_row(".svn",         _get_dot_svn(c, base))
    t.add_row(".htaccess",    _get_dot_htaccess(c, base))
    try:
        resp = c.get(url)
        soup = BeautifulSoup(resp.text, "html.parser")
        meta = [m.get("content","")[:60] for m in soup.find_all("meta")[:3] if m.get("content")]
        t.add_row("Meta",    ("; ".join(meta) or "None").replace("[","\\["))
        intel = _extract_intel(resp.text)
        t.add_row("Emails",  (", ".join(intel)[:100] if intel else "None").replace("[","\\["))
        btc = re.findall(r"\b[13][a-km-zA-HJ-NP-Z1-9]{25,34}\b", resp.text)
        t.add_row("BTC",     str(len(btc)) + (" → "+btc[0] if btc else ""))
    except Exception as e:
        t.add_row("Error", "[red]" + _esc(str(e)) + "[/red]")
    console.print(t)


def _get_robots(c, base):
    try:
        r = c.get(f"{base}/robots.txt")
        if r.status_code == 200:
            lines = [ln for ln in r.text.splitlines() if ln.strip()]
            return "[green]Found[/green] — " + " | ".join(lines[:3]).replace("[","\\[")
        return f"[dim]HTTP {r.status_code}[/dim]"
    except Exception as e: return "[red]" + _esc(str(e)) + "[/red]"

def _get_dot_git(c, base):
    try:
        r = c.get(f"{base}/.git/config")
        return "[red]EXPOSED![/red]" if r.status_code==200 else "[green]Not exposed[/green]"
    except Exception as e: return "[yellow]" + _esc(str(e)) + "[/yellow]"

def _get_dot_svn(c, base):
    try:
        r = c.get(f"{base}/.svn/entries")
        return "[red]EXPOSED![/red]" if r.status_code==200 else "[green]Not exposed[/green]"
    except Exception as e: return "[yellow]" + _esc(str(e)) + "[/yellow]"

def _get_dot_htaccess(c, base):
    try:
        r = c.get(f"{base}/.htaccess")
        if r.status_code == 403: return "[yellow]403 Forbidden[/yellow]"
        if r.status_code == 200: return "[red]Accessible![/red]"
        return "[green]Not found[/green]"
    except Exception as e: return "[yellow]" + _esc(str(e)) + "[/yellow]"

def _extract_intel(html: str) -> List[str]:
    results: List[str] = []
    for m in re.findall(r"([\w.-]+\.amazonaws\.com)|([\w.-]+@[\w.-]+\.[a-zA-Z]{2,})", html):
        val = m[0] or m[1]
        if val and val not in results: results.append(val)
    return results[:10]

def _crawl_links(c: httpx.Client, url: str, depth: int) -> None:
    visited:   set       = set()
    all_links: List[str] = []

    def recurse(cur: str, d: int) -> None:
        if d < 1: return
        new = _extract_links_from(c, cur, visited)
        for lnk in new:
            if lnk not in all_links: all_links.append(lnk)
        if d > 1:
            for lnk in new[:10]: recurse(lnk, d-1)

    recurse(url, depth)
    t = Table(box=box.SIMPLE, show_header=True, header_style="bold red")
    t.add_column("#",  style="dim", width=5)
    t.add_column("URL",style="cyan")
    t.add_column("St", width=8)
    for i, lnk in enumerate(all_links[:30], 1):
        try:
            r = c.get(lnk, follow_redirects=True)
            s = f"[green]{r.status_code}[/green]" if r.status_code==200 else f"[yellow]{r.status_code}[/yellow]"
        except Exception: s = "[red]Err[/red]"
        t.add_row(str(i), lnk, s)
    console.print(t)

def _extract_links_from(c: httpx.Client, url: str, visited: set) -> List[str]:
    links: List[str] = []
    try:
        visited.add(url)
        soup = BeautifulSoup(c.get(url).text, "html.parser")
        base = "{0.scheme}://{0.netloc}".format(urlsplit(url))
        for tag in soup.find_all("a", href=True):
            h = tag["href"].strip()
            if   h.startswith("http"): full = h
            elif h.startswith("/"):    full = base + h
            else: continue
            if full not in visited:
                links.append(full); visited.add(full)
    except Exception: pass
    return links


# ──────────────────────────────────────────────────────────────────
#  MODULE 13 — V2RAY CONFIG MANAGER
# ──────────────────────────────────────────────────────────────────

def v2ray_manager() -> None:
    console.print(Panel("[bold cyan]⚡ V2Ray Config Manager[/bold cyan]", box=box.ROUNDED))
    config_dir = os.path.expanduser("~/.vyas_v2ray")
    os.makedirs(config_dir, exist_ok=True)

    while True:
        console.print("\n  [bold cyan]V2Ray Options:[/bold cyan]")
        console.print("  1. Add config (paste vmess:// or vless:// link)")
        console.print("  2. List saved configs")
        console.print("  3. Export config as JSON to file")
        console.print("  4. Test config (ping check)")
        console.print("  5. Show connection guide")
        console.print("  0. Back")
        ch = console.input("\n  [yellow]  > [/yellow]").strip()

        if ch == "1":
            link = console.input("  Paste vmess:// or vless:// link: ").strip()
            if link.startswith(("vmess://","vless://","trojan://","ss://")):
                fname = f"{config_dir}/{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                with open(fname, "w") as f: f.write(link)
                console.print(f"  [green]Saved: {fname}[/green]")
            else:
                console.print("  [red]Invalid link format[/red]")

        elif ch == "2":
            files = [f for f in os.listdir(config_dir) if f.endswith(".txt")]
            if not files:
                console.print("  [dim]No configs saved.[/dim]")
            else:
                for i, fn in enumerate(files, 1):
                    with open(f"{config_dir}/{fn}") as f: content = f.read().strip()[:60]
                    console.print(f"  {i}. {fn} — {_esc(content)}...")

        elif ch == "3":
            files = [f for f in os.listdir(config_dir) if f.endswith(".txt")]
            if not files:
                console.print("  [dim]No configs.[/dim]"); continue
            for i, fn in enumerate(files, 1):
                console.print(f"  {i}. {fn}")
            idx = console.input("  Select number: ").strip()
            try:
                fname = files[int(idx)-1]
                with open(f"{config_dir}/{fname}") as f: link = f.read().strip()
                out = f"config_export_{fname}.json"
                with open(out, "w") as f:
                    json.dump({"link": link, "exported": datetime.now().isoformat()}, f, indent=2)
                console.print(f"  [green]Exported to {out}[/green]")
            except Exception as e:
                console.print("[red]Error: " + _esc(str(e)) + "[/red]")

        elif ch == "4":
            # Simple latency test to common endpoints
            hosts = ["8.8.8.8","1.1.1.1","9.9.9.9"]
            t = Table(box=box.SIMPLE, show_header=True, header_style="bold cyan")
            t.add_column("Host", style="cyan", width=16)
            t.add_column("Latency", style="white")
            for host in hosts:
                try:
                    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    s.settimeout(3)
                    start = time.time()
                    s.connect((host, 80))
                    ms = int((time.time()-start)*1000)
                    s.close()
                    t.add_row(host, f"[green]{ms}ms[/green]")
                except Exception:
                    t.add_row(host, "[red]timeout[/red]")
            console.print(t)

        elif ch == "5":
            guide = [
                ("Install V2Ray",    "bash <(curl -Ls https://multi.netlify.app/v2ray.sh)"),
                ("Install V2RayNG",  "Android: Install V2RayNG from Play Store or GitHub"),
                ("Import config",    "V2RayNG → + → Import from clipboard"),
                ("Termux install",   "pkg install v2ray"),
                ("Start V2Ray",      "v2ray run -c config.json"),
                ("Check running",    "systemctl status v2ray  OR  ps aux | grep v2ray"),
                ("Test proxy",       "curl -x socks5://127.0.0.1:1080 https://ipinfo.io"),
            ]
            t = Table(box=box.SIMPLE_HEAVY, show_header=True, header_style="bold cyan")
            t.add_column("Step",    style="bold white", width=20)
            t.add_column("Command", style="cyan")
            for name, cmd in guide:
                t.add_row(name, cmd)
            console.print(t)

        elif ch == "0":
            break


# ──────────────────────────────────────────────────────────────────
#  MODULE 14 — TOOL GUIDES + GOV ACCESS SECTION
# ──────────────────────────────────────────────────────────────────

_GOV_HASH = hashlib.sha256(b"madebymrgb").hexdigest()
_GOV_ATTEMPTS = 0

def _gov_auth() -> bool:
    """Gate the gov/advanced tools section with the second passkey.
    Shows a firm warning on wrong entry. Locks after 3 wrong attempts."""
    global _GOV_ATTEMPTS
    import getpass
    console.print("\n[bold red]  🔐 GOV ACCESS REQUIRED[/bold red]")
    console.print("  [dim]  Do you have the balls?[/dim]\n")

    try:
        entered = getpass.getpass("  Gov passkey: ")
    except (EOFError, KeyboardInterrupt):
        console.print("\n  [dim]Cancelled.[/dim]")
        return False

    if hashlib.sha256(entered.encode()).hexdigest() == _GOV_HASH:
        _GOV_ATTEMPTS = 0
        console.print("  [green]  Gov access granted.[/green]\n")
        return True

    _GOV_ATTEMPTS += 1
    if _GOV_ATTEMPTS >= 3:
        console.print("\n  [bold red]  ❌  4 wrong — that's your last, dude.[/bold red]")
        console.print("  [dim]  Gov section locked for this session.[/dim]\n")
    else:
        console.print(f"\n  [red]  ❌  Wrong passkey ({_GOV_ATTEMPTS}/3 wrong).[/red]\n")
    return False


def tools_help() -> None:
    console.print(Panel("[bold red]🛠  Tool Guides[/bold red]", box=box.ROUNDED))

    # ── Hydra guide ───────────────────────────────────────────
    console.print("\n[bold red]── HYDRA (Password Auditing) ──[/bold red]")
    console.print("  [dim]Install: sudo apt install hydra | pkg install hydra[/dim]")
    hydra_guide = [
        ("SSH",         "hydra -l USER -P wordlist.txt ssh://TARGET"),
        ("FTP",         "hydra -l USER -P wordlist.txt ftp://TARGET"),
        ("HTTP-GET",    "hydra -l USER -P list.txt http-get://TARGET/path"),
        ("HTTP-POST",   'hydra -l USER -P list.txt TARGET http-post-form "/login:u=^USER^&p=^PASS^:F=wrong"'),
        ("Telnet",      "hydra -l admin -P list.txt telnet://TARGET"),
        ("RDP",         "hydra -l USER -P list.txt rdp://TARGET"),
        ("SMB",         "hydra -l USER -P list.txt smb://TARGET"),
        ("MySQL",       "hydra -l root -P list.txt mysql://TARGET"),
        ("SMTP",        "hydra -l USER -P list.txt smtp://TARGET"),
        ("POP3",        "hydra -l USER -P list.txt pop3://TARGET"),
        ("IMAP",        "hydra -l USER -P list.txt imap://TARGET"),
        ("Wordlists",   "apt install seclists   OR   https://github.com/danielmiessler/SecLists"),
        ("Rockyou",     "/usr/share/wordlists/rockyou.txt  (gunzip first)"),
        ("Verbose",     "hydra -v -V -l USER -P list.txt ssh://TARGET"),
    ]
    t = Table(box=box.SIMPLE, show_header=True, header_style="bold red")
    t.add_column("Target",  style="cyan",  width=14)
    t.add_column("Command", style="white")
    for name, cmd in hydra_guide:
        t.add_row(name, cmd)
    console.print(t)

    # ── Wifite guide ─────────────────────────────────────────
    console.print("\n[bold red]── WIFITE (WiFi Auditing) ──[/bold red]")
    console.print("  [dim]Install: sudo apt install wifite | pip install wifite[/dim]")
    wifi_guide = [
        ("Basic attack",    "sudo wifite"),
        ("WPA targets only","sudo wifite --wpa"),
        ("WPS attack",      "sudo wifite --wps"),
        ("Target 1 BSSID",  "sudo wifite --bssid AA:BB:CC:DD:EE:FF"),
        ("Target channel",  "sudo wifite --channel 6"),
        ("Use wordlist",    "sudo wifite --dict /usr/share/wordlists/rockyou.txt"),
        ("PMKID attack",    "sudo wifite --pmkid"),
        ("No WPS",          "sudo wifite --no-wps"),
        ("Kill processes",  "sudo wifite --kill   (kills interfering processes)"),
        ("Verbose",         "sudo wifite --verbose"),
        ("Save cracked",    "Saved to ~/hs/ directory automatically"),
        ("Interface",       "sudo wifite --interface wlan0"),
        ("Aircrack only",   "sudo wifite --aircrack"),
        ("Hashcat mode",    "sudo wifite --hashcat"),
        ("Prerequisite",    "Monitor mode card required (check: iw list)"),
    ]
    t2 = Table(box=box.SIMPLE, show_header=True, header_style="bold red")
    t2.add_column("Action",  style="cyan",  width=20)
    t2.add_column("Command", style="white")
    for name, cmd in wifi_guide:
        t2.add_row(name, cmd)
    console.print(t2)

    # ── VOIP / SIP ────────────────────────────────────────────
    console.print("\n[bold red]── VOIP / SIP ──[/bold red]")
    voip_guide = [
        ("SIP scan",     "svmap TARGET          (pip install sipvicious)"),
        ("Ext enum",     "svwar -e100-200 TARGET"),
        ("SIP crack",    "svcrack -u 200 -d wordlist.txt TARGET"),
        ("Nmap SIP",     "nmap --script=sip-enum-users -p5060 TARGET"),
        ("SIP options",  "nmap -sU -p5060 --script=sip-methods TARGET"),
        ("SIPp",         "sipp -sn uac TARGET:5060"),
    ]
    t3 = Table(box=box.SIMPLE, show_header=True, header_style="bold red")
    t3.add_column("Action",  style="cyan",  width=16)
    t3.add_column("Command", style="white")
    for name, cmd in voip_guide:
        t3.add_row(name, cmd)
    console.print(t3)

    # ── Other tools ───────────────────────────────────────────
    console.print("\n[bold red]── OSINT / RECON TOOLS ──[/bold red]")
    oneliners = [
        ("theHarvester", "theHarvester -d TARGET -b google,bing,linkedin"),
        ("Sublist3r",    "sublist3r -d TARGET -o subs.txt"),
        ("Gobuster",     "gobuster dir -u http://TARGET -w common.txt"),
        ("WhatWeb",      "whatweb -v TARGET"),
        ("Nikto",        "nikto -h http://TARGET"),
        ("Shodan CLI",   "shodan host TARGET  (shodan.io API key)"),
        ("Maltego",      "GUI: https://www.maltego.com/"),
        ("SpiderFoot",   "python3 sf.py -s TARGET"),
        ("Metagoofil",   "metagoofil -d TARGET -t pdf,doc -o out/"),
        ("Recon-ng",     "recon-ng  then: marketplace install all"),
        ("OSINT Fwk",    "https://osintframework.com/"),
        ("Instaloader",  "instaloader --login USER TARGET"),
        ("Sherlock",     "python3 sherlock.py USERNAME"),
        ("Social-Fwk",   "python3 -m socialscan USERNAME"),
        ("Phoneinfoga",  "phoneinfoga scan -n +PHONENUMBER"),
        ("H8mail",       "h8mail -t EMAIL@EMAIL.COM"),
        ("Holehe",       "holehe EMAIL@EMAIL.COM  (account checker)"),
    ]
    t4 = Table(box=box.SIMPLE, show_header=True, header_style="bold red")
    t4.add_column("Tool",    style="cyan",  width=16)
    t4.add_column("Command", style="white")
    for name, cmd in oneliners:
        t4.add_row(name, cmd)
    console.print(t4)


def gov_tools_menu() -> None:
    """Advanced tools section — requires second passkey."""
    global _GOV_ATTEMPTS
    if _GOV_ATTEMPTS >= 3:
        console.print("[bold red]  Gov section locked for this session.[/bold red]")
        return
    if not _gov_auth():
        return

    console.print(Panel("[bold red]🏛  GOV ACCESS — Advanced Tools[/bold red]", box=box.ROUNDED))

    GOV_MENU = [
        ("1",  "🗺   Nmap — full scan profiles"),
        ("2",  "🔑  Hydra — password audit guide"),
        ("3",  "📡  Wifite — WiFi audit guide"),
        ("4",  "☎   VOIP / SIP recon guide"),
        ("5",  "🔬  OSINT tools reference"),
        ("6",  "🕸   Recon-ng quick start"),
        ("7",  "🕵   Shodan + Censys CLI"),
        ("8",  "📧  H8mail + Holehe (email pivot)"),
        ("9",  "📱  Phoneinfoga (phone OSINT)"),
        ("10", "🌐  Maltego + SpiderFoot"),
        ("0",  "Back"),
    ]

    while True:
        console.print()
        console.print(Rule("[bold red]  GOV TOOLS  [/bold red]"))
        for num, label in GOV_MENU:
            console.print(f"  [red]{num:>2}.[/red] {label}")
        console.print()
        ch = console.input("[bold red]  > [/bold red]").strip()

        if ch == "1":
            nmap_help()
        elif ch == "2":
            _gov_hydra_deep()
        elif ch == "3":
            _gov_wifite_deep()
        elif ch == "4":
            _gov_voip_deep()
        elif ch == "5":
            tools_help()
        elif ch == "6":
            _gov_recon_ng()
        elif ch == "7":
            _gov_shodan()
        elif ch == "8":
            _gov_email_pivot()
        elif ch == "9":
            _gov_phoneinfoga()
        elif ch == "10":
            _gov_maltego()
        elif ch == "0":
            break
        else:
            console.print("[red]  Invalid.[/red]")


def _gov_hydra_deep() -> None:
    console.print(Panel("[bold red]🔑 Hydra — Deep Guide[/bold red]", box=box.ROUNDED))
    steps = [
        ("Step 1 — Install",
         "sudo apt install hydra hydra-gtk\npkg install hydra  (Termux)"),
        ("Step 2 — Get wordlists",
         "sudo apt install seclists\nls /usr/share/seclists/Passwords/\nBest: rockyou.txt, darkweb2017-top10000.txt"),
        ("Step 3 — Basic SSH brute",
         "hydra -l root -P /usr/share/wordlists/rockyou.txt -t 4 ssh://TARGET"),
        ("Step 4 — Multiple usernames",
         "hydra -L users.txt -P passwords.txt ssh://TARGET"),
        ("Step 5 — HTTP login form",
         'hydra -l admin -P list.txt TARGET http-post-form\n  "/wp-login.php:log=^USER^&pwd=^PASS^:ERROR"'),
        ("Step 6 — Limit threads",
         "hydra -t 4 ...  (4 threads — avoid lockout)"),
        ("Step 7 — Resume attack",
         "hydra -R  (restore previous session)"),
        ("Step 8 — Save results",
         "hydra -o results.txt ..."),
        ("Step 9 — Proxy mode",
         "hydra -u -e nsr ...  (null/same/reverse pass check)"),
        ("Tips",
         "- Use -e nsr to check empty pass, same as user, reversed user\n"
         "- Use -f to stop after first valid pair found\n"
         "- Always test with -V for verbose to confirm\n"
         "- Services: ssh ftp http https smb rdp mysql smtp pop3 imap telnet"),
    ]
    for title, content in steps:
        console.print(f"\n  [bold cyan]{title}[/bold cyan]")
        for line in content.split("\n"):
            console.print(f"  [dim]{line}[/dim]")


def _gov_wifite_deep() -> None:
    console.print(Panel("[bold red]📡 Wifite — Deep Guide[/bold red]", box=box.ROUNDED))
    steps = [
        ("Step 1 — Check WiFi card",
         "iwconfig\niw list | grep 'monitor mode'"),
        ("Step 2 — Enable monitor mode",
         "sudo airmon-ng check kill\nsudo airmon-ng start wlan0"),
        ("Step 3 — Run Wifite",
         "sudo wifite\nsudo wifite --wpa --dict /usr/share/wordlists/rockyou.txt"),
        ("Step 4 — PMKID attack (no client needed)",
         "sudo wifite --pmkid\nsudo hcxdumptool -i wlan0mon -o cap.pcapng --enable_status=1"),
        ("Step 5 — Crack captured handshake",
         "aircrack-ng hs/handshake.cap -w rockyou.txt\nhashcat -m 22000 hash.hc22000 rockyou.txt"),
        ("Step 6 — WPS attack",
         "sudo wifite --wps\nsudo reaver -i wlan0mon -b BSSID -vv"),
        ("Step 7 — Evil Twin / Deauth",
         "sudo airbase-ng -e 'FreeWifi' -c 6 wlan0mon\nsudo aireplay-ng --deauth 0 -a BSSID wlan0mon"),
        ("Termux note",
         "Termux needs external WiFi adapter\npkg install aircrack-ng\nUSB WiFi adapter required"),
        ("Tips",
         "- Use 5GHz adapter for 5GHz networks\n"
         "- WPA3 networks require SAE attacks (limited tool support)\n"
         "- PMKID is faster than traditional handshake capture\n"
         "- Keep wordlist sorted: hashcat --stdout list | sort -u > sorted.txt"),
    ]
    for title, content in steps:
        console.print(f"\n  [bold cyan]{title}[/bold cyan]")
        for line in content.split("\n"):
            console.print(f"  [dim]{line}[/dim]")


def _gov_voip_deep() -> None:
    console.print(Panel("[bold red]☎  VOIP / SIP Deep Guide[/bold red]", box=box.ROUNDED))
    steps = [
        ("Install SIPVicious",  "pip install sipvicious\nOR: git clone https://github.com/EnableSecurity/sipvicious"),
        ("Scan for SIP servers","svmap 192.168.1.0/24\nsvmap TARGET --fp"),
        ("Enumerate extensions","svwar -e100-300 TARGET\nsvwar -e100-300 TARGET -m INVITE"),
        ("Crack extension",     "svcrash --attack per-extension TARGET\nsvcrack -u 200 -d wordlist.txt TARGET"),
        ("Nmap SIP",            "nmap -sU -p5060 --script=sip-enum-users,sip-methods TARGET\nnmap -sV -p5060,5061 TARGET"),
        ("Capture SIP traffic", "sngrep -I capture.pcap\nwireshark -i wlan0 -f 'port 5060'"),
        ("SIPp load test",      "sipp -sn uac TARGET:5060 -m 10"),
        ("Find SIP credentials","grep -r 'sip:' /etc/asterisk/\nasterisk -rx 'sip show peers'"),
    ]
    for title, content in steps:
        console.print(f"\n  [bold cyan]{title}[/bold cyan]")
        for line in content.split("\n"):
            console.print(f"  [dim]{line}[/dim]")


def _gov_recon_ng() -> None:
    console.print(Panel("[bold red]🕸  Recon-ng Quick Start[/bold red]", box=box.ROUNDED))
    steps = [
        "sudo apt install recon-ng",
        "recon-ng",
        "marketplace install all",
        "workspaces create TARGET_NAME",
        "db insert domains  → TARGET.com",
        "modules load recon/domains-hosts/hackertarget",
        "run",
        "modules load recon/hosts-ports/shodan_hostname",
        "keys add shodan_api YOUR_KEY",
        "run",
        "reporting load reporting/html",
        "set FILENAME report.html",
        "run",
    ]
    for i, step in enumerate(steps, 1):
        console.print(f"  [cyan]{i:>2}.[/cyan] [dim]{step}[/dim]")


def _gov_shodan() -> None:
    console.print(Panel("[bold red]🕵  Shodan + Censys[/bold red]", box=box.ROUNDED))
    queries = [
        ("All open RDP",        'port:3389 country:IR'),
        ("Exposed cameras",     'product:webcam country:IR'),
        ("Industrial systems",  'tag:ics country:IR'),
        ("Open MongoDB",        'port:27017 country:IR'),
        ("Open Elasticsearch",  'port:9200 country:IR'),
        ("Specific org",        'org:"TARGET_ORG"'),
        ("SSH banners",         'port:22 banner:"SSH"'),
        ("Default creds",       'http.title:"admin" country:IR'),
        ("VPN endpoints",       'port:1194 OR port:1723 country:IR'),
        ("CLI host lookup",     'shodan host IP_ADDRESS'),
        ("Censys",              'https://search.censys.io/?q=ip:TARGET'),
    ]
    t = Table(box=box.SIMPLE, show_header=True, header_style="bold red")
    t.add_column("Use Case",  style="cyan",  width=22)
    t.add_column("Query",     style="white")
    for name, q in queries:
        t.add_row(name, q)
    console.print(t)
    console.print("  [dim]Register: https://shodan.io  |  shodan init YOUR_API_KEY[/dim]")


def _gov_email_pivot() -> None:
    console.print(Panel("[bold red]📧 H8mail + Holehe[/bold red]", box=box.ROUNDED))
    steps = [
        ("Install H8mail",    "pip install h8mail"),
        ("Scan email",        "h8mail -t EMAIL@EXAMPLE.COM"),
        ("With API keys",     "h8mail -t EMAIL -c h8mail_config.ini"),
        ("Bulk scan",         "h8mail -t emails.txt"),
        ("Install Holehe",    "pip install holehe"),
        ("Check platforms",   "holehe EMAIL@EXAMPLE.COM"),
        ("Check + SMTP",      "holehe --only-used EMAIL@EXAMPLE.COM"),
        ("Output JSON",       "holehe --json EMAIL > results.json"),
        ("Combine",           "holehe EMAIL && h8mail -t EMAIL"),
    ]
    for title, cmd in steps:
        console.print(f"  [cyan]{title}:[/cyan]  [dim]{cmd}[/dim]")


def _gov_phoneinfoga() -> None:
    console.print(Panel("[bold red]📱 Phoneinfoga[/bold red]", box=box.ROUNDED))
    steps = [
        ("Install",           "pip install phoneinfoga\nOR: go install github.com/sundowndev/phoneinfoga/v2/cmd/phoneinfoga@latest"),
        ("Basic scan",        "phoneinfoga scan -n +PHONENUMBER"),
        ("Web interface",     "phoneinfoga serve -p 8080  then open http://localhost:8080"),
        ("All scanners",      "phoneinfoga scan -n +14155552671 --output json"),
        ("Docker",            "docker run -it sundowndev/phoneinfoga scan -n +PHONENUMBER"),
        ("Iranian numbers",   "phoneinfoga scan -n +98912xxxxxxx"),
        ("Output file",       "phoneinfoga scan -n +NUMBER --output json > result.json"),
    ]
    for title, cmd in steps:
        console.print(f"  [cyan]{title}:[/cyan]  [dim]{cmd}[/dim]")


def _gov_maltego() -> None:
    console.print(Panel("[bold red]🌐 Maltego + SpiderFoot[/bold red]", box=box.ROUNDED))
    console.print("\n  [bold cyan]Maltego:[/bold cyan]")
    maltego = [
        "Download: https://www.maltego.com/downloads/",
        "Register free account at maltego.com",
        "Install transforms: Maltego CE (Community Edition) is free",
        "Key transforms: DNS, WHOIS, Shodan, Social, Email, Phone",
        "Works on: Windows / Linux / macOS",
    ]
    for step in maltego:
        console.print(f"  [dim]• {step}[/dim]")

    console.print("\n  [bold cyan]SpiderFoot:[/bold cyan]")
    sf = [
        "git clone https://github.com/smicallef/spiderfoot.git",
        "cd spiderfoot && pip install -r requirements.txt",
        "python3 sf.py -l 127.0.0.1:5001   (web UI)",
        "python3 sf.py -s TARGET -t DOMAIN,EMAIL,PHONE -o json",
        "Connects 200+ data sources automatically",
    ]
    for step in sf:
        console.print(f"  [dim]• {step}[/dim]")


# ──────────────────────────────────────────────────────────────────
#  MODULE 15 — LET HAVE FUN  (run everything)
# ──────────────────────────────────────────────────────────────────

def let_have_fun(target: str) -> None:
    """Run all available modules on a single target using public APIs."""
    console.print(Panel(
        f"[bold magenta]🎯 LET HAVE FUN — Full OSINT on:[/bold magenta] [white]{_esc(target)}[/white]",
        box=box.ROUNDED))

    sep = lambda label: console.print(Rule(f"[bold cyan]{label}[/bold cyan]"))

    # Detect target type
    is_email  = bool(re.match(r"[^@]+@[^@]+\.[^@]+", target))
    is_phone  = bool(re.match(r"^\+\d{7,15}$", target))
    is_ip     = bool(re.match(r"^\d{1,3}(\.\d{1,3}){3}$", target))
    is_domain = bool(re.match(r"^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", target))
    is_crypto = _detect_coin(target) != "UNKNOWN"

    console.print(f"\n  [cyan]Target type detected:[/cyan]")
    console.print(f"  email={is_email} phone={is_phone} ip={is_ip} "
                  f"domain={is_domain} crypto={is_crypto}\n")

    if is_phone:
        sep("1. PHONE LOOKUP")
        phone_lookup(target)

    if is_email:
        sep("2. EMAIL OSINT")
        email_osint(target)

    if is_email or (not is_phone and not is_ip and not is_domain and not is_crypto):
        username = target.split("@")[0] if is_email else target
        sep(f"3. USERNAME HUNT — {username}")
        username_hunt(username, mode="all")

        sep(f"4. WEB SEARCH — {username}")
        web_search(username)

        sep(f"5. TELEGRAM — {username}")
        telegram_lookup(username)

        sep(f"6. INSTAGRAM — {username}")
        instagram_find_by(target, "email" if is_email else "username")

        sep(f"7. BREACH CHECK — {target}")
        breach_check(target)

    if is_ip or is_domain:
        sep("8. IP / DOMAIN INTELLIGENCE")
        ip_lookup(target)

        if is_domain:
            sep(f"9. URL CRAWL — {target}")
            crawl_url(f"https://{target}", depth=1)

    if is_crypto:
        sep("10. CRYPTO WALLET")
        crypto_lookup(target)

    sep("DONE")
    console.print(f"\n[bold green]  Full OSINT completed on: {_esc(target)}[/bold green]")
    console.print("[dim]  VYAS OSINT v2.0.0 — Mr.GB (@imxnito | @imxnito666)[/dim]")


# ──────────────────────────────────────────────────────────────────
#  INTERACTIVE MENU + MAIN
# ──────────────────────────────────────────────────────────────────

def _interactive_menu() -> None:
    MENU = [
        ("1",  "📞  Phone Lookup (single)",                "green"),
        ("2",  "📞  Phone Bulk  (up to 1000 from file)",  "green"),
        ("3",  "📸  Instagram Profile",                   "magenta"),
        ("4",  "📸  Instagram — find by email/phone",     "magenta"),
        ("5",  "🔍  Username Hunt — ALL (110+ platforms)","yellow"),
        ("6",  "🔍  Username Hunt — Iranian only",        "yellow"),
        ("7",  "🔍  Username Hunt — Israeli only",        "yellow"),
        ("8",  "🔍  Username Hunt — Global only",         "yellow"),
        ("9",  "🔓  Breach / Leaked DB Search",           "red"),
        ("10", "🌐  Web / Username / Email Search",       "blue"),
        ("11", "🌐  IP & Domain Intelligence",            "red"),
        ("12", "🗺   Nmap Scan",                          "red"),
        ("13", "🔬  Metadata Extractor",                  "cyan"),
        ("14", "₿   Crypto Wallet Lookup",                "yellow"),
        ("15", "✈   Telegram Username Lookup",            "cyan"),
        ("16", "🐻  Telegram Deep Lookup (MFB)",           "bold cyan"),
        ("16", "📧  Email OSINT",                         "magenta"),
        ("17", "🕷   URL / Site Crawler",                 "red"),
        ("18", "⚡  V2Ray Config Manager",                "cyan"),
        ("19", "🛠   Tool Guides (Hydra / VOIP / more)",  "red"),
        ("20", "🏛   GOV ACCESS — Advanced Tools",       "bold red"),
        ("21", "🎯  LET HAVE FUN  (run everything)",      "bold magenta"),
        ("?",  "Help — how to use",                       "dim"),
        ("0",  "Exit",                                    "dim"),
    ]

    while True:
        console.print()
        console.print(Rule("[bold cyan]  VYAS OSINT v2.0.0  —  @imxnito | @imxnito666  [/bold cyan]"))
        for num, label, style in MENU:
            console.print(f"  [{style}]{num:>2}.[/{style}] {label}")
        console.print()
        choice = console.input("[bold yellow]  Select > [/bold yellow]").strip()

        # ── output format choice (asked before each module) ──
        def ask_out(name: str) -> None:
            _ask_output(name)

        if choice == "1":
            n = console.input("[green]  Phone (+countrycode+number): [/green]").strip()
            if n: ask_out("phone"); phone_lookup(n); _flush_output()

        elif choice == "2":
            f = console.input("[green]  File path: [/green]").strip()
            if f: ask_out("bulk_phone"); phone_bulk(f); _flush_output()

        elif choice == "3":
            u = console.input("[magenta]  Instagram username (no @): [/magenta]").strip()
            s = console.input("[dim]  Session file (Enter skip): [/dim]").strip() or None
            if u: ask_out("instagram"); instagram_lookup(u, s); _flush_output()

        elif choice == "4":
            q = console.input("[magenta]  Email / phone / username: [/magenta]").strip()
            qt= console.input("[dim]  Type (email/phone/username): [/dim]").strip() or "email"
            if q: ask_out("ig_find"); instagram_find_by(q, qt); _flush_output()

        elif choice == "5":
            u = console.input("[yellow]  Username: [/yellow]").strip()
            if u: ask_out("hunt_all"); username_hunt(u, "all"); _flush_output()

        elif choice == "6":
            u = console.input("[yellow]  Username: [/yellow]").strip()
            if u: ask_out("hunt_iran"); username_hunt(u, "iran"); _flush_output()

        elif choice == "7":
            u = console.input("[yellow]  Username: [/yellow]").strip()
            if u: ask_out("hunt_israel"); username_hunt(u, "israel"); _flush_output()

        elif choice == "8":
            u = console.input("[yellow]  Username: [/yellow]").strip()
            if u: ask_out("hunt_global"); username_hunt(u, "global"); _flush_output()

        elif choice == "9":
            q = console.input("[red]  Email / username / hash: [/red]").strip()
            if q: ask_out("breach"); breach_check(q); _flush_output()

        elif choice == "10":
            q = console.input("[blue]  Query: [/blue]").strip()
            if q: ask_out("web"); web_search(q); _flush_output()

        elif choice == "11":
            tgt = console.input("[red]  IP or Domain: [/red]").strip()
            if tgt: ask_out("ip"); ip_lookup(tgt); _flush_output()

        elif choice == "12":
            tgt = console.input("[red]  Target IP or domain: [/red]").strip()
            if tgt:
                console.print("  Scan types: basic / full / stealth / udp / vuln / http / ssl / smb")
                stype = console.input("  Scan type [basic]: ").strip() or "basic"
                ask_out("nmap")
                nmap_scan(tgt, stype)
                _flush_output()
            console.print()
            console.print("  [dim]Show Nmap guide? (y/N)[/dim]", end=" ")
            if input().strip().lower() == "y": nmap_help()

        elif choice == "13":
            fp = console.input("[cyan]  File path: [/cyan]").strip()
            if fp: ask_out("metadata"); metadata_extract(fp); _flush_output()

        elif choice == "14":
            addr = console.input("[yellow]  Wallet address: [/yellow]").strip()
            if addr: ask_out("crypto"); crypto_lookup(addr); _flush_output()

        elif choice == "15":
            u = console.input("[cyan]  Telegram username (no @): [/cyan]").strip()
            if u: ask_out("telegram"); telegram_lookup(u); _flush_output()

        elif choice == "16":
            em = console.input("[magenta]  Email: [/magenta]").strip()
            if em: ask_out("email"); email_osint(em); _flush_output()

        elif choice == "17":
            url = console.input("[red]  URL: [/red]").strip()
            if url:
                tor   = console.input("[dim]  Tor? (y/N): [/dim]").strip().lower() == "y"
                dep   = console.input("[dim]  Depth [1]: [/dim]").strip()
                depth = int(dep) if dep.isdigit() else 1
                ask_out("crawl")
                crawl_url(url, tor, depth=depth)
                _flush_output()

        elif choice == "18":
            v2ray_manager()

        elif choice == "19":
            ask_out("tools_help"); tools_help(); _flush_output()

        elif choice == "20":
            gov_tools_menu()

        elif choice == "21":
            tgt = console.input("[bold magenta]  Target (email/phone/username/IP/domain/crypto): [/bold magenta]").strip()
            if tgt: ask_out("fun"); let_have_fun(tgt); _flush_output()

        elif choice == "?":
            _show_help()

        elif choice == "0":
            console.print("[dim]  Goodbye. — VYAS OSINT | Mr.GB @imxnito @imxnito666[/dim]")
            sys.exit(0)

        else:
            console.print("[red]  Invalid. Enter 0–21 or ?[/red]")


def _show_help() -> None:
    console.print(Panel("[bold]VYAS OSINT — Usage Guide[/bold]", box=box.ROUNDED))
    help_text = [
        ("Phone (single)",  "Select 1 → enter number with country code: +98912xxxxxxx"),
        ("Phone (bulk)",    "Select 2 → create a .txt file, one number per line, up to 1000"),
        ("Instagram",       "Select 3 → enter username WITHOUT @"),
        ("IG by email",     "Select 4 → enter email/phone, select type"),
        ("Username Hunt",   "Select 5–8 → enter username, picks all/iran/israel/global"),
        ("Breach Search",   "Select 9 → enter email to check HaveIBeenPwned + DeHashed"),
        ("Web Search",      "Select 10 → enter any query, dorks + paste + Ahmia + GitHub"),
        ("IP/Domain",       "Select 11 → enter IP like 8.8.8.8 or domain like example.com"),
        ("Nmap",            "Select 12 → enter target IP, choose scan type (basic/full/vuln...)"),
        ("Metadata",        "Select 13 → enter full path to image/audio/pdf file"),
        ("Crypto",          "Select 14 → enter BTC/ETH/LTC/DOGE wallet address"),
        ("Telegram",        "Select 15 → enter username WITHOUT @"),
        ("Email OSINT",     "Select 16 → enter full email address"),
        ("Crawler",         "Select 17 → enter full URL with https://"),
        ("V2Ray",           "Select 18 → paste vmess:// or vless:// links"),
        ("Tool Guides",     "Select 19 → step-by-step for Nmap, Hydra, VOIP, Shodan..."),
        ("Gov Tools",       "Select 20 → requires second passkey — advanced tools (Wifite, deep Hydra, Shodan, etc.)"),
        ("Let Have Fun",    "Select 21 → enter ANY target, runs all applicable modules"),
        ("Output format",   "Each module asks: 1=terminal  2=save to .txt file"),
    ]
    t = Table(box=box.SIMPLE_HEAVY, show_header=True, header_style="bold cyan")
    t.add_column("Module",       style="bold white", width=18)
    t.add_column("How to use",   style="white")
    for name, desc in help_text:
        t.add_row(name, desc)
    console.print(t)


def main() -> None:
    _auth()
    check_deps()
    print_banner()

    parser = argparse.ArgumentParser(
        prog="osint.py",
        description="VYAS OSINT v2.0.0 — Mr.GB (@imxnito)",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    sub = parser.add_subparsers(dest="cmd", required=False)
    sub.add_parser("phone",    help="Phone lookup").add_argument("number")
    p = sub.add_parser("bulk", help="Bulk phone"); p.add_argument("file")
    p = sub.add_parser("ig",   help="Instagram");  p.add_argument("username"); p.add_argument("--session",default=None)
    p = sub.add_parser("hunt", help="Username hunt"); p.add_argument("username"); p.add_argument("--mode",default="all")
    sub.add_parser("breach",   help="Breach check").add_argument("query")
    sub.add_parser("web",      help="Web search").add_argument("query")
    sub.add_parser("ip",       help="IP/Domain").add_argument("target")
    p = sub.add_parser("nmap", help="Nmap scan"); p.add_argument("target"); p.add_argument("--type",default="basic",dest="stype")
    sub.add_parser("meta",     help="Metadata").add_argument("file")
    sub.add_parser("crypto",   help="Crypto wallet").add_argument("address")
    p = sub.add_parser("tg",   help="Telegram"); p.add_argument("username")
    sub.add_parser("email",    help="Email OSINT").add_argument("email")
    p = sub.add_parser("crawl",help="URL crawler"); p.add_argument("url"); p.add_argument("--tor",action="store_true"); p.add_argument("--depth",default=1,type=int)
    sub.add_parser("fun",      help="Let have fun").add_argument("target")

    args = parser.parse_args()
    if args.cmd is None:
        _interactive_menu(); return

    cmd = args.cmd
    if   cmd=="phone":  phone_lookup(args.number)
    elif cmd=="bulk":   phone_bulk(args.file)
    elif cmd=="ig":     instagram_lookup(args.username, args.session)
    elif cmd=="hunt":   username_hunt(args.username, args.mode)
    elif cmd=="breach": breach_check(args.query)
    elif cmd=="web":    web_search(args.query)
    elif cmd=="ip":     ip_lookup(args.target)
    elif cmd=="nmap":   nmap_scan(args.target, args.stype)
    elif cmd=="meta":   metadata_extract(args.file)
    elif cmd=="crypto": crypto_lookup(args.address)
    elif cmd=="tg":     telegram_lookup(args.username)
    elif cmd=="email":  email_osint(args.email)
    elif cmd=="crawl":  crawl_url(args.url, args.tor, depth=args.depth)
    elif cmd=="fun":    let_have_fun(args.target)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[dim]  Interrupted — VYAS OSINT | @imxnito | @imxnito666[/dim]")
        sys.exit(0)
