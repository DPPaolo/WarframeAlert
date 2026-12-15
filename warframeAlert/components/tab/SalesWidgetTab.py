# coding=utf-8
from PyQt6 import QtWidgets, QtCore

from warframeAlert.components.common.InGameMarketBox import InGameMarketBox
from warframeAlert.components.common.SalesBox import SalesBox
from warframeAlert.constants.warframeTypes import FlashSales, FlashSale, InGameMarket
from warframeAlert.services.optionHandlerService import OptionsHandler
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils
from warframeAlert.utils.commonUtils import print_traceback
from warframeAlert.utils.gameTranslationUtils import get_item_names, get_market_category_name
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
        self.in_game_market_data = None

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
        self.gridInGameItems.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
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

    def update_in_game_market(self, data: InGameMarket) -> None:
        if (OptionsHandler.get_option("Tab/Market") == 1):
            try:
                self.parse_in_game_market(data)
            except Exception as er:
                LogHandler.err(translate("salesWidgetTab", "inGameMarketError") + ": " + str(er))
                print_traceback(translate("salesWidgetTab", "inGameMarketError") + ": " + str(er))
                self.reset_in_game_market()
        else:
            self.reset_in_game_market()

    def parse_in_game_market(self, data: InGameMarket) -> None:
        categories = data.get("LandingPage", {}).get("Categories", [])
        if (categories == self.in_game_market_data):
            return
        self.reset_in_game_market()
        valid = []
        for category in categories:
            try:
                items = list(category.get("Items", []))
                if (not all(isinstance(item, str) for item in items)):
                    raise TypeError("Items")
                if (len(items) > 0):
                    valid.append((category, items))
            except Exception as er:
                LogHandler.err(translate("salesWidgetTab", "inGameMarketError") + ": " + repr(er))
        names = get_item_names(sorted({item for _, items in valid for item in items}))
        for category, items in valid:
            category_name = category.get("CategoryName", "")
            box = InGameMarketBox()
            box.set_in_game_data(category_name, get_market_category_name(category_name, category.get("Name", "")),
                                 category.get("Icon", ""), category.get("AddToMenu", False),
                                 [names[item] for item in items])
            self.gridInGameItems.addWidget(box.MarketFrame, len(self.alerts['InGameMarket']), 0)
            self.alerts['InGameMarket'].append(box)
        self.in_game_market_data = categories

    def reset_in_game_market(self) -> None:
        for box in self.alerts['InGameMarket']:
            self.gridInGameItems.removeWidget(box.MarketFrame)
            box.remove()
        self.alerts['InGameMarket'] = []
        self.in_game_market_data = None
