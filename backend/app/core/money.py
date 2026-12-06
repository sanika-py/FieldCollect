import re
from decimal import Decimal

_RUPEES = re.compile(r"^-?\d{1,15}(\.\d{1,2})?$")


def rupees_to_paise(value: str) -> int:
    if not isinstance(value, str):
        raise TypeError("rupees_to_paise needs a string; floats and ints are not accepted")
    text = value.strip()
    if not _RUPEES.match(text):
        raise ValueError(f"invalid rupee amount: {value!r} (digits with at most 2 decimals, no commas or symbols)")
    return int(Decimal(text) * 100)


def paise_to_inr_display(paise: int) -> str:
    if isinstance(paise, bool) or not isinstance(paise, int):
        raise TypeError("paise_to_inr_display needs an int number of paise")
    sign = "-" if paise < 0 else ""
    rupees, rest = divmod(abs(paise), 100)
    digits = str(rupees)
    if len(digits) > 3:
        head, tail = digits[:-3], digits[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        digits = ",".join(groups + [tail])
    return f"{sign}₹{digits}.{rest:02d}"
