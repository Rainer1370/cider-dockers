#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load

# bats file_tags=test_env

setup_file() {
    export EXPECTED_GID=$(cat $BASE_ENV_FILE | grep SIGRAY_GID | awk -F= '{print $2}')
    export TEST_ENV_FILE=settings/Docker_env_test.list

    # Recreate test_env container so that subsequent tests are running with a fresh slate
    cd test
    docker compose up -d --build --force-recreate
    cd ..

    # Need to wait for entrypoint to finish executing?
    sleep 2
}

teardown_file() {
    cd test
    docker compose down
    cd ..
}

@test "Base settings for tests retrieves the correct sigray GID and UID" {
    source $TEST_ENV_FILE
    assert_equal $SIGRAY_GID $EXPECTED_GID
}

@test "mx-4122 is selected by default" {
    run docker exec test_env readlink $SETTINGS_FILE
    assert_output mx-4122.config
}

@test "sigray user and group is created with the correct id" {
    run docker exec test_env id sigray
    assert_output "uid=1000(sigray) gid=1000(sigray) groups=1000(sigray)"
}

@test "Local environment is synced with CIDER docker environment" {
    # Bashrc sources our environment
    run docker exec test_env bash -c "cat ~/.bashrc"
    assert_output --regexp "source .*settings/environment.sh"
    
    # Check environment variables were exported (Need to source bashrc since docker exec won't)
    run docker exec test_env bash -c "source ~/.bashrc && env"
    assert_output -p EPICS_CA_ADDR_LIST
}

@test "Data folders are generated in the test mode path and owned by sigray" {
    # Get IOC_DATA
    source $TEST_ENV_FILE

    run docker exec test_env ls -l $IOC_DATA
    assert_success
    
    # Folder is not empty
    refute_output "total 0"

    # Files are owned by sigray
    assert_output -p "sigray sigray"
    refute_output -p "root"
}

@test "Expected number of data folders are present in the test mode path" {
    # Get IOC_DATA
    source $TEST_ENV_FILE

    # Count the actual folders currently in IOC_DATA
    run bash -c "docker exec test_env ls $IOC_DATA | wc -l"

    # We expect there to be 18 of them
    assert_output "18"
}

@test "Start scripts are generated" {
    # Get number of containers
    run docker exec test_env bash -c "ls start_scripts"
    assert_success
    refute_output ""
}

@test "Systemd services are added" {
    run docker exec test_env systemctl --type=service
    assert_output -p sigray_iocs.service
}

@test "Medm autostart is set up" {
    run docker exec test_env ls ~/.config/autostart
    assert_output -p Medm.desktop
}

@test "Ignored volume mounts are not shared with host" {
    run ls start_scripts
    assert_output ""

    run ls test/output
    assert_output ""
}