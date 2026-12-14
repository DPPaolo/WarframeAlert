# coding=utf-8
import sys
from unittest.mock import patch

from PyQt6 import QtWidgets

from warframeAlert.components.widget.GeneralInfoWidget import GeneralInfoWidget, get_dojo_icon, load_dojo_icon
from warframeAlert.utils.logUtils import LogHandler

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)


def create_dojo(tier: int, name: str = "Clan#1", **other) -> dict:
    dojo = {'_id': {'$oid': "dojo" + str(tier)}, 'Name': name, 'Tier': tier}
    dojo.update(other)
    return dojo


def get_lines(widget: GeneralInfoWidget) -> list:
    return [text.text() for _, text in widget.dojo_rows]


def get_tooltip(widget: GeneralInfoWidget) -> str:
    return "\n".join(text.toolTip() for _, text in widget.dojo_rows)


class TestFeaturedDojo():

    def test_tier_names(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(tier) for tier in range(1, 6)])
        lines = get_lines(widget)
        assert lines == ["tier%d: Clan#1" % tier for tier in range(5, 0, -1)]

    def test_same_tier_keeps_file_order(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(1, "Low"), create_dojo(5, "First"), create_dojo(5, "Second")])
        assert get_lines(widget) == ["tier5: First", "tier5: Second", "tier1: Low"]

    def test_list_is_split_in_two_columns(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(tier) for tier in range(1, 6)])
        texts = [text for _, text in widget.dojo_rows]
        assert widget.DojoGrid.itemAtPosition(0, 1).widget() is texts[0]
        assert widget.DojoGrid.itemAtPosition(2, 1).widget() is texts[2]
        assert widget.DojoGrid.itemAtPosition(0, 3).widget() is texts[3]
        assert widget.DojoGrid.itemAtPosition(1, 3).widget() is texts[4]

    def test_unknown_tier(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(7)])
        assert get_lines(widget) == ["Tier 7: Clan#1"]

    def test_empty_data_clears_old_dojo(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(1)])
        widget.parse_featured_dojo([])
        assert get_lines(widget) == []
        assert widget.FeaturedDojo.text() == "N/D"
        assert not widget.FeaturedDojo.isHidden()

    def test_malformed_dojo_is_skipped(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([{}, create_dojo(2)])
        assert get_lines(widget) == ["tier2: Clan#1"]

    def test_tooltip_without_alliance(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(1)])
        assert get_tooltip(widget).count("dojo1") == 1
        assert "noAlliance" in get_tooltip(widget)

    def test_tooltip_lists_hidden_platforms(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(1, HiddenPlatforms={'PLATFORM_IOS': True,
                                                                    'PLATFORM_SWITCH': False})])
        assert "hiddenOn: ios)" in get_tooltip(widget)

    def test_tooltip_without_hidden_platforms(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(1)])
        assert "hiddenOn" not in get_tooltip(widget)

    def test_tooltip_icon_override(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(1, IconOverride=9)])
        assert "IconOverride: 9)" in get_tooltip(widget)
        widget.parse_featured_dojo([create_dojo(1)])
        assert "IconOverride" not in get_tooltip(widget)

    def test_tooltip_with_alliance(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(1, AllianceId={'$oid': "ally"})])
        assert "guildAllianceId ally, " in get_tooltip(widget)

    def test_icon_by_tier_and_override(self) -> None:
        assert get_dojo_icon(5, None) == "MoonLeaderEmblem.png"
        assert get_dojo_icon(2, 4) == "ShadowLeaderEmblem.png"
        assert get_dojo_icon(5, 1) == "DojoTorii.png"
        assert get_dojo_icon(5, 2) == "DojoLaurel.png"
        assert get_dojo_icon(1, 9) == "DojoTennobaum.png"

    def test_unknown_icon_is_reported(self) -> None:
        with patch("builtins.print") as console, patch.object(LogHandler, "err") as log:
            assert get_dojo_icon(5, 42) is None
        console.assert_called_once()
        log.assert_called_once()

    def test_icon_follows_screen_scale(self) -> None:
        for ratio, pixels in ((1.0, 32), (1.25, 40), (1.5, 48), (2.0, 64)):
            pixmap = load_dojo_icon("DojoTorii.png", ratio)
            assert pixmap.width() == pixels
            assert pixmap.devicePixelRatio() == ratio
            assert pixmap.deviceIndependentSize().width() == 32

    def test_icons_are_loaded(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(5), create_dojo(4, IconOverride=42)])
        assert not widget.dojo_rows[0][0].pixmap().isNull()
        assert widget.dojo_rows[1][0].pixmap().isNull()
