#!/usr/bin/env python3
"""Static regression contract; firmware recovery still needs a device test."""
from pathlib import Path
import unittest

SOURCE = (Path(__file__).resolve().parents[1] / "drivers/power/supply/qti_battery_charger.c").read_text()


def section(start, end):
    return SOURCE.split(start, 1)[1].split(end, 1)[0]


class BypassUnplugRecoveryTest(unittest.TestCase):
    def test_unplug_retains_pending_restore_and_reconnect_schedules_it(self):
        usb = section("static void battery_chg_update_usb_type_work(",
                      "static void battery_chg_check_status_work(")
        self.assertIn("bypass_restore_pending = bcdev->bypass_saved_valid", usb)
        self.assertIn("bypass_build_revert(bcdev)", usb)
        self.assertIn("schedule_delayed_work(&bcdev->bypass_charging_work", usb)
        self.assertIn("charger removed, restore pending", usb)

    def test_pending_restore_blocks_competing_charger_owners(self):
        self.assertIn("bypass_restore_pending", section("static ssize_t charge_control_en_store(",
                           "static ssize_t charge_control_en_show("))
        self.assertIn("bypass_restore_pending", section("static ssize_t fastcharge_enable_store(",
                           "static ssize_t fastcharge_enable_show("))
        self.assertIn("bypass_restore_pending", section("static ssize_t bypass_charging_enable_store(",
                           "static ssize_t bypass_charging_enable_show("))

    def test_restore_verifies_scene_and_clears_pending_only_on_success(self):
        worker = section("static void bypass_charging_work_fn(",
                         "static const struct bypass_mode")
        self.assertIn("bypass_restore_pending = false", worker)
        self.assertIn("XM_PROP_SMART_CHG", worker)
        self.assertIn("XM_PROP_SPORT_MODE", worker)
        self.assertIn("pst->prop[XM_PROP_SMART_CHG] != saved_smart", worker)
        self.assertIn("SMART_CHG_SCENE_NORMAL", worker)
        self.assertIn("if (bypass_usb_online(bcdev) != 1)", worker)
        self.assertIn("pst->prop[XM_PROP_SPORT_MODE] != saved_sport", worker)
        self.assertIn("PMIC_GLINK_STATE_UP", worker)
        revert = section("static void bypass_build_revert(struct battery_chg_dev *bcdev)\n{",
                         "static int bypass_usb_online(struct battery_chg_dev *bcdev)\n{")
        self.assertIn("bypass_saved_smart_chg", revert)
        self.assertIn("bypass_saved_sport_mode", revert)

    def test_glink_down_does_not_masquerade_as_live_usb(self):
        check = section("static int bypass_usb_online(struct battery_chg_dev *bcdev)\n{",
                        "static void bypass_charging_work_fn(")
        self.assertIn("atomic_read(&bcdev->state) != PMIC_GLINK_STATE_UP", check)


if __name__ == "__main__":
    unittest.main()
