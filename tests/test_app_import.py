def test_fastapi_app_imports_and_registers_primary_routes():
    from app.main import app

    paths = set(app.openapi()["paths"])

    assert "/" in paths
    assert "/admin" in paths
    assert "/api/auth/login" in paths
    assert "/api/access/decision" in paths
    assert "/api/admin/teachers" in paths
    assert "/api/admin/rooms" in paths
