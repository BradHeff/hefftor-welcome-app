# =================================================================
# =                  Author: Brad Heffernan                       =
# =================================================================
"""Software offered on the Software page, and the community links.

Every package in "packages" must exist in the official Arch repositories
or the HefftorLinux repositories. "icon" is an icon theme name; "image"
is the fallback picture in images/Tools.
"""

SOFTWARE = [
    ("Internet", [
        {"name": "Firefox", "about": "Fast, private web browser", "packages": ["firefox"],
         "icon": "firefox", "image": "firefox"},
        {"name": "Thunderbird", "about": "Email, calendar and contacts",
         "packages": ["thunderbird"], "icon": "thunderbird", "image": "thunderbird"},
        {"name": "Discord", "about": "Voice and text chat for communities",
         "packages": ["discord"], "icon": "discord", "image": "discord"},
        {"name": "Telegram", "about": "Messaging that syncs across your devices",
         "packages": ["telegram-desktop"], "icon": "org.telegram.desktop", "image": "telegram"},
        {"name": "FileZilla", "about": "Transfer files over FTP and SFTP",
         "packages": ["filezilla"], "icon": "filezilla", "image": "filezilla"},
    ]),
    ("Office and graphics", [
        {"name": "LibreOffice", "about": "Documents, spreadsheets and presentations",
         "packages": ["libreoffice-fresh"], "icon": "libreoffice-startcenter",
         "image": "libreoffiice"},
        {"name": "GIMP", "about": "Edit photos and create images",
         "packages": ["gimp"], "icon": "gimp", "image": "gimp"},
    ]),
    ("Music and video", [
        {"name": "Spotify", "about": "Stream music and podcasts",
         "packages": ["spotify-launcher"], "icon": ["spotify-launcher", "spotify"], "image": "spotify"},
        {"name": "mpv", "about": "A small, powerful video player",
         "packages": ["mpv"], "icon": "mpv", "image": "mpv"},
        {"name": "SMPlayer", "about": "Video player with a full interface",
         "packages": ["smplayer"], "icon": "smplayer", "image": "smplayer"},
    ]),
    ("Development", [
        {"name": "Code - OSS", "about": "The open source build of Visual Studio Code",
         "packages": ["code"], "icon": ["com.visualstudio.code.oss", "code"], "image": "code"},
    ]),
    ("Games", [
        {"name": "Steam", "about": "Thousands of games, many native to Linux",
         "packages": ["steam"], "icon": "steam", "image": "steam"},
        {"name": "Lutris", "about": "Play games from GOG, Epic and more",
         "packages": ["lutris"], "icon": "net.lutris.Lutris", "image": "lutris"},
        {"name": "SuperTuxKart", "about": "Kart racing with Tux and friends",
         "packages": ["supertuxkart"], "icon": "supertuxkart", "image": "supertuxcart"},
        {"name": "SuperTux", "about": "A classic side-scrolling platformer",
         "packages": ["supertux"], "icon": "supertux", "image": "supertux"},
    ]),
    ("System", [
        {"name": "Timeshift", "about": "System snapshots you can roll back to",
         "packages": ["timeshift"], "icon": "timeshift", "image": "timeshift"},
        {"name": "Winetricks", "about": "Helpers for running Windows programs with Wine",
         "packages": ["winetricks"], "icon": "winetricks", "image": "winetricks"},
    ]),
]

SOCIAL = [
    ("Discord", "Chat with the community and get help", "discord",
     "https://discord.gg/SZd4yng"),
    ("YouTube", "Videos, reviews and how-tos", "youtube",
     "https://www.youtube.com/c/bradheffernan"),
    ("GitHub", "Source code for HefftorLinux", "Octocat", "https://github.com/BradHeff"),
    ("Mastodon", "News and updates", "mastodon", "https://mastodon.online/@hefftorlinux"),
    ("Telegram", "News and chat", "tg", "https://t.me/hefftor_official"),
    ("Facebook", "News and updates", "facebook", "https://www.facebook.com/hefftorlinux"),
    ("Instagram", "Screenshots and news", "instagram", "https://www.instagram.com/hefftorlinux/"),
    ("Twitch", "Live streams", "twitch", "https://www.twitch.tv/bradheffernan"),
    ("X (Twitter)", "News and updates", "twitter", "https://twitter.com/hefftor"),
    ("LinkedIn", "HefftorLinux on LinkedIn", "linkedin",
     "https://www.linkedin.com/company/hefftorlinux"),
]

SUPPORT = [
    ("Website", "Downloads, news and documentation", "hefftorlinux", "https://hefftorlinux.com"),
    ("Patreon", "Support HefftorLinux every month", "patreon", "https://www.patreon.com/hefftor"),
    ("PayPal", "Make a one-off donation", "paypal", "https://www.paypal.me/heffserver"),
]
