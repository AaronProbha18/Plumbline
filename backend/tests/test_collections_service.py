"""Service rules with a fake `repo` module: no Postgres."""

import pytest

from plumbline.core.errors import Conflict, InvalidInput, NotFound
from plumbline.features.collections import service
from plumbline.features.collections.repo import (
    CollectionRow,
    DuplicateKey,
    MembershipRow,
    ScopeRow,
)


class FakeRepo:
    DuplicateKey = DuplicateKey

    def __init__(self, **returns):
        self.returns = returns
        self.calls = []

    def __getattr__(self, name):
        def call(conn, *args):
            self.calls.append((name, *args))
            result = self.returns.get(name)
            if isinstance(result, Exception):
                raise result
            return result

        return call


@pytest.fixture
def use(monkeypatch):
    def _use(**returns):
        fake = FakeRepo(**returns)
        monkeypatch.setattr(service, "repo", fake)
        return fake

    return _use


@pytest.mark.parametrize("name", ["", "   ", "x" * 101])
def test_invalid_name_never_reaches_the_repo(use, name):
    fake = use()

    for call in (
        lambda: service.create(None, name),
        lambda: service.rename(None, "col_a", name),
    ):
        with pytest.raises(service.InvalidName) as caught:
            call()
        assert isinstance(caught.value, InvalidInput)
        assert isinstance(caught.value, ValueError)
    assert fake.calls == []


def test_create_trims_and_returns_a_public_row(use):
    fake = use()

    out = service.create(None, "  HR ")

    assert out["name"] == "HR"
    assert out["document_count"] == 0
    assert out["id"].startswith("col_")
    assert fake.calls == [("insert", out["id"], "HR")]


def test_duplicate_key_becomes_duplicate_name_with_default_message(use):
    use(insert=DuplicateKey(), update_name=DuplicateKey())

    for call in (
        lambda: service.create(None, "HR"),
        lambda: service.rename(None, "col_a", "HR"),
    ):
        with pytest.raises(service.DuplicateName) as caught:
            call()
        assert isinstance(caught.value, Conflict)
        assert str(caught.value) == "A collection with this name exists"
        assert caught.value.__cause__ is None


def test_rename_returns_public_row_and_unknown_is_not_found(use):
    use(update_name=CollectionRow(7, "col_a", "HR", 3))
    assert service.rename(None, "col_a", " HR ") == {
        "id": "col_a",
        "name": "HR",
        "document_count": 3,
    }

    use(update_name=None)
    with pytest.raises(NotFound, match="^Collection not found$"):
        service.rename(None, "col_x", "HR")


def test_delete_unknown_is_not_found(use):
    use(delete=True)
    service.delete(None, "col_a")

    use(delete=False)
    with pytest.raises(NotFound, match="^Collection not found$"):
        service.delete(None, "col_x")


def test_add_document_is_idempotent_and_unknown_is_not_found(use):
    use(add_membership=True)
    service.add_document(None, "col_a", "doc_a")

    use(add_membership=False, both_exist=True)  # already a member
    service.add_document(None, "col_a", "doc_a")

    use(add_membership=False, both_exist=False)
    with pytest.raises(NotFound, match="^Not found$"):
        service.add_document(None, "col_a", "doc_x")


def test_remove_document_checks_both_exist(use):
    use(both_exist=True)
    service.remove_document(None, "col_a", "doc_a")

    use(both_exist=False)
    with pytest.raises(NotFound, match="^Not found$"):
        service.remove_document(None, "col_a", "doc_x")


def test_resolve_scope(use):
    assert service.resolve_scope(None, None) is None
    assert service.resolve_scope(None, []) is None

    use(scope_rows=[ScopeRow(1, "col_a", "A", False), ScopeRow(2, "col_b", "B", True)])
    assert service.resolve_scope(None, ["col_a", "col_b"]) == {
        "pks": [1, 2],
        "scope": [{"id": "col_a", "name": "A"}, {"id": "col_b", "name": "B"}],
        "has_documents": True,
    }

    use(scope_rows=[])
    assert service.resolve_scope(None, ["col_gone"]) == {
        "pks": [],
        "scope": [],
        "has_documents": False,
    }


def test_of_documents_groups_by_document_in_order(use):
    use(
        memberships=[
            MembershipRow("doc_1", "col_a", "A"),
            MembershipRow("doc_2", "col_a", "A"),
            MembershipRow("doc_1", "col_b", "B"),
        ]
    )

    assert service.of_documents(None) == {
        "doc_1": [{"id": "col_a", "name": "A"}, {"id": "col_b", "name": "B"}],
        "doc_2": [{"id": "col_a", "name": "A"}],
    }


def test_list_all_and_exists_pass_through(use):
    use(list_all=[CollectionRow(1, "col_a", "A", 2)], exists=True)

    assert service.list_all(None) == [{"id": "col_a", "name": "A", "document_count": 2}]
    assert service.exists(None, "col_a") is True
