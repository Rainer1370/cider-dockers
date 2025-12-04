#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

get_machine_id_from_sym_link() {
    # Get the link's target (relative to the link's path)
    settings_path=$(readlink settings/selected_machine.config)

    # Remove ".config" from the name
    machine_id=${settings_path%.config}
    
    echo $machine_id
}

setup_file() {
    # Grab the mx-4122 from the symlink
    if [[ -f settings/selected_machine.config ]]; then
        export PREVIOUS_MACHINE_ID=get_machine_id_from_sym_link
        echo $PREVIOUS_MACHINE_ID
    fi
}

teardown_file() {
    if [[ $PREVIOUS_MACHINE_ID != "" ]]; then
        # Restore the symlink
        ./scripts/select_settings.sh $PREVIOUS_MACHINE_ID
    fi
}

@test "Default to demo prisma settings if no machine ID is passed in" {
    ./scripts/select_settings.sh
    run get_machine_id_from_sym_link
    assert_output "mx-4122"
}

@test "Default to demo prisma settings if the machine ID does not exist" {
    ./scripts/select_settings.sh fake
    run get_machine_id_from_sym_link
    assert_output "mx-4122"
}

@test "Switch machine settings when passed a valid machine ID" {
    ./scripts/select_settings.sh mx-4123
    run get_machine_id_from_sym_link
    assert_output "mx-4123"
}