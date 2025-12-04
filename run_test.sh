#!/bin/bash

: <<'END'
This is a convenience script to make running tests easier.

It takes a partial test file name as its input and automatically finds 
the path to it. If there are multiple, it'll use the last listed path
(usually the shortest).

EXAMPLE:
If we only have one andor test file (test-andor.bats),
we can run it quickly like this:

    ./run_test.sh andor

END

PARTIAL_FILE_NAME=$1
shift # Dump the file name
ARGS=$@


# Find the test file path
TEST_FILE_PATH=$(find ./test/test_files -name "*$PARTIAL_FILE_NAME*" | tail -1)
SETUP_SUITE_FILE_PATH="./test/setup_suite.bash"

FULL_COMMAND="./test/bats/bin/bats $TEST_FILE_PATH --setup-suite-file $SETUP_SUITE_FILE_PATH --print-output-on-failure $ARGS"

echo "Running tests in $TEST_FILE_PATH"
echo "Command: '$FULL_COMMAND'"
eval $FULL_COMMAND