# Reusable desktop simulator

`desktop.py` provides the reusable desktop implementation. `win7.py` remains the Windows 7 entry point.

## Use from another Tkinter app

```python
import tkinter as tk
from desktop import DesktopApplication, DesktopConfig


def open_notes():
    pass


config = DesktopConfig(
    title="My Desktop",
    password="change-me",
    drive_dir="./My_Drive",
    state_path="./my_desktop_session.json",
    additional_apps=(("📓", "Notes", open_notes),),
)

root = tk.Tk()
DesktopApplication(root, config).run()
```

Set `state_path=""` to disable saved sessions. With **Remember me** enabled, the session file stores the authenticated state and installed app IDs, not the password. **Log out** clears the saved session.

The simulated VS Code app supports **Open...**, **Save**, **Save As...**, and Ctrl/Cmd+S. Files are opened and saved through the configured `drive_dir`.
