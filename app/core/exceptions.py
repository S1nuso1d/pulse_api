"""Доменные исключения бизнес-логики."""


class ActiveMembershipExists(Exception):
    """У клиента уже есть действующий абонемент."""


class NoActiveMembership(Exception):
    """У клиента нет действующего абонемента."""
