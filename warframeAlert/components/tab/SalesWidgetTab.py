# coding=utf-8
from PyQt6 import QtWidgets, QtCore

from warframeAlert.components.common.InGameMarketBox import InGameMarketBox
from warframeAlert.components.common.SalesBox import SalesBox
from warframeAlert.constants.warframeTypes import FlashSales, FlashSale, InGameMarket, InGameMarketLandingPage
from warframeAlert.services.optionHandlerService import OptionsHandler
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils
from warframeAlert.utils.commonUtils import print_traceback, remove_widget
from warframeAlert.utils.gameTranslationUtils import get_item_names
from warframeAlert.utils.logUtils import LogHandler


SALE_SECTIONS = {'Featured': "featuredItems", 'Discount': "discountedItems",
                 'Daily': "dailyItems", 'Hidden': "hiddenItems"}


def is_shown_in_market(sales: FlashSale) -> bool:
    return sales.get('ShowInMarket', False) and sales.get('HideFromMarket', True)


def get_sale_section(sales: FlashSale) -> str:
    if (sales.get('DailySaleGenerated', False)):
        return 'Daily'
    if (sales.get('Discount', 0) > 0):
        return 'Discount'
    return 'Featured' if is_shown_in_market(sales) else 'Hidden'


def get_sale_order(box: SalesBox) -> tuple:
    banner = box.data.get('BannerIndex')
    return (banner is None, banner or 0, int(box.SaleTime.get_time()), box.get_item_name())


def create_scroll_area(widget: QtWidgets.QWidget) -> QtWidgets.QScrollArea:
    area = QtWidgets.QScrollArea()
    area.setWidgetResizable(True)
    area.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setWidget(widget)
    return area


class SalesWidgetTab():

    def __init__(self) -> None:
        self.alerts = {'FlashSales': {section: [] for section in SALE_SECTIONS}, 'InGameMarket': []}

        self.SalesWidget = QtWidgets.QWidget()
        self.salesTabber = QtWidgets.QTabWidget()

        self.salesGrids = {}
        for section, title in SALE_SECTIONS.items():
            widget = QtWidgets.QWidget()
            grid = QtWidgets.QGridLayout(widget)
            grid.setColumnStretch(0, 1)
            grid.setColumnStretch(1, 1)
            grid.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
            self.salesGrids[section] = grid
            self.salesTabber.addTab(create_scroll_area(widget), translate("salesWidgetTab", title))

        self.InGameMarketWidget = QtWidgets.QWidget()
        self.gridInGameItems = QtWidgets.QGridLayout(self.InGameMarketWidget)
        self.salesTabber.addTab(create_scroll_area(self.InGameMarketWidget),
                                translate("salesWidgetTab", "inGameItems"))

        self.gridSales = QtWidgets.QGridLayout(self.SalesWidget)
        self.gridSales.addWidget(self.salesTabber, 0, 0)
        self.gridSales.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)

        self.SalesWidget.setLayout(self.gridSales)

    def get_widget(self) -> QtWidgets.QWidget:
        return self.SalesWidget

    def update_sales(self, data: FlashSales) -> None:
        if (OptionsHandler.get_option("Tab/Market") == 1):
            try:
                self.parse_sales(data)
            except Exception as er:
                LogHandler.err(translate("salesWidgetTab", "salesError") + ": " + str(er))
                print_traceback(translate("salesWidgetTab", "salesError") + ": " + str(er))
                self.reset_sales()
                return
        else:
            self.reset_sales()

    def parse_sales(self, data: FlashSales) -> None:
        old_boxes = {box.data['TypeName']: box for boxes in self.alerts['FlashSales'].values() for box in boxes}
        names = get_item_names([sales['TypeName'] for sales in data if 'TypeName' in sales])
        parsed = {section: [] for section in SALE_SECTIONS}
        seen = set()
        for sales in data:
            try:
                key = sales['TypeName']
                end = sales['EndDate']['$date']['$numberLong']
                if ('ProductExpiryOverride' in sales):
                    end = sales['ProductExpiryOverride']['$date']['$numberLong']
                if (key in seen or int(end[:10]) - int(timeUtils.get_local_time()) <= 0):
                    continue

                box = old_boxes.get(key)
                if (box is None or box.data != sales):
                    box = self.create_sales_box(sales, names[key], end)
                parsed[get_sale_section(sales)].append(box)
                seen.add(key)
            except Exception as er:
                LogHandler.err(translate("salesWidgetTab", "salesError") + ": " + repr(er))
                print_traceback(translate("salesWidgetTab", "salesError") + ": " + repr(er))

        self.show_sales(parsed)

    def create_sales_box(self, sales: FlashSale, item: str, end: str) -> SalesBox:
        init = timeUtils.get_time(sales['StartDate']['$date']['$numberLong'])
        box = SalesBox()
        box.data = sales
        box.set_sales_data(item, sales.get('RegularOverride', 0), sales.get('PremiumOverride', 0),
                           sales.get('Discount', 0), end)
        box.set_other_sales_data(sales, init)
        box.SaleTime.TimeOut.connect(self.remove_expired_sales)
        return box

    def show_sales(self, parsed: dict) -> None:
        kept = [box for boxes in parsed.values() for box in boxes]
        for key, grid in self.salesGrids.items():
            for box in self.alerts['FlashSales'][key]:
                grid.removeWidget(box.SalesFrame)
                if (box not in kept):
                    box.remove()
        for key, grid in self.salesGrids.items():
            boxes = sorted(parsed[key], key=get_sale_order)
            for i in range(0, len(boxes)):
                grid.addWidget(boxes[i].SalesFrame, i // 2, i % 2)
            self.alerts['FlashSales'][key] = boxes

    def remove_expired_sales(self) -> None:
        self.show_sales({key: [box for box in boxes if not box.is_expired()]
                         for key, boxes in self.alerts['FlashSales'].items()})

    def reset_sales(self) -> None:
        self.show_sales({section: [] for section in SALE_SECTIONS})

    def update_in_game_market(self, data: InGameMarket):
        if (OptionsHandler.get_option("Tab/Market") == 1):
            try:
                self.parse_in_game_market(data)
            except Exception as er:
                LogHandler.err(translate("salesWidgetTab", "inGameMarketError") + ": " + str(er))
                print_traceback(translate("salesWidgetTab", "inGameMarketError") + ": " + str(er))
                self.reset_in_game_market()
                return
        else:
            self.reset_in_game_market()


    def parse_in_game_market(self, data: InGameMarket) -> None:
        self.reset_in_game_market()
        n_in_game_market = len(self.alerts['InGameMarket'])
        for sales in data:
            if ("LandingPage" in sales):
                landing_page: InGameMarketLandingPage = InGameMarket["LandingPage"]
                if ("Categories" in landing_page):
                    for category in landing_page["Categories"]:
                        category_name = category["CategoryName"]
                        name = category["Name"]
                        icon = category["Icon"]
                        add_to_menu = category["AddToMenu"] if ("AddToMenu" in category) else False
                        items = category["Items"]

                        temp = InGameMarketBox()
                        temp.set_in_game_data(category_name, name, icon, add_to_menu, items)
                        self.alerts['InGameMarket'].add(temp)

        self.add_in_game_market(n_in_game_market)

    def add_in_game_market(self, n_in_game_market: int) -> None:
        for i in range(n_in_game_market, len(self.alerts['InGameMarket'])):
            if (not self.alerts['InGameMarket'][i].is_expired()):
                self.gridInGameItems.addLayout(self.alerts['InGameMarket'][i].MerBox,
                                                 self.gridInGameItems.count(), 0)


    def reset_in_game_market(self) -> None:
        cancelled = []
        for i in range(0, len(self.alerts['InGameMarket'])):
            cancelled.append(i)
        i = len(cancelled)
        while i > 0:
            self.alerts['InGameMarket'][cancelled[i - 1]].hide()
            remove_widget(self.alerts['InGameMarket'][cancelled[i - 1]].MerBox)
            del self.alerts['InGameMarket'][cancelled[i - 1]]
            i -= 1
