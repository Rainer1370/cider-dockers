import os
import re
import sys

from cider.core.config_io import ConfigIO
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter

MAX_FLIR = 4


def set_flir_ip(flir_num: int) -> None:
    """
    Set the IP address for a flir camera.
    :param flir_num: Number between 1-4.  This determines what its subnet is.
    """
    if flir_num < 1 or flir_num > MAX_FLIR:
        print("Flir number must be between 1-4")
        return

    # Start the sigray-iocs docker
    config_io = ConfigIO()
    script_runner = ScriptAdapter(config_io)
    docker_manager = OperateMachine(script_runner)
    docker_manager.start("sigray-iocs")

    container = "sigray_iocs"

    # Get the current IP address (maybe use FLIR* instead?)
    current_ip = get_current_ip(docker_manager, container)

    # Set the camera's IP address
    mask = "255.255.255.0"
    flir_ip = get_flir_ip(flir_num)
    if flir_ip is None:
        print("Unable to find flir. Exiting")
        return

    result = docker_manager.execute_command(
        container, f"arv-tool-0.8 network -n {current_ip} ip={flir_ip} mask={mask}"
    )

    # Ensure the persistent IP changed
    result = docker_manager.execute_command(
        container, f"arv-tool-0.8 network -n {current_ip}"
    )
    result = result.split("\n")
    verify_changes(flir_ip, result)


def get_flir_ip(num: int) -> str:
    """
    Get the IP address for a specific flir number.
    :param num: The nth flir that will be added to a system.
    """
    ip_variable_name = f"FLIR{num}_IP"
    return os.environ[ip_variable_name]


def get_current_ip(docker_manager, container: str) -> str:
    """
    Get the camera's current IP address.
    :return: The IP address of the camera.
    """
    result = docker_manager.execute_command(
        container, "arv-tool-0.8 network ls | grep FLIR"
    )
    print(result)
    current_ip = re.findall(r"[0-9]+(?:\.[0-9]+){3}", result)[0]
    return current_ip


def verify_changes(flir_ip, result) -> None:
    """
    Ensures the camera's IP address was successfully set.
    """
    camera_properties = {}
    for prop in result:
        if ":" in prop:
            name, value = prop.split(": ")
            camera_properties[name] = value

    print(camera_properties)
    assert camera_properties["Mode"] == "PersistentIP"
    assert camera_properties["Persistent IP"] == flir_ip
    assert camera_properties["Persistent Mask"] == "255.255.255.0"


if __name__ == "__main__":
    num = sys.argv[1]
    set_flir_ip(num)
