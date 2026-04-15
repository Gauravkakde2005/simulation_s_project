#!/usr/bin/env python3
"""
Installation Verification Script

Run this to verify all dependencies are correctly installed.
Usage: python verify_installation.py
"""

import sys

def check_module(module_name, pretty_name=None):
    """Check if a module is installed."""
    if pretty_name is None:
        pretty_name = module_name
    
    try:
        __import__(module_name)
        print(f"✓ {pretty_name:<20} OK")
        return True
    except ImportError as e:
        print(f"✗ {pretty_name:<20} MISSING")
        print(f"  Error: {e}")
        return False


def main():
    print("\n" + "=" * 60)
    print("  VF-A* Interactive Simulator - Installation Verification")
    print("=" * 60 + "\n")

    print("Checking Python version...")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 7:
        print(f"✓ Python {version.major}.{version.minor} (OK)\n")
    else:
        print(f"✗ Python {version.major}.{version.minor} (Requires 3.7+)\n")
        return False

    print("Checking required packages:")
    print("-" * 60)

    all_good = True
    all_good &= check_module("matplotlib", "matplotlib")
    all_good &= check_module("numpy", "numpy")
    all_good &= check_module("PyQt5", "PyQt5")

    print("-" * 60 + "\n")

    if all_good:
        print("Verifying package versions...")
        print("-" * 60)

        try:
            import matplotlib
            print(f"✓ matplotlib {matplotlib.__version__}")
        except:
            print("✗ Could not determine matplotlib version")
            all_good = False

        try:
            import numpy
            print(f"✓ numpy {numpy.__version__}")
        except:
            print("✗ Could not determine numpy version")
            all_good = False

        try:
            import PyQt5
            print(f"✓ PyQt5 {PyQt5.QtCore.PYQT_VERSION_STR}")
        except:
            print("✗ Could not determine PyQt5 version")
            all_good = False

        print("-" * 60 + "\n")

    if all_good:
        print("Checking project files...")
        print("-" * 60)

        import os
        required_files = [
            "project.py",
            "vfastar_interactive.py",
            "app_gui.py",
            "requirements.txt",
            "README.md",
            "QUICKSTART.md",
            "ARCHITECTURE.md",
        ]

        files_ok = True
        for filename in required_files:
            if os.path.exists(filename):
                size = os.path.getsize(filename)
                print(f"✓ {filename:<30} ({size:>6} bytes)")
            else:
                print(f"✗ {filename:<30} NOT FOUND")
                files_ok = False

        print("-" * 60 + "\n")

        if files_ok:
            print("=" * 60)
            print("  ✓ ALL CHECKS PASSED!")
            print("=" * 60)
            print("\nYou're ready to run the simulator:\n")
            print("    python app_gui.py\n")
            return True
        else:
            print("=" * 60)
            print("  ✗ SOME PROJECT FILES ARE MISSING")
            print("=" * 60)
            print("\nMake sure all files are in the same directory:")
            print("  - project.py")
            print("  - vfastar_interactive.py")
            print("  - app_gui.py\n")
            return False
    else:
        print("=" * 60)
        print("  ✗ MISSING REQUIRED PACKAGES")
        print("=" * 60)
        print("\nRun the following to install dependencies:\n")
        print("    pip install -r requirements.txt\n")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
