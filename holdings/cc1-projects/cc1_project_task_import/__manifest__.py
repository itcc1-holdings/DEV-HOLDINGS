# -*- coding: utf-8 -*-

# Part of Probuse Consulting Service Pvt Ltd. See LICENSE file for full copyright and licensing details.

{
    'name': 'Import Projects and Tasks from Excel ',
    'version': '0.1',
    'depends': [
        'cc1_project',
    ],
    'license': 'Other proprietary',
    'category': 'Projects/Projects',
    'summary': 'Allow you to import projects and tasks from Selected Excel File.',
    'description': """
        project import
        task import
            """,
    'author': 'Xboss',
    'website': 'www.xboss.com',
    'data': [
       'security/ir.model.access.csv',
       'views/task_action_export.xml',
       'wizard/project_task_import_wizard_view.xml',
             ],
    'installable': True,
    'application': False,
}

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
