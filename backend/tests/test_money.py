import pytest

from app.core.money import paise_to_inr_display, rupees_to_paise


@pytest.mark.parametrize("text,paise", [("8500.00", 850000), ("8500", 850000), ("0.01", 1), ("1234.5", 123450), ("123456.00", 12345600), ("-500.00", -50000), ("0", 0)])
def test_rupees_to_paise(text, paise):
    result = rupees_to_paise(text)
    assert result == paise and type(result) is int


@pytest.mark.parametrize("bad", ["1.234", "abc", "", "1,000", "₹10", "10.", ".5", "1e3", "--5"])
def test_rupees_to_paise_rejects_bad_text(bad):
    with pytest.raises(ValueError):
        rupees_to_paise(bad)


@pytest.mark.parametrize("bad", [8500.0, 8500, None])
def test_rupees_to_paise_rejects_non_strings(bad):
    with pytest.raises(TypeError):
        rupees_to_paise(bad)


def test_no_float_drift():
    assert rupees_to_paise("0.07") == 7 and rupees_to_paise("19.99") == 1999 and rupees_to_paise("1.15") == 115
    assert sum(rupees_to_paise("0.10") for _ in range(10)) == rupees_to_paise("1.00")


@pytest.mark.parametrize("paise,shown", [
    (850000, "₹8,500.00"), (12345600, "₹1,23,456.00"), (0, "₹0.00"), (5, "₹0.05"), (99900, "₹999.00"), (100000, "₹1,000.00"),
    (10000000, "₹1,00,000.00"), (123456789012, "₹1,23,45,67,890.12"), (-50000, "-₹500.00"),
])
def test_paise_to_inr_display(paise, shown):
    assert paise_to_inr_display(paise) == shown


def test_display_rejects_floats_and_bools():
    for bad in (1.5, True, "100"):
        with pytest.raises(TypeError):
            paise_to_inr_display(bad)


def test_round_trip():
    for text in ("8500.00", "1.01", "99999999.99"):
        shown = paise_to_inr_display(rupees_to_paise(text))
        assert rupees_to_paise(shown.replace("₹", "").replace(",", "")) == rupees_to_paise(text)
