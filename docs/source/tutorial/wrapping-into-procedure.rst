#######################
Wrapping into procedure
#######################

In the :doc:`previous section <writing-your-first-script>` we wrote a script that runs a DC IV sweep from top to bottom: configure the instrument, trigger the sweep, read the data, plot it. It works, but everything about it is one-off — the parameters live in local variables, the data lives in memory, and the only way to change anything is to edit the file.

In this section we turn that script into a **procedure**: a class that describes the same measurement, but in a form the package knows how to run, save and (in the next section) display.

.. seealso:: :ref:`learning-package/structure:Measurement scripts` and :ref:`learning-package/structure:Measurement GUI` to see how procedures are placed in the package.

Why wrap a script into a procedure
==================================

There are a few main advantages that you get when wrapping scripts into procedures:

1. You get consistent writing to a file out of the box, without the need to worry about in which format to store the data and the used parameters. See `The result file`_ for how to load it.

2. You can easily construct a :ref:`GUI <getting-started/usage:Running measurements with GUI>` for running the measurement — the parameters you declare on the procedure become the input fields, and the data you emit becomes the live plot.

3. It's easier to manipulate measurements and build :ref:`complex experimental workflows <learning-package/advanced-usage:Creating complex experiments>` when the measurements are class-based, so that the parameters, the data and the measurement logic itself are coupled together.

The price is an additional layer of complexity. Procedures are run by a worker rather than by the interpreter reading your file top to bottom, so the control flow is less obvious, and the instrument becomes a shared resource that several procedures may want at once — which is why the package routes access through a ``Session``.

.. caution::

    Procedures may also be a poor fit for measurements that produce non-tabular data, or a mix of tabular and non-tabular data — the result file is a single table with a fixed set of columns. If that's your case, consider staying at the script level.

Anatomy of a procedure
======================

A procedure is a subclass of :class:`~probe_station.measurements.pymeasure_base.BaseProcedure` (which in turn is a Pymeasure :class:`~pymeasure.experiment.procedure.Procedure`). Instead of one linear block of code, the measurement is split between a few well-defined pieces:

:parameters: Class attributes such as :class:`~pymeasure.experiment.parameters.FloatParameter` — everything you used to keep in the "main parameters" block of the script. They are written into the result file and turned into GUI fields.

:``DATA_COLUMNS``: The names of the columns of the produced table.

:``startup``: Runs first. Get the instrument and bring it into the state the measurement expects.

:``execute``: The measurement itself. Instead of collecting the data and returning it, you emit each point as soon as it arrives.

:``shutdown``: Runs last, whether the measurement finished, was stopped or raised — the place to bring the instrument back to a safe state.

The worker that runs the procedure calls these in order and takes care of the rest.

``emit("results", ...)`` is what ends up in the file (and, later, in the GUI plot), while ``emit("progress", ...)`` only drives the progress bar. Between the points you also check ``should_stop()``, which is how a running measurement can be interrupted from the outside.

Wrapping the IV sweep
=====================

Here is the full version of the wrapped script if you want to see it at once. We will go through it step by step below.

.. admonition:: DC IV sweep procedure
    :collapsible: closed

    .. literalinclude:: ../../../examples/iv_sweep_procedure.py
        :language: python

* We start by declaring the class and its parameters. This is the parameter block of the script, only now each value carries its name, units and allowed range with it:

  .. literalinclude:: ../../../examples/iv_sweep_procedure.py
    :language: python
    :start-at: class IvSweepProcedure
    :end-at: average = IntegerParameter

  Inside the procedure they are used as plain attributes: ``self.steps`` gives you the number, not the parameter object. The declared bounds are enforced for parameters such as ``steps``.

  .. tip:: Pass ``units`` whenever the value is physical — they are shown in the GUI and stored in the result file.

* Next we declare the columns of the resulting table:

  .. literalinclude:: ../../../examples/iv_sweep_procedure.py
    :language: python
    :start-at: DATA_COLUMNS
    :end-at: DATA_COLUMNS
    :dedent:

  These names are the contract between the measurement and everything downstream: the file header, the GUI plot axes and the :ref:`analysis handlers <getting-started/usage:Data processing>` all refer to the data by them. Prefer the names already used by similar procedures in the package over inventing new ones.

* Everything the script did before the measurement itself goes into ``startup``:

  .. literalinclude:: ../../../examples/iv_sweep_procedure.py
    :language: python
    :pyobject: IvSweepProcedure.startup
    :dedent:

  Compared to the script, the only real change is the first line: instead of creating a :class:`~probe_station.measurements.b1500.B1500` instance of its own, the procedure asks the process-wide ``Session`` for the shared one. The connection is opened on the first call and reused afterwards, so several procedures run one after another don't reconnect each time.

  .. note:: Don't forget ``super().startup()`` — it is what records the start time that ends up in the result file.

* The measurement itself goes into ``execute``. The configuration part is copied from the script almost verbatim, with the local variables replaced by parameters:

  .. literalinclude:: ../../../examples/iv_sweep_procedure.py
    :language: python
    :pyobject: IvSweepProcedure.execute
    :end-at: send_trigger
    :dedent:

* The reading part is where a procedure really differs from a script. The script read the whole sweep at once with :meth:`~pymeasure.instruments.agilent.agilentB1500.AgilentB1500.read_data` and got a :class:`~pandas.DataFrame` at the end. Here we instead pull the points one by one with :meth:`~probe_station.measurements.b1500.B1500.iter_output` and emit each of them immediately:

  .. literalinclude:: ../../../examples/iv_sweep_procedure.py
    :language: python
    :pyobject: IvSweepProcedure.execute
    :start-at: total_steps
    :dedent:

  Every emitted point is appended to the result file right away, which means a long sweep is already partly saved — and, in the GUI, already partly plotted — while it is still running. The progress emission uses the same loop counter, and the ``should_stop`` check is what makes a Stop request actually stop the sweep instead of waiting for all the remaining points.

  .. caution::

      The number of points you ask for must match what the instrument will actually produce, otherwise the reading blocks until the VISA timeout. ``LINEAR_DOUBLE`` sweeps from start to stop and back, so it returns twice as many points as ``steps``.

* Finally, the cleanup goes into ``shutdown``:

  .. literalinclude:: ../../../examples/iv_sweep_procedure.py
    :language: python
    :pyobject: IvSweepProcedure.shutdown
    :dedent:

  In the script, forcing 0 V was simply the last statement — if anything above it failed, the sample stayed biased. In a procedure ``shutdown`` runs in any case, including after an exception or a stop, so this is the right place for anything that must not be skipped.

Running the procedure
=====================

You don't execute a procedure by calling its methods yourself. Instead, you hand it to a :class:`~pymeasure.experiment.results.Results` object, which knows where to write, and to a worker, which runs it:

.. literalinclude:: ../../../examples/iv_sweep_procedure.py
    :language: python
    :start-at: if __name__

Running the file performs the same sweep as in the previous section, and additionally leaves you a datafile. Run it from the repository root. Each sweep creates a new CSV under ``results/``, such as ``results/iv_sweep_1.csv``. The script prints the path it used.

.. code-block:: console

    (.venv) python examples/iv_sweep_procedure.py

.. note::

    The package uses ``EndTimeWorker`` instead of the Pymeasure :class:`~pymeasure.experiment.workers.Worker`. It is the same worker, except that it also writes the measurement end time into the file header.

The result file
---------------

The file written by the worker contains the parameters and the metadata in its header, followed by the data table. Here is the beginning of a real result file — it was produced by the CV sweep procedure shipped with the package, but the layout is the same for any procedure:

.. literalinclude:: ../data/example_cv.csv
    :language: text
    :lines: 1-15

To open the IV sweep CSV, start Python from the repository root and pass ``IvSweepProcedure`` to :meth:`~pymeasure.experiment.results.Results.load`. When the example runs as a script, the CSV header identifies the class as ``__main__.IvSweepProcedure``. Passing the class lets Pymeasure reconstruct its parameters in a new Python session. Use the path printed by your run.

.. code-block:: python

    from pymeasure.experiment import Results

    from examples.iv_sweep_procedure import IvSweepProcedure

    results = Results.load("results/iv_sweep_1.csv", procedure_class=IvSweepProcedure)
    print(results.data)
    print(results.parameters["steps"].value)

.. seealso:: :ref:`getting-started/usage:Data access` for loading CSVs from the package's built-in procedures with :class:`~probe_station.analysis.dataset.Dataset`.

This is advantage number one from the beginning of the page, and you get it without writing a single line of file handling: the same measurement, run with different parameters, produces files that are self-describing and directly comparable.

How the package organizes this
==============================

The example above is a single self-contained file, which is convenient for learning. The measurements shipped with the package split the same code into two files instead:

- :file:`smu/iv_sweep_runner.py` — a plain ``run()`` function holding the instrument logic (the body of ``startup`` and the configuration part of ``execute``). It can be imported and called from a script or from an :ref:`experiment <learning-package/advanced-usage:Creating complex experiments>`, and it can be run directly for a quick manual check.

- :file:`smu/iv_sweep.py` — the procedure, which declares the parameters, calls ``run()`` and emits the results, together with the ``MainWindow`` that gives it a GUI.

The reason is reuse: the same ``run()`` is used by the procedure, by the experiment scripts and by anyone who just wants the bare measurement. When you write your own measurement, it's worth following the same split once the logic settles down.

.. seealso:: :ref:`learning-package/structure:Measurement scripts` for the naming conventions and the full list of available scripts.

Next steps
==========

Your measurement is now a procedure, which means it is one short class away from a full GUI with input fields, a live plot, a log and a Stop button — that is the :ref:`next step <learning-package/advanced-usage:Writing GUI for your scripts>` of this tutorial.
