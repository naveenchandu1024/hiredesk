"""Test script to verify FastAPI app setup"""
import sys
import os

# Add backend to path
sys.path.insert(0, r"C:\Users\karri.chandu\Desktop\HR_DESK\backend")

# Import the app using the server module approach
import importlib.util
spec = importlib.util.spec_from_file_location(
    "server", 
    r"C:\Users\karri.chandu\Desktop\HR_DESK\backend\server.py"
)
server_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server_module)

app = server_module.app
print("FastAPI app imported successfully!")
print(f"Title: {app.title}")
print(f"Number of routes: {len(app.routes)}")

# List route paths
print("\nRoutes:")
for route in app.routes:
    if hasattr(route, 'methods'):
        methods = ", ".join(method for method in route.methods if method) if route.methods else "GET"
        print(f"  {methods} {route.path}")
    else:
        print(f"  {route.path}")