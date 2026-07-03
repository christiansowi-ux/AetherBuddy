"""
Aether Buddy – PyInstaller build script
Run:  python build.py
"""
import subprocess, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))

cmd = [
    sys.executable, "-m", "PyInstaller",
    "--noconfirm",
    "--onedir",                     # folder-based dist (faster startup vs --onefile)
    "--windowed",                   # no console window
    "--name", "AetherBuddy",
    "--distpath", os.path.join(HERE, "dist"),
    "--workpath", os.path.join(HERE, "build"),
    "--specpath", HERE,
    # Hidden imports needed by customtkinter / cv2
    "--hidden-import", "customtkinter",
    "--hidden-import", "darkdetect",
    "--hidden-import", "PIL._tkinter_finder",
    "--hidden-import", "cv2",
    "--hidden-import", "numpy",
    # Collect full customtkinter package (themes, fonts, etc.)
    "--collect-all", "customtkinter",
    os.path.join(HERE, "main.py"),
]

print("Building Aether Buddy executable…")
result = subprocess.run(cmd, cwd=HERE)

if result.returncode == 0:
    print("\n✅  Build successful!")
    print(f"   Executable location: {os.path.join(HERE, 'dist', 'AetherBuddy', 'AetherBuddy.exe')}")
    print("\nNext step – create installer:")
    print("  Option A (Inno Setup):  Open installer.iss in Inno Setup Compiler")
    print("  Option B (portable):    Zip the dist/AetherBuddy folder and share it")
else:
    print("\n❌  Build failed. See output above.")
    sys.exit(1)
