from cider.core.config_io import ConfigIO
from cider.core.script_adapter import ScriptAdapter
from cider.core.system_migrator import SystemMigrator


class TestSystemMigrator:
    def setup_class(self) -> None:
        config_io = ConfigIO()
        self.migrator = SystemMigrator(config_io)
        self.script_runner = ScriptAdapter(config_io)

    def test_pvs_are_the_same(self) -> None:
        # TODO: Implmement this when components store dbl result in iocData and in saves
        ...

    def test_autosave_saves_the_same_pvs(self) -> None:
        saved_pvs = self.migrator.get_saved_pv_names_from_autosave()
        used_pvs = self.migrator.get_used_pv_names_from_autosave()
        for component in saved_pvs.keys():
            assert component in used_pvs
            saved_component_pvs = saved_pvs[component]
            used_component_pvs = used_pvs[component]
            assert saved_component_pvs.difference(used_component_pvs) == set()

    def test_file_permissions(self) -> None:
        self.script_runner.run_bats_tests("file")

    def test_hardware(self) -> None:
        self.script_runner.run_bats_tests("hardware")
