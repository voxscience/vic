"""Worker exit codes and graceful stop: SIGTERM / SIGINT set a flag; workers finish the current star, close their run and exit 0."""
import os, signal, sqlite3, sys, threading, traceback

EXIT_GPU, EXIT_DB = 75, 76          # the supervisor checks the GPU / the database before it restarts the worker

class Stopper(threading.Event):
    def __init__(self):
        super().__init__()
        if threading.current_thread() is threading.main_thread():
            for s in (signal.SIGTERM, signal.SIGINT):
                signal.signal(s, lambda *_: self.set())

def run_worker(main):
    """Run main() and leave at once with its exit code, without waiting for download threads stuck in a request."""
    code = 0
    try: main()
    except SystemExit as e: code = e.code if isinstance(e.code, int) else int(bool(e.code))
    except BaseException as e:
        from .store import is_gpu_error
        traceback.print_exc(); code = EXIT_DB if isinstance(e, sqlite3.DatabaseError) else EXIT_GPU if is_gpu_error(e) else 1
    sys.stdout.flush(); sys.stderr.flush(); os._exit(code)
