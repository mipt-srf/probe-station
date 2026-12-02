"""DC IV sweep from the tutorial, wrapped into a Pymeasure procedure.

Run it directly to perform one sweep and write a new CSV under ``results/``::

    (.venv) python examples/iv_sweep_procedure.py
"""

from typing import ClassVar

from pymeasure.experiment import FloatParameter, IntegerParameter, Results, unique_filename

from probe_station.measurements.b1500 import (
    SMU,
    ADCMode,
    ADCType,
    ControlMode,
    MeasMode,
    MeasOpMode,
    PgSelectorConnectionStatus,
    PgSelectorPort,
    SweepMode,
)
from probe_station.measurements.pymeasure_base import BaseProcedure
from probe_station.measurements.session import Session
from probe_station.measurements.workers import EndTimeWorker as Worker


class IvSweepProcedure(BaseProcedure):
    """Staircase voltage sweep on one SMU, measuring current."""

    voltage_start = FloatParameter("Start voltage", units="V", default=-3)
    voltage_end = FloatParameter("End voltage", units="V", default=3)
    top_channel = IntegerParameter("Top channel", default=4, minimum=1, maximum=4)
    bottom_channel = IntegerParameter("Bottom channel", default=3, minimum=1, maximum=4)
    steps = IntegerParameter("Steps", default=100, minimum=1, maximum=10001)
    average = IntegerParameter("Integration coefficient", default=127, minimum=1, maximum=127)

    DATA_COLUMNS: ClassVar[list[str]] = ["Voltage", "Current", "Time"]

    def startup(self):
        super().startup()
        self.b1500 = Session.acquire(reset=True)
        self.b1500.data_format(output_format=1, mode=1)

        self.b1500.io_control_mode = ControlMode.SMU_PGU_SELECTOR
        self.b1500.set_port_connection(port=PgSelectorPort.OUTPUT_1_FIRST, status=PgSelectorConnectionStatus.SMU_ON)
        self.b1500.set_port_connection(port=PgSelectorPort.OUTPUT_2_FIRST, status=PgSelectorConnectionStatus.SMU_ON)

        self.smu_top: SMU = self.b1500.smus[self.top_channel]
        self.smu_top.enable()

        self.smu_bottom: SMU = self.b1500.smus[self.bottom_channel]
        self.smu_bottom.enable()

        self.smu_top.force(source_type="voltage", source_range=0, output=0)
        self.smu_bottom.force(source_type="voltage", source_range=0, output=0)

    def execute(self):
        self.b1500.time_stamp = True
        self.b1500.meas_mode(MeasMode.STAIRCASE_SWEEP, self.smu_top)
        self.smu_top.meas_op_mode = MeasOpMode.CURRENT
        self.smu_top.meas_range_current = 0
        self.smu_top.adc_type = ADCType.HRADC
        self.b1500.adc_setup(ADCType.HRADC, ADCMode.MANUAL, self.average)

        self.smu_top.staircase_sweep_source(
            source_type="Voltage",
            mode=SweepMode.LINEAR_DOUBLE,
            source_range=0,
            start=self.voltage_start,
            stop=self.voltage_end,
            steps=self.steps,
            comp=1e-1,
        )

        self.b1500.clear_timer()
        self.b1500.send_trigger()

        total_steps = 2 * self.steps  # LINEAR_DOUBLE sweeps there and back
        for measured, (time, current, voltage) in enumerate(self.b1500.iter_output(total_steps, 3), start=1):
            self.emit("results", {"Time": time, "Current": current, "Voltage": voltage})
            self.emit("progress", measured / total_steps * 100)

            if self.should_stop():
                self.b1500.abort()
                return

    def shutdown(self):
        super().shutdown()
        # shutdown() runs even if startup() failed halfway through
        if getattr(self, "b1500", None) is not None:
            self.b1500.force_gnd()


if __name__ == "__main__":
    procedure = IvSweepProcedure()
    procedure.voltage_start = -3
    procedure.voltage_end = 3
    procedure.steps = 100

    filename = unique_filename("results", prefix="iv_sweep", datetimeformat="")
    results = Results(procedure, filename)

    worker = Worker(results)
    worker.start()
    worker.join(timeout=120)

    print(f"Results file: {filename}")
    print(results.data)
