# coding=utf-8
import sys
import time
from unittest.mock import patch

from PyQt6 import QtWidgets

from warframeAlert.components.tab.SalesWidgetTab import SalesWidgetTab
from warframeAlert.services.optionHandlerService import OptionsHandler

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)


def create_date(seconds_from_now: int) -> dict:
    return {'$date': {'$numberLong': str((int(time.time()) + seconds_from_now) * 1000)}}


def create_sale(name: str, seconds: int = 3600, **other) -> dict:
    sale = {'TypeName': "/Lotus/Test/" + name, 'StartDate': create_date(-60), 'EndDate': create_date(seconds),
            'PremiumOverride': 10}
    sale.update(other)
    return sale


def create_visible(name: str, seconds: int = 3600, **other) -> dict:
    return create_sale(name, seconds, ShowInMarket=True, HideFromMarket=True, **other)


def get_names(tab: SalesWidgetTab, key: str = 'Featured') -> list:
    return [box.get_item_name() for box in tab.alerts['FlashSales'][key]]


class TestSales():

    def setup_method(self) -> None:
        OptionsHandler.set_during_init(True)

    def test_sections(self) -> None:
        tab = SalesWidgetTab()
        tab.update_sales([create_visible("A"), create_visible("B", Discount=20)])
        assert get_names(tab) == ["A"]
        assert get_names(tab, 'Discount') == ["B"]

    def test_update_removes_old_and_reuses_unchanged(self) -> None:
        tab = SalesWidgetTab()
        first, second = create_visible("A"), create_visible("B")
        tab.update_sales([first, second])
        box = tab.alerts['FlashSales']['Featured'][1]
        tab.update_sales([second, create_visible("C")])
        assert get_names(tab) == ["B", "C"]
        assert tab.alerts['FlashSales']['Featured'][0] is box
        assert tab.salesGrids['Featured'].count() == 2

    def test_changed_price_is_updated(self) -> None:
        tab = SalesWidgetTab()
        sale = create_visible("A")
        tab.update_sales([sale])
        tab.update_sales([dict(sale, Discount=50)])
        assert get_names(tab) == []
        assert get_names(tab, 'Discount') == ["A"]

    def test_expired_and_malformed_are_skipped(self) -> None:
        tab = SalesWidgetTab()
        tab.update_sales([create_visible("old", -10), {'TypeName': "/a/bad"}, create_visible("ok")])
        assert get_names(tab) == ["ok"]

    def test_timeout_removes_sale(self) -> None:
        tab = SalesWidgetTab()
        tab.update_sales([create_visible("A")])
        countdown = tab.alerts['FlashSales']['Featured'][0].SaleTime
        countdown.set_countdown(int(time.time()) - 5)
        countdown.update_label()
        assert get_names(tab) == []
        assert tab.salesGrids['Featured'].count() == 0

    def test_disabled_tab_is_emptied(self) -> None:
        tab = SalesWidgetTab()
        tab.update_sales([create_visible("A")])
        with patch.object(OptionsHandler, "get_option", return_value=0):
            tab.update_sales([create_visible("A")])
        assert get_names(tab) == []

    def test_sorted_by_end_in_two_columns(self) -> None:
        tab = SalesWidgetTab()
        tab.update_sales([create_visible("C", 9000), create_visible("A", 3000), create_visible("B", 6000)])
        assert get_names(tab) == ["A", "B", "C"]
        boxes = tab.alerts['FlashSales']['Featured']
        for box, position in zip(boxes, ((0, 0), (0, 1), (1, 0))):
            assert tab.salesGrids['Featured'].itemAtPosition(*position).widget() is box.SalesFrame

    def test_visibility_is_not_in_tooltip(self) -> None:
        tab = SalesWidgetTab()
        tab.update_sales([create_visible("A")])
        box = tab.alerts['FlashSales']['Featured'][0]
        assert "isShow" not in box.SalesFrame.toolTip()

    def test_hidden_and_daily_sections(self) -> None:
        tab = SalesWidgetTab()
        tab.update_sales([create_sale("hidden"), create_visible("seen"),
                          create_sale("daily", Discount=20, DailySaleGenerated=True),
                          create_sale("cut", Discount=20)])
        assert get_names(tab, 'Hidden') == ["hidden"]
        assert get_names(tab) == ["seen"]
        assert get_names(tab, 'Daily') == ["daily"]
        assert get_names(tab, 'Discount') == ["cut"]

    def test_tabs_stay_when_empty(self) -> None:
        tab = SalesWidgetTab()
        tab.update_sales([])
        assert tab.salesTabber.count() == 5

    def test_tooltip_shows_only_present_fields(self) -> None:
        tab = SalesWidgetTab()
        tab.update_sales([create_visible("A"), create_visible("B", Popular=False, ExperimentFeatured=[
            {'ExperimentGroup': "GroupA", 'FeaturedIndex': 3}])])
        first, second = tab.alerts['FlashSales']['Featured']
        assert first.SalesFrame.toolTip() == ""
        assert second.SalesFrame.toolTip() == "popular: no\nexperimentFeatured: GroupA (3)"

    def test_banner_index_comes_first(self) -> None:
        tab = SalesWidgetTab()
        tab.update_sales([create_visible("soon", 3000), create_visible("second", 9000, BannerIndex=2),
                          create_visible("first", 9500, BannerIndex=0), create_visible("late", 6000)])
        assert get_names(tab) == ["first", "second", "soon", "late"]
