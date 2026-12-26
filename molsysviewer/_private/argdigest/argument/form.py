from molsysviewer._private.exceptions import ArgumentError

methods_where_bool = ["molsysmt.basic.compare.compare"]


def digest_form(form, caller=None):
    """Validate molecular forms or the quantity backend selected by a configuration call.

    Quantity form and parser preferences each accept a single supported PyUnitWizard name.

    Parameters
    ----------
    form: str or list of str
        The name or names of the forms.

    caller: str, optional
        Name of the function or method that is being digested.

    Returns
    -------
     str or list of str
        The name or names of the forms.

    Raises
    ------
    ArgumentError
        The supplied name is unsupported for this caller.

    """
    from argdigest.core.caller import caller_matches

    # The configuration API uses "form" for a PyUnitWizard backend.
    quantity_form = caller_matches(caller, "molsysviewer.config.set_default_quantities_form")
    if quantity_form or caller_matches(caller, "molsysviewer.config.set_default_quantities_parser"):
        from molsysviewer._pyunitwizard import puw

        supported = puw.configure.get_libraries_supported() if quantity_form else puw.configure.get_parsers_supported()
        if isinstance(form, str) and form.lower() in supported:
            return form.lower()
        raise ArgumentError("form", value=form, caller=caller, message=f"Choose one of {supported}.")

    from molsysmt.form import _dict_forms_lowercase, is_file

    if caller in methods_where_bool:
        if isinstance(form, bool):
            return form

    if isinstance(form, (list, tuple)):
        return [digest_form(ii, caller=caller) for ii in form]
    else:
        if is_file(form):
            return form
        else:
            try:
                return _dict_forms_lowercase[form.lower()]
            except:  # noqa: E722
                pass

    raise ArgumentError("form", value=form, caller=caller, message=None)
