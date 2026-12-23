"""Unit tests for BroDOS."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

SRC_PATH = Path(__file__).resolve().parent.parent / "src" / "brodos"


def load_brodos():
    loader = importlib.machinery.SourceFileLoader("brodos_mod", str(SRC_PATH))
    spec = importlib.util.spec_from_loader("brodos_mod", loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    loader.exec_module(mod)
    return mod


brodos = load_brodos()


class TestExecutableRankingAndScanner(unittest.TestCase):
    def test_mario_beats_setup_and_dos4gw(self) -> None:
        ranked = brodos.rank_executables(
            "Mario",
            ["SETUP.EXE", "DOS4GW.EXE", "INSTALL.EXE", "MARIO.EXE", "README.BAT"],
        )
        self.assertEqual(ranked[0], "MARIO.EXE")
        self.assertNotIn(ranked[0], {"SETUP.EXE", "DOS4GW.EXE", "INSTALL.EXE"})

    def test_doom_beats_setup_and_sersetup(self) -> None:
        ranked = brodos.rank_executables(
            "Doom",
            ["SETUP.EXE", "SERSETUP.EXE", "IPXSETUP.EXE", "DOOM.EXE", "DM.EXE"],
        )
        self.assertEqual(ranked[0], "DOOM.EXE")

    def test_scan_games_dir_top_and_nested(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Standard game with multiple exes
            mario = root / "Mario"
            mario.mkdir()
            (mario / "SETUP.EXE").write_bytes(b"")
            (mario / "MARIO.EXE").write_bytes(b"")

            # Nested executable 1 level deep
            prince = root / "Prince_of_Persia"
            (prince / "bin").mkdir(parents=True)
            (prince / "bin" / "PRINCE.EXE").write_bytes(b"")

            # Empty folder and hidden folder should be ignored
            (root / "EmptyFolder").mkdir()
            hidden = root / ".hidden"
            hidden.mkdir()
            (hidden / "GAME.EXE").write_bytes(b"")

            games = brodos.scan_games_dir(root)
            self.assertEqual([g.game_id for g in games], ["Mario", "Prince_of_Persia"])
            self.assertEqual(games[0].default_exe, "MARIO.EXE")
            self.assertEqual(games[0].executables, ("MARIO.EXE", "SETUP.EXE"))
            self.assertEqual(games[1].name, "Prince of Persia")
            self.assertEqual(games[1].default_exe, "bin/PRINCE.EXE")

    def test_missing_games_dir_returns_empty(self) -> None:
        self.assertEqual(brodos.scan_games_dir(Path("/nonexistent/brodos/path")), [])


class TestConfigPersistence(unittest.TestCase):
    def test_roundtrip_and_game_prefs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg = brodos.load_config(cfg_path)
            self.assertEqual(cfg["theme"], "dark")
            self.assertEqual(cfg["lang"], "en")

            cfg["theme"] = "winter"
            cfg["lang"] = "de"
            cfg["games_dir"] = "/tmp/dos"
            brodos.set_game_prefs(cfg, "Mario", speed="max", fullscreen=True, exe="MARIO.EXE")
            brodos.save_config(cfg, cfg_path)

            reloaded = brodos.load_config(cfg_path)
            self.assertEqual(reloaded["theme"], "winter")
            self.assertEqual(reloaded["lang"], "de")
            self.assertEqual(reloaded["games_dir"], "/tmp/dos")

            entry = brodos.GameEntry(
                game_id="Mario",
                name="Mario",
                path=Path("/tmp/dos/Mario"),
                executables=("MARIO.EXE", "SETUP.EXE"),
                default_exe="MARIO.EXE",
            )
            prefs = brodos.get_game_prefs(reloaded, entry)
            self.assertEqual(prefs, {"speed": "max", "fullscreen": True, "exe": "MARIO.EXE"})

    def test_corrupt_config_falls_back_to_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg_path.write_text("{broken json", encoding="utf-8")
            cfg = brodos.load_config(cfg_path)
            self.assertEqual(cfg["theme"], "dark")
            self.assertEqual(cfg["lang"], "en")


class TestDosboxEngine(unittest.TestCase):
    def test_build_dosbox_conf_presets(self) -> None:
        conf_fast = brodos.build_dosbox_conf(speed="fast", fullscreen=False)
        self.assertIn("fullscreen=false", conf_fast)
        self.assertIn("output=openglnb", conf_fast)
        self.assertIn("windowresolution=1280x960", conf_fast)
        self.assertIn("aspect=true", conf_fast)
        self.assertIn("cycles=fixed 12000", conf_fast)

        conf_classic = brodos.build_dosbox_conf(speed="classic", fullscreen=True)
        self.assertIn("fullscreen=true", conf_classic)
        self.assertIn("cycles=fixed 3000", conf_classic)

        conf_max = brodos.build_dosbox_conf(speed="max", fullscreen=False)
        self.assertIn("cycles=max", conf_max)

    def test_build_dosbox_command_top_and_nested(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            game_dir = Path(tmp) / "Mario"
            game_dir.mkdir()
            conf_path = Path(tmp) / "brodos-Mario.conf"

            cmd = brodos.build_dosbox_command("/usr/bin/dosbox", conf_path, game_dir, "MARIO.EXE")
            self.assertEqual(cmd[0], "/usr/bin/dosbox")
            self.assertIn("-conf", cmd)
            self.assertIn(f'mount c "{game_dir.resolve()}"', cmd)
            self.assertIn("MARIO.EXE", cmd)
            self.assertEqual(cmd[-1], "exit")

            nested_cmd = brodos.build_dosbox_command("/usr/bin/dosbox", conf_path, game_dir, "bin/GAME.EXE")
            self.assertIn('cd "bin"', nested_cmd)
            self.assertIn("GAME.EXE", nested_cmd)

    def test_find_dosbox_binary(self) -> None:
        self.assertEqual(
            brodos.find_dosbox_binary(lambda name: "/usr/bin/dosbox" if name == "dosbox" else None),
            "/usr/bin/dosbox",
        )
        self.assertEqual(
            brodos.find_dosbox_binary(lambda name: f"/usr/bin/{name}"),
            "/usr/bin/dosbox-staging",
        )
        self.assertIsNone(brodos.find_dosbox_binary(lambda _name: None))

    def test_launch_game_invokes_popen_and_handles_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            game_dir = Path(tmp) / "Vlak"
            game_dir.mkdir()
            entry = brodos.GameEntry(
                game_id="Vlak",
                name="Vlak",
                path=game_dir,
                executables=("VLAK.EXE",),
                default_exe="VLAK.EXE",
            )
            ok, err = brodos.launch_game(entry, which_fn=lambda _n: None)
            self.assertFalse(ok)
            self.assertEqual(err, "missing")

            captured: list[list[str]] = []

            def fake_popen(cmd, **_kwargs):
                captured.append(cmd)
                return None

            ok2, err2 = brodos.launch_game(
                entry,
                speed="fast",
                fullscreen=True,
                which_fn=lambda n: "/usr/bin/dosbox" if n == "dosbox" else None,
                popen_fn=fake_popen,
                temp_dir=Path(tmp),
            )
            self.assertTrue(ok2)
            self.assertEqual(err2, "")
            self.assertEqual(len(captured), 1)
            self.assertEqual(captured[0][0], "/usr/bin/dosbox")
            self.assertTrue((Path(tmp) / "brodos-Vlak.conf").exists())


class TestTranslations(unittest.TestCase):
    def test_en_and_de_keys_match(self) -> None:
        en_keys = set(brodos.TRANSLATIONS["en"].keys())
        de_keys = set(brodos.TRANSLATIONS["de"].keys())
        self.assertEqual(en_keys, de_keys)
        self.assertEqual(brodos.tr("de", "play"), "Spielen")
        self.assertEqual(brodos.tr("de", "fullscreen"), "Vollbild")
        self.assertEqual(brodos.tr("de", "speed"), "Geschwindigkeit")
        self.assertEqual(brodos.format_games_count("en", 1), "1 game")
        self.assertEqual(brodos.format_games_count("de", 1), "1 Spiel")
        self.assertEqual(brodos.format_games_count("de", 4), "4 Spiele")


if __name__ == "__main__":
    unittest.main()
