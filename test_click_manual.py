#!/usr/bin/env python3
"""Manual test for Click CLI - run this directly in nix develop."""

import sys

# Add src to path
sys.path.insert(0, "src")

try:
    from aw_narrator.cli.click_main import main

    print("✅ Click CLI imported successfully")

    # Test Click CLI help
    sys.argv = ["test_click_manual.py", "--help"]
    try:
        result = main()
        print("✅ Click CLI help executed successfully")
    except SystemExit as e:
        if e.code == 0:
            print("✅ Click CLI help executed successfully (SystemExit 0)")
        else:
            print(f"❌ Click CLI help failed with exit code: {e.code}")

except ImportError as e:
    print(f"❌ Failed to import Click CLI: {e}")
except Exception as e:
    print(f"❌ Error testing Click CLI: {e}")
