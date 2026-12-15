# coding=utf-8
import json
import sys
from unittest.mock import patch

from PyQt6 import QtWidgets

from warframeAlert.components.tab.SalesWidgetTab import SalesWidgetTab
from warframeAlert.services.optionHandlerService import OptionsHandler
from warframeAlert.utils.gameTranslationUtils import get_market_category_name

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)


def create_category(category_name: str = "POPULAR", items: list | None = None, **other) -> dict:
    category = {'CategoryName': category_name, 'Name': "/Lotus/Language/Menu/StorePopular", 'Icon': "popular",
                'AddToMenu': True, 'Items': items if items is not None else ["/Lotus/Test/ItemOne", "/Lotus/Test/ItemTwo"]}
    category.update(other)
    return category


def create_market(*categories: dict) -> dict:
    return {'LandingPage': {'Categories': list(categories)}}


def get_titles(tab: SalesWidgetTab) -> list:
    return [box.SaleCategory.text() for box in tab.alerts['InGameMarket']]


def language(code: str):
    real = OptionsHandler.get_option

    def get_option(name, *args):
        return code if name == "Language" else real(name, *args)
    return patch.object(OptionsHandler, "get_option", side_effect=get_option)


class TestInGameMarket():

    def setup_method(self) -> None:
        OptionsHandler.set_during_init(True)

    def test_real_data(self) -> None:
        with open("data/allerte.json", encoding="utf-8") as file:
            data = json.load(file)['InGameMarket']
        tab = SalesWidgetTab()
        tab.update_in_game_market(data)
        categories = data['LandingPage']['Categories']
        filled = [category for category in categories if category['Items']]
        assert len(filled) < len(categories)
        assert len(tab.alerts['InGameMarket']) == len(filled)
        assert tab.gridInGameItems.count() == len(filled)
        for box, category in zip(tab.alerts['InGameMarket'], filled):
            assert len(box.ItemLabels) == len(category['Items'])

    def test_categories_keep_file_order_and_items_too(self) -> None:
        tab = SalesWidgetTab()
        with language("en"):
            tab.update_in_game_market(create_market(
                create_category("NEW", ["/a/Second", "/a/First"]), create_category("SEASONAL", ["/a/Third"])))
        assert get_titles(tab) == ["New", "Seasonal"]
        assert [label.text() for label in tab.alerts['InGameMarket'][0].ItemLabels] == ["Second", "First"]

    def test_empty_category_is_hidden(self) -> None:
        tab = SalesWidgetTab()
        tab.update_in_game_market(create_market(create_category("SALE", []), create_category("NEW")))
        assert len(tab.alerts['InGameMarket']) == 1
        assert tab.gridInGameItems.count() == 1

    def test_empty_category_that_fills_up_appears(self) -> None:
        tab = SalesWidgetTab()
        tab.update_in_game_market(create_market(create_category("SALE", [])))
        assert tab.alerts['InGameMarket'] == []
        tab.update_in_game_market(create_market(create_category("SALE", ["/a/b"])))
        assert len(tab.alerts['InGameMarket']) == 1

    def test_same_data_does_not_rebuild(self) -> None:
        tab = SalesWidgetTab()
        data = create_market(create_category())
        tab.update_in_game_market(data)
        first = tab.alerts['InGameMarket'][0]
        for _ in range(3):
            tab.update_in_game_market(json.loads(json.dumps(data)))
        assert tab.alerts['InGameMarket'][0] is first
        assert tab.gridInGameItems.count() == 1

    def test_changed_data_is_rebuilt(self) -> None:
        tab = SalesWidgetTab()
        tab.update_in_game_market(create_market(create_category("NEW"), create_category("SEASONAL")))
        tab.update_in_game_market(create_market(create_category("POPULAR")))
        assert len(tab.alerts['InGameMarket']) == 1
        assert tab.gridInGameItems.count() == 1

    def test_removed_categories_disappear(self) -> None:
        tab = SalesWidgetTab()
        tab.update_in_game_market(create_market(create_category()))
        tab.update_in_game_market({})
        assert tab.alerts['InGameMarket'] == []
        assert tab.gridInGameItems.count() == 0

    def test_missing_fields_are_tolerated(self) -> None:
        tab = SalesWidgetTab()
        tab.update_in_game_market(create_market({'CategoryName': "NEW", 'Items': ["/a/b"]}, {'Items': ["/a/b"]}))
        assert len(tab.alerts['InGameMarket']) == 2

    def test_malformed_category_is_skipped(self) -> None:
        tab = SalesWidgetTab()
        with language("en"):
            tab.update_in_game_market(create_market(
                create_category("SEASONAL", Items=5), create_category("COMMUNITY", Items=[1, 2]), create_category("NEW")))
        assert get_titles(tab) == ["New"]

    def test_missing_landing_page(self) -> None:
        tab = SalesWidgetTab()
        tab.update_in_game_market({'Other': {}})
        assert tab.alerts['InGameMarket'] == []

    def test_disabled_tab_is_emptied(self) -> None:
        tab = SalesWidgetTab()
        data = create_market(create_category())
        tab.update_in_game_market(data)
        with patch.object(OptionsHandler, "get_option", return_value=0):
            tab.update_in_game_market(data)
        assert tab.alerts['InGameMarket'] == []
        assert tab.gridInGameItems.count() == 0

    def test_after_disabling_it_comes_back(self) -> None:
        tab = SalesWidgetTab()
        data = create_market(create_category())
        tab.update_in_game_market(data)
        with patch.object(OptionsHandler, "get_option", return_value=0):
            tab.update_in_game_market(data)
        tab.update_in_game_market(data)
        assert len(tab.alerts['InGameMarket']) == 1

    def test_errors_do_not_propagate(self) -> None:
        tab = SalesWidgetTab()
        tab.update_in_game_market(None)
        assert tab.alerts['InGameMarket'] == []

    def test_tooltip_has_technical_data(self) -> None:
        tab = SalesWidgetTab()
        tab.update_in_game_market(create_market(create_category("NEW_PLAYER", Icon="newplayer")))
        tip = tab.alerts['InGameMarket'][0].SaleCategory.toolTip()
        assert "NEW_PLAYER" in tip and "newplayer" in tip

    def test_heirloom_keeps_its_english_name_in_italian(self) -> None:
        tab = SalesWidgetTab()
        with language("it"):
            tab.update_in_game_market(create_market(create_category("HEIRLOOM")))
        assert get_titles(tab) == ["Heirloom"]

    def test_cards_have_a_border(self) -> None:
        tab = SalesWidgetTab()
        tab.update_in_game_market(create_market(create_category()))
        assert "border" in tab.alerts['InGameMarket'][0].MarketFrame.styleSheet()


class TestCategoryName():

    def test_known_category_in_both_languages(self) -> None:
        with language("it"):
            assert get_market_category_name("POPULAR", "/x") == "Popolari"
        with language("en"):
            assert get_market_category_name("POPULAR", "/x") == "Popular"

    def test_unknown_category_is_reported_once(self) -> None:
        with language("en"), patch("builtins.print") as console:
            first = get_market_category_name("BRAND_NEW_TEST", "/Lotus/Language/Test/BrandNewTitle")
            get_market_category_name("BRAND_NEW_TEST", "/Lotus/Language/Test/BrandNewTitle")
        assert first == "BrandNewTitle"
        console.assert_called_once()
        assert "BRAND_NEW_TEST" in console.call_args[0][0]

    def test_unknown_category_without_key_uses_internal_name(self) -> None:
        with language("en"), patch("builtins.print"):
            assert get_market_category_name("ANOTHER_TEST", "") == "ANOTHER_TEST"
