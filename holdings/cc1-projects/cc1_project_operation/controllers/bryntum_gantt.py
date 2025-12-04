from odoo.addons.bryntum_gantt.controllers.controllers import BryntumGantt
from odoo import http


class ProjectGantt(BryntumGantt):

    def build_project_task(self, task_obj: dict, project: dict, project_id: str, tz: str):
        tasks = task_obj._reorder_for_gantt()
        tasks_list = super().build_project_task(tasks, project, project_id, tz)
        for idx, task in enumerate(tasks):
            task_val = tasks_list[idx]
            # replace 'kpiNote' with wbs_number
            task_val['kpiNote'] = task.wbs_number or '#'
            # replace 'resultNote' with percent_done
            task_val['resultNote'] = task.percent_done
            # replace 'parentIndex' with 0, dont handle this
            task_val['parentIndex'] = 0
        return tasks_list

    @http.route()
    def bryntum_gantt_load(self, data=None, **kw):
        result = super().bryntum_gantt_load(data=data, **kw)
        assignments = result['assignments']['rows']
        finalize_assignments_map = {}
        for assignment in assignments:
            finalize_assignments_map[assignment['id']] = assignment
        result['assignments']['rows'] = list(finalize_assignments_map.values())
        return result
