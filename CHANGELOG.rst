0.9.3
-----

* Dropped the legacy ``?_method`` HTTP verb override usage from CRUD forms (TurboGears/tg2#166):
  the edit form no longer injects a ``_method`` value and now submits to the ``put`` endpoint,
  so editing a record reaches ``put()`` on TurboGears versions where the override is removed.
  Deletes are reached via a real ``DELETE /<pk>`` request; ``POST /<pk>/delete`` is no longer
  a delete route now that the override is gone. The default listing delete button issues a real
  ``DELETE`` (via javascript) instead of a hidden override field, and form actions now include
  ``SCRIPT_NAME`` so apps deployed under a URL prefix keep working. Limitation: the override-free
  listing delete button and edit form are only installed when the controller uses the default
  ``table_filler``/``edit_form``; subclasses providing their own ``table_filler_type`` or
  ``edit_form_type`` must not rely on the legacy verb override in their custom sprox widgets either.
* Fixed compatibility with TurboGears 2.5.x (lazy validation error handler resolution). Applications on
  TurboGears 2.5 must register the tw2 middleware and the formencode/tw2 validation error
  configuration themselves (TurboGears 2.5 no longer does it automatically); see the README
  "TurboGears 2.5 compatibility" section. Behaviour change: the edit form submits to the ``put``
  endpoint and the post-edit redirect now targets the collection URL.

0.8.0
-----

* __setters__ are no longer supported.
* __form_new_options__ and __form_edit_options__ are now available to set options specific to new or edit forms.
* get_all now logs exception when unable to retrieve data
* post, put and delete now return the created/edited/deleted object when called from child class method
* When subclassed error handler are now properly retrieved from the subclass when overridden.
* post, put and delete now redirect after the controller has been executed, not during.

0.7.4
-----
* Allow custom provider selector

0.5.6
-----------------------
* Make possible to choose whenever to rollback session or abort transaction when a database error occurs using the tgext.crud.abort_transactions option

0.4 (Jan. 31, 2012)
-----------------------
 * Support filtering results in table view when passing arguments to the url
 * Added keep_params option which makes possible to keep around
filters, useful when you want to administer only a subset of the
available objects.

0.3 (Sept. 30, 2009)
----------------------

* Mako template support
* Title template fixes
* Provider session bug fixed 
* TW 0.9.7.2 support
* Pagination added.

0.2.x
------
Prehistory (should have kept better logs)
