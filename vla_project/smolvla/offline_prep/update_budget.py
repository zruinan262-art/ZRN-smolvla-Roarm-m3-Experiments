"""001.4 同一授权的所有续跑共享优化步上限。在调优化器前写入占用，不自动退回存疑的步数。"""
from contextlib import contextmanager
import fcntl

from common import inside, read, sha, write
from protocol import require, Reject


@contextmanager
def budget_session(plan_file, plan, start, *, resumed):
    """只锁定同一个已授权计划。只要发生了未保存的更新，原预算就不足以补齐原终点。"""
    require(type(start) is int and 0 <= start < plan["max_steps"], "BUDGET_EXHAUSTED")
    usage = inside(plan_file.with_name("usage.json"), plan_file.parent)
    with plan_file.open("rb") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Reject("PLAN_IN_USE") from exc
        require(read(plan_file) == plan, "PLAN_CHANGED")
        fingerprint = sha(plan_file)
        header = dict(plan_sha256=fingerprint, limit=plan["max_steps"], run_id=plan["run_id"])

        def record(n):
            return dict(**header, reserved_steps=n, remaining=plan["max_steps"]-n)

        if resumed:
            require(usage.is_file(), "BUDGET_LEDGER_MISSING")
            state = read(usage)
            n = state.get("reserved_steps")
            require(type(n) is int and 0 <= n <= plan["max_steps"] and state == record(n),
                    "BUDGET_LEDGER_CHANGED")
            require(n == start, "UNSAVED_UPDATES_NEED_REVIEW")
        else:
            require(start == 0 and not usage.exists(), "BUDGET_ALREADY_OPENED")
            write(usage, record(0))
        reserved = start

        def reserve(step):
            nonlocal reserved
            require(not handle.closed and type(step) is int and step == reserved + 1
                    and step <= plan["max_steps"], "BUDGET_EXHAUSTED")
            require(sha(plan_file) == fingerprint and read(usage) == record(reserved), "BUDGET_LEDGER_CHANGED")
            # 写入失败不得执行本次更新。更新中断时，宁愿少用一步也不重复扣减。
            write(usage, record(step))
            reserved = step

        yield reserve
