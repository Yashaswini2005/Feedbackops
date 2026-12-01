import pytest
from backend.auth import create_customer
from backend.database import init_database
from training.train import train
from backend.classifier import load_model


@pytest.fixture(autouse=True)
def no_real_model_in_unit_tests(monkeypatch):
    """Unit/CI tests are fast and offline; live-model checks use a separate script."""
    from backend import genai
    def unavailable():
        raise FileNotFoundError("Local model deliberately disabled in unit tests.")
    monkeypatch.setattr(genai, "get_generator", unavailable)


@pytest.fixture(scope="session")
def artifact(tmp_path_factory):
    folder = tmp_path_factory.mktemp("model")
    path = folder / "classifier.joblib"
    train(model_path=path, report_path=folder / "evaluation.json")
    return load_model(path)


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "test.db"
    init_database(path)
    create_customer("C001", "Demo Customer", "demo@example.com", "test-password-123", path)
    create_customer("C002", "Other Customer", "other@example.com", "other-password-123", path)
    return path


@pytest.fixture
def complaint():
    return {"customer_name": "Demo Customer", "customer_email": "demo@example.com",
            "customer_id": "C001", "order_id": "NEW-ORDER-001", "amount": 3500,
            "complaint_text": "My payment was deducted twice, but I still have not received an order confirmation."}
