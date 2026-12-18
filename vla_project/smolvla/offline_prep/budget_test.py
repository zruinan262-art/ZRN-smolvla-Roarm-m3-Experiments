"""只在 SYNTHETIC_TEST 目录测试授权计数器。无模型、数据集、训练入口或任何硬件操作。"""
from uuid import uuid4
from common import OUT, LOCK, read, write
from protocol import SYN, require, Reject
from update_budget import budget_session


def main():
    root = OUT / SYN / ("budget-" + uuid4().hex[:10])
    plan = {"kind": SYN, "run_id": root.name, "max_steps": 20, "updates_authorized": False}
    file = root / "plan.json"
    usage = root / "usage.json"
    write(file, plan)
    checks = []

    def blocked(name, operation, code):
        try:
            operation()
        except Reject as err:
            require(str(err) == code, name)
            checks.append(name)
        else:
            raise RuntimeError("unexpected pass " + name)

    def attempt(start, resumed=True):
        with budget_session(file, plan, start, resumed=resumed):
            pass

    blocked("missing", lambda: attempt(0), "BUDGET_LEDGER_MISSING")
    with budget_session(file, plan, 0, resumed=False) as reserve:
        blocked("concurrent", lambda: attempt(0), "PLAN_IN_USE")
        blocked("jump", lambda: reserve(2), "BUDGET_EXHAUSTED")
        for n in range(1, 11):
            reserve(n)
        blocked("double", lambda: reserve(10), "BUDGET_EXHAUSTED")
    blocked("closed", lambda: reserve(11), "BUDGET_EXHAUSTED")
    blocked("restart", lambda: attempt(0, False), "BUDGET_ALREADY_OPENED")
    blocked("old_checkpoint", lambda: attempt(0), "UNSAVED_UPDATES_NEED_REVIEW")
    blocked("future_checkpoint", lambda: attempt(11), "UNSAVED_UPDATES_NEED_REVIEW")
    with budget_session(file, plan, 10, resumed=True) as reserve:
        require(read(usage)["remaining"] == 10, "REMAINING")
        checks.append("resume_at_10")
        for n in range(11, 21):
            reserve(n)
        blocked("overrun", lambda: reserve(21), "BUDGET_EXHAUSTED")
    blocked("exhausted", lambda: attempt(20), "BUDGET_EXHAUSTED")
    end = read(usage)
    require(end["remaining"] == 0 and end["reserved_steps"] == 20, "INVALID_LEDGER")
    corrupt = root / "corrupt" / "plan.json"
    write(corrupt, plan)
    write(corrupt.with_name("usage.json"), dict(end, reserved_steps=10))

    def tampered():
        with budget_session(corrupt, plan, 10, resumed=True):
            pass

    blocked("tampered", tampered, "BUDGET_LEDGER_CHANGED")
    result = dict(kind=SYN, simulated_only=True, tests=checks, count=len(checks), passed=True,
                  weight_updates=0, remaining=end["remaining"], **LOCK)
    write(root/"results.json", result)
    print(root/"results.json", result)


if __name__ == "__main__":
    main()
