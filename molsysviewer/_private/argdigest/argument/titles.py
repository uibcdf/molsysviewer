from ...exceptions import ArgumentError


def digest_titles(titles, caller=None):
    if isinstance(titles, (list, tuple)) and all(isinstance(title, str) and title.strip() for title in titles):
        return tuple(titles)
    raise ArgumentError("titles", value=titles, caller=caller, message=" Supply a sequence of nonempty view titles.")
