import pytest

from app import create_app
from app.extensions import db as _db


@pytest.fixture
def app(tmp_path):
    app = create_app("testing")
    app.config["ATTESTATION_STORAGE_DIR"] = str(tmp_path / "attestations")
    app.config["PUBLIC_BASE_URL"] = "http://testserver"

    with app.app_context():
        _db.create_all()
        from app.seeds import run_seeds

        run_seeds()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()