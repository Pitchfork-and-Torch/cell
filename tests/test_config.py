import os
import unittest

import harness  # noqa: F401
from cell.config import load
from harness import SID, TOKEN, CellHomeCase


class TestConfig(CellHomeCase):
    def test_env_wins_from_number(self):
        self.write_twilio_config(from_number="+15125550100")
        os.environ["CELL_FROM"] = "+15125550111"
        cfg = load()
        self.assertEqual(cfg.from_number, "+15125550111")
        self.assertEqual(cfg.masked()["twilio_auth_token"], "set")
        self.assertNotIn(TOKEN, str(cfg.masked()))

    def test_create_false_missing_home(self):
        missing = self.home / "nope"
        os.environ["CELL_HOME"] = str(missing)
        cfg = load(create=False)
        self.assertFalse(cfg.config_path.is_file())
        self.assertEqual(cfg.provider, "twilio")

    def test_sid_mask(self):
        self.write_twilio_config()
        cfg = load()
        masked = cfg.masked()["twilio_account_sid"]
        self.assertIsNotNone(masked)
        self.assertIn("...", masked)
        self.assertNotEqual(masked, cfg.twilio_account_sid)

    def test_auto_confirm_env(self):
        self.write_twilio_config()
        os.environ["CELL_AUTO_CONFIRM"] = "1"
        cfg = load()
        self.assertTrue(cfg.auto_confirm)


    def test_init_fills_empty_from_number(self):
        from cell.config import write_init

        self.write_twilio_config(from_number="")
        # Empty from_number in file; env/arg should fill it without rewriting other keys.
        write_init(from_number="+15125550999")
        cfg_text = (self.home / "config.toml").read_text(encoding="utf-8")
        self.assertIn("from_number = \"+15125550999\"", cfg_text)
        self.assertIn("daily_sms_limit", cfg_text)

    def test_init_explicit_from_number_replaces(self):
        from cell.config import write_init

        self.write_twilio_config(from_number="+15125550100")
        write_init(from_number="+15125550999")
        cfg_text = (self.home / "config.toml").read_text(encoding="utf-8")
        self.assertIn("from_number = \"+15125550999\"", cfg_text)
        self.assertNotIn("from_number = \"+15125550100\"", cfg_text)

    def test_init_explicit_provider_replaces(self):
        from cell.config import write_init

        self.write_twilio_config(from_number="+15125550100")
        write_init(provider="telnyx", telnyx_api_key="KEY")
        cfg_text = (self.home / "config.toml").read_text(encoding="utf-8")
        self.assertIn('provider = "telnyx"', cfg_text)
        self.assertNotIn('provider = "twilio"', cfg_text)
        self.assertIn('from_number = "+15125550100"', cfg_text)
        cfg = load()
        self.assertEqual(cfg.telnyx_api_key, "KEY")
        self.assertEqual(cfg.twilio_account_sid, SID)
        self.assertEqual(cfg.twilio_auth_token, TOKEN)

    def test_init_omitted_provider_keeps_existing(self):
        from cell.config import write_init

        self.write_twilio_config(from_number="+15125550100")
        write_init(from_number="+15125550999")
        cfg_text = (self.home / "config.toml").read_text(encoding="utf-8")
        self.assertIn('provider = "twilio"', cfg_text)
        self.assertIn('from_number = "+15125550999"', cfg_text)

    def test_telnyx_public_key_is_not_the_api_key(self):
        (self.home / "config.toml").write_text('provider = "telnyx"\n', encoding="utf-8")
        (self.home / "secrets.toml").write_text(
            "\n".join(
                [
                    'twilio_account_sid = ""',
                    'twilio_auth_token = ""',
                    'telnyx_api_key = "KEY0187example"',
                    'telnyx_public_key = "cHVibGlj"',
                    "",
                ]
            ),
            encoding="utf-8",
        )
        cfg = load()
        self.assertEqual(cfg.telnyx_api_key, "KEY0187example")
        self.assertEqual(cfg.telnyx_public_key, "cHVibGlj")
        self.assertEqual(cfg.masked()["telnyx_api_key"], "set")
        self.assertEqual(cfg.masked()["telnyx_public_key"], "set")
        self.assertNotIn("KEY0187example", str(cfg.masked()))
        self.assertNotIn("cHVibGlj", str(cfg.masked()))

    def test_telnyx_public_key_env_does_not_replace_api_key(self):
        self.write_twilio_config()
        os.environ["TELNYX_API_KEY"] = "KEY0187example"
        os.environ["TELNYX_PUBLIC_KEY"] = "ZW52"
        cfg = load()
        self.assertEqual(cfg.telnyx_api_key, "KEY0187example")
        self.assertEqual(cfg.telnyx_public_key, "ZW52")

    def test_reinit_keeps_existing_public_key(self):
        from cell.config import write_init

        self.write_twilio_config()
        (self.home / "secrets.toml").write_text(
            "\n".join(
                [
                    'twilio_account_sid = "ACaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"',
                    'twilio_auth_token = "unit-test-only-token-zz"',
                    'telnyx_api_key = "KEY0187example"',
                    'telnyx_public_key = "cHVibGlj"',
                    "",
                ]
            ),
            encoding="utf-8",
        )
        write_init(from_number="+15125550999")
        cfg = load()
        self.assertEqual(cfg.twilio_account_sid, "ACaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
        self.assertEqual(cfg.twilio_auth_token, "unit-test-only-token-zz")
        self.assertEqual(cfg.telnyx_api_key, "KEY0187example")
        self.assertEqual(cfg.telnyx_public_key, "cHVibGlj")
        self.assertNotIn("cHVibGlj", str(cfg.masked()))
        self.assertNotIn("unit-test-only-token-zz", str(cfg.masked()))
        self.assertNotIn("KEY0187example", str(cfg.masked()))


if __name__ == "__main__":
    unittest.main()
