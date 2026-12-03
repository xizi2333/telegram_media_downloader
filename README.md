
<h1 align="center">Telegram Media Downloader</h1>

<h3 align="center">
  <a href="./README_CN.md">中文</a>
</h3>

## Overview

> Support two default running

* The robot is running, and the command `download` or `forward` is issued from the robot

* Download as a one-time download tool

### UI

#### Web page

> After running, open a browser and visit `localhost:5000`
> If it is a remote machine, you need to configure web_host: 0.0.0.0

### Robot

> Need to configure `bot_token` before using the robot mode.

### Support

| Category             | Support                                          |
| -------------------- | ------------------------------------------------ |
| Language             | `Python 3.10`                                    |
| Download media types | audio, document, photo, video, video_note, voice |

## Installation

After cloning this repository, enter its directory and create the Conda environment:

```powershell
git clone https://github.com/xizi2333/telegram_media_downloader.git
cd telegram_media_downloader
conda env create -f environment.yml
conda activate telegram
```

## Download, Pack, and Upload

Run these commands independently. They pass files between steps through local directories. Packing supports any regular file and preserves relative paths. The output directory must be outside the source directory and must not already exist.

```powershell
python media_downloader.py
python pack_files.py downloads --output packed
python pack_files.py downloads --output archives --compress
python pack_files.py downloads --output archives-and-folders --compress --keep-folders
python upload_files.py archives --chat "@your_channel" --zip-only
```

`--compress` creates a separate ZIP for each group and removes the generated group copies after verifying all archives. Add `--keep-folders` to retain those copies. Source files are preserved. Each group and each upload must be strictly smaller than 2,000,000,000 bytes. ZIP overhead counts toward the limit. The packing command reports the group count, its lower bound, and whether the count is proven minimal.

The upload command accepts a file or directory. Run it from the project directory to use `config.yaml` and `sessions/media_downloader.session`. The account needs permission to post to the channel. Pass an `@username` or a numeric chat ID to `--chat`. Directory uploads are recursive, and `--zip-only` restricts uploads to ZIP files. If a send is unconfirmed, check whether the channel received the file before retrying it individually.
