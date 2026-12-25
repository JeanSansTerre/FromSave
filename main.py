import ctypes
import logging
import os
import sys
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QTimer
import app_logging
import app_paths
import config
import storage
from ui.main_window import MainWindow
from ui.title_bar import TitleBarStyler

_CA_BUNDLE_PATHS = (
    "/etc/ssl/certs/ca-certificates.crt",  # Debian/Ubuntu/Arch/SteamOS
    "/etc/pki/tls/certs/ca-bundle.crt",    # Fedora/RHEL
    "/etc/ssl/ca-bundle.pem",              # openSUSE
    "/etc/ssl/cert.pem",                   # misc
)


def _configure_ssl_certs() -> None:
    """Point the bundled OpenSSL at the host's CA store instead of the build machine's paths."""
    if not (getattr(sys, "frozen", False) and sys.platform.startswith("linux")):
        return
    if os.environ.get("SSL_CERT_FILE") or os.environ.get("SSL_CERT_DIR"):
        return
    for path in _CA_BUNDLE_PATHS:
        if os.path.exists(path):
            os.environ["SSL_CERT_FILE"] = path
            break


def _fix_helper_permissions() -> None:
    """Restore exec bits lost when an older updater extracted a release zip."""
    if not (getattr(sys, "frozen", False) and sys.platform.startswith("linux")):
        return
    helper = app_paths.bundled_dir() / "PySide6" / "Qt" / "libexec" / "QtWebEngineProcess"
    if helper.exists() and not os.access(helper, os.X_OK):
        os.chmod(helper, 0o755)


def _self_check(app: QApplication) -> int:
    """Open the main window, confirm the predefined games are listed, and return an exit code.

    The build workflow runs this (--self-check) on every build before offering it for download.
    """
    logger = logging.getLogger(__name__)
    try:
        window = MainWindow(check_updates=False)
        window.show()
        for _ in range(20):
            app.processEvents()
        listed = {window.game_combo.itemText(i) for i in range(window.game_combo.count())}
        missing = sorted(set(storage.BUNDLED_GAMES) - listed)
        if missing:
            raise RuntimeError(f"Predefined games not listed: {', '.join(missing)}")
        window.close()
    except Exception:
        logger.exception("Self-check failed")
        return 1
    logger.info("Self-check passed: %d predefined games listed", len(storage.BUNDLED_GAMES))
    return 0


def main() -> None:
    # Only when run from source: the custom ID stops Windows from showing Python's icon. The
    # built .exe has its own icon, which Windows only falls back on if no custom ID is set.
    if sys.platform == "win32" and not getattr(sys, "frozen", False):
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("FromSave.Manager")
    _configure_ssl_certs()
    _fix_helper_permissions()

    app_logging.configure_logging()
    app_logging.install_exception_hooks()

    is_first_run = not config.CONFIG_FILE.exists()

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    # Needed because the embedded browser (used only for web video links) is created after
    # the application, on demand, to keep start-up fast.
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    app = QApplication(sys.argv)
    app.setApplicationName("FromSave Manager")
    # The PNG always loads (the .ico needs Qt's ico image plugin, which can be missing from a
    # build); an icon that fails to load leaves the taskbar button blank.
    icon = QIcon()
    for name in ("fromsave.png", "fromsave.ico"):
        icon.addFile(str(app_paths.bundled_dir() / name))
        if not icon.isNull():
            break
    app.setWindowIcon(icon)
    # Dark title bars (Windows only); the filter must stay referenced for the app's lifetime.
    title_bar_styler = TitleBarStyler(app, str(app_paths.bundled_dir() / "fromsave.ico"))
    app.installEventFilter(title_bar_styler)

    font = app.font()
    font.setPointSize(10)
    app.setFont(font)

    if "--self-check" in sys.argv:
        sys.exit(_self_check(app))

    window = MainWindow()
    window.setWindowIcon(icon)
    window.status_bar.showMessage("Logging started.", 5000)
    window.show()

    if is_first_run:
        QTimer.singleShot(0, window.show_first_run_dialog)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
