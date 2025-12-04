from . import models

def migrate_project(env):
    company_ids = env['res.company'].search([])
    for company in company_ids:
        projects = env['project.project'].search_read([('company_id', '=', company.id)], ['id', 'name', 'user_id', 'members'])
        for item in projects:
            team_id = env['project.task.team'].search([('name', '=', item['name'])], limit=1)
            if not team_id:
                team_id = env['project.task.team'].create({
                    'name': item['name'] or 'Team Project',
                    'manager_id': item['user_id'][0],
                    'member_ids': [(6, 0, item['members'])]
                })
            tasks = env['project.task'].search([('project_id', '=', item['id'])])
            tasks.write({
                'team_id': team_id.id
            })
