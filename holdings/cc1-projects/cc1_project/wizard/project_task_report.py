from odoo import api, fields, models, tools, _


class ReportProjectTaskUser(models.Model):
    _inherit = "report.project.task.user"

    date_finished = fields.Datetime(string='Done Date', readonly=True)
    check_late = fields.Selection(
        selection=[('late', 'Late'), ('not_late', 'Not Late')], string="Overdue")
    remaning_duration = fields.Float('Remaning Duration')
    planned = fields.Float('Planned')
    implement = fields.Float('Implement')

    @api.model
    def fields_get(self, allfields=None, attributes=None):
        res = super(ReportProjectTaskUser, self).fields_get(
            allfields, attributes=attributes)
        res['working_days_close']['store'] = False
        res['working_days_open']['store'] = False
        res['delay_endings_days']['store'] = False
        res['nbr']['store'] = False
        # res['hours_planned']['store'] = False
        # res['hours_effective']['store'] = False
        # res['remaining_hours']['store'] = False
        res['progress']['store'] = False
        return res

    def _select(self):
        return super(ReportProjectTaskUser, self)._select() + """,
            t.date_finished as date_finished,
            CASE
                WHEN t.date_deadline is not null AND t.date_start is not null
                THEN (EXTRACT (EPOCH FROM (t.date_deadline - t.date_start)))/86400
                ELSE NULL
            END planned,
            CASE
                WHEN t.date_finished is not null AND t.date_deadline is not null
                THEN (EXTRACT (EPOCH FROM (t.date_finished - t.date_deadline)))/86400
                WHEN t.date_finished is null AND t.date_deadline is not null
                THEN (EXTRACT (EPOCH FROM (current_timestamp - t.date_deadline)))/86400
                ELSE NULL
            END implement,
            CASE
                WHEN t.date_finished is null AND t.date_deadline is not null AND t.date_deadline <= current_timestamp
                    OR t.date_finished is not null AND t.date_deadline is not null AND t.date_deadline <= t.date_finished
                THEN 'late'
                WHEN t.date_finished is null AND t.date_deadline is not null AND t.date_deadline > current_timestamp
                    OR t.date_finished is not null AND t.date_deadline is not null AND t.date_deadline > t.date_finished
                THEN 'not_late'
            END check_late,
            CASE
                WHEN t.date_finished is null AND t.date_deadline is not null
                THEN (EXTRACT (EPOCH FROM (t.date_deadline - current_timestamp)))/86400
                WHEN t.date_finished is not null AND t.date_deadline is not null
                THEN (EXTRACT (EPOCH FROM (t.date_deadline - t.date_finished)))/86400
            END remaning_duration"""

    def _group_by(self):
        return super(ReportProjectTaskUser, self)._group_by() + """,
            t.date_finished
            """
