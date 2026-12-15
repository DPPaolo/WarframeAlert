# coding=utf-8
import sys
from unittest.mock import patch

from PyQt6 import QtWidgets

from warframeAlert.components.common.WeeklyMission import WeeklyMissionType
from warframeAlert.components.tab.WeeklyWidgetTab import WeeklyWidgetTab
from warframeAlert.constants.other_missions import AYATAN_ANCHOR_START
from warframeAlert.services.optionHandlerService import OptionsHandler
from warframeAlert.utils import timeUtils
from warframeAlert.utils.gameTranslationUtils import get_ayatan_sculpture

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

WEEK = timeUtils.WEEK_SECONDS
MONDAY = AYATAN_ANCHOR_START
SCULPTURES = ["Sah", "Ayr", "Orta", "Vaya", "Piv", "Valana"]


def at(now: int):
    return patch("warframeAlert.utils.timeUtils.get_local_time", return_value=str(now))


def language(code: str):
    real = OptionsHandler.get_option

    def get_option(name, *args):
        return code if name == "Language" else real(name, *args)
    return patch.object(OptionsHandler, "get_option", side_effect=get_option)


class TestWeeklyReset():

    def test_reset_is_next_monday_midnight_utc(self) -> None:
        assert timeUtils.get_next_weekly_reset(MONDAY + 3 * 86400 + 5000) == MONDAY + WEEK

    def test_exact_monday_moves_to_following_week(self) -> None:
        assert timeUtils.get_next_weekly_reset(MONDAY) == MONDAY + WEEK

    def test_last_second_of_sunday(self) -> None:
        assert timeUtils.get_next_weekly_reset(MONDAY + WEEK - 1) == MONDAY + WEEK

    def test_before_anchor(self) -> None:
        assert timeUtils.get_next_weekly_reset(MONDAY - 10) == MONDAY

    def test_reset_is_one_in_the_morning_in_italy_in_winter(self) -> None:
        assert timeUtils.get_weekly_reset_start(MONDAY + 100) % WEEK == timeUtils.FIRST_MONDAY % WEEK


class TestAyatanRotation():

    def test_anchor_week_is_piv(self) -> None:
        with language("en"):
            assert get_ayatan_sculpture(MONDAY + 1000) == "Ayatan Piv Sculpture"

    def test_following_weeks(self) -> None:
        with language("it"):
            names = [get_ayatan_sculpture(MONDAY + n * WEEK + 5) for n in range(1, 4)]
        assert names == ["Scultura Ayatan Valana", "Scultura Ayatan Sah", "Scultura Ayatan Ayr"]

    def test_previous_weeks(self) -> None:
        with language("it"):
            names = [get_ayatan_sculpture(MONDAY - n * WEEK + 5) for n in range(1, 7)]
        assert [name.split()[-1] for name in names] == ["Vaya", "Orta", "Ayr", "Sah", "Valana", "Piv"]

    def test_full_cycle_repeats(self) -> None:
        with language("en"):
            assert get_ayatan_sculpture(MONDAY + 6 * WEEK) == get_ayatan_sculpture(MONDAY)

    def test_changes_exactly_at_reset(self) -> None:
        with language("en"):
            assert get_ayatan_sculpture(MONDAY + WEEK - 1) == "Ayatan Piv Sculpture"
            assert get_ayatan_sculpture(MONDAY + WEEK) == "Ayatan Valana Sculpture"

    def test_unknown_language_falls_back_to_italian(self) -> None:
        with language("fr"):
            assert get_ayatan_sculpture(MONDAY) == "Scultura Ayatan Piv"


class TestOtherWeeklyTab():

    def setup_method(self) -> None:
        OptionsHandler.set_during_init(True)

    def test_both_missions_are_created_once(self) -> None:
        with at(MONDAY + 100):
            tab = WeeklyWidgetTab()
            for _ in range(3):
                tab.update_other_weekly()
        assert list(tab.other_missions) == [WeeklyMissionType.MAROO, WeeklyMissionType.CLEM, WeeklyMissionType.AMIR]
        assert tab.gridOther.count() == 3
        assert [tab.gridOther.itemAtPosition(row, 0).widget() for row in range(3)] == [
            mission.MissionFrame for mission in tab.other_missions.values()]

    def test_not_created_by_lite_sortie(self) -> None:
        tab = WeeklyWidgetTab()
        with patch.object(tab, "parse_lite_sortie"):
            tab.update_lite_sortie([])
        assert tab.gridOther.count() == 0

    def test_cards_have_a_border(self) -> None:
        with at(MONDAY + 100):
            tab = WeeklyWidgetTab()
            tab.update_other_weekly()
        for mission in tab.other_missions.values():
            assert "border" in mission.MissionFrame.styleSheet()

    def test_countdown_points_to_next_reset(self) -> None:
        with at(MONDAY + 100):
            tab = WeeklyWidgetTab()
            tab.update_other_weekly()
        for mission in tab.other_missions.values():
            assert mission.ResetTime.get_time() == MONDAY + WEEK
            assert mission.ResetTime.TimeLab.toolTip() != ""

    def test_maroo_shows_this_weeks_sculpture(self) -> None:
        with at(MONDAY + 100), language("en"):
            tab = WeeklyWidgetTab()
            tab.update_other_weekly()
        assert tab.other_missions[WeeklyMissionType.MAROO].AlertRew.text() == "Ayatan Piv Sculpture"

    def test_clem_reward_is_fixed(self) -> None:
        with at(MONDAY + 100), language("en"):
            tab = WeeklyWidgetTab()
            tab.update_other_weekly()
        assert tab.other_missions[WeeklyMissionType.CLEM].AlertRew.text() == "Clem Clone Blueprint"

    def test_rolls_over_when_timer_ends(self) -> None:
        with language("en"):
            with at(MONDAY + WEEK - 5):
                tab = WeeklyWidgetTab()
                tab.update_other_weekly()
            maroo = tab.other_missions[WeeklyMissionType.MAROO]
            assert maroo.AlertRew.text() == "Ayatan Piv Sculpture"
            with at(MONDAY + WEEK + 5):
                maroo.ResetTime.update_label()
            assert maroo.AlertRew.text() == "Ayatan Valana Sculpture"
            assert maroo.ResetTime.get_time() == MONDAY + 2 * WEEK
            assert maroo.ResetTime.stop == 0

    def test_update_refreshes_after_time_jump(self) -> None:
        with language("en"):
            with at(MONDAY + 100):
                tab = WeeklyWidgetTab()
                tab.update_other_weekly()
            with at(MONDAY + 3 * WEEK + 100):
                tab.update_other_weekly()
            maroo = tab.other_missions[WeeklyMissionType.MAROO]
            assert maroo.AlertRew.text() == "Ayatan Ayr Sculpture"
            assert maroo.ResetTime.get_time() == MONDAY + 4 * WEEK

    def test_disabled_tab_removes_missions(self) -> None:
        with at(MONDAY + 100):
            tab = WeeklyWidgetTab()
            tab.update_other_weekly()
            with patch.object(OptionsHandler, "get_option", return_value=0):
                tab.update_other_weekly()
        assert tab.other_missions == {}
        assert tab.gridOther.count() == 0

    def test_errors_do_not_propagate(self) -> None:
        tab = WeeklyWidgetTab()
        with patch.object(tab, "parse_other_weekly", side_effect=RuntimeError("boom")):
            tab.update_other_weekly()

    def test_maroo_tooltip_lists_next_five_weeks(self) -> None:
        with at(MONDAY + 100), language("en"):
            tab = WeeklyWidgetTab()
            tab.update_other_weekly()
        lines = tab.other_missions[WeeklyMissionType.MAROO].AlertRew.toolTip().split("\n")
        assert len(lines) == 6
        assert [line.split(" - ")[1] for line in lines[1:]] == [
            "Ayatan Valana Sculpture", "Ayatan Sah Sculpture", "Ayatan Ayr Sculpture",
            "Ayatan Orta Sculpture", "Ayatan Vaya Sculpture"]

    def test_both_missions_show_their_requirement(self) -> None:
        with at(MONDAY + 100), language("en"):
            tab = WeeklyWidgetTab()
            tab.update_other_weekly()
        clem = tab.other_missions[WeeklyMissionType.CLEM]
        maroo = tab.other_missions[WeeklyMissionType.MAROO]
        assert "A Man of Few Words" in clem.Requirement.text()
        assert not clem.Requirement.isHidden()
        assert "Unlock Maroo's Bazaar" in maroo.Requirement.text()
        assert not maroo.Requirement.isHidden()

    def test_countdown_is_in_the_title_row(self) -> None:
        with at(MONDAY + 100):
            tab = WeeklyWidgetTab()
            tab.update_other_weekly()
        for mission in tab.other_missions.values():
            assert mission.TitleRow.indexOf(mission.ResetTime.TimeLab) == 1

    def test_amir_mission(self) -> None:
        with at(MONDAY + 100), language("en"):
            tab = WeeklyWidgetTab()
            tab.update_other_weekly()
        amir = tab.other_missions[WeeklyMissionType.AMIR]
        assert amir.MissionTitle.text() == "Oops! All Eximus!"
        assert amir.AlertRew.text() == "Surge Eximus Specter Blueprint"
        assert "Fables & Frontiers" in amir.Requirement.text()
        assert not amir.MissionLocation.isHidden()
        assert "Höllvania" in amir.MissionLocation.text()
        assert amir.ResetTime.get_time() == MONDAY + WEEK
        assert "border" in amir.MissionFrame.styleSheet()

    def test_amir_in_italian(self) -> None:
        with at(MONDAY + 100), language("it"):
            tab = WeeklyWidgetTab()
            tab.update_other_weekly()
        assert tab.other_missions[WeeklyMissionType.AMIR].AlertRew.text() == "Spettro Surge Eximus (Schema)"

    def test_other_missions_keep_their_location(self) -> None:
        with at(MONDAY + 100):
            tab = WeeklyWidgetTab()
            tab.update_other_weekly()
        assert not tab.other_missions[WeeklyMissionType.MAROO].MissionLocation.isHidden()
        assert not tab.other_missions[WeeklyMissionType.CLEM].MissionLocation.isHidden()
