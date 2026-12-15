#!/usr/bin/env python3
"""Rebuild template/BlueIsland-Server-prism.zip (a Prism Launcher instance).

The archive contains a MultiMC/Prism instance with the two packwiz installer
jars and a pre-launch command. Importing the zip once is the only manual step
players need; every launch then syncs the pack from GitHub Pages.
"""

from __future__ import annotations

import argparse
import io
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK_URL = "https://hybrizat.github.io/BlueIsland-Server/pack.toml"
BOOTSTRAP_VERSION = "v0.0.3"
INSTALLER_VERSION = "v0.5.14"
BOOTSTRAP_URL = f"https://github.com/packwiz/packwiz-installer-bootstrap/releases/download/{BOOTSTRAP_VERSION}/packwiz-installer-bootstrap.jar"
INSTALLER_URL = f"https://github.com/packwiz/packwiz-installer/releases/download/{INSTALLER_VERSION}/packwiz-installer.jar"

INSTANCE_CFG = f"""[General]
ConfigVersion=1.2
InstanceType=OneSix
JoinServerOnLaunch=false
ManagedPack=false
OverrideCommands=true
OverrideConsole=false
OverrideEnv=false
PreLaunchCommand="$INST_JAVA" -jar packwiz-installer-bootstrap.jar --bootstrap-no-update --bootstrap-main-jar packwiz-installer.jar -s client {PACK_URL}
WrapperCommand=
iconKey=default
name=BlueIsland-Server
notes=BlueIsland-Server - 1.21.1 NeoForge 21.1.219. Mods sync automatically on launch.
"""

MMC_PACK = """{
    "components": [
        {
            "important": true,
            "uid": "net.minecraft",
            "version": "1.21.1"
        },
        {
            "uid": "net.neoforged",
            "version": "21.1.219"
        }
    ],
    "formatVersion": 1
}
"""


def download(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "blueisland-server-template/1.0"})
    with urllib.request.urlopen(req, timeout=120) as response:
        return response.read()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(ROOT / "template" / "BlueIsland-Server-prism.zip"))
    parser.add_argument("--bootstrap-jar", help="reuse a local bootstrap jar instead of downloading")
    parser.add_argument("--installer-jar", help="reuse a local installer jar instead of downloading")
    args = parser.parse_args()

    bootstrap = Path(args.bootstrap_jar).read_bytes() if args.bootstrap_jar else download(BOOTSTRAP_URL)
    installer = Path(args.installer_jar).read_bytes() if args.installer_jar else download(INSTALLER_URL)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("BlueIsland-Server/instance.cfg", INSTANCE_CFG)
        zf.writestr("BlueIsland-Server/mmc-pack.json", MMC_PACK)
        zf.writestr("BlueIsland-Server/.minecraft/packwiz-installer-bootstrap.jar", bootstrap)
        zf.writestr("BlueIsland-Server/.minecraft/packwiz-installer.jar", installer)
    print(f"wrote {output} ({output.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
