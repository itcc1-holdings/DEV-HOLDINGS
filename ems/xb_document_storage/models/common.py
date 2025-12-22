from odoo import fields, models, api, _


DOCUMENT_STORE_TYPES = [
    ('physical', _("Physical Stored")),
    ('digital', _("Not Stored")),
    ('to_be_store', _("To be Stored")),
]

DOCUMENTS_LOCATION_TYPES = [
    ('internal', _("Internal")),
    ('external', _("External")),
    ('virtual', _("Virtual")),
]

DOCUMENTS_LOCATION_TYPES_DEFAULT = DOCUMENTS_LOCATION_TYPES[0][0]

DOCUMENTS_OPERATION_TYPES = [
    ('receive', _("Receive")),
    ('request', _("Request")),
    ('transfer', _("Transfer")),
    ('lend', _("Lend")),
    ('return', _("Return")),
    ('destroy', _("Destroy")),
]

DOCUMENTS_OPERATION_TYPES_DEFAULT = DOCUMENTS_OPERATION_TYPES[0][0]

DOCUMENTS_TRANSFER_STATES = [
    ('draft', _("Draft")),
    ('submit', _("Submitted")),
    ('process', _("In Process")),
    ('done', _("Done")),
    ('cancel', _("Canceled")),
]

DOCUMENTS_TRANSFER_STATES_DEFAULT = DOCUMENTS_TRANSFER_STATES[0][0]


