#!/bin/bash
# The Environment used in this script are set in the build environment and passed to
# the container.

usermod -d /var/lib/mysql/ mysql
service mysql start
#mysql --defaults-extra-file=/etc/mysql/my.cnf -e "CREATE DATABASE archappl"
#mysql --defaults-extra-file=/etc/mysql/my.cnf -e "GRANT ALL ON archappl.* TO 'archappl' identified by 'archappl'"
mysql --user=root --password=epics -e "CREATE DATABASE archappl"

# Grant privileges based on MySQL version
mysql --user=root --password=epics <<EOF
CREATE USER IF NOT EXISTS 'archappl'@'%' IDENTIFIED BY 'archappl';
ALTER USER 'archappl' IDENTIFIED BY 'archappl';
GRANT ALL ON archappl.* TO 'archappl';
EOF

# Change permissions of mysql folder and create tables
export MYSQL_CONNECTION_STRING="--user=archappl --password=archappl --database=archappl"

# Change permissions of mysql folder and create tables
service mysql restart && mysql ${MYSQL_CONNECTION_STRING} < ${SCRIPTS_DIR}/archappl_mysql.sql

# Add the connection pool to the context.xml file - temporarily change ${tomcat_home}
export TOMCAT_HOME=${DEPLOY_DIR}/mgmt
python2 ${SCRIPTS_DIR}/addMysqlConnPool.py
export TOMCAT_HOME=${DEPLOY_DIR}/${TOMCAT_VERSION_FOLDER}

service mysql restart

