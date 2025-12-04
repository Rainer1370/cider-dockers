import os

from cider.core.config_io import ConfigIO
from cider.core.defect_correction import constants
from cider.core.docker_component import DockerComponent
from cider.core.docker_component_state import DockerComponentState
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector


def create_component_status(component_name: str) -> DockerComponentState:
    """
    Create the component state for the given component name.
    :param component_name: Name of the component to create the status for.
    :return: Component's state instance.
    """
    os.environ["PYTHONASYNCIODEBUG"] = "1"

    config_io = ConfigIO()
    script_runner = ScriptAdapter(config_io)
    operate_machine = OperateMachine(script_runner)
    machine_selector = MachineSelector(operate_machine)
    machine_creator = MachineCreator(machine_selector)
    machine = constants.get_current_machine_name()

    machine_info = operate_machine.yaml_parser.get_machine_info(machine)
    yml_component = machine_info.nodes[component_name]

    # Load machine settings for variable evaluation
    machine_creator.load_machine_settings(machine)
    evaluated_settings = operate_machine.get_evaluated_environment(machine)
    docker_component = DockerComponent(yml_component=yml_component,
                                       machine_name=machine,
                                       machine_creator=machine_creator,
                                       evaluated_settings=evaluated_settings)
    component_state = DockerComponentState(docker_component)
    return component_state
