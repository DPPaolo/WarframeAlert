# coding=utf-8
import json
import sys
import time
from unittest.mock import patch

from PyQt6 import QtWidgets

from warframeAlert.components.common.CalendarDayBox import get_event_text
from warframeAlert.components.tab.WeeklyWidgetTab import WeeklyWidgetTab
from warframeAlert.services.optionHandlerService import OptionsHandler

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

NOW = int(time.time())


def create_date(seconds_from_now: int) -> dict:
    return {'$date': {'$numberLong': str((NOW + seconds_from_now) * 1000)}}


def create_season(start: int = -3600, end: int = 3600, days: list | None = None, **other) -> dict:
    season = {'Activation': create_date(start), 'Expiry': create_date(end), 'Season': "CST_WINTER",
              'YearIteration': 5, 'Version': 2, 'UpgradeAvaliabilityRequirements': ["/Lotus/Test/Requirement"],
              'Days': days if days is not None else []}
    season.update(other)
    return season


def create_day(day: int, *events: dict) -> dict:
    return {'day': day, 'events': list(events)}


def get_day_numbers(tab: WeeklyWidgetTab) -> list:
    return [day.day for day in tab.calendar_box.alerts['CalendarsDays']]


def get_day_texts(tab: WeeklyWidgetTab, index: int) -> list:
    return [label.text() for label in tab.calendar_box.alerts['CalendarsDays'][index].EventLabels]


class TestCalendarSeason():

    def setup_method(self) -> None:
        OptionsHandler.set_during_init(True)

    def test_real_data(self) -> None:
        with open("data/allerte.json", encoding="utf-8") as file:
            data = json.load(file)['KnownCalendarSeasons']
        tab = WeeklyWidgetTab()
        with patch("warframeAlert.components.tab.WeeklyWidgetTab.timeUtils.get_local_time",
                   return_value=int(data[0]['Activation']['$date']['$numberLong'][:10]) + 10):
            tab.update_calendar_season(data)
        expected = [day['day'] for day in data[0]['Days'] if day['events']]
        assert get_day_numbers(tab) == sorted(expected)
        assert tab.calendar_box.gridCalendarDays.count() == len(expected)

    def test_same_season_does_not_grow_the_grid(self) -> None:
        tab = WeeklyWidgetTab()
        data = [create_season(days=[create_day(1, {'type': "CET_REWARD", 'reward': "/a/Forma"})])]
        for _ in range(3):
            tab.update_calendar_season(data)
        assert tab.calendar_box.gridCalendarDays.count() == 1

    def test_changed_season_is_rebuilt(self) -> None:
        tab = WeeklyWidgetTab()
        tab.update_calendar_season([create_season(days=[create_day(1, {'type': "CET_REWARD", 'reward': "/a/b"})])])
        tab.update_calendar_season([create_season(days=[create_day(2, {'type': "CET_REWARD", 'reward': "/a/b"}),
                                                        create_day(3, {'type': "CET_REWARD", 'reward': "/a/b"})])])
        assert get_day_numbers(tab) == [2, 3]
        assert tab.calendar_box.gridCalendarDays.count() == 2

    def test_any_number_of_events(self) -> None:
        tab = WeeklyWidgetTab()
        tab.update_calendar_season([create_season(days=[
            create_day(1, {'type': "CET_REWARD", 'reward': "/a/one"}),
            create_day(2, {'type': "CET_UPGRADE", 'upgrade': "/Lotus/Upgrades/Calendar/MagazineCapacity"},
                       {'type': "CET_UPGRADE", 'upgrade': "/Lotus/Upgrades/Calendar/AbilityStrength"}),
            create_day(3, *[{'type': "CET_REWARD", 'reward': "/a/r" + str(i)} for i in range(4)])])])
        assert [len(day.EventLabels) for day in tab.calendar_box.alerts['CalendarsDays']] == [1, 2, 4]

    def test_mixed_types_are_all_named(self) -> None:
        tab = WeeklyWidgetTab()
        tab.update_calendar_season([create_season(days=[create_day(
            1, {'type': "CET_REWARD", 'reward': "/a/b"},
            {'type': "CET_CHALLENGE", 'challenge': "/Lotus/Types/Challenges/Calendar1999/CalendarDestroyPropsEasy"})])])
        assert "," in tab.calendar_box.alerts['CalendarsDays'][0].EventName.text()

    def test_days_are_sorted(self) -> None:
        tab = WeeklyWidgetTab()
        tab.update_calendar_season([create_season(days=[create_day(9, {'type': "CET_REWARD", 'reward': "/a/b"}),
                                                        create_day(2, {'type': "CET_REWARD", 'reward': "/a/b"})])])
        assert get_day_numbers(tab) == [2, 9]

    def test_current_season_is_chosen(self) -> None:
        tab = WeeklyWidgetTab()
        tab.update_calendar_season([
            create_season(-9000, -100, days=[create_day(1, {'type': "CET_REWARD", 'reward': "/a/old"})]),
            create_season(-100, 3000, days=[create_day(2, {'type': "CET_REWARD", 'reward': "/a/now"})]),
            create_season(3000, 9000, days=[create_day(3, {'type': "CET_REWARD", 'reward': "/a/next"})])])
        assert get_day_numbers(tab) == [2]

    def test_missing_optional_fields(self) -> None:
        tab = WeeklyWidgetTab()
        season = create_season()
        for field in ('Season', 'YearIteration', 'Version', 'UpgradeAvaliabilityRequirements', 'Days'):
            del season[field]
        tab.update_calendar_season([season])
        assert get_day_numbers(tab) == []

    def test_malformed_season_is_skipped(self) -> None:
        tab = WeeklyWidgetTab()
        bad = create_season()
        del bad['Expiry']
        tab.update_calendar_season([bad, create_season(days=[create_day(1, {'type': "CET_REWARD", 'reward': "/a/b"})])])
        assert get_day_numbers(tab) == [1]

    def test_no_current_season(self) -> None:
        tab = WeeklyWidgetTab()
        tab.update_calendar_season([create_season(days=[create_day(1, {'type': "CET_REWARD", 'reward': "/a/b"})])])
        tab.update_calendar_season([create_season(-9000, -100)])
        assert get_day_numbers(tab) == []
        assert tab.calendar_box.gridCalendarDays.count() == 0
        assert tab.calendar_box.season is None
        assert tab.calendar_box.SeasonEndTime.TimeLab.text().endswith("N/D")

    def test_empty_data(self) -> None:
        tab = WeeklyWidgetTab()
        tab.update_calendar_season([])
        assert tab.calendar_box.season is None

    def test_disabled_tab_is_emptied(self) -> None:
        tab = WeeklyWidgetTab()
        data = [create_season(days=[create_day(1, {'type': "CET_REWARD", 'reward': "/a/b"})])]
        tab.update_calendar_season(data)
        with patch.object(OptionsHandler, "get_option", return_value=0):
            tab.update_calendar_season(data)
        assert get_day_numbers(tab) == []

    def test_season_timeout_empties_calendar(self) -> None:
        tab = WeeklyWidgetTab()
        tab.update_calendar_season([create_season(days=[create_day(1, {'type': "CET_REWARD", 'reward': "/a/b"})])])
        countdown = tab.calendar_box.SeasonEndTime
        countdown.set_countdown(int(time.time()) - 5)
        countdown.update_label()
        assert get_day_numbers(tab) == []


class TestEventText():

    def test_reward_name_is_translated_when_known(self) -> None:
        assert get_event_text({'type': "CET_REWARD", 'reward': "/a/b/Forma"}, {"/a/b/Forma": "Forma Name"}) == "Forma Name"

    def test_unknown_reward_uses_last_part(self) -> None:
        assert get_event_text({'type': "CET_REWARD", 'reward': "/a/b/Forma"}, {}) == "Forma"

    def test_dialogue_fields_are_joined(self) -> None:
        text = get_event_text({'type': "CET_PLOT", 'dialogueName': "/a/b/Name", 'dialogueConvo': "/x/y"}, {})
        assert text.startswith("Name - ")

    def test_no_line_breaks_in_upgrade_text(self) -> None:
        text = get_event_text({'type': "CET_UPGRADE", 'upgrade': "/Lotus/Upgrades/Calendar/OrbsDuplicateOnPickup"}, {})
        assert "\n" not in text
        assert "possibilità di duplicarsi" in text or "duplicating" in text

    def test_days_are_not_in_a_nested_tab(self) -> None:
        tab = WeeklyWidgetTab()
        assert not hasattr(tab.calendar_box, "daysTabber")
