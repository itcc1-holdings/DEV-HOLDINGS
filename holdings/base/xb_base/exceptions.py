import odoo


class UserError(odoo.exceptions.UserError):
    def __init__(self, message, help_code=None):
        super().__init__(message)
        self.help_code = help_code


class ValidationError(odoo.exceptions.ValidationError):
    def __init__(self, message, help_code=None):
        super().__init__(message)
        self.help_code = help_code


Warning = UserError  # pylint: disable=W0622


ERRORS = (UserError, ValidationError, Warning)
