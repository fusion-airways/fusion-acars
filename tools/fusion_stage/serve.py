"""One isolated Waitress process per Fusion runtime, with a systemd listener."""
import errno
import os
from pathlib import Path
import socket
import sys

from waitress import serve


def main():
    env = os.environ
    if (os.geteuid() == 0 or env.get("PAC_PROFILE") != "fusion"
            or env.get("PAC_PUBLIC") != "0" or env.get("PAC_STAGING") != "1"
            or env.get("PAC_HOST") != "127.0.0.1" or not Path(env["PAC_DATA_DIR"]).is_absolute()
            or env.get("LISTEN_PID") != str(os.getpid()) or env.get("LISTEN_FDS") != "1"):
        raise RuntimeError("Expected isolated Fusion environment and one systemd listener")
    listener = socket.socket(fileno=3)
    listener.set_inheritable(False)
    if listener.getsockname() != (env["PAC_HOST"], int(env["PAC_PORT"])):
        raise RuntimeError("Listener does not match configured loopback port")
    for family in (socket.AF_INET, socket.AF_INET6):
        try:
            socket.socket(family).close()
        except OSError as exc:
            if exc.errno not in (errno.EAFNOSUPPORT, errno.EPERM):
                raise
        else:
            raise RuntimeError("Service socket restriction missing")

    sys.path.insert(0, str(Path.cwd()))
    import app
    if not app.IDENTITY or app.IDENTITY["identifier"] != env["FUSION_IDENTIFIER"]:
        raise RuntimeError("Unexpected installation")
    # Mirror the independent branch of app.py __main__ before accepting requests.
    app.db().close()
    app.backup_data("startup")
    app.repair_logbook()
    app.migrate_booking_file()
    app.va.backpay()
    app.restore_flight_state()
    serve(app.app, sockets=[listener], threads=6, ident="Fusion")


if __name__ == "__main__":
    main()
