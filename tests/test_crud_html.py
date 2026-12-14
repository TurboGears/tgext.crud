from tg import TGController, expose, tmpl_context
import transaction
from urllib.parse import urljoin
from tgext.crud import EasyCrudRestController
from .base import CrudTest, Movie, Pair, DBSession, metadata, Actor, Genre


class TestCrudHTML(CrudTest):
    def controller_factory(self):
        class MovieController(EasyCrudRestController):
            model = Movie

            @expose(inherit=True)
            def post(self, *args, **kw):
                resp = super(MovieController, self).post(*args, **kw)
                tmpl_context.obj = resp['obj']
                return resp

        class CrudHTMLController(TGController):
            movies = MovieController(DBSession)

        return CrudHTMLController()

    def test_post(self):
        result = self.app.post('/movies/', params={'title':'Movie Test'}, status=302)

        movie = DBSession.query(Movie).first()
        assert movie is not None

        assert result.headers['Location'] == 'http://localhost/movies/', result

    def test_post_validation(self):
        result = self.app.post('/movies/')

        assert '<form' in result, result
        assert 'Please enter a value' in result, result
        assert DBSession.query(Movie).first() is None

    def test_post_validation_dberror(self):
        metadata.drop_all(tables=[Movie.__table__])

        result = self.app.post('/movies/', params={'title':'Movie Test'})
        assert '<form' in result, result
        assert 'no such table: movies' in result, result
        assert 'status_alert' in result, result

    def test_post_object_accessible(self):
        result = self.app.post('/movies/', params={'title': 'Movie Test'})
        tmpl_c = result.request.environ['paste.testing_variables']['tmpl_context']

        created_object = DBSession.merge(tmpl_c.obj, load=False)
        movie = DBSession.query(Movie).first()
        assert created_object.movie_id == movie.movie_id, created_object

    def test_search(self):
        result = self.app.get('/movies/')
        assert 'id="crud_search_field"' in result, result

    def test_search_disabled(self):
        self.root_controller.movies.search_fields = False
        result = self.app.get('/movies/')
        assert 'id="crud_search_field"' not in result, result

    def test_search_some(self):
        self.root_controller.movies.search_fields = ['title']
        result = self.app.get('/movies/')
        assert 'id="crud_search_field"' in result, result
        assert 'value="title"' in result, result
        assert 'value="genre"' not in result, result


class TestCrudHTMLSearch(CrudTest):
    def controller_factory(self):
        class MovieController(EasyCrudRestController):
            model = Movie

        class CrudHTMLController(TGController):
            movies = MovieController(DBSession)

        return CrudHTMLController()

    def setUp(self):
        super(TestCrudHTMLSearch, self).setUp()
        genre = Genre(name='action')
        DBSession.add(genre)

        actors = [Actor(name='James Who'), Actor(name='John Doe'), Actor(name='Man Alone')]
        list(map(DBSession.add, actors))

        DBSession.add(Movie(title='First Movie', genre=genre, actors=actors[:2]))
        DBSession.add(Movie(title='Second Movie', genre=genre))
        DBSession.add(Movie(title='Third Movie', genre=genre))
        DBSession.add(Movie(title='Fourth Movie', genre=genre))
        DBSession.add(Movie(title='Fifth Movie'))
        DBSession.add(Movie(title='Sixth Movie'))
        DBSession.flush()
        transaction.commit()

    def test_search_no_filters(self):
        result = self.app.get('/movies/')
        assert 'First Movie' in result
        assert 'Second Movie' in result

    def test_search_by_text(self):
        result = self.app.get('/movies/?title=First%20Movie')
        assert 'First Movie' in result
        assert 'Second Movie' not in result

    def test_search_by_substring(self):
        self.root_controller.movies.substring_filters = ['title']
        result = self.app.get('/movies/?title=d%20Movie')
        assert 'First Movie' not in result
        assert 'Second Movie' in result
        assert 'Third Movie' in result
        assert 'Fourth Movie' not in result

    def test_search_relation(self):
        result = self.app.get('/movies/?actors=James%20Who')
        assert 'First Movie' in result, result
        assert 'Second Movie' not in result, result


class TestCrudHTMLSort(CrudTest):
    def controller_factory(self):
        class MovieController(EasyCrudRestController):
            model = Movie

        class CrudHTMLController(TGController):
            movies = MovieController(DBSession)

        return CrudHTMLController()

    def setUp(self):
        super(TestCrudHTMLSort, self).setUp()
        genre = Genre(name='action')
        DBSession.add(genre)

        actors = [Actor(name='James Who'), Actor(name='John Doe'), Actor(name='Man Alone')]
        list(map(DBSession.add, actors))

        DBSession.add(Movie(title='First Movie', genre=genre, actors=actors[:2]))
        DBSession.add(Movie(title='Second Movie', genre=genre, actors=[actors[2]]))
        DBSession.add(Movie(title='Third Movie', genre=genre))
        DBSession.add(Movie(title='Fourth Movie', genre=genre))
        DBSession.add(Movie(title='Fifth Movie'))
        DBSession.add(Movie(title='Sixth Movie', actors=[actors[0]]))
        DBSession.flush()
        transaction.commit()

    def test_sort_by_text(self):
        result = self.app.get('/movies/?order_by=title')
        movies = [
            line.strip() for line in result.text.split('\n') if 'Movie' in line
        ][2:]
        assert movies == ['Fifth Movie', 'First Movie', 'Fourth Movie',
                          'Second Movie', 'Sixth Movie', 'Third Movie'], movies

    def test_sort_by_relation(self):
        result = self.app.get('/movies/?order_by=actors&desc=1')
        movies = [
            line.strip() for line in result.text.split('\n') if 'Movie' in line
        ][2:]
        assert movies == ['Second Movie', 'First Movie', 'Sixth Movie',
                          'Third Movie', 'Fourth Movie', 'Fifth Movie'], movies


class TestCrudHTMLPutDispatch(CrudTest):
    """The edit form must reach put() without relying on the legacy
    ?_method HTTP verb override (TurboGears/tg2#166)."""

    def controller_factory(self):
        class MovieController(EasyCrudRestController):
            model = Movie

            @expose(inherit=True)
            def put(self, *args, **kw):
                tmpl_context.action_hit = 'put'
                return super(MovieController, self).put(*args, **kw)

            @expose(inherit=True)
            def post(self, *args, **kw):
                tmpl_context.action_hit = 'post'
                return super(MovieController, self).post(*args, **kw)

        class CrudHTMLController(TGController):
            movies = MovieController(DBSession)

        return CrudHTMLController()

    def setUp(self):
        super(TestCrudHTMLPutDispatch, self).setUp()
        DBSession.add(Movie(title='Original Title'))
        DBSession.flush()
        transaction.commit()
        self.movie_id = DBSession.query(Movie).first().movie_id

    def test_edit_form_values_have_no_method_override(self):
        result = self.app.get('/movies/%s/edit' % self.movie_id)
        namespace = result.request.environ['paste.testing_variables']['namespace']
        assert '_method' not in namespace['value'], namespace['value']

    def test_edit_form_submit_reaches_put(self):
        result = self.app.get('/movies/%s/edit' % self.movie_id)
        form = result.forms[0]
        # the rendered form must not submit a _method override at the wire level
        assert '_method' not in dict(form.submit_fields()), dict(form.submit_fields())
        form['title'] = 'Edited Title'
        action = urljoin(result.request.url, form.action)

        result = self.app.post(action, params=dict(form.submit_fields()), status=302)

        # the redirect must land on the collection, not over-climb to the app root
        assert result.headers['Location'] == urljoin(action, './'), result.headers['Location']
        tmpl_c = result.request.environ['paste.testing_variables']['tmpl_context']
        assert tmpl_c.action_hit == 'put', tmpl_c.action_hit
        movie = DBSession.query(Movie).one()
        assert movie.title == 'Edited Title', movie.title
        assert DBSession.query(Movie).count() == 1

    def test_get_one_trailing_slash_form_reaches_put(self):
        # get_one has no @without_trailing_slash: the form rendered at
        # /movies/<pk>/ must still submit to <mount>/put, not <mount>/<pk>/put
        result = self.app.get('/movies/%s/' % self.movie_id)
        form = result.forms[0]
        action = urljoin(result.request.url, form.action)
        assert action == 'http://localhost/movies/put', action

        form['title'] = 'Edited Via Get One'
        result = self.app.post(action, params=dict(form.submit_fields()), status=302)
        tmpl_c = result.request.environ['paste.testing_variables']['tmpl_context']
        assert tmpl_c.action_hit == 'put', tmpl_c.action_hit
        assert DBSession.query(Movie).one().title == 'Edited Via Get One'
        assert DBSession.query(Movie).count() == 1

    def test_put_validation_error_rerender_form_action(self):
        # put()'s error handler re-renders edit at /movies/put; the form action
        # must still point at /movies/put so the corrected resubmit works
        result = self.app.get('/movies/%s/edit' % self.movie_id)
        fields = dict(result.forms[0].submit_fields())
        fields['title'] = ''
        result = self.app.post('/movies/put', params=fields)
        assert result.status_code == 200, result.status_code
        form = result.forms[0]
        action = urljoin(result.request.url, form.action)
        assert action == 'http://localhost/movies/put', action

        form['title'] = 'Fixed Title'
        result = self.app.post(action, params=dict(form.submit_fields()), status=302)
        tmpl_c = result.request.environ['paste.testing_variables']['tmpl_context']
        assert tmpl_c.action_hit == 'put', tmpl_c.action_hit
        assert DBSession.query(Movie).one().title == 'Fixed Title'

    def test_no_method_literal_left_in_package(self):
        import os
        import tgext.crud
        pkg_dir = os.path.dirname(tgext.crud.__file__)
        for root, dirs, files in os.walk(pkg_dir):
            dirs[:] = [d for d in dirs if d != '__pycache__']
            for name in files:
                if not name.endswith(('.py', '.html', '.jinja', '.mak', '.xhtml')):
                    continue
                with open(os.path.join(root, name)) as f:
                    assert '_method' not in f.read(), name


class TestCrudHTMLDeleteDispatch(CrudTest):
    """Deletes go through a real DELETE /<pk> request, which dispatches to
    post_delete(). Without the legacy ?_method override, POST /<pk>/delete is
    not a delete route anymore: it dispatches to post()."""

    def controller_factory(self):
        class MovieController(EasyCrudRestController):
            model = Movie

        class CrudHTMLController(TGController):
            movies = MovieController(DBSession)

        return CrudHTMLController()

    def setUp(self):
        super(TestCrudHTMLDeleteDispatch, self).setUp()
        DBSession.add(Movie(title='Movie To Delete'))
        DBSession.flush()
        transaction.commit()
        self.movie_id = DBSession.query(Movie).first().movie_id

    def test_real_delete_reaches_post_delete(self):
        result = self.app.delete('/movies/%s' % self.movie_id, status=302)

        assert result.headers['Location'] == 'http://localhost/movies/', result.headers['Location']
        assert DBSession.query(Movie).count() == 0

    def test_post_to_delete_path_does_not_delete(self):
        self.app.post('/movies/%s/delete' % self.movie_id,
                      params={'title': 'ACCIDENTAL'}, status='*')

        # the record must still be there: the request was handled by post(),
        # not by post_delete()
        movie = DBSession.query(Movie).filter_by(movie_id=self.movie_id).one()
        assert movie.title == 'Movie To Delete', movie.title
        # ...and the stray POST was dispatched to post(), which created a
        # duplicate row from the POST body instead of deleting anything
        assert DBSession.query(Movie).count() == 2


class TestCrudHTMLPutCompositeKey(CrudTest):
    """A real PUT on a composite-primary-key record must redirect back to
    the collection URL, not one level too deep."""

    def controller_factory(self):
        class PairController(EasyCrudRestController):
            model = Pair

        class CrudHTMLController(TGController):
            pairs = PairController(DBSession)

        return CrudHTMLController()

    def setUp(self):
        super(TestCrudHTMLPutCompositeKey, self).setUp()
        DBSession.add(Pair(first=1, second=2, name='Original'))
        DBSession.flush()
        transaction.commit()

    def test_put_composite_key_redirects_to_collection(self):
        result = self.app.put('/pairs/1/2', params={'name': 'Updated'}, status=302)

        assert result.headers['Location'] == 'http://localhost/pairs/', result.headers['Location']
        assert DBSession.query(Pair).one().name == 'Updated'


class TestCrudHTMLListingDeleteButton(CrudTest):
    """The default listing delete button must not rely on the legacy
    ?_method verb override (TurboGears/tg2#166): it submits a real
    DELETE /<pk> via crud_delete() instead of a hidden _method field."""

    def controller_factory(self):
        class MovieController(EasyCrudRestController):
            model = Movie

        class CrudHTMLController(TGController):
            movies = MovieController(DBSession)

        return CrudHTMLController()

    def setUp(self):
        super(TestCrudHTMLListingDeleteButton, self).setUp()
        DBSession.add(Movie(title='Movie To Delete'))
        DBSession.flush()
        transaction.commit()
        self.movie_id = DBSession.query(Movie).first().movie_id

    def test_listing_delete_form_has_no_method_override(self):
        result = self.app.get('/movies/')
        assert 'button-to' in result, result
        assert '_method' not in result, result

    def test_listing_actions_escape_pk_values(self):
        # a string primary key must not break out of the href/action attributes
        filler = self.root_controller.movies.table_filler

        class FakeMovie(object):
            movie_id = 'x"><script>alert(1)</script><a href="'

        markup = filler.__actions__(FakeMovie())
        assert '<script>' not in markup, markup
        quoted = 'x%22%3E%3Cscript%3Ealert%281%29%3C%2Fscript%3E%3Ca%20href%3D%22'
        assert 'href="%s/edit"' % quoted in markup, markup
        assert 'action="%s"' % quoted in markup, markup


class TestCrudHTMLRootMounted(CrudTest):
    """A CRUD controller mounted as the app root has mount_point == '';
    the edit form action must be the absolute /put, not the relative
    ./put (which would dispatch to post() and create a duplicate)."""

    def controller_factory(self):
        class MovieController(EasyCrudRestController):
            model = Movie

            @expose(inherit=True)
            def put(self, *args, **kw):
                tmpl_context.action_hit = 'put'
                return super(MovieController, self).put(*args, **kw)

            @expose(inherit=True)
            def post(self, *args, **kw):
                tmpl_context.action_hit = 'post'
                return super(MovieController, self).post(*args, **kw)

        return MovieController(DBSession)

    def setUp(self):
        super(TestCrudHTMLRootMounted, self).setUp()
        DBSession.add(Movie(title='Original Title'))
        DBSession.flush()
        transaction.commit()
        self.movie_id = DBSession.query(Movie).first().movie_id

    def test_root_mounted_edit_form_action_is_absolute(self):
        result = self.app.get('/%s/edit' % self.movie_id)
        form = result.forms[0]
        action = urljoin(result.request.url, form.action)
        assert action == 'http://localhost/put', action

    def test_root_mounted_edit_submit_reaches_put(self):
        result = self.app.get('/%s/edit' % self.movie_id)
        form = result.forms[0]
        form['title'] = 'Edited Title'
        action = urljoin(result.request.url, form.action)
        result = self.app.post(action, params=dict(form.submit_fields()), status=302)

        tmpl_c = result.request.environ['paste.testing_variables']['tmpl_context']
        assert tmpl_c.action_hit == 'put', tmpl_c.action_hit
        assert DBSession.query(Movie).one().title == 'Edited Title'
        assert DBSession.query(Movie).count() == 1


class TestCrudHTMLScriptNamePrefix(CrudTest):
    """Apps deployed under a SCRIPT_NAME URL prefix must get form actions
    that include the prefix; mount_point alone never contains it."""

    def controller_factory(self):
        class MovieController(EasyCrudRestController):
            model = Movie

        class CrudHTMLController(TGController):
            movies = MovieController(DBSession)

        return CrudHTMLController()

    def setUp(self):
        super(TestCrudHTMLScriptNamePrefix, self).setUp()
        from webtest import TestApp
        self.app = TestApp(self.app.app, extra_environ={'SCRIPT_NAME': '/myapp'})
        DBSession.add(Movie(title='Original Title'))
        DBSession.flush()
        transaction.commit()
        self.movie_id = DBSession.query(Movie).first().movie_id

    def test_edit_form_action_keeps_script_name(self):
        result = self.app.get('/movies/%s/edit' % self.movie_id)
        form = result.forms[0]
        action = urljoin(result.request.url, form.action)
        assert action == 'http://localhost/myapp/movies/put', action
