from ...exceptions import ArgumentError


def digest_card_id(card_id, caller=None):
    if isinstance(card_id, str) and card_id.strip() and len(card_id) <= 200:
        return card_id
    raise ArgumentError("card_id", value=card_id, caller=caller, message="Expected a result plot card ID.")
