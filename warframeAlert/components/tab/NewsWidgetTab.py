# coding=utf-8
import json

from PyQt6 import QtWidgets, QtCore, QtGui

from warframeAlert.components.common.CommonImageButton import CommonImageButton
from warframeAlert.components.common.GlobalUpgrade import GlobalUpgrade
from warframeAlert.constants.warframeTypes import GlobalUpgrades, Events
from warframeAlert.services.notificationService import NotificationService
from warframeAlert.services.optionHandlerService import OptionsHandler
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils, commonUtils
from warframeAlert.utils.commonUtils import remove_widget, bool_to_yes_no, get_last_item_with_backslash
from warframeAlert.utils.fileUtils import get_separator, get_cur_dir
from warframeAlert.utils.gameTranslationUtils import get_node, get_upgrade_type, get_item_name_en
from warframeAlert.utils.logUtils import LogHandler
from warframeAlert.utils.stringUtils import divide_message
from warframeAlert.utils.warframeUtils import get_operation_type


def get_localized_text(entries: list, field: str, language: str) -> str:
    texts = {entry['LanguageCode']: entry[field] for entry in entries if entry.get(field)}
    for code in (language, "it", "en"):
        if (code in texts):
            return texts[code]
    return ""


def clean_image_url(url: str) -> str:
    return url.replace(" ", "").split("?")[0]


def get_news_date(news: dict, key: str) -> str:
    try:
        return timeUtils.get_time(news[key]['$date']['$numberLong'])
    except KeyError:
        return "???"


def get_news_timestamp(news: dict) -> int:
    try:
        return int(news['Date']['$date']['$numberLong'])
    except KeyError:
        return 0


def get_news_info(news: dict) -> str:
    lines = []
    if ('Date' in news):
        lines.append(translate("newsWidgetTab", "newsInit") + " " + get_news_date(news, 'Date'))
    if ('EventStartDate' in news):
        lines.append(translate("newsWidgetTab", "eventInit") + " " + get_news_date(news, 'EventStartDate'))
    if ('EventEndDate' in news):
        end = translate("newsWidgetTab", "eventEnd") + " " + get_news_date(news, 'EventEndDate')
        if (news.get('HideEndDateModifier')):
            end += " (" + translate("newsWidgetTab", "endHidden") + ")"
        lines.append(end)
    return "\n".join(lines)


def get_news_tooltip(news: dict) -> str:
    lines = []
    if ('EventLiveUrl' in news):
        lines.append(translate("newsWidgetTab", "newsSite") + ": " + news['EventLiveUrl'])
    lines.append(translate("newsWidgetTab", "priority") + ": " + bool_to_yes_no(news.get('Priority', False)))
    return "\n".join(lines)


def get_news_section(news: dict) -> str:
    if ('Date' not in news):
        return 'Permanent'
    if (news.get('MobileOnly')):
        return 'Mobile'
    if (news.get('Community')):
        return 'Community'
    return 'News'


class NewsWidgetTab():
    def __init__(self) -> None:
        self.NewsWidgetTab = QtWidgets.QWidget()
        sections = (('News', "newsLabel"), ('Community', "communityLabel"),
                    ('Mobile', "mobileLabel"), ('Permanent', "permanentLabel"))
        self.alerts = {'Events': {key: [] for key, _ in sections}, 'GlobalUpgrades': []}
        self.discarded_news = []
        self.DEFAULT_IMAGE_PATH = "assets" + get_separator() + "image" + get_separator() + "default_news_image.jpg"

        self.NewsTabber = QtWidgets.QTabWidget()
        self.grids = {}
        self.empty_labels = {}

        for key, label in sections:
            widget = QtWidgets.QWidget()
            grid = QtWidgets.QGridLayout(widget)
            empty_label = QtWidgets.QLabel(translate("newsWidgetTab", "noNews"))
            empty_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(empty_label, 0, 0, 1, 2)
            grid.setColumnStretch(0, 1)
            grid.setColumnStretch(1, 1)
            grid.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)

            scroll_bar = QtWidgets.QScrollArea()
            scroll_bar.setWidgetResizable(True)
            scroll_bar.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll_bar.setBackgroundRole(QtGui.QPalette.ColorRole.NoRole)
            scroll_bar.setWidget(widget)

            self.NewsTabber.addTab(scroll_bar, translate("newsWidgetTab", label))
            self.grids[key] = grid
            self.empty_labels[key] = empty_label

        self.NewsLabel = QtWidgets.QLabel("")

        self.upgradeGrid = QtWidgets.QGridLayout()

        self.gridNews = QtWidgets.QGridLayout(self.NewsWidgetTab)
        self.gridNews.addLayout(self.upgradeGrid, 0, 0, 1, 3)
        self.gridNews.addWidget(self.NewsLabel, 1, 0, 1, 3)
        self.gridNews.addWidget(self.NewsTabber, 2, 0, 1, 3)
        self.gridNews.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)

        self.NewsWidgetTab.setLayout(self.gridNews)

    def get_widget(self) -> QtWidgets.QWidget:
        return self.NewsWidgetTab

    def update_news(self, data: Events) -> None:
        try:
            self.parse_news(data)
        except Exception as er:
            LogHandler.err(translate("newsWidgetTab", "newsError") + ": " + str(er))
            commonUtils.print_traceback(translate("newsWidgetTab", "newsError") + ": " + str(er))
            self.reset_news()

    def parse_news(self, data: Events) -> None:
        old_news = {news.get_news_id(): news for section in self.alerts['Events'].values() for news in section}
        language = OptionsHandler.get_option("Language", str)
        parsed = {key: [] for key in self.alerts['Events']}
        for news in data:
            news_id = None
            try:
                news_id = news['_id']['$oid']
                signature = json.dumps(news, sort_keys=True) + language
                widget = old_news.get(news_id)
                if (widget is not None and widget.signature == signature):
                    widget.update_image_news_button()
                else:
                    widget = self.create_news(news, language)
                    if (widget is None):
                        continue
                    widget.signature = signature
            except Exception as er:
                LogHandler.err(translate("newsWidgetTab", "newsError") + ": " + str(er))
                commonUtils.print_traceback(translate("newsWidgetTab", "newsError") + ": " + str(er))
                widget = old_news.get(news_id)
                if (widget is None):
                    continue
            parsed[widget.section].append(widget)

        for key in parsed:
            parsed[key].sort(key=lambda item: (item.priority, item.timestamp), reverse=True)

        if (parsed != self.alerts['Events']):
            self.show_news(parsed)
        self.notify_news([news for section in parsed.values() for news in section
                          if news.get_news_id() not in old_news])
        self.reset_news()

    def create_news(self, news: dict, language: str) -> CommonImageButton | None:
        message = get_localized_text(news['Messages'], 'Message', language)
        if (not message):
            return None
        if (message.startswith("/Lotus/")):
            message = get_item_name_en(message)

        forum_url = news.get('Prop', "")
        if (forum_url == "" and 'Links' in news):
            forum_url = get_localized_text(news['Links'], 'Link', language)
            if (not forum_url):
                return None

        if ('ImageUrl' in news):
            url = clean_image_url(news['ImageUrl'])
        elif ('Icon' in news):
            url = clean_image_url(news['Icon'])
        else:
            url = get_cur_dir() + get_separator() + self.DEFAULT_IMAGE_PATH

        temp = CommonImageButton(news['_id']['$oid'])
        temp.section = get_news_section(news)
        temp.timestamp = get_news_timestamp(news)
        temp.priority = bool(news.get('Priority'))
        if (temp.priority):
            temp.highlight()
        temp.set_text_news_button(divide_message(message))
        temp.set_news_url(forum_url)
        temp.set_tooltip(get_news_tooltip(news))
        temp.set_info_news(get_news_info(news))
        if ('EventLiveUrl' in news):
            temp.set_live_url(translate("newsWidgetTab", "newsSite"), news['EventLiveUrl'])
        temp.set_image_news(get_last_item_with_backslash(url), url)
        return temp

    def show_news(self, parsed: dict) -> None:
        for key, grid in self.grids.items():
            for news in self.alerts['Events'][key]:
                grid.removeItem(news.NewsBox)
                news.NewsBox.setParent(None)
                if (news not in parsed[key]):
                    remove_widget(news.NewsBox)
                    if (news.is_downloading()):
                        self.discarded_news.append(news)
            for i in range(0, len(parsed[key])):
                grid.addLayout(parsed[key][i].NewsBox, 1 + int(i / 2), i % 2, QtCore.Qt.AlignmentFlag.AlignTop)
                parsed[key][i].show()
            self.alerts['Events'][key] = parsed[key]

    def update_news_info(self, build_label: str, game_time: int) -> None:
        translated_time = timeUtils.get_time(str(game_time * 1000))
        console = "PC"

        news_text = translate("newsWidgetTab", "version") + " " + console + "\t"
        news_text += translate("newsWidgetTab", "build") + ": " + build_label + "\t"
        news_text += translate("newsWidgetTab", "time") + ": " + translated_time
        self.NewsLabel.setText(news_text)

    def notify_news(self, new_news: list) -> None:
        for news in new_news:
            NotificationService.send_notification(
                translate("newsWidgetTab", "newNews!"),
                news.get_title(),
                None)

    def update_global_upgrades(self, data: GlobalUpgrades) -> None:
        try:
            self.parse_global_upgrade(data)
        except Exception as er:
            LogHandler.err(translate("newsWidgetTab", "globalUpgradeError") + ": " + str(er))
            commonUtils.print_traceback(translate("newsWidgetTab", "globalUpgradeError") + ": " + str(er))
            self.reset_global_upgrades()

    def parse_global_upgrade(self, data: GlobalUpgrades) -> None:
        self.reset_global_upgrades()
        if (data):
            n_upgrade = len(self.alerts['GlobalUpgrades'])
            for upgrade in data:
                init = timeUtils.get_time(upgrade['Activation']['$date']['$numberLong'])
                end = upgrade['ExpiryDate']['$date']['$numberLong']
                upgrade_id = upgrade['_id']['$oid']

                remaining_time = int(end[:10]) - int(timeUtils.get_local_time())
                if (remaining_time > 0):
                    found = 0

                    for upgrades in self.alerts['GlobalUpgrades']:
                        if (upgrades.get_id() == upgrade_id):
                            found = 1

                    if (found == 0):
                        upgrade_type = upgrade['UpgradeType']
                        operation = get_operation_type(upgrade['OperationType'])
                        value = upgrade['Value']
                        if ('LocalizeTag' in upgrade):
                            tag = get_last_item_with_backslash(upgrade['LocalizeTag'])
                        else:
                            tag = ""
                        if ('LocalizeDescTag' in upgrade):
                            desc = get_last_item_with_backslash(upgrade['LocalizeDescTag'])
                        else:
                            desc = ""
                        if ('Nodes' in upgrade):
                            node = []
                            for nodes in upgrade['Nodes']:
                                node.append(get_node(nodes))
                        else:
                            node = []
                        if ('ValidType' in upgrade):
                            valid_type = get_upgrade_type(upgrade['ValidType'])
                        else:
                            valid_type = ""
                        temp = GlobalUpgrade(upgrade_id)
                        temp.set_upgrade_data(init, end, upgrade_type, operation, value, node)
                        temp.set_other_data(tag, desc, valid_type)

                        self.alerts['GlobalUpgrades'].append(temp)
                        del temp

            self.add_global_upgrades(n_upgrade)

    def add_global_upgrades(self, n_upgrade: int) -> None:
        for i in range(n_upgrade, len(self.alerts['GlobalUpgrades'])):
            upgrade = self.alerts['GlobalUpgrades'][i]
            self.upgradeGrid.addLayout(upgrade.UpgradeBox, int(i / 3), i % 3)
            NotificationService.send_notification(
                translate("newsWidgetTab", "newBooster!"),
                upgrade.to_string(),
                upgrade.get_image())

    def reset_news(self) -> None:
        for key, label in self.empty_labels.items():
            label.setHidden(len(self.alerts['Events'][key]) > 0)

    def reset_global_upgrades(self) -> None:
        upgrades = self.alerts['GlobalUpgrades']
        expired = [upgrade for upgrade in upgrades if upgrade.is_expired()]
        if (not expired):
            return
        for upgrade in upgrades:
            self.upgradeGrid.removeItem(upgrade.UpgradeBox)
            upgrade.UpgradeBox.setParent(None)
        for upgrade in expired:
            upgrade.hide()
            remove_widget(upgrade.UpgradeBox)
            upgrades.remove(upgrade)
        for i in range(0, len(upgrades)):
            self.upgradeGrid.addLayout(upgrades[i].UpgradeBox, int(i / 3), i % 3)
