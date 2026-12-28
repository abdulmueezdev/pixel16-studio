import pytest
from test_engine import MOCK

from api.upload import CONTRACT, FORM, validator


def test_v2_contract():
    assert CONTRACT["info"]["version"] == "2.1.0"
    validator("Palettes").validate(MOCK["listPalettes"])
    assert set(CONTRACT["paths"]) == {"/api/v1/health", "/api/v1/palettes", "/api/v1/convert"}
    for key in ("convert", "convertIcon", "convertScene"):
        validator("Conversion").validate(MOCK[key])
    for key, default in (("theme_id", "none"), ("framing", "contain")):
        assert FORM.schema["properties"][key]["default"] == default
    assert [p["id"] for p in MOCK["listPalettes"]["palettes"]] == [
        "Pixel16-32",
        "Pixel16-Medieval-32",
        "Pixel16-DarkFantasy-32",
        "Adaptive Oklab K-Means",
    ]


@pytest.mark.parametrize("preset,minimum", [("avatar", 12), ("icon", 6), ("scene", 24)])
def test_wire_limits(preset, minimum):
    fields = dict(MOCK["formFields"][preset], image="")
    for p in MOCK["listPalettes"]["palettes"]:
        for n in (minimum, 64):
            FORM.validate(
                dict(
                    fields,
                    grid_size="8x512",
                    max_colors=n,
                    scale_factor=3,
                    palette_id=p["id"],
                    theme_id="darkfantasy",
                )
            )
    for key, invalid in {
        "grid_size": ["7x8", "8x513", "519x9", "08x8", "8X8"],
        "max_colors": [minimum - 1, 65],
        "palette_id": ["DuoKhata-32", "Sweetie 16", "DawnBringer 32", "Endesga 32"],
        "theme_id": ["gothic"],
        "scale_factor": [1, 5],
        "framing": ["stretch"] if preset == "scene" else ["cover"],
    }.items():
        for value in invalid:
            assert not FORM.is_valid({**fields, key: value})
