# coding=utf-8
import copy
import json
import sys
from unittest.mock import patch

from PyQt6 import QtWidgets

from warframeAlert.components.common.Invasion import get_invasion_color
from warframeAlert.components.tab.InvasionWidgetTab import InvasionWidgetTab
from warframeAlert.services.optionHandlerService import OptionsHandler

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

NOW = 1797348040
REWARD = {'countedItems': [{'ItemType': "/Lotus/Types/Items/Research/EnergyComponent", 'ItemCount': 3}]}


def at(now: int = NOW):
    return patch("warframeAlert.utils.timeUtils.get_local_time", return_value=str(now))


def notifications():
    return patch("warframeAlert.components.tab.InvasionWidgetTab.NotificationService.send_notification")


def create_invasion(invasion_id: str, attacker: str = "FC_CORPUS", defender: str = "FC_GRINEER",
                    count: int = 0, goal: int = 1000, completed: bool = False, **other) -> dict:
    invasion = {'_id': {'$oid': invasion_id}, 'Faction': attacker, 'DefenderFaction': defender, 'Node': "SolNode131",
                'Count': count, 'Goal': goal, 'LocTag': "/Lotus/Language/Menu/CorpusInvasionGeneric",
                'Completed': completed, 'AttackerReward': copy.deepcopy(REWARD), 'DefenderReward': copy.deepcopy(REWARD),
                'AttackerMissionInfo': {'seed': 1, 'faction': defender},
                'DefenderMissionInfo': {'seed': 2, 'faction': attacker},
                'Activation': {'$date': {'$numberLong': str(NOW * 1000)}}}
    invasion.update(other)
    return invasion


def create_node(node_id: str, faction: str = "FC_CORPUS", expiry: int | None = NOW + 3600, **other) -> dict:
    node = {'_id': {'$oid': node_id}, 'Node': "SolNode56", 'Faction': faction}
    if (expiry is not None):
        node['Expiry'] = {'$date': {'$numberLong': str(expiry * 1000)}}
    node.update(other)
    return node


def counts(tab: InvasionWidgetTab) -> dict:
    return {faction: len(boxes) for faction, boxes in tab.alerts['Invasions'].items()}


class TestInvasions():

    def setup_method(self) -> None:
        OptionsHandler.set_during_init(True)

    def test_real_data(self) -> None:
        with open("data/allerte.json", encoding="utf-8") as file:
            data = json.load(file)
        tab = InvasionWidgetTab()
        with at(data['Time']), notifications() as notify:
            tab.update_invasion(data['Invasions'])
            tab.update_node_override(data['NodeOverrides'])
            tab.update_invasion_project(data['ProjectPct'])
        active = [item for item in data['Invasions'] if not item['Completed']]
        assert sum(counts(tab).values()) == len(active)
        assert notify.call_count == len(active)
        assert len(tab.alerts['NodeOverrides']) == len([n for n in data['NodeOverrides'] if 'Faction' in n])
        assert tab.FomorianPer.value() == int(data['ProjectPct'][0])

    def test_invasions_go_to_the_tab_of_their_faction(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([create_invasion("a", attacker="FC_GRINEER", defender="FC_CORPUS"),
                                 create_invasion("b", attacker="FC_CORPUS", defender="FC_GRINEER"),
                                 create_invasion("c", attacker="FC_INFESTATION", defender="FC_CORPUS")])
        assert counts(tab) == {'Grineer': 1, 'Corpus': 1, 'Infested': 1}

    def test_same_data_does_not_duplicate_or_renotify(self) -> None:
        tab = InvasionWidgetTab()
        data = [create_invasion("a"), create_invasion("b")]
        with at(), notifications() as notify:
            for _ in range(3):
                tab.update_invasion(copy.deepcopy(data))
        assert counts(tab)['Corpus'] == 2
        assert tab.gridCInv.count() == 3
        assert notify.call_count == 2

    def test_progress_is_updated(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([create_invasion("a", count=0, goal=1000)])
            tab.update_invasion([create_invasion("a", count=500, goal=1000)])
        assert tab.alerts['Invasions']['Corpus'][0].InvPer.toolTip() == "75.00%"

    def test_invasion_removed_from_file_disappears(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([create_invasion("a"), create_invasion("b")])
            tab.update_invasion([create_invasion("b")])
        assert [box.get_invasion_id() for box in tab.alerts['Invasions']['Corpus']] == ["b"]
        assert tab.gridCInv.count() == 2

    def test_completed_invasion_disappears(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([create_invasion("a"), create_invasion("b")])
            tab.update_invasion([create_invasion("a", completed=True), create_invasion("b")])
        assert [box.get_invasion_id() for box in tab.alerts['Invasions']['Corpus']] == ["b"]

    def test_completed_invasion_is_not_shown_nor_notified(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications() as notify:
            tab.update_invasion([create_invasion("a", completed=True)])
        assert sum(counts(tab).values()) == 0
        assert notify.call_count == 0

    def test_empty_labels(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([])
            assert not tab.NoInvC.isHidden()
            tab.update_invasion([create_invasion("a")])
            assert tab.NoInvC.isHidden()
            assert not tab.NoInvG.isHidden()
            tab.update_invasion([])
            assert not tab.NoInvC.isHidden()

    def test_unknown_faction_is_skipped(self) -> None:
        tab = InvasionWidgetTab()
        bad = create_invasion("bad", attacker="FC_SENTIENT")
        with at(), notifications():
            tab.update_invasion([bad, create_invasion("ok")])
        assert [box.get_invasion_id() for box in tab.alerts['Invasions']['Corpus']] == ["ok"]

    def test_malformed_invasion_is_skipped(self) -> None:
        tab = InvasionWidgetTab()
        bad = create_invasion("bad")
        del bad['Node']
        with at(), notifications():
            tab.update_invasion([bad, create_invasion("ok")])
        assert counts(tab)['Corpus'] == 1

    def test_malformed_invasion_already_shown_is_kept(self) -> None:
        tab = InvasionWidgetTab()
        bad = create_invasion("a")
        del bad['Count']
        with at(), notifications():
            tab.update_invasion([create_invasion("a")])
            tab.update_invasion([bad])
        assert counts(tab)['Corpus'] == 1

    def test_goal_zero_does_not_break(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([create_invasion("a", goal=0), create_invasion("b")])
        assert counts(tab)['Corpus'] == 2

    def test_progress_formulas(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([
                create_invasion("start", count=0, goal=1000),
                create_invasion("won", count=1000, goal=1000),
                create_invasion("lost", count=-1000, goal=1000),
                create_invasion("outbreak", attacker="FC_INFESTATION", defender="FC_CORPUS", count=-250, goal=1000),
                create_invasion("outbreak_start", attacker="FC_INFESTATION", defender="FC_CORPUS", count=-1000, goal=1000)])
        tips = {box.get_invasion_id(): box.InvPer.toolTip() for boxes in tab.alerts['Invasions'].values() for box in boxes}
        assert tips == {"start": "50.00%", "won": "100.00%", "lost": "0.00%", "outbreak": "75.00%",
                        "outbreak_start": "0.00%"}

    def test_reward_without_counted_items(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([
                create_invasion("a", AttackerReward={'credits': 5000}, DefenderReward={'items': ["/Lotus/Test/Item"]}),
                create_invasion("b", AttackerReward=[], DefenderReward=[])])
        assert counts(tab)['Corpus'] == 2

    def test_disabled_tab_is_emptied(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([create_invasion("a")])
            tab.update_node_override([create_node("n")])
            tab.update_invasion_project([50.0, 20.0, 0])
            with patch.object(OptionsHandler, "get_option", return_value=0):
                tab.update_invasion([create_invasion("a")])
                tab.update_node_override([create_node("n")])
                tab.update_invasion_project([50.0, 20.0, 0])
        assert sum(counts(tab).values()) == 0
        assert tab.alerts['NodeOverrides'] == []
        assert tab.FomorianPer.value() == -1

    def test_errors_do_not_propagate(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion(None)
            tab.update_node_override(None)
            tab.update_invasion_project(None)


class TestOccupiedNodes():

    def setup_method(self) -> None:
        OptionsHandler.set_during_init(True)

    def test_nodes_are_shown(self) -> None:
        tab = InvasionWidgetTab()
        with at():
            tab.update_node_override([create_node("a"), create_node("b", faction="FC_GRINEER")])
        assert [box.get_node_id() for box in tab.alerts['NodeOverrides']] == ["a", "b"]
        assert tab.gridOccInv.count() == 3
        assert tab.NoInvOcc.isHidden()

    def test_same_data_does_not_duplicate(self) -> None:
        tab = InvasionWidgetTab()
        data = [create_node("a")]
        with at():
            for _ in range(3):
                tab.update_node_override(copy.deepcopy(data))
        assert len(tab.alerts['NodeOverrides']) == 1
        assert tab.gridOccInv.count() == 2

    def test_overrides_without_faction_are_ignored(self) -> None:
        tab = InvasionWidgetTab()
        plain = create_node("a")
        del plain['Faction']
        with at():
            tab.update_node_override([plain])
        assert tab.alerts['NodeOverrides'] == []
        assert not tab.NoInvOcc.isHidden()

    def test_expired_node_is_not_shown(self) -> None:
        tab = InvasionWidgetTab()
        with at():
            tab.update_node_override([create_node("old", expiry=NOW - 10), create_node("new")])
        assert [box.get_node_id() for box in tab.alerts['NodeOverrides']] == ["new"]

    def test_node_that_expires_is_removed(self) -> None:
        tab = InvasionWidgetTab()
        with at():
            tab.update_node_override([create_node("a", expiry=NOW + 5)])
        with at(NOW + 100):
            tab.update_node_override([create_node("a", expiry=NOW + 5)])
        assert tab.alerts['NodeOverrides'] == []

    def test_node_removed_from_file_disappears(self) -> None:
        tab = InvasionWidgetTab()
        with at():
            tab.update_node_override([create_node("a"), create_node("b")])
            tab.update_node_override([create_node("b")])
        assert [box.get_node_id() for box in tab.alerts['NodeOverrides']] == ["b"]
        assert tab.gridOccInv.count() == 2

    def test_changed_node_is_rebuilt(self) -> None:
        tab = InvasionWidgetTab()
        with at():
            tab.update_node_override([create_node("a", faction="FC_CORPUS")])
            first = tab.alerts['NodeOverrides'][0]
            tab.update_node_override([create_node("a", faction="FC_GRINEER")])
        assert tab.alerts['NodeOverrides'][0] is not first
        assert tab.alerts['NodeOverrides'][0].OccFaz.text() == "Grineer"

    def test_node_without_expiry_has_no_timer(self) -> None:
        tab = InvasionWidgetTab()
        with at():
            tab.update_node_override([create_node("a", expiry=None)])
        box = tab.alerts['NodeOverrides'][0]
        assert box.OccTime.TimeLab.isHidden()
        assert not box.is_expired()

    def test_malformed_node_is_skipped(self) -> None:
        tab = InvasionWidgetTab()
        bad = create_node("bad")
        del bad['_id']
        with at():
            tab.update_node_override([bad, create_node("ok")])
        assert [box.get_node_id() for box in tab.alerts['NodeOverrides']] == ["ok"]

    def test_occupied_tab_is_added_and_removed_without_duplicates(self) -> None:
        tab = InvasionWidgetTab()
        with at():
            tab.update_tab()
            assert tab.InvTabber.count() == 3
            tab.update_node_override([create_node("a")])
            for _ in range(3):
                tab.update_tab()
            assert tab.InvTabber.count() == 4
            tab.update_node_override([])
            tab.update_tab()
        assert tab.InvTabber.count() == 3


class TestInvasionProject():

    def setup_method(self) -> None:
        OptionsHandler.set_during_init(True)

    def test_values_and_tooltips(self) -> None:
        tab = InvasionWidgetTab()
        tab.update_invasion_project([57.332322, 6.7218, 0])
        assert tab.FomorianPer.value() == 57
        assert tab.RazorbackPer.value() == 6
        assert tab.FomorianPer.toolTip() == "57.33%"
        assert tab.RazorbackPer.maximum() == 100

    def test_values_above_100_are_clamped(self) -> None:
        tab = InvasionWidgetTab()
        tab.update_invasion_project([150.0, -5.0, 0])
        assert tab.FomorianPer.value() == 100
        assert tab.RazorbackPer.value() == 0

    def test_short_data_is_tolerated(self) -> None:
        tab = InvasionWidgetTab()
        tab.update_invasion_project([40.0])
        assert tab.FomorianPer.value() == 40
        assert tab.RazorbackPer.value() == 0
        tab.update_invasion_project([])
        assert tab.FomorianPer.value() == 0

    def test_unknown_third_value_does_not_break(self) -> None:
        tab = InvasionWidgetTab()
        tab.update_invasion_project([10.0, 20.0, 3])
        assert tab.RazorbackPer.value() == 20


class TestInvasionLook():

    def setup_method(self) -> None:
        OptionsHandler.set_during_init(True)

    def test_invasions_and_nodes_have_a_border(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([create_invasion("a")])
            tab.update_node_override([create_node("n")])
        assert "border" in tab.alerts['Invasions']['Corpus'][0].InvasionFrame.styleSheet()
        assert "border" in tab.alerts['NodeOverrides'][0].InvasionNodeFrame.styleSheet()

    def test_faction_colors(self) -> None:
        colors = [get_invasion_color(faction) for faction in ("Grineer", "Corpus", "Infested")]
        assert all("color" in color for color in colors)
        assert len(set(colors)) == 3
        assert "blue" not in colors[1] and "red" not in colors[0]
        assert get_invasion_color("Sconosciuta") == ""

    def test_unknown_attacker_faction_does_not_break(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([create_invasion("a", defender="FC_TENNO")])
        assert counts(tab)['Corpus'] == 1

    def test_invasions_are_sorted_by_closeness_to_the_end(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([
                create_invasion("middle", count=0, goal=1000),
                create_invasion("almost_lost", count=-900, goal=1000),
                create_invasion("almost_won", count=800, goal=1000)])
        assert [box.get_invasion_id() for box in tab.alerts['Invasions']['Corpus']] == ["almost_lost", "almost_won", "middle"]
        rows = [tab.gridCInv.getItemPosition(tab.gridCInv.indexOf(box.InvasionFrame))[0]
                for box in tab.alerts['Invasions']['Corpus']]
        assert rows == [1, 2, 3]

    def test_outbreaks_are_sorted_by_progress(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([
                create_invasion("low", attacker="FC_INFESTATION", defender="FC_CORPUS", count=-900, goal=1000),
                create_invasion("high", attacker="FC_INFESTATION", defender="FC_CORPUS", count=-100, goal=1000)])
        assert [box.get_invasion_id() for box in tab.alerts['Invasions']['Infested']] == ["high", "low"]

    def test_order_follows_progress_updates(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([create_invasion("a", count=0), create_invasion("b", count=700)])
            assert [box.get_invasion_id() for box in tab.alerts['Invasions']['Corpus']] == ["b", "a"]
            tab.update_invasion([create_invasion("a", count=950), create_invasion("b", count=700)])
        assert [box.get_invasion_id() for box in tab.alerts['Invasions']['Corpus']] == ["a", "b"]

    def test_invasion_tooltip_has_points_and_chain(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([create_invasion("a", count=250, goal=1000, ChainID={'$oid': "chain123"})])
        tip = tab.alerts['Invasions']['Corpus'][0].InvDesc.toolTip()
        assert "250 / 1000" in tip and "chain123" in tip

    def test_invasion_tooltip_without_chain(self) -> None:
        tab = InvasionWidgetTab()
        with at(), notifications():
            tab.update_invasion([create_invasion("a")])
        assert "chain" not in tab.alerts['Invasions']['Corpus'][0].InvDesc.toolTip().lower()

    def test_nodes_are_sorted_by_expiry_and_unlimited_last(self) -> None:
        tab = InvasionWidgetTab()
        with at():
            tab.update_node_override([create_node("late", expiry=NOW + 9000), create_node("forever", expiry=None),
                                      create_node("soon", expiry=NOW + 100)])
        assert [box.get_node_id() for box in tab.alerts['NodeOverrides']] == ["soon", "late", "forever"]

    def test_node_tooltip_shows_extra_data(self) -> None:
        tab = InvasionWidgetTab()
        node = create_node("a", EnemySpec="/Lotus/Types/Game/EnemySpecs/DesertGrineerSquadOne", ExtraEnemySpec="/x/ExtraSpec",
                           CustomNpcEncounters=["/Lotus/Types/Heists/ExploiterHeistFissure"],
                           LevelOverride="/Lotus/Levels/Proc/Test", Hide=False,
                           Activation={'$date': {'$numberLong': str((NOW - 1000) * 1000)}})
        with at():
            tab.update_node_override([node])
        tip = tab.alerts['NodeOverrides'][0].InvasionNodeFrame.toolTip()
        for text in ("DesertGrineerSquadOne", "ExtraSpec", "ExploiterHeistFissure", "Test"):
            assert text in tip
        assert len(tip.split("\n")) == 5

    def test_node_without_extra_data_has_no_tooltip(self) -> None:
        tab = InvasionWidgetTab()
        with at():
            tab.update_node_override([create_node("a", ExtraEnemySpec="")])
        assert tab.alerts['NodeOverrides'][0].InvasionNodeFrame.toolTip() == ""
