# coding=utf-8
from unittest.mock import patch

from PyQt6 import QtWidgets

from warframeAlert.components.tab.NewsWidgetTab import NewsWidgetTab, get_localized_text, get_news_type, \
    get_news_tooltip, clean_image_url
from warframeAlert.services.optionHandlerService import OptionsHandler

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

LONG_URL = "https://forums.warframe.com/topic/1234-a-very-long-title with a space after fifty characters"


def create_news(news_id: str, **other) -> dict:
    news = {'_id': {'$oid': news_id},
            'Messages': [{'LanguageCode': 'en', 'Message': 'English'}, {'LanguageCode': 'it', 'Message': 'Italiano'}],
            'Prop': 'https://forums.warframe.com/topic/1'}
    news.update(other)
    return news


def create_upgrade(upgrade_id: str, end: str) -> dict:
    return {'_id': {'$oid': upgrade_id}, 'Activation': {'$date': {'$numberLong': '1000000000000'}},
            'ExpiryDate': {'$date': {'$numberLong': end}}, 'UpgradeType': 'GAMEPLAY_KILL_XP_AMOUNT',
            'OperationType': 'MULTIPLY', 'Value': 2}


# Images are never downloaded during tests
@patch("warframeAlert.components.common.CommonImageButton.CommonImageButton.set_image_news")
class TestNewsWidgetTab():

    def test_language_fallback(self, _) -> None:
        entries = create_news("1")['Messages']
        assert get_localized_text(entries, 'Message', 'en') == "English"
        assert get_localized_text(entries, 'Message', 'it') == "Italiano"
        assert get_localized_text(entries, 'Message', 'xx') == "Italiano"
        assert get_localized_text(entries[:1], 'Message', 'it') == "English"
        assert get_localized_text([{'LanguageCode': 'fr', 'Message': 'F'}], 'Message', 'it') == ""

    def test_news_type(self, _) -> None:
        assert get_news_type("", "") == 2
        assert get_news_type("", "https://www.youtube.com/watch") == 2
        assert get_news_type("", "https://forums.warframe.com/topic/1") == 1

    def test_tooltip_lines(self, _) -> None:
        tooltip = get_news_tooltip(create_news("1", EventLiveUrl="https://live"))
        assert any(line.endswith(": https://live") for line in tooltip.split("\n"))

    def test_clean_image_url(self, _) -> None:
        assert clean_image_url("https://a/b c.png?x=1") == "https://a/bc.png"

    def test_link_is_not_broken(self, _) -> None:
        tab = NewsWidgetTab()
        news = create_news("1", Links=[{'LanguageCode': 'en', 'Link': LONG_URL}])
        del news['Prop']
        tab.parse_news([news])
        assert tab.alerts['Events']['News'][0].url == LONG_URL

    def test_no_duplicates_and_old_news_removed(self, _) -> None:
        tab = NewsWidgetTab()
        data = [create_news("1"), create_news("2", Community=True), create_news("3"), create_news("4")]
        tab.parse_news(data)
        tab.parse_news(data)
        assert len(tab.alerts['Events']['News']) == 3
        assert len(tab.alerts['Events']['Contest']) == 1
        tab.parse_news(data[2:])
        assert [news.get_news_id() for news in tab.alerts['Events']['News']] == ["3", "4"]
        assert tab.alerts['Events']['Contest'] == []
        assert tab.grid.itemAtPosition(1, 0).layout() is tab.alerts['Events']['News'][0].NewsBox
        assert tab.grid.itemAtPosition(1, 1).layout() is tab.alerts['Events']['News'][1].NewsBox
        assert not tab.NoNewsOtherLabel.isHidden()

    def test_malformed_news_does_not_stop_others(self, _) -> None:
        tab = NewsWidgetTab()
        tab.parse_news([{'_id': {'$oid': 'bad'}}, create_news("1")])
        assert len(tab.alerts['Events']['News']) == 1

    def test_global_upgrades(self, _) -> None:
        OptionsHandler.set_during_init(True)
        tab = NewsWidgetTab()
        data = [create_upgrade(str(i), "4000000000000") for i in range(4)]
        tab.parse_global_upgrade(data)
        tab.parse_global_upgrade(data)
        assert len(tab.alerts['GlobalUpgrades']) == 4
        assert tab.upgradeGrid.itemAtPosition(1, 0) is not None
        with patch.object(tab.alerts['GlobalUpgrades'][0], "is_expired", return_value=True):
            tab.reset_global_upgrades()
        assert [upgrade.get_id() for upgrade in tab.alerts['GlobalUpgrades']] == ["1", "2", "3"]
        assert tab.upgradeGrid.itemAtPosition(1, 0) is None
