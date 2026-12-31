=======
History
=======
2026.12.30 -- Archive the iterations' files when the job ends
    * The new option "Iteration files" can be set to "archive when the job ends": the
      folders of the iterations that succeeded are then packed into one file in the
      loop's folder, ``seamm_iterations.zip``, when the job ends successfully. Failed
      iterations stay as they are. The Dashboard, ``job://`` references and resuming
      show and use the archived files as if they were still in their folders. The
      default is still to keep the folders.
    * An iteration of a parallel loop that was killed, e.g. out of memory, now has a
      ``stderr.out`` saying so, like other failed iterations. When a failed iteration
      is resumed, what its ``stderr.out`` said is moved to
      ``stderr_before_resume.out``.

2026.11.23 -- Bugfix: a step that stopped without an error ended the loop quietly
    * A step in the loop body that stopped without raising an error (returning
      nothing, as the MOPAC step did when its calculation failed) ended the whole
      loop: the remaining iterations were skipped, no failure was counted, and the
      job ended "finished". Such a step now fails its iteration like any other
      error, following the loop's "On errors" setting.
    * At the end of a loop that ran its iterations one after another, job.out now
      says how many iterations failed and which, as a parallel loop already does.

2026.10.30.2 --Bugfix: Foreach values lost their backslashes (Z double bonds in SMILES)
    * The values of a Foreach loop were split with ``shlex.split``, which treats a
      backslash as an escape and drops it. A SMILES with a Z double bond such as
      ``C/C=C\N`` became ``C/C=CN``, and the molecule was built as the E isomer (or
      with the stereo unspecified) under the Z name. The values are now split with
      ``seamm_util.split_values``, which keeps backslashes; quotes work as before, and
      '#' is not taken as a comment. Quoting each value was the workaround.

2026.10.30.1 -- Separate-task iterations: where the resources go, and a warning
    * With "Calculations run: separate tasks" the cores and memory per iteration now go
      to the calculations each iteration submits, and the iteration itself runs in one
      core and 4 GB (seamm-exec 2026.10.30). The description and the help say so.
    * Checking the flowchart warns about steps that run their code in the iteration,
      as an MDI engine (Thermochemistry, Normal Mode Sampling, Dimer Builder): with
      separate tasks they would get only the small share. The fix offered is
      "inline".

2026.10.30 -- The description says what a failed iteration does
    * The Loop's description now says what happens when an iteration fails. For
      iterations run in parallel with "On resume, rerun failed iterations" set, it says
      that any failure stops the job at the end of the loop, so that a resume runs the
      failed iterations again, and the steps after the loop run only then. Before, only
      the help of that option said so, and a job could stop after a loop whose "On
      errors" was "continue to next iteration".
    * The help of "On errors" explains how it works with parallel iterations.

2026.10.29.1 -- Bugfix: a system-name regexp with braces stopped the job
    * A Loop over systems whose system name is a regular expression with a ``{m}`` or
      ``{m,n}`` quantifier, such as ``^(CBH:)?C{6,8}$``, stopped the job before it ran
      (KeyError: '6,8'): the description took the braces for a format field. The
      names and expressions are now printed as given.

2026.10.29 -- Bugfix: iteration directories named with spaces stopped a job
    * When the iterations' directories are named from the systems or configurations,
      the names are made safe for paths and batch scripts: only letters, digits and
      ``. _ + @ , -`` are kept, and anything else -- spaces, '=', quotes, slashes,
      shell characters -- becomes '_'. A configuration named
      'LiDMCct_chel_ctmin_toO=pbc=F F F' gave a directory with spaces, which stopped
      a parallel loop sent to a cluster's queue at its start. A job checkpointed with
      such a name and resumed starts those iterations in the new directories.

2026.10.25 -- Bugfix: one wording for a failed loop iteration
    * A parallel loop reported a failed iteration as "Caught an error in loop
      iteration", a serial loop as "Caught exception in loop iteration", which is the
      text the documentation tells you to search job.out for. Both now use "Caught
      exception in loop iteration", so one search finds every failed iteration.

2026.10.24.1 -- How many of a loop's queue jobs may wait at once
    * New setting for parallel loops whose iterations go to a cluster's queue:
      "Queued at most", the most of the loop's queue jobs waiting or running at
      once (default no limit). The queue's own limit, now shared fairly between
      jobs (seamm-exec 2026.10.24), applies as well.

2026.10.24 -- Bugfix: a loop whose iterations all failed counted as done
    * A loop whose iterations had all failed -- e.g. four replica MD runs that each
      stopped with an error -- carried on as if it were done, so the steps after it
      ran on nothing and a resume skipped it (SEAMM job 5366). Now the job stops at
      the end of such a loop, and resuming it runs the loop again; a parallel loop
      runs the failed iterations again, each from where it failed. A loop with no
      iterations is still done.
    * New for parallel loops: "On resume, rerun failed iterations". With it, a loop
      with any failed iteration stops the job at its end, and the resume runs just
      those iterations again and merges them after the others. It can be turned on
      for the resume of a job that has already stopped.

2026.10.22.1 -- Bugfix: loops checkpointed before 2026.10.22 could not resume
    * A job with a loop that was checkpointed before 2026.10.22 refused to resume
      unless its cores per iteration was changed to automatic. It now resumes
      unchanged too (needs seamm 2026.10.22.1). Its other settings of how the
      iterations run must still be as they were.
    * The user guide now says that a resume refused because a setting changed runs
      nothing, rather than starting the job from the top.

2026.10.22 -- Bugfix: a parallel loop's iterations share the job's cores
    * A parallel loop gave each iteration one core by default, so four replicas in a
      64-core job ran on four cores (job 5368). "Cores per iteration" now defaults to
      automatic: the job's cores shared among the iterations that run at once, e.g.
      16 each for four replicas in a 64-core job. A number is used as given;
      flowcharts saved with 1 keep it, so set them to automatic.
    * The settings that say only how the iterations run -- iterations at once, cores,
      memory and time per iteration, and where the calculations run -- can now be
      changed before resuming the job (needs seamm 2026.10.22).

2026.10.17.1 -- Warn about a fixed random seed in a loop
    * A step in a loop's body that uses a fixed random seed, such as LAMMPS's
      Velocities, gives every iteration the same random numbers: iterations that start
      from the same structure are then the same run, not independent replicas. The
      check before the job runs warns about it, with a fix setting the seed to random.

2026.10.17 -- Parallel loops: MD runs kept for analysis, and a check before running
    * The record of the MD runs that analysis steps read (Viscosity, Diffusivity,
      Liquid Structure, Dielectric Constant, Ionic Conductivity) now comes back from
      a parallel loop: each iteration's runs are added in iteration order, as after a
      serial loop. Independent MD runs in a loop can now run in parallel and be
      analyzed together after it, with "the last MD run of each loop iteration".
      Before, the steps after a parallel loop did not see its runs.
    * Bugfix: the runs of a skipped iteration, whose directory is removed, are no
      longer left in the record, where they named files that no longer existed.
    * A parallel loop over one structure now warns, before the job runs, about each
      step in its body that writes its structure over the current configuration --
      the default of MD and optimization steps -- since two iterations changing the
      structure cannot be merged. The warning offers to discard the structure (for
      independent runs such as MD replicas) or to create a new configuration. The
      warning is repeated in the job's output when the loop starts.
    * Requires seamm 2026.10.17, in which the sub-steps of steps such as LAMMPS keep
      their citations and files in their own iteration; before, iterations running
      together could fail on the job's shared citations. Requires molsystem
      2026.10.17, in which iterations that change a structure in the same way (for
      example by reading its spin multiplicity) no longer conflict.
    * Internal: the source distribution now includes the files needed to build the
      package from it.

2026.10.5 -- Run a loop's iterations in parallel
    * New option "Run iterations in parallel" (off by default). Each iteration then
      runs in an evaluator of its own, at the same time as others, on this machine or
      bundled into queue jobs, and what it did -- structures, properties, table rows
      and cells, files written in the job's directory -- is merged back in iteration
      order. The iterations must be independent: each sees the job's database as it
      was when the loop started (a job-level file it reads is read as it is at that
      moment), and variables set in the loop are not visible after it. ``break``,
      ``continue`` and skipping work as before; a failed iteration is never merged.
      Two iterations changing the same table cell or structure are an error unless
      "the later iteration wins" is chosen, which keeps the later change and writes a
      warning to ``job.out``.
    * Its settings, shown only for a parallel loop: iterations at once (by default
      as many as cores and memory allow), cores, memory and time per iteration, what
      each iteration gets (the structures it works on, or the whole database -- every
      iteration's copy is written as the loop starts, which needs disk space), where
      calculations run (inline, or as separate tasks -- experimental) and same-cell
      writes. Starting an evaluator takes about five seconds, so short iterations are
      better run serially.
    * A job stopped part way through a parallel loop resumes it: merged iterations are
      not run again and running ones resume where they were; an iteration whose
      evaluator was killed is run again, up to twice.
    * A user guide for the Loop step.
    * Requires molsystem, seamm and seamm-exec 2026.10.5.
2026.10.4 -- Loops resume where they stopped
    * A job resumed from its checkpoint (seamm_exec 2026.10.4.1, ``--resume``)
      continues a loop at the iteration and step it had reached, with the same
      iteration directory and the same rows, structures or values to loop over as
      when the loop started; a finished iteration is not run again. An iteration that
      failed and was skipped ("continue to next iteration" or "exit the loop")
      keeps what it wrote, as before, and is not retried.
    * Requires seamm 2026.10.4.

2026.10.3 -- Loops over tables in the job's database
    * Loops over the rows of a table work with tables kept in the job's database (seamm
      2026.10.3); the job's database is committed after each step of the loop body.
    * Bugfix: selecting rows with a test on a numeric column failed when the second
      value was empty, although only "between" uses it.
    * Rows can be selected on the table's index column too.
    * The values of ``_row`` and of the row variables are plain Python values.
2026.9.18 -- Standard structure selection for loops over systems
    * The "For systems in the database" loop now uses SEAMM's standard structure
      selection: the systems to loop over (all, the current one, or those whose name
      is / matches / matches a regular expression) and which configurations of each
      (last, first, all, the current one, or by name), or a variable holding a list
      of configurations or systems. The defaults -- every system, its last
      configuration -- are unchanged, and flowcharts saved with the old options are
      translated when loaded.
    * Bugfix: selecting configurations by "name is" never matched (the name was
      compared by identity, not equality), and "name matches" / "name regexp" fell
      through to no selection at all.
    * Requires seamm 2026.9.18.1 or later.

2025.11.22: Bugfix: fixed floating-point precision issues in For loops
    * This fix addresses floating-point precision issues in For loops that caused early
      termination and generated malformed directory names (e.g., "3.00000000002" or
      "2.999999999998"). The fix calculates the number of decimal places from loop
      parameters and applies rounding to maintain precision throughout loop iterations.

2025.7.23: Bugfix: options not properly set if the loop is in a subflowchart
   * The options of the steps in the loop were not set correctly if the loop was in a
     subflowchart in e.g. a substep step or training step.

2025.5.15: Improved and added to loops over tables
   * Added a 'between' operator to filter rows of tables.
   * Ensured the correct types of variables in the rows of a table, fixing an issues
     that caused e.g. integers to be treated as floats.
   * Added an option, on by default, to make variables with the name of the columns in
     the tables, holding the values.
   * Using directory names that are the index of the row in the table.
     
2024.12.23: Bugfix: Directory name widget not displayed
   * The directory name widget was not displayed for loops over systems in the database.
     This is now corrected.

2024.11.19: Bugfix: error in selection of table rows
   * In a loop "For rows in table" a crietrion on the value of a row might cause an
     error due to mismatch of the types. This is now corrected.
     
2024.11.18: Removed automatic output of structures.
   * While often convenient, writing out the structure at the end of the loop was not a
     reasonable default. If you want the structure, add a write_structure step in the
     loop.
     
2024.11.14: Enhancement: loop control
   * Added methods in the loop_step module to break from a loop, break_loop(), continue
     a loop, continue_loop(), and totally skip an iteration, removing any files
     associated with it, skip_iteration.
     
2024.10.15: Bugfix: incorrectly wrapping text description of substeps
   * When printing the description of the substeps in the loop, the code incorrectly
     wrapped the text, which caused issues with e.g. tables.
     
2024.8.23 -- Enhancement to 'For' loops
   * For integer loops, ensure that the loop variable is an integer and
     make the directory name be value of the loop variable to make it easier
     to find the iteration of interest.

2024.8.21 -- Bugfix: Error selecting systems by name
   * There was a bug selecting system by name in the For Systems in Database branch.
     
2024.8.16 -- Improved handling for For Systems in Database
   * Added ability to get all configurations for each system, as well as using matching
     or regexps for the names of configurations to select.
     
2024.7.30 -- Further improving naming of loop subdirectories
   * For loops now use the value of loop index as the subdirectory
   * Improved handling of lists for ForEach loops so blank-delimited lists work
     properly. Quotes can be used for values with embedded blanks, much like the Linux
     commandline.
     
2024.7.28 -- Improved naming of loop subdirectories
   * The subdirectories now start at 1, not 0, to make counting more normal
   * When looping over systems, now have the option to name the directories
     after the system or configuration name, not the iteration number.
     
2023.11.9 -- Bugfix: "For" loops could crash
   * For loops could crash writing to write final_structure.mmcif before the directory
     had been made.
     
2023.10.30 -- Improved consistency of printing loop information

2023.4.24 -- Better support for rerunning/restarting jobs
    * Remove 'iteration.out' if it already exists.
      
2023.2.15 -- Starting to add loops over structures in the database

* Reorganized the documentation and changed to the standard MolSSI theme.

2022.1.16 -- Improved error handling

* Wrote the traceback for any errors caught to item_nnn/stderr.out to aid debugging.

2021.12.21 -- Cleaned up the printing

2021.12.12 -- Error handling and querying for loops over tables

* Errors in the body of the loop are caught and can be ignored or handled in different
  ways at the direction of the user.
* When looping over rows in a table, a query can be used to select the rows to operate
  on.

2021.10.13 -- updated to Python 3.8 and 3.9

2021.6.3 -- updated for internal changes in argument parsing

2021.2.11 (11 February 2021)
----------------------------

* Updated the README file to give a better description.
* Updated the short description in setup.py to work with the new installer.
* Added keywords for better searchability.

2021.2.4 (4 February 2021)
--------------------------

* Updated for compatibility with the new system classes in MolSystem
  2021.2.2 release.

2020.12.4 (4 December 2020)
---------------------------

* Internal: switching CI from TravisCI to GitHub Actions, and in the
  process moving documentation from ReadTheDocs to GitHub Pages where
  it is consolidated with the main SEAMM documentation.

2020.11.2 (2 November 2020)
---------------------------

* Updated to be compatible with the new command-line argument
  handling.

2020.10.1 (1 October 2020)
--------------------------

* Bugfix: fixed a blocking bug in handling of periodic system.

2020.9.25.1 (25 September 2020)
-------------------------------

* Internal: added a missed installation requirement.

2020.9.25 (25 September 2020)
-----------------------------

* Updated to be compatible with the new system classes in MolSystem.

2020.8.3 (3 August 2020)
------------------------

* Bugfix: corrected problem that caused nested loops to fail
  sometimes.

2020.7.0 (23 July 2020)
-----------------------

* Write the structure out at the end of each iteration so that it can
  be viewed in the dashboard.

0.9 (15 April 2020)
-------------------

* Support for plots in the dashboard.

0.7.0 (17 December 2019)
------------------------

* General clean-up of code and output.

0.6 (8 September 2019)
----------------------

* Cleaned up description.
* Internal: preparing for using PyUp to check dependencies.
  
0.2.0 (2019-07-29)
------------------

* First release on PyPI.

0.1.0 (2019-01-13)
------------------

* First version created in GitHub.
