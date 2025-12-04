from enum import StrEnum


class EnvironmentVariableNames(StrEnum):
    SERVER_PORT = "EPICS_CA_SERVER_PORT"
    PORT_LIST = "EPICS_CA_ADDR_LIST"
