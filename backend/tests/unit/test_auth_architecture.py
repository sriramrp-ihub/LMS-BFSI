from __future__ import annotations

import importlib
import sys
import unittest
from pathlib import Path


class AuthArchitectureSeparationTests(unittest.TestCase):
    def test_app_package_has_minimal_imports(self) -> None:
        source = Path("app/__init__.py").read_text(encoding="utf-8")
        self.assertNotIn("from app.", source)
        self.assertNotIn("import app.", source)

    def test_db_package_does_not_eagerly_load_heavy_adapters(self) -> None:
        for module_name in list(sys.modules):
            if module_name.startswith(("app.db.minio", "app.db.qdrant", "app.workers", "app.adapters.minio", "app.adapters.qdrant")):
                sys.modules.pop(module_name)

        importlib.import_module("app.db")

        loaded_modules = set(sys.modules)
        self.assertFalse(any(module.startswith("app.db.minio") for module in loaded_modules))
        self.assertFalse(any(module.startswith("app.db.qdrant") for module in loaded_modules))
        self.assertFalse(any(module.startswith("app.workers") for module in loaded_modules))
        self.assertFalse(any(module.startswith("app.adapters.minio") for module in loaded_modules))
        self.assertFalse(any(module.startswith("app.adapters.qdrant") for module in loaded_modules))

    def test_auth_startup_path_imports_without_bootstrapping_infra(self) -> None:
        from tests.auth_test_utils import auth_client, build_stack

        stack = build_stack()
        try:
            with auth_client(stack) as client:
                response = client.get("/health")
                self.assertEqual(response.status_code, 200)
        finally:
            stack.session.close()
            if hasattr(stack.engine, "dispose"):
                stack.engine.dispose()
