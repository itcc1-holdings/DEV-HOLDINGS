from odoo import api, SUPERUSER_ID
from odoo.addons.cc1_project import _migrate_project


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    _migrate_project(env)
