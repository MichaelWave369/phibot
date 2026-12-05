"""Five-task resource scheduling. All task identifiers are inert domain data."""

from functools import lru_cache
from itertools import permutations

from foundry import SPECIALISTS
from .domain import Domain, fields, integer, list_of, schema

BRIEF, ARTIFACT = SPECIALISTS["orchestrator"]
T = 5
IDS = tuple("ABCDE")
ORDERS = tuple(permutations(range(T)))


def validate(i):
    fields(i, "schema workers tasks")
    schema(i, BRIEF)
    integer(i["workers"], 1, 3)
    for idx, task in enumerate(list_of(i["tasks"], T)):
        fields(task, "id duration depends_on")
        if task["id"] != IDS[idx] or type(task["depends_on"]) is not list:
            raise ValueError("invalid task identity")
        parents = task["depends_on"]
        if any(type(p) is not str or p not in IDS[:idx] for p in parents):
            raise ValueError("dependencies must reference earlier tasks")
        if len(set(parents)) != len(parents) or parents != sorted(parents):
            raise ValueError("dependencies must be unique and ordered")
        integer(task["duration"], 1, 15)
    return i


def sample(rng):
    return {
        "schema": BRIEF,
        "workers": int(rng.integers(1, 4)),
        "tasks": [
            {
                "id": id,
                "duration": int(rng.integers(1, 16)),
                "depends_on": [p for p in IDS[:idx] if rng.random() < 0.23],
            }
            for idx, id in enumerate(IDS)
        ],
    }


def problem(i):
    return (
        tuple(t["duration"] for t in i["tasks"]),
        tuple(tuple(IDS.index(p) for p in t["depends_on"]) for t in i["tasks"]),
        i["workers"],
    )


def critical(duration, parents):
    remaining = list(duration)
    for idx in reversed(range(T)):
        for p in parents[idx]:
            remaining[p] = max(remaining[p], duration[p] + remaining[idx])
    return remaining


def encode(i):
    duration, parents, workers = problem(i)
    return [
        workers / 3,
        *[d / 15 for d in duration],
        *[float(p in parents[j]) for j in range(T) for p in range(j)],
        *[d / (T * 15) for d in critical(duration, parents)],
    ]


def schedule(duration, parents, workers, priority):
    start_times = [0] * T
    ends = [0] * T
    assignments = [0] * T
    occupied_until = [0] * workers
    now = 0
    unscheduled = list(priority)
    while unscheduled:
        available = next((w for w, ready in enumerate(occupied_until) if ready <= now), None)
        task = next(
            (
                t
                for t in unscheduled
                if all(p not in unscheduled and ends[p] <= now for p in parents[t])
            ),
            None,
        )
        if available is None or task is None:
            now = min(time for time in occupied_until if time > now)
            continue
        start_times[task] = now
        ends[task] = occupied_until[available] = now + duration[task]
        assignments[task] = available
        unscheduled.remove(task)
    return start_times, ends, assignments


@lru_cache(maxsize=8192)
def optimal(duration, parents, workers):
    scores = critical(duration, parents)
    longest = tuple(sorted(range(T), key=lambda t: (-scores[t], t)))
    best = longest
    makespan = max(schedule(duration, parents, workers, best)[1])
    lower = max(max(scores), (sum(duration) + workers - 1) // workers)
    if makespan > lower:
        for candidate in ORDERS:
            output = max(schedule(duration, parents, workers, candidate)[1])
            if output < makespan:
                best, makespan = candidate, output
                if makespan == lower:
                    break
    return best, makespan


def target(i):
    order, _ = optimal(*problem(i))
    return [(0.88 - 0.18 * order.index(idx)) for idx in range(T)]


def decode(i, y):
    ordered = sorted(range(T), key=lambda t: (-y[t], t))
    starts, ends, workers = schedule(*problem(i), ordered)
    assignments = [
        {"task": task, "worker": workers[idx] + 1, "start": starts[idx], "end": ends[idx]}
        for idx, task in enumerate(IDS)
    ]
    return {
        "schema": ARTIFACT,
        "time_unit": "ticks",
        "assignments": assignments,
        "makespan": max(ends),
    }


def check(i, art):
    fields(art, "schema time_unit assignments makespan")
    schema(art, ARTIFACT)
    if art["time_unit"] != "ticks":
        raise ValueError("wrong time unit")
    duration, parents, workers = problem(i)
    assignments = list_of(art["assignments"], T)
    end = []
    by_worker = [[] for _ in range(workers)]
    for idx, (name, row) in enumerate(zip(IDS, assignments)):
        fields(row, "task worker start end")
        if row["task"] != name:
            raise ValueError("unexpected task")
        worker = integer(row["worker"], 1, workers)
        start = integer(row["start"], 0, 75)
        finish = integer(row["end"], 1, 75)
        if finish - start != duration[idx] or any(end[p] > start for p in parents[idx]):
            raise ValueError("duration or dependency violation")
        by_worker[worker - 1].append((start, finish))
        end.append(finish)
    for intervals in by_worker:
        intervals.sort()
        if any(a[1] > b[0] for a, b in zip(intervals, intervals[1:])):
            raise ValueError("worker assignments overlap")
    makespan = integer(art["makespan"], 1, 75)
    if makespan != max(end):
        raise ValueError("incorrect makespan")
    _, best = optimal(duration, parents, workers)
    # The reference is best among work-conserving schedules under the decoder.
    return {
        "makespan_regret": max(0.0, makespan / best - 1),
        "makespan_ticks": float(makespan),
        "matches_reference": float(makespan == best),
    }


DOMAIN = Domain(
    "orchestrator", 21, 5, validate, sample, encode, target, decode, check, "makespan_regret"
)
