# coding=utf-8
from unittest.mock import patch

from PyQt6 import QtWidgets, QtCore

from warframeAlert.components.tab.NewsWidgetTab import NewsWidgetTab, get_localized_text, \
    get_news_tooltip, get_news_info, clean_image_url
from warframeAlert.services.optionHandlerService import OptionsHandler

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

LONG_URL = "https://forums.warframe.com/topic/1234-a-very-long-title with a space after fifty characters"


def create_news(news_id: str, **other) -> dict:
    news = {'_id': {'$oid': news_id}, 'Date': create_date("1500000000000"),
            'Messages': [{'LanguageCode': 'en', 'Message': 'English'}, {'LanguageCode': 'it', 'Message': 'Italiano'}],
            'Prop': 'https://forums.warframe.com/topic/1'}
    news.update(other)
    return news


def create_date(milliseconds: str) -> dict:
    return {'$date': {'$numberLong': milliseconds}}


def create_upgrade(upgrade_id: str, end: str) -> dict:
    return {'_id': {'$oid': upgrade_id}, 'Activation': {'$date': {'$numberLong': '1000000000000'}},
            'ExpiryDate': {'$date': {'$numberLong': end}}, 'UpgradeType': 'GAMEPLAY_KILL_XP_AMOUNT',
            'OperationType': 'MULTIPLY', 'Value': 2}


@patch("warframeAlert.components.common.CommonImageButton.CommonImageButton.set_image_news")
class TestNewsWidgetTab():

    def test_language_fallback(self, _) -> None:
        entries = create_news("1")['Messages']
        assert get_localized_text(entries, 'Message', 'en') == "English"
        assert get_localized_text(entries, 'Message', 'it') == "Italiano"
        assert get_localized_text(entries, 'Message', 'xx') == "Italiano"
        assert get_localized_text(entries[:1], 'Message', 'it') == "English"
        assert get_localized_text([{'LanguageCode': 'fr', 'Message': 'F'}], 'Message', 'it') == ""

    def test_sections(self, _) -> None:
        tab = NewsWidgetTab()
        permanent = create_news("4", Community=True, MobileOnly=True)
        del permanent['Date']
        tab.parse_news([create_news("1", Prop="https://www.warframe.com/tau"), create_news("2", Community=True),
                        create_news("3", Community=True, MobileOnly=True), permanent])
        ids = {key: [news.get_news_id() for news in value] for key, value in tab.alerts['Events'].items()}
        assert ids == {'News': ["1"], 'Community': ["2"], 'Mobile': ["3"], 'Permanent': ["4"]}
        assert tab.alerts['Events']['Permanent'][0].infoLabel.text() == ""

    def test_tooltip_has_no_dates(self, _) -> None:
        tooltip = get_news_tooltip(create_news("1", EventEndDate=create_date("2000000000000"), MobileOnly=True))
        assert len(tooltip.split("\n")) == 1

    def test_newest_first(self, _) -> None:
        tab = NewsWidgetTab()
        data = [create_news("old", Date=create_date("1000000000000")),
                create_news("new", Date=create_date("2000000000000"))]
        tab.parse_news(data)
        assert [news.get_news_id() for news in tab.alerts['Events']['News']] == ["new", "old"]
        assert tab.grids['News'].itemAtPosition(1, 0).layout() is tab.alerts['Events']['News'][0].NewsBox

    def test_priority_news_first_and_highlighted(self, _) -> None:
        tab = NewsWidgetTab()
        tab.parse_news([create_news("new", Date=create_date("2000000000000")), create_news("important", Priority=True)])
        cards = tab.alerts['Events']['News']
        assert [news.get_news_id() for news in cards] == ["important", "new"]
        assert cards[0].news_button.graphicsEffect() is not None
        assert cards[1].news_button.graphicsEffect() is None

    def test_hidden_end_date_is_marked(self, _) -> None:
        end = create_date("2000000000000")
        hidden = get_news_info(create_news("1", EventEndDate=end, HideEndDateModifier=True))
        assert hidden == get_news_info(create_news("1", EventEndDate=end)) + " (endHidden)"

    def test_cards_stay_at_the_same_distance(self, _) -> None:
        def get_positions(count: int) -> list:
            tab = NewsWidgetTab()
            tab.parse_news([create_news(str(i)) for i in range(count)])
            widget = tab.get_widget()
            widget.resize(700, 900)
            widget.show()
            app.processEvents()
            positions = [card.news_button.pos() for card in tab.alerts['Events']['News']]
            widget.close()
            return [(position.x(), position.y()) for position in positions]

        many = get_positions(12)
        for count in (1, 3):
            for position, expected in zip(get_positions(count), many):
                assert position[1] == expected[1]
                assert abs(position[0] - expected[0]) <= 15

    def test_no_popup_windows_while_loading(self, _) -> None:
        windows = []

        class Spy(QtCore.QObject):
            def eventFilter(self, obj, event) -> bool:
                if (event.type() == QtCore.QEvent.Type.Show and obj.isWidgetType() and obj.isWindow()):
                    windows.append(obj)
                return False

        tab = NewsWidgetTab()
        spy = Spy()
        app.installEventFilter(spy)
        tab.parse_news([create_news("1", EventLiveUrl="https://live")])
        app.processEvents()
        app.removeEventFilter(spy)
        assert windows == []

    def test_dates_and_live_link_on_card(self, _) -> None:
        tab = NewsWidgetTab()
        tab.parse_news([create_news("1", EventEndDate=create_date("2000000000000"), EventLiveUrl="https://live?a&b")])
        card = tab.alerts['Events']['News'][0]
        assert len(card.infoLabel.text().split("\n")) == 2
        assert 'href="https://live?a&amp;b"' in card.liveLabel.text()
        assert not card.liveLabel.isHidden()

    def test_changed_news_is_updated_without_new_notification(self, _) -> None:
        tab = NewsWidgetTab()
        with patch.object(tab, "notify_news") as notify:
            tab.parse_news([create_news("1")])
            first = tab.alerts['Events']['News'][0]
            tab.parse_news([create_news("1")])
            assert tab.alerts['Events']['News'][0] is first
            tab.parse_news([create_news("1", Messages=[{'LanguageCode': 'it', 'Message': 'Nuovo'}])])
            assert tab.alerts['Events']['News'][0].get_title() == "Nuovo"
            assert [len(call.args[0]) for call in notify.call_args_list] == [1, 0, 0]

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
        assert len(tab.alerts['Events']['Community']) == 1
        tab.parse_news(data[2:])
        assert [news.get_news_id() for news in tab.alerts['Events']['News']] == ["3", "4"]
        assert tab.alerts['Events']['Community'] == []
        assert tab.grids['News'].itemAtPosition(1, 0).layout() is tab.alerts['Events']['News'][0].NewsBox
        assert tab.grids['News'].itemAtPosition(1, 1).layout() is tab.alerts['Events']['News'][1].NewsBox
        assert not tab.empty_labels['Community'].isHidden()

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
