import sys
print("Python executable:", sys.executable)
print("Python version:", sys.version)
print("\nTesting imports...")

try:
    import mcp
    print("✅ MCP installed")
except ImportError:
    print("❌ MCP not installed")

try:
    import plaid
    print("✅ Plaid installed")
except ImportError:
    print("❌ Plaid not installed")

try:
    import pandas
    print("✅ Pandas installed")
except ImportError:
    print("❌ Pandas not installed")

print("\nTesting server import...")
try:
    from src import server
    print("✅ Server module can be imported")
except Exception as e:
    print(f"❌ Server import failed: {e}")