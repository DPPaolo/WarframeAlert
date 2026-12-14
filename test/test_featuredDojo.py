# coding=utf-8
import sys

from PyQt6 import QtWidgets

from warframeAlert.components.widget.GeneralInfoWidget import GeneralInfoWidget

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)


def create_dojo(tier: int, name: str = "Clan#1", **other) -> dict:
    dojo = {'_id': {'$oid': "dojo" + str(tier)}, 'Name': name, 'Tier': tier}
    dojo.update(other)
    return dojo


class TestFeaturedDojo():

    def test_tier_names(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(tier) for tier in range(1, 6)])
        lines = widget.FeaturedDojo.text().split("\n")
        assert lines == ["tier%d: Clan#1" % tier for tier in range(5, 0, -1)]

    def test_same_tier_keeps_file_order(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(1, "Low"), create_dojo(5, "First"), create_dojo(5, "Second")])
        assert widget.FeaturedDojo.text() == "tier5: First\ntier5: Second\ntier1: Low"

    def test_unknown_tier(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(7)])
        assert widget.FeaturedDojo.text() == "Tier 7: Clan#1"

    def test_empty_data_clears_old_dojo(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(1)])
        widget.parse_featured_dojo([])
        assert widget.FeaturedDojo.text() == "N/D"
        assert widget.FeaturedDojo.toolTip() == ""

    def test_malformed_dojo_is_skipped(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([{}, create_dojo(2)])
        assert widget.FeaturedDojo.text() == "tier2: Clan#1"

    def test_tooltip_without_alliance(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(1)])
        assert widget.FeaturedDojo.toolTip().count("dojo1") == 1
        assert "noAlliance" in widget.FeaturedDojo.toolTip()

    def test_tooltip_lists_hidden_platforms(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(1, HiddenPlatforms={'PLATFORM_IOS': True,
                                                                    'PLATFORM_SWITCH': False})])
        assert "hiddenOn: ios)" in widget.FeaturedDojo.toolTip()

    def test_tooltip_without_hidden_platforms(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(1)])
        assert "hiddenOn" not in widget.FeaturedDojo.toolTip()

    def test_tooltip_icon_override(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(1, IconOverride=9)])
        assert "IconOverride: 9)" in widget.FeaturedDojo.toolTip()
        widget.parse_featured_dojo([create_dojo(1)])
        assert "IconOverride" not in widget.FeaturedDojo.toolTip()

    def test_tooltip_with_alliance(self) -> None:
        widget = GeneralInfoWidget()
        widget.parse_featured_dojo([create_dojo(1, AllianceId={'$oid': "ally"})])
        assert "guildAllianceId ally, " in widget.FeaturedDojo.toolTip()
