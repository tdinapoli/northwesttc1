import logging

import pyvisa
from pyvisa.constants import Parity, ControlFlow, StopBits


logger = logging.getLogger(__name__)


class NorthwestTC1:
    BAUD_RATE = 19200
    DATA_BITS = 8
    PARITY = Parity.none
    STOP_BIT = StopBits.one
    FLOW_CONTROL = ControlFlow.none
    READ_TERMINATION = "]"
    WRITE_TERMINATION = "]"
    ID = "14"

    def __init__(
        self,
        resource: pyvisa.resources.SerialInstrument,
        ID: str | None = None,
        baud_rate: int | None = None,
        line_ending: str | None = None,
    ) -> None:

        if ID:
            self.ID = ID

        if baud_rate:
            self.BAUD_RATE = baud_rate

        if line_ending:
            self.READ_TERMINATION = line_ending
            self.WRITE_TERMINATION = line_ending

        self.resource = resource

        self.resource.baud_rate = self.BAUD_RATE
        self.resource.data_bits = self.DATA_BITS
        self.resource.stop_bits = self.STOP_BIT
        self.resource.parity = self.PARITY
        self.resource.flow_control = self.FLOW_CONTROL
        self.resource.read_termination = self.READ_TERMINATION
        self.resource.write_termination = self.WRITE_TERMINATION

        ID = self.query("ID")
        assert ID == self.ID, (
            f"ID query for Northwest TC1 should be {self.ID}, not {ID}"
        )

    def query[T](self, msg: str, read_type: type[T] = str) -> T:
        if read_type not in [int, float, str]:
            logger.error(
                f"Invalid read type {read_type}. Valids are int, float and str"
            )
            return read_type()

        self.write(msg, is_query=True)
        response = self.read(msg_len=len(msg))

        match read_type:
            case _ if read_type is int:
                return int(response)
            case _ if read_type is float:
                return float(response)
            case _ if read_type is str:
                return response
            case _:
                logger.error(
                    f"Invalid read type {read_type}. Valids are int, float and str"
                )
                return read_type()

    def read(self, msg_len: int = 0) -> str:
        msg_padding = 1 if msg_len > 0 else 0
        response = self.resource.read()[4 + msg_len + msg_padding :]
        return response

    def write(self, msg: str, value: str = "", is_query: bool = False):
        query_str = "?" if is_query else ""
        self.resource.write(f"[F1 {msg} {value}" + query_str)

    def get_max_stirrer_speed(self) -> float:
        return self.query("MS", read_type=float)

    def get_min_stirrer_speed(self) -> float:
        return self.query("LS", read_type=float)

    def set_stirrer_state(self, state_on: bool):
        state = "+" if state_on else "-"
        self.write(msg="SS", value=state)

    def is_stirrer_on(self) -> bool:
        return self.query("SS") == "+"

    def set_stirrer_speed(self, speed: int):
        max_speed = self.get_max_stirrer_speed()
        min_speed = self.get_min_stirrer_speed()
        assert min_speed <= speed <= max_speed, (
            f"Speed {speed} is out of bounds. Should be in [{min_speed}, {max_speed}]"
        )
        self.write("SS S", value=str(speed))

    def set_temperature_control_state(self, state_on: bool):
        state = "+" if state_on else "-"
        self.write(msg="TC", value=state)

    def is_temperature_control_on(self) -> bool:
        return self.query("TC") == "+"

    def get_max_target_temperature(self) -> float:
        return self.query("MT", read_type=float)

    def get_min_target_temperature(self) -> float:
        return self.query("LT", read_type=float)

    def get_target_temperature(self) -> float:
        return self.query("TT", read_type=float)

    def set_target_temperature(self, temperature: float):
        max_temp = self.get_max_target_temperature()
        min_temp = self.get_min_target_temperature()
        assert min_temp <= temperature <= max_temp, (
            f"Temperature {temperature} is out of bounds. Should be in [{min_temp}, {max_temp}]"
        )
        self.write("TT S", value=f"{temperature:.2f}")

    def get_temperature(self) -> float:
        return self.query("CT", read_type=float)


def main():
    rm = pyvisa.ResourceManager("@py")
    resource = rm.open_resource(rm.list_resources()[-1])
    assert isinstance(resource, pyvisa.resources.SerialInstrument)
    instr = NorthwestTC1(resource)
    print(instr.get_max_stirrer_speed())
    return instr


if __name__ == "__main__":
    instr = main()
