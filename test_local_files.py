import asyncio
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock
from zipfile import ZipFile

from pack_files import pack, solve
from upload_files import channel_identifier, select_files, upload


class LocalFilesTest(unittest.TestCase):
    def test_search_improves_greedy_result(self):
        entries = [(Path(str(i)), size) for i, size in enumerate([6, 5, 3, 2, 2, 2])]
        groups, lower = solve(entries, 10, seconds=0)
        self.assertEqual((len(groups), lower), (3, 2))
        groups, lower = solve(entries, 10)
        self.assertEqual((len(groups), lower), (2, 2))

    def test_pack_modes_and_exclusive_limit(self):
        with TemporaryDirectory() as temp, redirect_stdout(StringIO()):
            root = Path(temp)
            source = root / "source"
            relative = Path("视频") / "clip.mp4"
            video = source / relative
            video.parent.mkdir(parents=True)
            video.write_bytes(b"a" * 100)
            (source / "notes.txt").write_bytes(b"text")
            for name, compress, keep in [
                ("folders", False, False),
                ("archive", True, False),
                ("both", True, True),
            ]:
                with self.subTest(mode=name):
                    output = root / name
                    pack(source, output, compress, keep, limit=800)
                    self.assertEqual(
                        (output / "part-001" / relative).exists(), not compress or keep
                    )
                    if compress:
                        zip_path = output / "part-001.zip"
                        with ZipFile(zip_path) as archive:
                            self.assertEqual(archive.read(relative.as_posix()), video.read_bytes())
                            self.assertEqual(archive.read("notes.txt"), b"text")
                        self.assertEqual(select_files(output, zip_only=True), [zip_path])
            with self.assertRaises(ValueError):
                pack(source, root / "limit", limit=100)
            with self.assertRaises(ValueError):
                pack(source, root / "headers", compress=True, limit=210)
            self.assertFalse((root / "limit").exists())
            self.assertFalse((root / "headers").exists())
            with self.assertRaises(ValueError):
                select_files(video, limit=100)
            self.assertEqual(select_files(video, limit=101), [video])
            self.assertEqual(video.read_bytes(), b"a" * 100)

    def test_upload_reports_partial_failure(self):
        with TemporaryDirectory() as temp, redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
            files = [Path(temp) / name for name in ["a.zip", "b.zip", "c.zip"]]
            for file in files:
                file.write_bytes(b"test")
            client = AsyncMock()
            client.get_chat.return_value = SimpleNamespace(
                id=-100123, type=SimpleNamespace(value="channel")
            )
            client.get_chat_member.return_value = SimpleNamespace(
                status=SimpleNamespace(value="administrator"),
                privileges=SimpleNamespace(can_post_messages=True),
            )
            client.send_document.side_effect = [SimpleNamespace(id=17), RuntimeError("test error")]
            result = asyncio.run(upload(client, files, channel_identifier("@example")))
            self.assertEqual(result, 1)
            client.get_chat.assert_awaited_once_with("@example")
            self.assertEqual(client.send_document.await_count, 2)
            client.send_document.assert_any_await(-100123, str(files[0]), force_document=True)
            self.assertIn("17", out.getvalue())
            self.assertIn("1/3", err.getvalue())
            self.assertIn("b.zip", err.getvalue())
            self.assertIn("c.zip", err.getvalue())
            client.get_chat_member.return_value.privileges.can_post_messages = False
            with self.assertRaises(ValueError):
                asyncio.run(upload(client, files, channel_identifier("-100123")))
            self.assertEqual(client.send_document.await_count, 2)
