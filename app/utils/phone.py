import re

_SEPARATORS = re.compile(r"[\s\-().]")
_DIGITS = re.compile(r"[0-9]+")


def normalize_phone(raw: str) -> str:
    """Приводит телефон к каноническому виду `+<цифры>`.

    - пробелы, дефисы, точки и скобки удаляются;
    - российские форматы `8XXXXXXXXXX`, `7XXXXXXXXXX`, `XXXXXXXXXX` (10 цифр)
      превращаются в `+7XXXXXXXXXX`, чтобы один и тот же номер не регистрировался дважды;
    - прочие номера считаются международными и получают `+` в начало;
    - в итоге должно получиться от 10 до 15 цифр.

    Бросает ValueError, если номер некорректен.
    """
    value = _SEPARATORS.sub("", raw)
    has_plus = value.startswith("+")
    digits = value[1:] if has_plus else value

    if not _DIGITS.fullmatch(digits):
        raise ValueError(
            "Телефон может содержать только цифры, пробелы, дефисы, скобки и ведущий +"
        )

    if not has_plus:
        if len(digits) == 11 and digits[0] in "78":
            digits = "7" + digits[1:]
        elif len(digits) == 10:
            digits = "7" + digits

    if not 10 <= len(digits) <= 15:
        raise ValueError("Телефон должен содержать от 10 до 15 цифр")
    return "+" + digits
