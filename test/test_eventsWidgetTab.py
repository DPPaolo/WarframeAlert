# coding=utf-8
import json
import sys
import time
from unittest.mock import patch

from PyQt6 import QtWidgets

from warframeAlert.components.common.CommonImages import CommonImages
from warframeAlert.components.common.ClanEvent import ClanEvent
from warframeAlert.components.common.Event import EventType
from warframeAlert.components.common.MilestoneProgressBar import MilestoneProgressBar, format_number
from warframeAlert.components.common.ReconstructionRelayEvent import ReconstructionRelayEvent
from warframeAlert.components.common.ScoreEvent import ScoreEvent
from warframeAlert.components.common.SquadLinkEvent import SquadLinkEvent
from warframeAlert.components.tab.EventsWidgetTab import EventsWidgetTab, create_event
from warframeAlert.services.notificationService import NotificationService
from warframeAlert.services.optionHandlerService import OptionsHandler

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

NOW = int(time.time())
REWARD = {'credits': 0, 'xp': 0, 'items': ["/Lotus/StoreItems/Test/Item"], 'countedItems': []}


def create_date(seconds_from_now: int) -> dict:
    return {'$date': {'$numberLong': str((NOW + seconds_from_now) * 1000)}}


def create_goal(event_id: str, seconds: int = 3600, **other) -> dict:
    goal = {'_id': {'$oid': event_id}, 'Activation': create_date(-60), 'Expiry': create_date(seconds),
            'Tag': "Tag" + event_id, 'Desc': "/Lotus/Language/Test/" + event_id, 'Node': "SolNode129", 'Goal': 100,
            'Reward': REWARD}
    goal.update(other)
    return goal


def create_fomorian(event_id: str, **other) -> dict:
    return create_goal(event_id, **({'Fomorian': "Test", 'HealthPct': 0.5, 'VictimNode': "SolNode129"} | other))


def create_relay(event_id: str, regions: list, tasks: int) -> tuple:
    goal = create_goal(event_id, RelayReconstruction=1, Regions=regions, Tag="Relay")
    projects = [{'Tag': "Relay", 'Tasks': ["/Lotus/Test/Task" + str(i) for i in range(tasks)]}]
    return goal, projects


def create_squad_link(event_id: str) -> dict:
    return create_goal(event_id, AltActivation=create_date(-60), AltExpiry=create_date(600),
                       NextAltActivation=create_date(1200), NextAltExpiry=create_date(1800),
                       CompletionBonus=[1, 2], EpochNum=3, PauseAutoScheduling=False,
                       Metadata=json.dumps({'progressReq': 5, 'duration': 10, 'cooldown': 20}))


def get_texts(event) -> list:
    return [label.text() for label in event.EventFrame.findChildren(QtWidgets.QLabel)]


def get_ids(tab: EventsWidgetTab) -> list:
    return [event.get_event_id() for event in tab.alerts['Goals']]


def get_tab_titles(tab: EventsWidgetTab) -> list:
    return [tab.EventTabber.tabText(i) for i in range(tab.EventTabber.count())]


class TestEvents():

    def setup_method(self) -> None:
        OptionsHandler.set_during_init(True)
        self.patches = [patch.object(CommonImages, "set_image", return_value=False),
                        patch.object(NotificationService, "send_notification")]
        self.notification = self.patches[1].start() if False else None
        self.image = self.patches[0].start()
        self.notification = self.patches[1].start()

    def teardown_method(self) -> None:
        for active in self.patches:
            active.stop()

    def test_real_event(self) -> None:
        with open("data/allerte.json", encoding="utf-8") as file:
            goals = json.load(file)['Goals']
        event = create_event("1", goals[0], [])
        assert isinstance(event, ScoreEvent)
        assert event.get_event_type() == EventType.GENERAL

    def test_event_types(self) -> None:
        assert create_event("1", create_fomorian("1"), []).get_event_type() == EventType.FOMORIAN
        assert create_event("2", create_fomorian("2", Jobs=[]).copy() | {'Fomorian': ""}, []).get_event_type() \
            == EventType.GHOUL
        assert isinstance(create_event("3", create_goal("3", ClanGoal=[1, 2, 3, 4, 5, 6]), []), ClanEvent)
        assert isinstance(create_event("4", create_squad_link("4"), []), SquadLinkEvent)
        goal, projects = create_relay("5", [0, 1, 2, 3, 4], 5)
        event = create_event("5", goal, projects)
        assert isinstance(event, ReconstructionRelayEvent)
        assert event.get_event_type() == EventType.RECOSTRUCTION

    def test_relay_with_four_regions_and_tasks(self) -> None:
        goal, projects = create_relay("1", [0, 1, 2, 3], 4)
        assert isinstance(create_event("1", goal, projects), ReconstructionRelayEvent)

    def test_relay_with_few_tasks(self) -> None:
        goal, projects = create_relay("1", [0, 1], 2)
        assert isinstance(create_event("1", goal, projects), ReconstructionRelayEvent)

    def test_bonus_goal_is_used(self) -> None:
        event = create_event("1", create_goal("1", Goal=100, BonusGoal=500, BonusReward=REWARD), [])
        assert "500" in get_texts(event)

    def test_score_block_guilds_uses_its_field(self) -> None:
        event = create_event("1", create_fomorian("1", ScoreTagBlocksGuildTierChanges=True), [])
        assert "yes" in event.EventScoreLab.toolTip()

    def test_bad_event_does_not_block_others(self) -> None:
        tab = EventsWidgetTab()
        bad = create_goal("bad")
        del bad['Expiry']
        tab.update_events([create_goal("a"), bad, create_goal("b")], [])
        assert get_ids(tab) == ["a", "b"]
        assert tab.EventGrid.count() == 2

    def test_changed_event_is_refreshed_without_new_notification(self) -> None:
        tab = EventsWidgetTab()
        tab.update_events([create_fomorian("a", HealthPct=0.5)], [])
        first = tab.alerts['Goals'][0]
        tab.update_events([create_fomorian("a", HealthPct=0.5)], [])
        assert tab.alerts['Goals'][0] is first
        tab.update_events([create_fomorian("a", HealthPct=0.3)], [])
        assert tab.alerts['Goals'][0].TAPerAtt.value() == 30
        assert tab.EventRazorGrid.count() == 1
        self.notification.assert_called_once()

    def test_expired_goal_is_skipped(self) -> None:
        tab = EventsWidgetTab()
        tab.update_events([create_goal("a", -10), create_goal("b")], [])
        assert get_ids(tab) == ["b"]

    def test_relay_shows_every_region_and_task(self) -> None:
        goal, projects = create_relay("1", [0, 1, 2, 3, 4], 5)
        event = create_event("1", goal, projects)
        assert len(event.TARegions) == 5
        assert len(event.TATasks) == 5

    def test_removed_event_disappears(self) -> None:
        tab = EventsWidgetTab()
        tab.update_events([create_goal("a"), create_goal("b")], [])
        tab.update_events([create_goal("b")], [])
        assert get_ids(tab) == ["b"]
        assert tab.EventGrid.count() == 1

    def test_notification_title_per_event(self) -> None:
        tab = EventsWidgetTab()
        tab.update_events([create_fomorian("a"), create_goal("b")], [])
        titles = [call.args[0] for call in self.notification.call_args_list]
        assert titles == ["newFomorianEvent", "newEvent"]

    def test_expired_event_tabs_are_removed(self) -> None:
        tab = EventsWidgetTab()
        tab.update_events([create_goal("a")], [])
        tab.update_tab()
        assert "genericEvent" in get_tab_titles(tab)
        tab.update_events([], [])
        tab.update_tab()
        assert get_tab_titles(tab) == []

    def test_tabs_follow_event_types(self) -> None:
        tab = EventsWidgetTab()
        tab.update_events([create_fomorian("a")], [])
        tab.update_tab()
        assert get_tab_titles(tab) == ["fomorian"]

    def test_disabled_tab_is_emptied(self) -> None:
        tab = EventsWidgetTab()
        tab.update_events([create_goal("a")], [])
        with patch.object(OptionsHandler, "get_option", return_value=0):
            tab.update_events([create_goal("a")], [])
        assert get_ids(tab) == []


class TestEventDetails():

    def setup_method(self) -> None:
        OptionsHandler.set_during_init(True)
        self.patches = [patch.object(CommonImages, "set_image", return_value=False)]
        self.patches[0].start()

    def teardown_method(self) -> None:
        self.patches[0].stop()

    def test_score_progress_and_milestones(self) -> None:
        event = create_event("1", create_goal("1", HealthPct=0.2, Count=20, Goal=100, InterimGoals=[5, 50],
                                              ScoreVar="FissuresClosed"), [])
        bar = event.TAPerAtt
        assert (bar.value(), bar.maximum(), bar.format()) == (20, 100, "20 / 100")
        assert bar.milestones == [5, 50]
        assert bar.toolTip() == "FissuresClosed: 20"

    def test_zero_progress_is_still_a_score_event(self) -> None:
        event = create_event("1", create_goal("1", HealthPct=0.0, Count=0), [])
        assert isinstance(event, ScoreEvent)

    def test_progress_is_capped_at_goal(self) -> None:
        event = create_event("1", create_goal("1", HealthPct=1.0, Count=250, Goal=100), [])
        assert event.TAPerAtt.value() == 100

    def test_fomorian_keeps_percentage(self) -> None:
        event = create_event("1", create_fomorian("1", Goal=100), [])
        assert (event.TAPerAtt.maximum(), event.TAPerAtt.value()) == (100, 50)
        assert event.TAPerAtt.format() == "%p%"

    def test_description_only_when_translated(self) -> None:
        event = create_event("1", create_goal("1", ToolTip="/Lotus/Language/Test/Missing"), [])
        assert event.EventDesc.isHidden()
        with patch("warframeAlert.components.tab.EventsWidgetTab.get_item_name_en", return_value="Seal fractures"):
            event = create_event("2", create_goal("2", ToolTip="/Lotus/Language/Test/Found"), [])
        assert event.EventDesc.text() == "Seal fractures"
        assert not event.EventDesc.isHidden() or event.EventDesc.text() != ""

    def test_name_tooltip_has_no_count(self) -> None:
        event = create_event("1", create_goal("1", Count=20, Community=True), [])
        assert "21" not in event.EventName.toolTip()

    def test_unlock_requirement_only_when_present(self) -> None:
        event = create_event("1", create_goal("1", ConcurrentNodes=["SolNode129"], ConcurrentNodeReqs=[40],
                                              Goal=10, InterimGoals=[5], InterimRewards=[REWARD]), [])
        texts = [label.text() for label in event.EventFrame.findChildren(QtWidgets.QLabel) if not label.isHidden()]
        assert "40" in texts
        assert "0" not in texts

    def test_score_number_format(self) -> None:
        assert format_number(5) == "5"
        assert format_number(5.0) == "5"
        assert format_number(2.5) == "2.5"
        event = create_event("1", create_goal("1", HealthPct=0.5, Count=12.5, Goal=100), [])
        assert event.TAPerAtt.format() == "12.5 / 100"
        assert event.TAPerAtt.toolTip() == "12.5"

    def test_scale_space_only_with_milestones(self) -> None:
        bar = MilestoneProgressBar()
        base = bar.sizeHint().height()
        bar.set_milestones([5, 25])
        assert bar.sizeHint().height() > base

    def test_hub_event_inside_event(self) -> None:
        hub = {'Tag': "HubTag", 'Activation': create_date(-60), 'Expiry': create_date(600), 'Node': "SolNode129",
               'RepeatInterval': 600, 'CycleFrequency': 60, 'Transmissions': ["line one", "line two"]}
        event = create_event("1", create_goal("1", ContinuousHubEvent=hub), [])
        texts = get_texts(event)
        assert "hubEvent" in texts
        assert "line one\nline two" in texts
