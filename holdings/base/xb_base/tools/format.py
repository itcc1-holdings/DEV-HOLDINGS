import re
from odoo.tools import get_lang, remove_accents

def remove_vn_sign(input_str):
    return remove_accents(input_str).replace('đ', 'd').replace('Đ', 'D')

def remove_lang_accents(lang, input_str):
    """ Remove accents of the input string based on the language of the environment """
    if lang == 'vi_VN':
        return remove_vn_sign(input_str)
    return remove_accents(input_str)

def nagative_number_to_number(env, number):
    decimal = 0
    if env.company.currency_id.decimal_places:
        decimal = env.company.currency_id.decimal_places
    type_format = "{:,." + str(decimal) + "f}"
    lang = get_lang(env, env.user.lang) # Why env.user.lang instead of env.context.get('lang')?
    decimal_point = lang.decimal_point
    thousands_sep = lang.thousands_sep
    if thousands_sep == ",":
        if number < 0:
            return "(" + type_format.format(number * -1) + ")"
        return type_format.format(number)
    else:
        if number < 0:
            return (
                "("
                + type_format.format(number * -1)
                .replace(decimal_point, "%")
                .replace(thousands_sep, decimal_point)
                .replace("%", thousands_sep)
                + ")"
            )
        return (
            type_format.format(number)
            .replace(decimal_point, "%")
            .replace(thousands_sep, decimal_point)
            .replace("%", thousands_sep)
        )
