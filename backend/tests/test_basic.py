"""Basic tests for HireDesk backend - import and model definition tests"""
import sys
sys.path.insert(0, r"C:\Users\karri.chandu\Desktop\HR_DESK\backend")

import db.Models as models


# Test 1: Import database module without connecting
def test_database_module_imports():
    """Test that database modules import correctly without DB connection"""
    import importlib.util
    
    # Load database module
    spec = importlib.util.spec_from_file_location(
        "database", 
        r"C:\Users\karri.chandu\Desktop\HR_DESK\backend\db\database.py"
    )
    db_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(db_module)
    
    # Check that key attributes exist
    assert hasattr(db_module, 'Base'), "Base should exist"
    assert hasattr(db_module, 'get_engine'), "get_engine should exist"
    assert hasattr(db_module, 'get_session'), "get_session should exist"
    assert hasattr(db_module, 'get_base'), "get_base should exist"
    
    print("Database module import test passed!")


# Test 2: Import Models module
def test_models_module_imports():
    """Test that Models module imports correctly"""
    import importlib.util
    
    # Load Models module
    spec = importlib.util.spec_from_file_location(
        "Models", 
        r"C:\Users\karri.chandu\Desktop\HR_DESK\backend\db\Models.py"
    )
    models_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(models_module)
    
    # Check that key model classes exist
    assert hasattr(models_module, 'User'), "User model should exist"
    assert hasattr(models_module, 'Ticket'), "Ticket model should exist"
    assert hasattr(models_module, 'CaseEvent'), "CaseEvent model should exist"
    assert hasattr(models_module, 'Approval'), "Approval model should exist"
    assert hasattr(models_module, 'Project'), "Project model should exist"
    assert hasattr(models_module, 'Milestone'), "Milestone model should exist"
    assert hasattr(models_module, 'Task'), "Task model should exist"
    assert hasattr(models_module, 'Policy'), "Policy model should exist"
    assert hasattr(models_module, 'SavedView'), "SavedView model should exist"
    assert hasattr(models_module, 'Notification'), "Notification model should exist"
    assert hasattr(models_module, 'Run'), "Run model should exist"
    assert hasattr(models_module, 'RunStep'), "RunStep model should exist"
    assert hasattr(models_module, 'IdempotencyKey'), "IdempotencyKey model should exist"
    
    # Check that Base is imported
    from db.database import Base
    assert hasattr(models_module, 'Base'), "Base should be importable"
    
    print("Models module import test passed!")


# Test 3: Verify model definitions have required fields
def test_model_fields():
    """Test that model classes have required SQLAlchemy fields"""
    from sqlalchemy import Integer, String, DateTime, Text, Boolean, ForeignKey, Table, JSON
    from sqlalchemy.orm import relationship
    from db.database import Base
    from datetime import datetime
    
    # Check User model has required fields
    user_fields = {c.name for c in models.User.__table__.columns}
    required_user_fields = {'id', 'username', 'email', 'role'}
    assert required_user_fields.issubset(user_fields), f"User missing fields: {required_user_fields - user_fields}"
    
    # Check Ticket model has required fields
    ticket_fields = {c.name for c in models.Ticket.__table__.columns}
    required_ticket_fields = {'id', 'title', 'category', 'priority', 'status'}
    assert required_ticket_fields.issubset(ticket_fields), f"Ticket missing fields: {required_ticket_fields - ticket_fields}"
    
    print("Model fields test passed!")


# Test 4: Verify API routes are set up
def test_api_routes():
    """Test that API routes are configured correctly"""
    # Import route modules directly
    from app.api.auth.router import router as auth_router
    from app.api.tickets.router import router as tickets_router
    from app.api.approvals.router import router as approvals_router
    
    # Check routers have prefixes
    assert hasattr(auth_router, 'prefix'), "Auth router should have prefix"
    assert hasattr(tickets_router, 'prefix'), "Tickets router should have prefix"
    assert hasattr(approvals_router, 'prefix'), "Approvals router should have prefix"
    
    print("API routes test passed!")


if __name__ == "__main__":
    test_database_module_imports()
    test_models_module_imports()
    test_model_fields()
    test_api_routes()
    
    print("\n=== All basic tests passed! ===")