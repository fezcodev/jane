"""Runs the tests in tests/e2e/, each on an hc core of its own: `e2e.py [-j N] [NAME...]`.

A test is a function `test_...(t)` in any file there; `t` is a `bed.Bed`. NAME picks by a part of `file.function`.
"""
import concurrent.futures, importlib.util, os, sys, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bed


def load(path):
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(path, name):
    """One test in a process of its own. Returns why it failed, or nothing."""
    began, t = time.monotonic(), None
    why = ""
    try:
        t = bed.Bed()
        getattr(load(path), name)(t)
    except bed.Failed as e:
        lines = [f.lineno for f in traceback.extract_tb(e.__traceback__) if f.filename == path]
        why = f"line {lines[-1] if lines else '?'}: {e}"
    except Exception:
        why = traceback.format_exc() + (t.app.text() if t and t.app else "")
    finally:
        if why and t and t.app and t.app.ended:
            why += f"\njane had ended by itself, with {t.app.close()}"
        if t:
            try:
                t.stop()
            except Exception:
                why += "\nthe core did not stop: " + traceback.format_exc()
    return why, time.monotonic() - began


def main():
    args = sys.argv[1:]
    jobs = min(4, os.cpu_count() or 1)
    if args[:1] == ["-j"]:
        jobs, args = int(args[1]), args[2:]
    found = []
    for file in sorted(os.listdir(HERE + "/e2e")):
        if file.endswith(".py"):
            path = f"{HERE}/e2e/{file}"
            found += [(path, n) for n in vars(load(path)) if n.startswith("test_")]
    found = [(p, n) for p, n in found if not args or any(a in f"{os.path.basename(p)[:-3]}.{n}" for a in args)]
    failed = 0
    with concurrent.futures.ProcessPoolExecutor(jobs) as pool:
        for (path, name), (why, took) in zip(found, pool.map(run, *zip(*found))):
            print(f"{'FAIL' if why else 'ok  '} {os.path.basename(path)[:-3]}.{name} {took:.1f} s", flush=True)
            if why:
                failed += 1
                print(why, flush=True)
    print(f"{len(found) - failed} of {len(found)} passed")
    return 1 if failed or not found else 0


if __name__ == "__main__":
    sys.exit(main())
