from . import models
from . import wizard


from odoo import api, SUPERUSER_ID


def _migrate_project(env):
    print('Start Migrate')
    company_ids = env['res.company'].search([])
    standard_project_other = env.ref(
        'cc1_project.other_project', raise_if_not_found=False)
    if standard_project_other:
        for company in company_ids:
            project_other = env['project.project'].search([
                ('company_id', '=', company.id),
                ('project_type', '=', 'other_task')
            ], limit=1)
            if not project_other:
                project_other = standard_project_other.copy(
                    default={'tasks': False, 'company_id': company.id})
                project_other.name = 'Other Project (%s)' % (company.name)
                project_other.company_id = company.id

            projects = env['project.project'].search(
                [('project_type', '!=', 'other_task'), ('company_id', '=', company.id)])
            tasks = env['project.task'].search(
                [('project_id', 'in', projects.ids)])
            tasks.with_context(ignore_check_project_type=True).write({
                'project_type': project_other.project_type,
                'project_id': project_other.id
            })


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    _migrate_project(env)
