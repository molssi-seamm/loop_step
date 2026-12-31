.. _user-guide:

**********
User Guide
**********
The Loop step runs the steps in its body repeatedly: once for each value of a
variable, each item in a list, each row of a table, or each structure in the
database.

Types of loops
==============
For
   A variable runs from a start to an end value by a step, e.g. ``i`` from 1 to
   10. Each iteration runs in a directory named after the value,
   ``iter_01``, ``iter_02``, ...
Foreach
   A variable takes each of a list of values in turn, e.g. SMILES strings or
   Hamiltonians.
For rows in table
   The body runs once for each row of a table, or each row matching a criterion.
   The row is the table's current row during the iteration, so steps can read
   and write its cells; with "Values as variables" each cell is also a variable.
   The rows are chosen when the loop starts: rows the body appends are not
   looped over.
For systems in the database
   The body runs once for each structure chosen by the standard structure
   selection (by default every system, with its last configuration), which is
   the current system and configuration during the iteration. Directories may
   be named after the systems or configurations.

Errors
======
"On errors" says what happens when a step in the body fails: continue with the
next iteration (the default), leave the loop and carry on with the rest of the
flowchart, or stop the job.

A loop whose iterations *all* failed does not count as done, whatever "On errors"
says: the steps after it would have nothing to work on. The job stops at the end
of the loop, and resuming it, once the cause is fixed, runs the loop again (in
parallel, the failed iterations, each from where it failed). A loop with no
iterations at all is done.

Iteration files
===============
Each iteration leaves a folder with the files of its steps, so a loop with thousands
of iterations leaves hundreds of thousands of small files, which slows down copying,
backing up and browsing the job. "Iteration files" says what becomes of them:

keep
   The folders stay as they are (the default).
archive when the job ends
   When the job ends successfully, the folders of the iterations that succeeded are
   packed into one file in the loop's folder, ``seamm_iterations.zip``, typically a
   third of the size. The folders are deleted only once the zip has been checked
   against them.

The archived files are used as before: the Dashboard shows them in their folders,
other jobs can read them with ``job://`` references, and resuming the job or running
it again restores them first. On the command line, ``seamm-job-files ls``, ``cat`` and
``extract`` read them, and ``seamm-manager unarchive-job`` restores the folders.

- It is done after the last step of the flowchart, not when the loop ends, because
  the steps after a loop may read its files: the analysis of a set of MD runs, for
  instance. Until then the files take their usual space, plus that of the zip while it
  is written. Packing takes time too: about four minutes for a quarter of a million
  files, which a job's time limit in a queue should allow for.
- Failed iterations stay as folders, with the error in ``stderr.out``.
- A job that fails or is killed is not archived, so that it can be looked at and
  resumed; it is archived when the resumed job ends.
- In nested loops, an iteration is archived whole, with the loops inside it, so it is
  enough to set it for the outermost loop. If only the inner loop is archived, there
  is one zip for each iteration of the outer one.
- The setting can be changed before resuming a job.

Jobs that have already run can be archived with ``seamm-manager archive-jobs``.

Restarting
==========
A job stopped part way through a loop (killed, out of time) resumes in the
iteration it was in, at the step that had not finished, when rerun with
``--resume``; the JobServer does this for you. Finished iterations are not run
again.

.. _parallel-iterations:

Running iterations in parallel
==============================
With "Run iterations in parallel" set to yes, the iterations run at the same
time, each in an evaluator of its own, and what they did is brought back into
the job afterwards. This is worthwhile when each iteration does a substantial
calculation: starting an evaluator takes about five seconds, so for iterations
of a few seconds a serial loop is as fast or faster.

The contract
------------
Choosing parallel declares that the iterations are independent:

- Each iteration sees the job's database as it was when the loop started. An
  iteration does not see what another one does, even an earlier one. (A file in
  the job's directory that an iteration reads, but has not written itself, is
  read as it is at that moment.)
- What comes back, merged in iteration order: new and changed structures
  (systems and configurations, with new ids), the current configuration of a
  system, properties, table rows (appended after those of the iterations
  before, as serially) and cells, new tables and columns, and files written in
  the job's directory
  (``/name``). Files a step appends to, such as a structure file written by
  Write Structure in append mode, get each iteration's part in order; other
  files are those of the last iteration that wrote them, as for a serial loop;
  a table saved inside the loop is saved again after the merge.
- Variables set in the body are not visible after the loop, with one exception:
  the record of the MD runs (``_md_runs``) that analysis steps such as
  Viscosity, Diffusivity, Liquid Structure, Dielectric Constant and Ionic
  Conductivity read. Each iteration's runs are added to it, in iteration order,
  as a serial loop leaves it, so a loop of independent MD runs can run in
  parallel and the steps after it analyse all of them ("the last MD run of each
  loop iteration"). The runs of a skipped iteration, whose directory is removed,
  are left out, in a serial loop too.

  For such replicas, set the MD steps' "structure handling" to "Discard the
  structure", so each iteration starts from the same structure with new
  velocities. By default each MD step writes its final structure over the
  current configuration, which in a serial loop makes each iteration continue
  from the last, and in a parallel loop is an error (two iterations changing
  one configuration). The check before the job runs warns about each such step
  in the body of a parallel loop over one structure, and the editor offers to
  change it with one click (``seamm-flowchart validate --fix`` does the same).
  Replicas need different random numbers too: the check also warns about a step
  in the body with a fixed random seed, such as LAMMPS's Velocities, which by
  default draws a new one each time.
- ``break``, ``continue`` and skipping an iteration work as in a serial loop:
  after a break in iteration *k* the iterations after *k* are not merged, so
  the result is the serial one.
- A failed iteration is never merged (a serial loop keeps what a failed
  iteration wrote before it failed). With "continue" it is reported and the
  loop goes on; with "exit the loop" the iterations after it are not merged;
  with "stop the job" the job fails, and resuming it runs the failed iteration
  again.

A loop whose iterations build on each other -- each reading a table row or a
structure an earlier iteration wrote, or overwriting the current structure that
an earlier iteration created -- gives a different result in parallel. Read
Structure's "Create a new system and configuration" keeps such iterations
independent.

Settings
--------
These appear when "Run iterations in parallel" is yes.

Iterations at once
   How many iterations run at the same time on this machine. By default as
   many as the cores and memory allow, given the cores and memory per iteration.
Cores per iteration
   The cores each iteration's calculations use. The default, *automatic*, shares
   the job's cores among the iterations that run at once: 16 each for 4
   replicas in a 64-core job, 8 each in a 32-core one. A number is used as
   given. (Before 2026.10.22 the default was 1, which left most of the job's cores
   idle.)
Memory per iteration
   The most memory an iteration needs (default 2 GB), so that the iterations
   running together fit in the machine's memory.
Time per iteration
   An estimate of an iteration's time, used to bundle iterations into queue
   jobs when the job's calculations go to a queue.
Each iteration gets
   *selected structures* (the default): the structure the iteration works on (a
   loop over systems) and the current one, with all the tables. *Whole
   database*: a copy of the whole database, for a body that reads other
   structures. Every iteration's copy is written when the loop starts, so a
   long loop over a large database needs that much disk space.
Calculations run
   *inline* (the default): each iteration's calculations run in its own share
   of the machine. *Separate tasks*: they go to the job's target as tasks, each
   with the cores and memory per iteration, while the iteration itself runs in
   one core and 4 GB. Steps that run their code in the iteration, as an MDI
   engine (Thermochemistry, Normal Mode Sampling, Dimer Builder), get only that
   small share, so they need *inline*; checking the flowchart warns about them.
Queued at most
   When the iterations go to a cluster's queue: the most of this loop's queue
   jobs waiting or running at once (default no limit). The queue's own limit,
   shared fairly between the jobs using it, applies as well.
On resume, rerun failed iterations
   *no* (the default): a failed iteration is reported and the job carries on
   without it. *Yes*: if any iteration failed, the job stops at the end of the
   loop instead, and resuming it runs the failed iterations again, each from
   where it failed, and merges them after the others. It can be turned on just
   for the resume of a job whose iterations failed. A loop whose iterations all
   failed always stops like this.
Two iterations writing one table cell
   Two iterations changing the same thing that existed before the loop -- a
   cell of a table row, or a structure: its atoms' coordinates, velocities or
   other values, or the structure itself -- are an error by default; the
   alternative keeps the later iteration's change, with a warning in the
   output. For example, a loop over methods that each optimize the current
   structure in place is an error unless the later iteration may win.

Where things are
----------------
Each iteration's step directories are where a serial loop puts them,
``<loop>/<iteration>/<step>``. The iteration's own files -- its output
(``job.out``), its copy of the database and any job-level files it wrote -- are
in ``<loop>/<iteration>/_evaluator/``, which is kept for checking or debugging.

Restarting a parallel loop
--------------------------
A job stopped while its parallel loop runs resumes it: iterations already merged
are not run again, finished ones are merged, and running ones resume from their
own checkpoints. An iteration whose evaluator was killed while the job ran on
(out of memory, say) is run again, resuming where it was, up to twice.

The settings above that say only how the iterations run -- iterations at once,
cores, memory and time per iteration, where the calculations run, how many
may be queued, and rerunning failed iterations -- and "Iteration files" can be changed before resuming, e.g. to give the iterations more cores. Changing any
other setting stops the resume: nothing is run, and ``job.out`` says why. A job
checkpointed before seamm 2026.10.22 resumes only with these settings as they
were, except that cores per iteration 1, the default then, may be set to
automatic.

Index
=====

* :ref:`genindex`
