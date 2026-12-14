from tg import expose, request, response
from formencode import FancyValidator, Invalid

@expose('json:', content_type='application/json')
def report_json_error(*args, **kw):
    response.status_code = 400
    return request.validation.errors
