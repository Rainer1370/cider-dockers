setup_suite() {

    # Get the path to the root directory of this repo
    export PROJECT_ROOT="$(cd "$(git rev-parse --show-toplevel)" >/dev/null 2>&1 && pwd)"
    export TAG=$(git describe --tags)

    source scripts/helper_functions.sh

    export SETTINGS_FILE="settings/current_machine/environment.config"
    export BASE_ENV_FILE=$(get_base_environment_file)

    set -a
        source $BASE_ENV_FILE
    set +a

    # make executables in src/ visible to PATH
    PATH="$PROJECT_ROOT/src:$PATH"
}
