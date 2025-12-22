import pathlib
from os import path

dir = pathlib.Path(__file__).parent

PRESET_ALL = {
    "dir": "/attachments",
    "domain": [("id", "!=", -1)],
}

PRESET_PROJECT_TASKS = {
    "dir": "/projects/{res.project_id.name}/tasks/{res.name}",
    "domain": [("res_model", "=", "project.task")],
}

PRESET_EMPLOYEES = {
    "dir": "/departments/{res.department_id.name}/employees/{res.display_name}",
    "domain": [("res_model", "=", "hr.employee")],
}

PRESET_PROJECT_UPDATES = {
    "dir": "/projects/{res.project_id.name}/updates/{res.name}",
    "domain": [("res_model", "=", "project.update")],
}

with open(path.join(dir, "invoices.py")) as f:
    PRESET_INV = {
        "dir": "/invoices/{res.invoice_partner_display_name}/{create_date.year}",
        "domain": f.read(),
    }

with open(path.join(dir, "discuss.py")) as f:
    PRESET_DISCUSS = {
        "dir": "/discuss/{res.display_name}",
        "domain": f.read(),
    }
