import sys
print("Python path:")
for p in sys.path:
    print(f"  {p}")
    
sys.path.insert(0, r"C:\Users\karri.chandu\Desktop\HR_DESK\backend")

print("\nAfter insert:")
for p in sys.path:
    print(f"  {p}")

# Check if app package is importable
try:
    import app
    print("\n 'app' imported from:", app.__file__)
except ImportError as e:
    print(f"\nFailed to import 'app': {e}")