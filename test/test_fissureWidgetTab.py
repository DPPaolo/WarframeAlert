# coding=utf-8
import time
from unittest.mock import patch

from PyQt6 import QtWidgets

from warframeAlert.components.common.Countdown import Countdown
from warframeAlert.components.tab.FissureWidgetTab import FissureWidgetTab, get_relic_tier
from warframeAlert.services.optionHandlerService import OptionsHandler
from warframeAlert.utils.gameTranslationUtils import get_node_en

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def create_date(seconds_from_now: int) -> dict:
    return {'$date': {'$numberLong': str((int(time.time()) + seconds_from_now) * 1000)}}


def create_fissure(fissure_id: str, seconds: int = 3600, **other) -> dict:
    fissure = {'_id': {'$oid': fissure_id}, 'Activation': create_date(-60), 'Expiry': create_date(seconds),
               'Node': 'SolNode4', 'MissionType': 'MT_DEFENSE', 'Modifier': 'VoidT1', 'Region': 8, 'Seed': 1}
    fissure.update(other)
    return fissure


def create_void_storm(fissure_id: str) -> dict:
    return {'_id': {'$oid': fissure_id}, 'Activation': create_date(-60), 'Expiry': create_date(3600),
            'Node': 'CrewBattleNode525', 'ActiveMissionTier': 'VoidT3'}


def get_ids(tab: FissureWidgetTab) -> dict:
    return {key: [box.get_fissure_id() for box in boxes] for key, boxes in tab.alerts.items()}


class TestFissureWidgetTab():

    def setup_method(self) -> None:
        OptionsHandler.set_during_init(True)

    def test_relic_tier(self) -> None:
        assert get_relic_tier("VoidT1") == (1, "T1 Lith")
        assert get_relic_tier("VoidT6") == (6, "T6 Omnia")

    def test_sections(self) -> None:
        tab = FissureWidgetTab()
        tab.parse_fissure([create_fissure("1"), create_fissure("2", Hard=True), create_fissure("3", -10)],
                          [create_void_storm("4")])
        assert get_ids(tab) == {'ActiveMissions': ["1"], 'HardActiveMissions': ["2"], 'VoidStorms': ["4"]}
        assert tab.NoFissureLabel.isHidden()

    def test_no_duplicates_and_old_fissures_removed(self) -> None:
        tab = FissureWidgetTab()
        data = [create_fissure("1"), create_fissure("2"), create_fissure("3")]
        tab.parse_fissure(data, [])
        first = tab.alerts['ActiveMissions'][1]
        tab.parse_fissure(data, [])
        assert get_ids(tab)['ActiveMissions'] == ["1", "2", "3"]
        tab.parse_fissure(data[1:], [])
        assert get_ids(tab)['ActiveMissions'] == ["2", "3"]
        assert tab.alerts['ActiveMissions'][0] is first
        assert tab.gridFissure.itemAtPosition(1, 0).widget() is first.FisNode
        assert tab.gridFissure.itemAtPosition(3, 0) is None
        tab.parse_fissure([], [])
        assert not tab.NoFissureLabel.isHidden()

    def test_order_by_tier_then_expiry(self) -> None:
        tab = FissureWidgetTab()
        tab.parse_fissure([create_fissure("axi", Modifier="VoidT4"), create_fissure("late", 7200),
                           create_fissure("soon", 600)], [])
        assert get_ids(tab)['ActiveMissions'] == ["soon", "late", "axi"]

    def test_upcoming_fissure_becomes_active(self) -> None:
        tab = FissureWidgetTab()
        tab.parse_fissure([create_fissure("1", Activation=create_date(600))], [])
        box = tab.alerts['ActiveMissions'][0]
        assert box.FisTime.TimeLab.text().startswith("startsIn")
        with patch.object(box, "is_upcoming", return_value=False):
            box.on_timeout()
        assert not box.FisTime.TimeLab.text().startswith("startsIn")
        assert int(box.FisTime.get_time()) == box.end

    def test_columns_are_aligned(self) -> None:
        tab = FissureWidgetTab()
        tab.parse_fissure([create_fissure("1"), create_fissure("2", Node="CrewBattleNode525")], [])
        for column in range(0, 6):
            assert tab.gridFissure.itemAtPosition(1, column) is not None
            assert tab.gridFissure.itemAtPosition(2, column) is not None

    def test_void_storm_mission_and_faction(self) -> None:
        tab = FissureWidgetTab()
        nodes = {'CrewBattleNode525': {'type': 'Extermination', 'enemy': 'Corpus'}}
        with patch("warframeAlert.components.tab.FissureWidgetTab.get_sol_nodes", return_value=nodes):
            tab.parse_fissure([], [create_void_storm("1")])
        box = tab.alerts['VoidStorms'][0]
        assert box.FisMis.text() == "Sterminio"
        assert box.FisFaction.text() == "Corpus"

    def test_one_timer_for_all_countdowns(self) -> None:
        first, second = Countdown(), Countdown()
        expired = []
        first.TimeOut.connect(lambda: expired.append(1))
        for countdown in (first, second):
            countdown.set_countdown(int(time.time()) + 100)
            countdown.start()
        assert Countdown.timer.isActive()
        first.set_countdown(int(time.time()) - 5)
        Countdown.tick()
        Countdown.tick()
        assert expired == [1]
        assert second.TimeLab.text() != ""

    def test_expired_fissure_is_removed(self) -> None:
        tab = FissureWidgetTab()
        tab.parse_fissure([create_fissure("1")], [])
        with patch.object(tab.alerts['ActiveMissions'][0], "is_expired", return_value=True):
            tab.remove_expired()
        assert tab.alerts['ActiveMissions'] == []
        assert not tab.NoFissureLabel.isHidden()

    def test_malformed_fissure_does_not_stop_others(self) -> None:
        tab = FissureWidgetTab()
        tab.parse_fissure([{'_id': {'$oid': 'bad'}}, create_fissure("1")], [])
        assert get_ids(tab)['ActiveMissions'] == ["1"]

    def test_only_new_fissures_are_notified(self) -> None:
        tab = FissureWidgetTab()
        with patch.object(tab, "notify_fissures") as notify:
            tab.parse_fissure([create_fissure("1")], [])
            tab.parse_fissure([create_fissure("1"), create_fissure("2")], [])
            assert [len(call.args[0]) for call in notify.call_args_list] == [1, 1]


class TestNodeEnglish():

    def test_names_with_spaces(self) -> None:
        nodes = '{"A": {"value": "Brom Cluster (Neptune)"}, "B": {"value": "Tamu (Kuva Fortress)"}}'
        with patch("builtins.open") as mock_open:
            mock_open.return_value.read.return_value = nodes
            assert get_node_en("A") == ("Brom Cluster", "(Neptune)")
            assert get_node_en("B") == ("Tamu", "(Kuva Fortress)")
            assert get_node_en("SolNode4") == ("Acheron", "(Plutone)")
