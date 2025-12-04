from . multi_converter import convert_multiple_file as converter, __dispatch_pdf

def convert_multiple_file(binary, mimetype=None, filename=None, format="path", mime_export='pdf', converted_filename=False):
    result_filename = filename
    if converted_filename:
        result_filename = filename + '.' + mime_export
    return converter(binary, mimetype=mimetype, filename=filename, format=format, mime_export=mime_export), result_filename

def check_pdf_convertible(mimetype):
    return mimetype in __dispatch_pdf