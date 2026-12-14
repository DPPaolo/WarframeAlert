# coding=utf-8
import json
import sys
import time
from unittest.mock import patch

from PyQt6 import QtWidgets

from warframeAlert.components.common.SpecialAlert import create_alert
from warframeAlert.components.widget.AlertWidget import AlertWidget
from warframeAlert.services.notificationService import NotificationService
from warframeAlert.services.optionHandlerService import OptionsHandler
from warframeAlert.utils.warframeUtils import parse_reward

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)


def create_date(seconds_from_now: int) -> dict:
    return {'$date': {'$numberLong': str((int(time.time()) + seconds_from_now) * 1000)}}


def create_data(alert_id: str, seconds: int = 3600, **mission) -> dict:
    info = {'location': 'SolNode79', 'missionType': 'MT_DEFENSE', 'faction': 'FC_GRINEER', 'difficulty': 1,
            'missionReward': {'credits': 100}, 'levelOverride': '/Lotus/Levels/Proc/Grineer/GrineerForestDefense',
            'enemySpec': '/Lotus/EnemySpecs/Grineer', 'minEnemyLevel': 10, 'maxEnemyLevel': 15}
    info.update(mission)
    return {'_id': {'$oid': alert_id}, 'Activation': create_date(-60), 'Expiry': create_date(seconds),
            'MissionInfo': info}


def get_ids(widget: AlertWidget) -> list:
    return [alert.get_alert_id() for alert in widget.alerts['Alerts']]


class TestAlertWidget():

    def setup_method(self) -> None:
        OptionsHandler.set_during_init(True)

    def test_update_removes_old_and_keeps_order(self) -> None:
        widget = AlertWidget()
        widget.parse_alert_data([create_data("1"), create_data("2")])
        second = widget.alerts['Alerts'][1]
        widget.parse_alert_data([create_data("2"), create_data("3")])
        assert get_ids(widget) == ["2", "3"]
        assert widget.alerts['Alerts'][0] is second
        assert widget.alertGrid.itemAtPosition(1, 0).widget() is second.AlertFrame
        assert widget.alertGrid.count() == 3

    def test_reset_removes_all(self) -> None:
        widget = AlertWidget()
        widget.parse_alert_data([create_data("1")])
        widget.reset_alerts()
        assert widget.get_length() == 0
        assert not widget.NoAlert.isHidden()

    def test_expired_and_malformed_are_skipped(self) -> None:
        widget = AlertWidget()
        widget.parse_alert_data([create_data("old", -10), {'_id': {'$oid': "bad"}}, create_data("ok")])
        assert get_ids(widget) == ["ok"]

    def test_timeout_removes_alert(self) -> None:
        widget = AlertWidget()
        widget.parse_alert_data([create_data("1")])
        widget.alerts['Alerts'][0].AlertTime.set_countdown(int(time.time()) - 5)
        widget.alerts['Alerts'][0].AlertTime.update_label()
        assert widget.get_length() == 0
        assert not widget.NoAlert.isHidden()

    def test_hide_button_removes_alert(self) -> None:
        widget = AlertWidget()
        widget.parse_alert_data([create_data("1")])
        widget.alerts['Alerts'][0].AlertHide.click()
        assert widget.get_length() == 0

    def test_hidden_alert_is_read_from_log(self) -> None:
        with patch("builtins.open") as log:
            log.return_value.readlines.return_value = ["ERROR error on alert abc: bad\n", "DEBUG hidden:xyz\n"]
            assert not create_alert(create_data("abc")['MissionInfo'], "abc").is_hidden()
            assert create_alert(create_data("xyz")['MissionInfo'], "xyz").is_hidden()

    def test_only_new_alerts_are_notified(self) -> None:
        widget = AlertWidget()
        with patch.object(NotificationService, "send_notification") as notify:
            widget.parse_alert_data([create_data("1")])
            widget.parse_alert_data([create_data("1"), create_data("2")])
        assert notify.call_count == 2

    def test_false_flags_are_ignored(self) -> None:
        info = create_data("1", nightmare=False, archwingRequired=False)['MissionInfo']
        mission = create_alert(info, "1").AlertMis.text()
        assert "Nightmare" not in mission and "Archwing" not in mission

    def test_tag_is_the_fallback_title(self) -> None:
        info = create_data("1")['MissionInfo']
        assert create_alert(info, "1", "LotusGift").AlertExtraData.text() == "LOTUSGIFT"
        info['descText'] = "/Lotus/Language/Alerts/LotusGiftDesc"
        assert create_alert(info, "1", "OtherTag").AlertExtraData.text() == "DONO DI LOTUS"

    def test_optional_fields(self) -> None:
        info = create_data("1", seed=42, questReq="/Lotus/Quests/TheQuest", forceAllyFaction=True,
                           invasionAllyFaction="FC_CORPUS", customAdvancedSpawners=["/a/Custom"])['MissionInfo']
        alert = create_alert(info, "1")
        assert alert.AlertSeed.text() == "seed: 42"
        assert "TheQuest" in alert.AlertExtraInfo.text() and "Custom" in alert.AlertExtraInfo.text()
        assert "forceAllyFaction: " in alert.AlertLoc.toolTip()
        assert alert.AlertLoc.toolTip().endswith("invasionAllyFaction: Corpus")

    def test_optional_fields_absent(self) -> None:
        alert = create_alert(create_data("1")['MissionInfo'], "1")
        assert alert.AlertSeed.text() == ""
        assert "Ally" not in alert.AlertLoc.toolTip()

    def test_icon_replaces_reward_image(self) -> None:
        widget = AlertWidget()
        data = create_data("1")
        data['Icon'] = "/Lotus/Icons/OmegaMod.png"
        widget.parse_alert_data([data])
        assert widget.alerts['Alerts'][0].get_image().endswith("OmegaMod.png")

    def test_extra_enemy_tooltip(self) -> None:
        info = create_data("1", extraEnemySpec="/Lotus/EnemySpecs/Extra")['MissionInfo']
        tooltip = create_alert(info, "1").AlertLoc.toolTip()
        assert "Grineer\n" in tooltip and tooltip.endswith("Extra")

    def test_rewards_are_separated(self) -> None:
        items = [{'ItemType': "/a/First", 'ItemCount': 1}, {'ItemType': "/a/Second", 'ItemCount': 2}]
        res = parse_reward({'countedItems': items, 'xp': 5})
        assert res.startswith("1 x First + 2 x Second + 5 ")
