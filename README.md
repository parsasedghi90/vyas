# VYAS OSINT v1.0.2

```
  ██╗   ██╗██╗   ██╗ █████╗ ███████╗
  ██║   ██║╚██╗ ██╔╝██╔══██╗██╔════╝
  ██║   ██║ ╚████╔╝ ███████║███████╗
  ╚██╗ ██╔╝  ╚██╔╝  ██╔══██║╚════██║
   ╚████╔╝    ██║   ██║  ██║███████║
    ╚═══╝     ╚═╝   ╚═╝  ╚═╝╚══════╝
```

**Developer:** Mr.GB | **Telegram:** @imxnito | **Email:** parsasedghi90@gmail.com
**Get helped by rami & v1ksil** | 

> 🔑 Protected by passkey. See `pass.txt` for access info.

---

## Modules

| # | Module | Description |
|---|--------|-------------|
| 1  | 📞 Phone Lookup (single) | Country, carrier, timezone, type, validity |
| 2  | 📞 Phone Bulk | Process up to 1000 numbers from a file |
| 3  | 📸 Instagram OSINT | Full profile, posts, business data |
| 4  | 🔍 Username Hunt (All) | 80+ global + Iranian + international platforms |
| 5  | 🔍 Username Hunt (Iran) | Iranian platforms only |
| 6  | 🔍 Username Hunt (Global) | Major global platforms |
| 7  | 🌐 Web/Email/Username Search | Dorks, paste sites, Ahmia, GitHub, HackerNews |
| 8  | 🕷 URL Crawler | robots.txt, .git, emails, BTC, links |
| 9  | 🌐 IP & Domain Intel | GeoIP, DNS, WHOIS, crt.sh, port scan |
| 10 | 🔬 Metadata Extractor | EXIF/GPS from images, audio tags, PDF meta |
| 11 | ₿ Crypto Wallet | BTC/ETH/LTC/DOGE balance, tx count |
| 12 | ✈ Telegram Lookup | Public profile scrape from t.me |
| 13 | 📧 Email OSINT | MX, Gravatar, dorks, account hunt |

---

## Install

```bash
# Termux
pkg update && pkg install python git -y
pip install -r requirements.txt

# Linux
chmod +x install.sh && ./install.sh
```

---

## Usage

```bash
python3 osint.py                          # interactive menu
python3 osint.py phone +98912xxxxxxx
python3 osint.py bulk numbers.txt
python3 osint.py ig username
python3 osint.py hunt username --mode all
python3 osint.py hunt username --mode iran
python3 osint.py web johndoe
python3 osint.py ip 8.8.8.8
python3 osint.py ip example.com
python3 osint.py meta photo.jpg
python3 osint.py crypto 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa
python3 osint.py telegram username
python3 osint.py email user@example.com
python3 osint.py crawl https://example.com --depth 2
```

---

## Platforms (Username Hunt — 80+)

**Global (45):** Instagram, Twitter/X, Facebook, TikTok, Snapchat, Pinterest, Tumblr, Reddit,
LinkedIn, Telegram, YouTube, Twitch, Vimeo, Dailymotion, Rumble, SoundCloud, Spotify, Bandcamp,
Mixcloud, GitHub, GitLab, Codepen, Replit, Dev.to, HackerNews, Keybase, Medium, WordPress,
Blogger, Substack, Flickr, VK, Patreon, Steam, Xbox, PSN, Behance, Dribbble,
ProductHunt, AngelList, Crunchbase, About.me, Gravatar

**Iranian (21):** Aparat, Filimo, Namasha, Telewebion, Virgool, Blogfa, ParsiBlog, Blogsky,
Digikala, Cafebazaar, Myket, Divar, Sheypoor, Snapp, Rubika, Eitaa, Bale, Gap, Soroush,
iGap, Namnak, Ninisite, Chetor, Hidoctor, Tebna

**International+ (17):** Weibo, WeChat, Line, KakaoTalk, Zalo, Odnoklassniki, Taringa,
Skyrock, Mixi, Minds, MeWe, Gab, Parler, Mastodon, Diaspora, Ello, Vero

---

## Disclaimer

Public information only. Respect local laws.
