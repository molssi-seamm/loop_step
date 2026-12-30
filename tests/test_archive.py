# -*- coding: utf-8 -*-

"""'Iteration files': archiving the iterations of a loop when the job ends."""

import json
from pathlib import Path

import pytest

import seamm
from seamm_util.job_files import ARCHIVE_NAME, JobFolder

from .test_parallel import (  # noqa: F401
    AFTER,
    BIN,
    fake_plugin,
    job,
    system_names,
)
from .test_resume import (  # noqa: F401
    Crash,
    Step,
    add_loop,
    build,
    execute,
    fresh,
    make_loop,
)

ARCHIVE = "archive when the job ends"

needs_run_flowchart = pytest.mark.skipif(
    not (BIN / "run_flowchart").exists(),
    reason="run_flowchart (for the iterations) is not installed beside Python",
)


class Files(Step):
    """Writes a file in its directory; can check that the loop's files are there."""

    seen = None

    def run(self):
        directory = Path(self.directory)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "out.txt").write_text(f"{self.title}{list(self._indices())}\n")
        root = Path(self.flowchart.root_directory)
        Files.seen = sorted(p.parent.name for p in root.rglob("iteration.out"))
        return super().run()


def names(root, folder):
    return sorted(p.name for p in (root / folder).iterdir())


def make(root, setting=ARCHIVE):
    flowchart = seamm.Flowchart(directory=str(root))
    loop = make_loop(flowchart, type="Foreach", variable="x", values="a b c")
    loop.parameters["iteration files"].value = setting
    add_loop(flowchart, flowchart.get_node("1"), loop, [Files(flowchart, title="B")])
    after = Files(flowchart, title="After")
    flowchart.add_node(after)
    flowchart.add_edge(loop, after, edge_type="execution", edge_subtype="exit")
    flowchart.set_ids()
    return flowchart, loop


def test_the_default_keeps_the_folders(tmp_path):
    flowchart, loop = make(tmp_path, "keep")
    execute(tmp_path, flowchart)
    assert list(tmp_path.rglob(ARCHIVE_NAME)) == []
    assert len(list(tmp_path.rglob("iteration.out"))) == 3
    assert ARCHIVE_NAME not in loop.description_text()


def test_archived_after_the_last_step(tmp_path):
    """A step after the loop still finds the iterations' folders."""
    Step.fail = {("B", (2,))}
    flowchart, loop = make(tmp_path)
    execute(tmp_path, flowchart)
    assert Files.seen == ["iter_1", "iter_2", "iter_3"]
    folder = Path(loop.directory).relative_to(tmp_path)
    # The failed iteration stays
    assert names(tmp_path, folder) == ["iter_2", ARCHIVE_NAME]
    with JobFolder(tmp_path) as files:
        for i in (1, 3):
            text = files.read_text(f"{folder}/iter_{i}/0/out.txt")
            assert text == f"B[{i}]\n"
    assert ARCHIVE_NAME in loop.description_text()


def test_a_resume_after_the_loop_still_archives_it(tmp_path):
    Step.crash = ("After", None)
    flowchart, loop = make(tmp_path)
    with pytest.raises(Crash):
        execute(tmp_path, flowchart)
    assert list(tmp_path.rglob(ARCHIVE_NAME)) == []
    Step.runs = []
    flowchart, loop = make(tmp_path)
    execute(tmp_path, flowchart, resume=True)
    assert [title for title, _ in Step.runs] == ["After"]
    assert names(tmp_path, Path(loop.directory).relative_to(tmp_path)) == [ARCHIVE_NAME]


def test_the_setting_can_be_changed_for_a_resume(tmp_path):
    Step.crash = ("B", (2,))
    flowchart, loop = make(tmp_path, "keep")
    with pytest.raises(Crash):
        execute(tmp_path, flowchart)
    flowchart, loop = make(tmp_path)
    execute(tmp_path, flowchart, resume=True)
    # The iteration that was interrupted finished, so it is archived too
    assert names(tmp_path, Path(loop.directory).relative_to(tmp_path)) == [ARCHIVE_NAME]


def test_an_iteration_that_failed_and_then_ran_is_archived(tmp_path):
    """With 'stop the job', the resume runs the failed iteration again."""
    Step.fail = {("B", (2,))}
    flowchart, loop = make(tmp_path)
    loop.parameters["errors"].value = "stop the job"
    with pytest.raises(RuntimeError):
        execute(tmp_path, flowchart)
    folder = Path(loop.directory)
    assert (folder / "iter_2" / "stderr.out").exists()
    Step.fail = set()
    flowchart, loop = make(tmp_path)
    loop.parameters["errors"].value = "stop the job"
    execute(tmp_path, flowchart, resume=True)
    assert [p.name for p in folder.iterdir()] == [ARCHIVE_NAME]
    with JobFolder(folder) as files:
        assert not files.exists("iter_2/stderr.out")
        assert "failed at" in files.read_text("iter_2/stderr_before_resume.out")


@pytest.mark.parametrize("outer_setting", ("keep", ARCHIVE))
def test_nested_loops(tmp_path, outer_setting):
    """Both archive: one zip, of the outer loop. Only the inner: one for each outer
    iteration."""
    flowchart = seamm.Flowchart(directory=str(tmp_path))
    inner = make_loop(flowchart, type="Foreach", variable="x", values="a b")
    inner.parameters["iteration files"].value = ARCHIVE
    outer = make_loop(flowchart, type="For", variable="i", start=1, end=2)
    outer.parameters["iteration files"].value = outer_setting
    body = [(inner, [Files(flowchart, title="B")])]
    add_loop(flowchart, flowchart.get_node("1"), outer, body)
    flowchart.set_ids()
    execute(tmp_path, flowchart)
    zips = sorted(tmp_path.rglob(ARCHIVE_NAME))
    if outer_setting == "keep":
        assert len(zips) == 2
        assert all(p.parent.parent.name.startswith("iter_") for p in zips)
    else:
        assert [p.parent for p in zips] == [Path(outer.directory)]
    with JobFolder(tmp_path) as files:
        found = [e.path for e in files.walk() if e.name == "out.txt"]
    assert len(found) == 4


@needs_run_flowchart
@pytest.mark.parametrize("fail", ((), ("beta",)))
def test_parallel(fake_plugin, tmp_path, fail):  # noqa: F811
    """A parallel loop, with a step after it that reads the iterations' records."""
    d = tmp_path / "job"
    loop = f"\n    iteration files: '{ARCHIVE}'"
    result = job(fake_plugin, d, "alpha beta gamma", loop, AFTER, fail=fail)
    assert result.returncode == 0, result.stdout[-3000:] + result.stderr[-3000:]
    (path,) = d.rglob(ARCHIVE_NAME)
    # 'tasks' is the loop's own
    kept = {p.name for p in path.parent.iterdir() if p.is_dir()} - {"tasks"}
    assert kept == ({"iter_2"} if fail else set())
    records = json.loads((d / "md_runs.json").read_text())
    expected = [n for n in ("alpha", "beta", "gamma") if n not in fail]
    assert [r["name"] for r in records] == expected
    with JobFolder(d) as files:
        for record in records:
            assert files.read_text(record["path"]) == record["name"] + "\n"
    assert "Archived the loops' iterations" in (d / "job.out").read_text()
    if fail:
        assert (path.parent / "iter_2" / "stderr.out").exists()
        assert "beta" not in system_names(d)


def test_a_killed_iteration_is_marked_as_failed(tmp_path, monkeypatch):
    """An evaluator that was killed, e.g. out of memory, could not say so itself; its
    iteration is not to be archived as one that succeeded."""
    from types import SimpleNamespace

    from seamm_exec import iteration as iterations

    monkeypatch.setattr(iterations, "iteration_outcome", lambda evaluator: None)
    (tmp_path / "iter_1").mkdir()
    loop = make_loop(seamm.Flowchart(directory=str(tmp_path)))
    state = {"directories": {"1": "iter_1"}, "failed": [], "next": 1}
    loop._merge_iteration(
        {"errors": "continue to next iteration"},
        {},
        state,
        None,
        1,
        SimpleNamespace(reason="out of memory", returncode=137),
        SimpleNamespace(parallel_loop=lambda *args: None),
        None,
        tmp_path,
        tmp_path,
        False,
    )
    assert state["failed"] == [1]
    assert "out of memory" in (tmp_path / "iter_1" / "stderr.out").read_text()
