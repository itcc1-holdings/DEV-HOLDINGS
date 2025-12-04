from odoo import models


class RunManualRuleWizard(models.TransientModel):
    _name = 'document.run.manual.rule.wizard'
    _description = "Document Run Manual Rule Wizard"

    def action_run_manual(self):
        res_ids = self.env.context.get('active_ids', [])
        self.env['document.auto.generate.rule'].browse(res_ids).run_manual()
