# coding=utf-8
import json
import sys
import time
from unittest.mock import patch

from PyQt6 import QtWidgets

from warframeAlert.components.common.HubEvent import create_hub_event
from warframeAlert.components.widget.HubWidget import HubWidget

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

NOW = int(time.time())


def create_date(seconds_from_now: int) -> dict:
    return {'$date': {'$numberLong': str((NOW + seconds_from_now) * 1000)}}


def create_hub(tag: str, seconds: int = 3600, **other) -> dict:
    hub = {'Tag': tag, 'Activation': create_date(-60), 'Expiry': create_date(seconds), 'Node': "SolNode129",
           'RepeatInterval': 600, 'CycleFrequency': 60, 'Transmission': "/Lotus/Test/Line"}
    hub.update(other)
    return hub


def get_tags(widget: HubWidget) -> list:
    return [hub_event.get_name() for hub_event in widget.data['HubEvents']]


class TestHubWidget():

    def test_events_are_sorted_by_expiry(self) -> None:
        widget = HubWidget()
        widget.parse_hub_event([create_hub("late", 9000), create_hub("soon", 3000)])
        assert get_tags(widget) == ["soon", "late"]
        assert widget.NoHubLab.isHidden()

    def test_same_tag_twice_is_kept(self) -> None:
        widget = HubWidget()
        widget.parse_hub_event([create_hub("same", 3000), create_hub("same", 6000)])
        assert get_tags(widget) == ["same", "same"]

    def test_removed_event_disappears_and_unchanged_is_reused(self) -> None:
        widget = HubWidget()
        first, second = create_hub("a"), create_hub("b", 7200)
        widget.parse_hub_event([first, second])
        kept = widget.data['HubEvents'][1]
        widget.parse_hub_event([second])
        assert get_tags(widget) == ["b"]
        assert widget.data['HubEvents'][0] is kept
        assert widget.gridHub.count() == 2

    def test_empty_shows_message(self) -> None:
        widget = HubWidget()
        widget.parse_hub_event([create_hub("a")])
        widget.parse_hub_event([])
        assert get_tags(widget) == []
        assert not widget.NoHubLab.isHidden()
        assert widget.gridHub.count() == 1

    def test_bad_entry_does_not_block_others(self) -> None:
        widget = HubWidget()
        with patch("warframeAlert.components.widget.HubWidget.create_hub_event", side_effect=[KeyError("x"), create_hub_event(create_hub("ok"))]):
            widget.parse_hub_event([create_hub("bad"), create_hub("ok")])
        assert get_tags(widget) == ["ok"]

    def test_expired_is_skipped(self) -> None:
        widget = HubWidget()
        widget.parse_hub_event([create_hub("old", -10), create_hub("ok")])
        assert get_tags(widget) == ["ok"]

    def test_timeout_removes_event(self) -> None:
        widget = HubWidget()
        widget.parse_hub_event([create_hub("a")])
        countdown = widget.data['HubEvents'][0].HubEnd
        countdown.set_countdown(int(time.time()) - 5)
        countdown.update_label()
        assert get_tags(widget) == []
        assert widget.gridHub.count() == 1


class TestCreateHubEvent():

    def test_minimal_data(self) -> None:
        hub_event = create_hub_event({'Tag': "Only"})
        assert hub_event.get_name() == "Only"
        assert hub_event.HubRepeatCycle.isHidden()
        assert hub_event.HubCycle.isHidden()
        assert hub_event.HubTransmission.isHidden()

    def test_missing_dates_use_formatted_now(self) -> None:
        hub_event = create_hub_event({})
        assert "*" not in hub_event.HubInit.text()
        assert not hub_event.HubInit.text().isdigit()

    def test_transmissions_are_joined(self) -> None:
        hub_event = create_hub_event(create_hub("a", Transmissions=["one", "two"], Transmission="three"))
        assert hub_event.HubTransmission.text() == "one\ntwo\nthree"

    def test_fields_are_shown_when_present(self) -> None:
        hub_event = create_hub_event(create_hub("a"))
        assert not hub_event.HubRepeatCycle.isHidden()
        assert hub_event.HubRepeatCycle.text() == "600 seconds"
