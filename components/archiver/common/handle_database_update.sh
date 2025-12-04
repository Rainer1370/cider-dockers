#!/bin/bash

innodb_folder=$1

usermod -d /var/lib/mysql mysql

# Remove old log files to avoid InnoDB startup issues and create innodb_redo directory.
rm -f /var/lib/mysql/ib_logfile*
mkdir -p $innodb_folder

# Clear MySQL error log and set ownership of mysql directories
: > /var/log/mysql/error.log
chown -R mysql:mysql /var/lib/mysql /var/run/mysqld /var/log/mysql

service mysql start

# Wait until MySQL reports server upgrade completed in the error log
echo "Waiting for MySQL Database Upgrade to finish..."
while ! grep -q "ready for connections\." /var/log/mysql/error.log; do
  echo "MySQL status: $(tail -n 1 /var/log/mysql/error.log)"
  sleep 20
done

# Get the debian-sys-maint user password from the configuration file
MYSQL_DEB_PASS=$(grep 'password =' /etc/mysql/debian.cnf | awk -F= '{gsub(/^[ \t]+/, "", $NF); print $NF}' | head -n 1)

# Update the debian-sys-maint user with the retrieved password
mysql --user=root --password=epics <<EOF
CREATE USER IF NOT EXISTS 'debian-sys-maint'@'localhost' IDENTIFIED BY "$MYSQL_DEB_PASS";
ALTER USER 'debian-sys-maint'@'localhost' IDENTIFIED BY "$MYSQL_DEB_PASS";
GRANT ALL PRIVILEGES ON *.* TO 'debian-sys-maint'@'localhost' WITH GRANT OPTION;
FLUSH PRIVILEGES;
EOF

service mysql stop