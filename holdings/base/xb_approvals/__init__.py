from odoo import api, SUPERUSER_ID

from . import models
from . import wizard


def post_init_hook(env):
    companies = env['res.company'].search([])
    companies._generate_approval_request_type()
