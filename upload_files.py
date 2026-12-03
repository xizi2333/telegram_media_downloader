"""Send local files to a Telegram channel using the downloader's user session."""

import argparse
import asyncio
from pathlib import Path
import sys

from utils.local_files import SIZE_LIMIT, configure_cli_output, regular_files


def select_files(path, zip_only=False, limit=SIZE_LIMIT):
    files = regular_files(path)
    if zip_only:
        files = [file for file in files if file.suffix.lower() == ".zip"]
    if not files:
        raise ValueError("没有符合条件的上传文件")
    invalid = []
    for file in files:
        size = file.stat().st_size
        if size == 0 or size >= limit:
            invalid.append(f"{file}（{size} 字节）")
    if invalid:
        raise ValueError(
            f"上传文件大小必须大于 0 且小于 {limit} 字节：\n" + "\n".join(invalid)
        )
    return files


def channel_identifier(value):
    if value.startswith("@") and len(value) > 1:
        return value
    try:
        return int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("频道必须是 @username 或数字聊天 ID") from None


def create_client():
    from yaml import safe_load

    from module.pyrogram_extension import HookClient

    with Path("config.yaml").open(encoding="utf-8") as stream:
        config = safe_load(stream)
    if not isinstance(config, dict) or not config.get("api_id") or not config.get("api_hash"):
        raise ValueError("config.yaml 必须包含 api_id 和 api_hash")
    sessions = Path("sessions").absolute()
    sessions.mkdir(exist_ok=True)
    return HookClient(
        "media_downloader",
        api_id=config["api_id"],
        api_hash=config["api_hash"],
        proxy=config.get("proxy") or {},
        workdir=str(sessions),
        start_timeout=int(config.get("start_timeout", 60)),
        request_timeout=int(config.get("request_timeout", 60)),
        no_updates=True,
        hide_password=True,
    )


async def upload(client, files, channel):
    async with client:
        chat = await client.get_chat(channel)
        if chat.type.value != "channel":
            raise ValueError("目标必须是 Telegram 频道")
        member = await client.get_chat_member(chat.id, "me")
        if member.status.value != "owner" and not (
            member.status.value == "administrator"
            and member.privileges
            and member.privileges.can_post_messages
        ):
            raise ValueError("当前账号没有在目标频道发帖的权限")

        for index, file in enumerate(files):
            try:
                size = file.stat().st_size
                if size == 0 or size >= SIZE_LIMIT:
                    raise ValueError(f"文件大小已变化：{size} 字节")
                message = await client.send_document(chat.id, str(file), force_document=True)
                if message is None:
                    raise RuntimeError("客户端未返回发送结果")
            except (Exception, asyncio.CancelledError) as error:
                print(f"已确认发送 {index}/{len(files)} 个文件", file=sys.stderr)
                print(f"发送未确认：{file}（{error}）", file=sys.stderr)
                for pending in files[index + 1:]:
                    print(f"待发送：{pending}", file=sys.stderr)
                return 1
            print(f"已发送：{file}（消息 ID {message.id}）", flush=True)
    return 0


async def run_upload(files, channel):
    return await upload(create_client(), files, channel)


def main():
    parser = argparse.ArgumentParser(description="将本地文件发送到 Telegram 频道")
    parser.add_argument("path", type=Path)
    parser.add_argument("--chat", type=channel_identifier, required=True)
    parser.add_argument("--zip-only", action="store_true")
    args = parser.parse_args()
    try:
        files = select_files(args.path.absolute(), args.zip_only)
        return asyncio.run(run_upload(files, args.chat))
    except KeyboardInterrupt:
        return 130
    except Exception as error:
        print(f"上传失败：{error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    configure_cli_output()
    raise SystemExit(main())
