TurboGears CRUD Generator
=========================

Automatically creates CRUD and REST-APIS based on a SQLAlchemy or Ming model.
This is the tool that empowers the ``tgext.admin`` extension, but can also be used by itself.

TurboGears 2.5 compatibility
-----------------------------

Since 0.9.3 tgext.crud requires ``TurboGears2 >= 2.5.0``. TurboGears 2.5 no longer
registers the ToscaWidgets2 middleware nor the formencode/tw2 validation error
handlers automatically, so applications using the HTML CRUD forms must register
them in their own configuration, otherwise every CRUD page will fail::

    from formencode import Invalid as FormEncodeInvalid
    from tw2.core import ValidationError as TW2ValidationError

    conf['validation.exceptions'] = [TW2ValidationError, FormEncodeInvalid]
    conf['validation.explode'] = {FormEncodeInvalid: my_explode_function}

    wsgi_app = conf.make_wsgi_app()
    from tw2.core.middleware import make_middleware
    wsgi_app = make_middleware(wsgi_app)

See ``tests/base.py`` in the source distribution for a complete working example.

