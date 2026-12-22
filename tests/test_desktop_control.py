import platform

import pytest

from loop_ai.desktop_control import DesktopControlError, WindowsDesktop


def test_desktop_control_requires_explicit_enablement():
    if platform.system() == "Windows":
        with pytest.raises(DesktopControlError, match="disabled"):
            WindowsDesktop(enabled=False)
    else:
        with pytest.raises(DesktopControlError, match="Windows"):
            WindowsDesktop(enabled=True)
