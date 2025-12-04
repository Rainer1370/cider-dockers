# Sources the bashrc file to load environment variables
usage="Usage: $(basename "$0") [OPTIONS]

Run unit tests.

OPTIONS:
    -h:         Display help text and options
    -c:         Exclude coverage tests.
    -d:         Perform a dry run, listing the tests that would be run.
    -i:         Include deploy tests, which take much longer than normal unit tests.
    -u:         Run tests and assign failed tests as ignored on future runs.

This script runs unit tests for CIDER.

Example: $(basename "$0")
Example: $(basename "$0") -u
Example: $(basename "$0") -c
"

# Configuration
TEST_CORE_PATH="tests/core"
ignored_tests_file="tests/core/ignored_tests.txt"
MARKS_TO_IGNORE="select_machine or deploy"

# Parse arguments
COVERAGE=true
update=false
dry_run=false
include_deploy_tests=false

while getopts 'hcdiu' flag; do
    case $flag in
    h)
        echo "$usage"
        exit
        ;;
    c) COVERAGE=false ;;
    d) dry_run=true ;;
    i) include_deploy_tests=true ;;
    u) update=true ;;
    esac
done

run_pytest() {
    test_folder=$1
    args=$2

    if [[ $dry_run == true ]]; then
        args+=" --collect-only"
    fi

    unit_test_args="$args"
    deploy_test_args="$args"
    if [[ $COVERAGE == true ]]; then
        # TODO CS-674: Increase coverage threshold to 85% (migrator logic has 30% coverage)
        coverage_fail_args="--cov-fail-under=80 --cov-report term"
        coverage_args="--cov=cider --cov-report xml"

        # If running deploy tests, check the combined coverage report. Otherwise,
        # only check the unit tests coverage.
        unit_test_args+=" $coverage_args"
        deploy_test_args+=" $coverage_args"
        if [[ $include_deploy_tests == true ]]; then
            deploy_test_args+=" $coverage_fail_args --cov-append"
        else
            unit_test_args+=" $coverage_fail_args"
        fi
    fi

    # TODO CS-528: Fix marked tests, which fail intermittently due to select_machine
    unit_test_args+=" -m 'not ($MARKS_TO_IGNORE)'"
    command=$(get_pytest_command $test_folder auto "$unit_test_args")
    echo "$command"
    eval "$command"

    if [[ $include_deploy_tests == true ]]; then
        deploy_test_args+=" -m deploy"
        echo "Running deploy tests"
        command=$(get_pytest_command $test_folder 1 "$deploy_test_args")
        echo "$command"
        eval "$command"
    fi

    if [[ $COVERAGE == true ]]; then
        echo "Checking coverage of changes that differ from master"
        poetry run diff-cover coverage.xml --compare-branch origin/master --fail-under=85
    fi
}

get_pytest_command() {
    # Return the command for running pytest with:
    # - Optional parallel workers
    # - pytest marks to ignore
    test_folder=$1
    num_processes=$2
    args=$3

    command="poetry run pytest -n $num_processes --dist loadgroup $test_folder $args"
    echo $command
}

update_ignored_tests_file() {
    # Update the file that stores the failed tests we should ignore
    test_folder=$1
    ignore_file=$2

    output=$(run_pytest $test_folder -rf | tee /dev/tty)
    failed_tests=$(echo "$output" | grep FAILED | cut -d ' ' -f 2 | sort)

    echo "$failed_tests" > $ignore_file
}

get_ignored_test_args() {
    file=$1
    args=""
    while read test_name; do
        args+="--deselect=$test_name "
    done < $file


    echo "$args"
}

# Run tests
source ~/.bashrc
set -e

./run_test.sh service

# TODO CS-7: Remove the ignored tests file when the tests are all fixed
if [[ $update == true ]]; then
    echo "Updating ignored tests"
    update_ignored_tests_file $TEST_CORE_PATH $ignored_tests_file
else
    echo "Running tests"
    pytest_args=$(get_ignored_test_args $ignored_tests_file)
    run_pytest $TEST_CORE_PATH "$pytest_args"
fi
