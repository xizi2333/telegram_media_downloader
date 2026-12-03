
<h1 align="center">电报资源下载</h1>

<h3 align="center">
  <a href="./README.md">English</a>
</h3>

## 概述

> 支持两种默认运行

* 机器人运行，从机器人下发命令`下载`或者`转发`

* 作为一个一次性的下载工具下载

### 界面

#### 网页

> 运行后打开浏览器访问`localhost:5000`
> 如果是远程机器需要配置web_host: 0.0.0.0

### 机器人

> 使用机器人模式前需要配置 `bot_token`。

### 支持

| 类别         | 支持                                     |
| ------------ | ---------------------------------------- |
| 语言         | `Python 3.10`                             |
| 下载媒体类型 | 音频、文档、照片、视频、video_note、语音 |

## 安装

克隆仓库后进入项目目录，创建 Conda 环境：

```powershell
git clone https://github.com/xizi2333/telegram_media_downloader.git
cd telegram_media_downloader
conda env create -f environment.yml
conda activate telegram
```

## 下载、打包和上传

以下命令分别运行，通过本地文件衔接。打包支持任意普通文件，保留相对路径。输出目录须位于源目录之外且尚不存在。

```powershell
python media_downloader.py
python pack_files.py downloads --output packed
python pack_files.py downloads --output archives --compress
python pack_files.py downloads --output archives-and-folders --compress --keep-folders
python upload_files.py archives --chat "@your_channel" --zip-only
```

`--compress` 为每组创建独立 ZIP，校验全部归档后删除生成的分组副本。`--keep-folders` 保留分组副本。源文件不受影响。分组与上传文件的大小必须严格小于 2,000,000,000 字节，压缩模式计算 ZIP 开销。打包会报告分组数、下界和是否已证明组数最少。

上传接受单个文件或目录。从项目目录运行时，上传复用 `config.yaml` 和 `sessions/media_downloader.session`，需要用户账号有频道发帖权限。`--chat` 可以使用 `@username` 或数字聊天 ID。目录默认递归上传，加 `--zip-only` 仅上传 ZIP。收到发送未确认的报告时，先检查频道中是否已经收到该文件，再用单文件命令补发。
