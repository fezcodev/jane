"""What a process costs: CPU, wakeups and memory, on Linux and macOS."""
import ctypes, os, re, struct, sys

MAC = sys.platform == "darwin"
if MAC:
    _lib = ctypes.CDLL("/usr/lib/libproc.dylib")
    _base = (ctypes.c_uint32 * 2)()
    ctypes.CDLL(None).mach_timebase_info(_base)


def _usage(pid):
    """Fields of rusage_info_v2 after its uuid, as in <sys/resource.h>."""
    room = ctypes.create_string_buffer(1024)
    if _lib.proc_pid_rusage(pid, 2, room):
        raise ProcessLookupError(pid)
    return struct.unpack_from("<14Q", room, 16)


def cpu(pid):
    """Seconds of CPU time that the process has used."""
    if MAC:
        use = _usage(pid)
        return (use[0] + use[1]) * _base[0] / _base[1] / 1e9
    return sum(int(_read(pid, f"task/{t}/schedstat").split()[0]) for t in os.listdir(f"/proc/{pid}/task")) / 1e9


def children(pid):
    """The same for the programs that it ran and that have ended."""
    if MAC:
        use = _usage(pid)
        return (use[10] + use[11]) * _base[0] / _base[1] / 1e9
    stat = _read(pid, "stat").rsplit(")", 1)[1].split()
    return (int(stat[13]) + int(stat[14])) / os.sysconf("SC_CLK_TCK")


def wakeups(pid):
    """How often it went from asleep to running."""
    if MAC:
        use = _usage(pid)
        return use[2] + use[3]
    return sum(int(re.search(r"^voluntary_ctxt_switches:\s+(\d+)", _read(pid, f"task/{t}/status"), re.M)[1]) for t in os.listdir(f"/proc/{pid}/task"))


def memory(pid):
    """Megabytes that it holds for itself."""
    if MAC:
        return _usage(pid)[7] / 1e6
    return int(re.search(r"^Pss:\s+(\d+)", _read(pid, "smaps_rollup"), re.M)[1]) / 1024


def _read(pid, name):
    with open(f"/proc/{pid}/{name}") as f:
        return f.read()
