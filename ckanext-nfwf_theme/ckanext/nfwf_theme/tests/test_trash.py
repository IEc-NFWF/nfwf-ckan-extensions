# encoding: utf-8
"""The Trash page (``templates/admin/trash.html``), datasets only.

The override this replaced was written for CKAN 2.8. On 2.11 it posted no
CSRF token (400 on staging), sent ``purge-packages`` where 2.11 expects
``action``, and looped over ``deleted_packages``, which 2.11 no longer passes.

What these tests cannot show: requests authenticated with an API token are
exempt from CSRF checks, so they confirm the form *carries* the token but not
that a browser's post is accepted. That part is checked by hand on staging.
"""
import pytest

from ckan import model
from ckan.lib.helpers import url_for
from ckan.tests import factories

# ``activity`` because the theme's header calls its ``new_activities`` helper.
pytestmark = [
    pytest.mark.ckan_config(u'ckan.plugins', u'activity nfwf_theme'),
    pytest.mark.ckan_config(u'ckan.search.remove_deleted_packages', True),
    # Plugins first: the activity migration needs the plugin loaded.
    pytest.mark.usefixtures(u'with_plugins', u'clean_db'),
]


@pytest.fixture
def clean_db(reset_db, migrate_db_for):
    """Core's reset plus the activity plugin's own tables, as its tests do."""
    reset_db()
    migrate_db_for(u'activity')


@pytest.fixture
def sysadmin_headers():
    return {u'Authorization': factories.SysadminWithToken()[u'token']}


def _trash(app, headers):
    return app.get(url_for(u'admin.trash'), headers=headers, status=200).body


def test_lists_deleted_datasets_with_a_working_purge_form(app, sysadmin_headers):
    factories.Dataset(title=u'Gone dataset', state=u'deleted')
    factories.Dataset(title=u'Live dataset')

    body = _trash(app, sysadmin_headers)

    assert u'Gone dataset' in body
    assert u'Live dataset' not in body
    assert u'name="action" value="package"' in body
    assert u'name="_csrf_token"' in body


def test_offers_no_purge_all_and_hides_deleted_grants(app, sysadmin_headers):
    factories.Dataset(state=u'deleted')
    factories.Organization(title=u'Deleted grant', state=u'deleted')

    body = _trash(app, sysadmin_headers)

    assert u'Purge all' not in body
    assert u'value="all"' not in body
    assert u'Deleted grant' not in body


def test_says_so_when_there_is_nothing_to_purge(app, sysadmin_headers):
    body = _trash(app, sysadmin_headers)

    assert u'There are no datasets to purge' in body
    assert u'form-purge-package' not in body


def test_purging_datasets_leaves_deleted_grants_in_place(app, sysadmin_headers):
    """What the page's ``action=package`` does: datasets go, grants stay.

    The deleted grants are the Task 125 cleanup's soft deletes, which
    undo-cleanup.sql can only restore while the rows exist.
    """
    dataset = factories.Dataset(state=u'deleted')
    grant = factories.Organization(state=u'deleted')

    response = app.post(url_for(u'admin.trash'),
                        data={u'action': u'package'},
                        headers=sysadmin_headers)

    assert u'datasets have been purged' in response.body
    assert model.Package.get(dataset[u'id']) is None
    assert model.Group.get(grant[u'id']) is not None


def test_closed_to_everyone_but_platform_administrators(app):
    user = factories.UserWithToken()
    app.get(url_for(u'admin.trash'),
            headers={u'Authorization': user[u'token']}, status=403)
