##############################################################################
#
#    Copyright Domiup (<http://domiup.com>).
#
##############################################################################

from . import models
from . import wizard


def uninstall_hook(env):
    env['ir.model'].search([('model', '=', 'approval.request')]).write({'is_mailing_enabled': False})
