#!/bin/bash

# TODO CS-747: Remove when update logic is handled by a post-update script
# Check if innodb_redo folder exists to determine if database update is required
innodb_folder="/var/lib/mysql/#innodb_redo"
if [ ! -d $innodb_folder ]; then
  /opt/archiver/handle_database_update.sh $innodb_folder
fi

/opt/archiver/mysql_start.sh

# Restarts tomcat twice as the site won't load consistently when restarting
./sampleStartup.sh restart
./sampleStartup.sh restart