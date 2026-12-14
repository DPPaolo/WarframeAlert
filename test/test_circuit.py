# coding=utf-8
import sys
import time

from PyQt6 import QtWidgets

from warframeAlert.components.tab.WeeklyWidgetTab import WeeklyWidgetTab
from warframeAlert.services.optionHandlerService import OptionsHandler

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

WARFRAMES = ["Ash", "Frost", "Nyx"]
WEAPONS = ["Zylok", "Sibear", "Dread", "Despair", "Hate"]


def create_date(seconds_from_now: int) -> dict:
    return {'$date': {'$numberLong': str((int(time.time()) + seconds_from_now) * 1000)}}


def create_week(start: int = -60, end: int = 3600, warframes: list = WARFRAMES,
                weapons: list = WEAPONS) -> dict:
    return {'Activation': create_date(start), 'Expiry': create_date(end),
            'CategoryChoices': [{'Category': "EXC_NORMAL", 'Choices': warframes},
                                {'Category': "EXC_HARD", 'Choices': weapons}]}


def get_texts(labels: list) -> list:
    return [label.text() for label in labels]


class TestCircuit():

    def setup_method(self) -> None:
        OptionsHandler.set_during_init(True)

    def test_choices_are_shown(self) -> None:
        tab = WeeklyWidgetTab()
        tab.update_endless_xp_choices([create_week()])
        assert get_texts(tab.circuit_box.warframe_labels) == WARFRAMES
        assert get_texts(tab.circuit_box.weapon_labels) == WEAPONS

    def test_any_number_of_choices(self) -> None:
        tab = WeeklyWidgetTab()
        tab.update_endless_xp_choices([create_week(warframes=["Ash"], weapons=WEAPONS + ["Lato", "Bo"])])
        assert get_texts(tab.circuit_box.warframe_labels) == ["Ash"]
        assert len(tab.circuit_box.weapon_labels) == 7
        assert tab.circuit_box.WeaponGrid.count() == 8

    def test_only_active_week_is_shown(self) -> None:
        tab = WeeklyWidgetTab()
        tab.update_endless_xp_choices([create_week(warframes=["Now"]),
                                       create_week(3600, 7200, warframes=["Next"])])
        assert get_texts(tab.circuit_box.warframe_labels) == ["Now"]

    def test_no_active_week(self) -> None:
        tab = WeeklyWidgetTab()
        tab.update_endless_xp_choices([create_week()])
        tab.update_endless_xp_choices([create_week(-7200, -3600)])
        assert get_texts(tab.circuit_box.warframe_labels) == ["N/D"]
        assert get_texts(tab.circuit_box.weapon_labels) == ["N/D"]

    def test_countdown(self) -> None:
        tab = WeeklyWidgetTab()
        tab.update_endless_xp_choices([create_week()])
        assert tab.circuit_box.CircuitTime.TimeLab.text().startswith("changesIn")
        assert not tab.circuit_box.CircuitTime.TimeLab.isHidden()
        tab.update_endless_xp_choices([])
        assert tab.circuit_box.CircuitTime.TimeLab.isHidden()

    def test_next_week_on_timeout(self) -> None:
        tab = WeeklyWidgetTab()
        first = create_week(warframes=["Now"])
        tab.update_endless_xp_choices([first, create_week(-30, 7200, warframes=["Next"])])
        first['Expiry'] = create_date(-5)
        tab.circuit_box.CircuitTime.set_countdown(int(time.time()) - 5)
        tab.circuit_box.CircuitTime.update_label()
        assert get_texts(tab.circuit_box.warframe_labels) == ["Next"]

    def test_missing_category(self) -> None:
        tab = WeeklyWidgetTab()
        tab.update_endless_xp_choices([create_week()])
        week = create_week()
        del week['CategoryChoices'][1]
        tab.update_endless_xp_choices([week])
        assert get_texts(tab.circuit_box.weapon_labels) == ["N/D"]
