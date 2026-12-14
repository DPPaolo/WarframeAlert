# coding=utf-8
import sys
import time
from unittest.mock import patch

from PyQt6 import QtWidgets

from warframeAlert.components.widget.RelayStationWidget import RelayStationWidget
from warframeAlert.services.optionHandlerService import OptionsHandler
from warframeAlert.utils.gameTranslationUtils import get_deal_item_name

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

ITEM = "/Lotus/StoreItems/Weapons/Grineer/Melee/GrnBoomerang/HalikarWraithWeapon"


def create_date(seconds_from_now: int) -> dict:
    return {'$date': {'$numberLong': str((int(time.time()) + seconds_from_now) * 1000)}}


def create_deal(seconds: int = 3600, sold: int = 9) -> dict:
    return {'StoreItem': ITEM, 'Activation': create_date(-60), 'Expiry': create_date(seconds), 'Discount': 30,
            'OriginalPrice': 150, 'SalePrice': 105, 'AmountTotal': 300, 'AmountSold': sold}


class TestDailyDeals():

    def setup_method(self) -> None:
        OptionsHandler.set_during_init(True)

    def test_all_deals_are_shown(self) -> None:
        widget = RelayStationWidget()
        widget.parse_daily_deals([create_deal(sold=1), create_deal(sold=2)])
        assert len(widget.data['DailyDeals']) == 2
        assert widget.data['DailyDeals'][1].DealsAmount.text().endswith("298 / 300")
        assert widget.NoDeals.isHidden()

    def test_update_replaces_old_deals(self) -> None:
        widget = RelayStationWidget()
        widget.parse_daily_deals([create_deal()])
        widget.parse_daily_deals([create_deal()])
        assert widget.dealsBox.count() == 2
        widget.parse_daily_deals([])
        assert widget.data['DailyDeals'] == []
        assert not widget.NoDeals.isHidden()

    def test_expired_and_malformed_are_skipped(self) -> None:
        widget = RelayStationWidget()
        widget.parse_daily_deals([create_deal(-10), {}, create_deal()])
        assert len(widget.data['DailyDeals']) == 1

    def test_timeout_removes_deal(self) -> None:
        widget = RelayStationWidget()
        widget.parse_daily_deals([create_deal()])
        countdown = widget.data['DailyDeals'][0].DealsEnd
        countdown.set_countdown(int(time.time()) - 5)
        countdown.update_label()
        assert widget.data['DailyDeals'] == []
        assert not widget.NoDeals.isHidden()

    def test_sold_out(self) -> None:
        widget = RelayStationWidget()
        widget.parse_daily_deals([create_deal(sold=300)])
        assert widget.data['DailyDeals'][0].DealsAmount.text() == "soldOut"

    def test_item_name(self) -> None:
        assert get_deal_item_name(ITEM) == "Halikar Wraith"

    def test_item_name_without_language_file(self) -> None:
        with patch("builtins.open", side_effect=FileNotFoundError):
            assert get_deal_item_name("/a/Unknown") == "Unknown"
