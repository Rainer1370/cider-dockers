usage="Usage: $(basename "$0")

Copy the log files from all components to /data1/logs.

Options:
-h  Display help text and options
"

while getopts 'h' flag; do
    case $flag in
    h)
        echo "$usage"
        exit
        ;;
    esac
done

timestamp=$(date +"%y%m%d-%H%M%S")
destination_folder="/data1/logs/$timestamp"
echo "Copying log folders to $destination_folder"
mkdir -p $destination_folder

cd $CIDER_REPO
log_folders=$(./operate_machine.sh config | grep iocInfo | grep source | awk '{print $2}')
for folder in $log_folders; do
  # Copy iocInfo
  echo "Making a copy of $folder"
  component=$(echo $folder | awk -F/ '{print $(NF-1)}')
  destination_component_folder="$destination_folder/$component"
  cp -r $folder $destination_component_folder

  # Copy the shadobox log folder
  parent_folder=$(dirname $folder)
  extra_log_folder="$parent_folder/log"
  if [[ -d $extra_log_folder ]]; then
    echo "Making a copy of the extra log folder $extra_log_folder"
    cp -r $extra_log_folder $destination_component_folder
  fi
done


