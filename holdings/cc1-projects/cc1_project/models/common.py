# from odoo.addons.xb_base.tools.date_utils import timezone_conversion
from datetime import datetime, time
from pytz import timezone, UTC, utc


def convert_date_to_datetime(self, date_input, custom_time=False):
    # Report and cc1_project_update_data_report will call
    if custom_time:
        return datetime.combine(date_input, custom_time).replace(tzinfo=UTC)
    return datetime.combine(date_input, time.max).replace(tzinfo=UTC)


def calculation_datetime_length(self, datetime_start, datetime_end):
    user_tz = timezone(
        self.env.user.tz or self.env.context.get('tz') or 'UTC')
    calc_time = utc.localize(datetime_end).astimezone(user_tz) - \
        utc.localize(datetime_start).astimezone(user_tz)
    return calc_time.days + calc_time.seconds/86400


def round_value(self, value):
    precision = self.env['decimal.precision'].precision_get('Project Update')
    return precision and (round(value, precision)) or round(value)
